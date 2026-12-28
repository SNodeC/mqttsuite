# MQTTStore — Operator’s Guide

*Operate and recover a MariaDB archive*

Copyright © 2026 Volker Christian · [me@vchrist.at](mailto:me@vchrist.at)

Yesterday’s report printed the same temperature for three hours. Did the greenhouse really stay that steady, or did the reporting job keep showing an old row? Check the raw archive and the climate table separately before restarting the writer.

This guide uses the two tables from [the Quickstart](quickstart.md). Keep a database client open on that test installation and the writer’s log visible beside it. You will need both to distinguish a gap in delivery from a report the database could not accept.

![Operating an archive](figures/operator-guide.svg)

## 1. Choose the installation boundary

Install the [writer](../README.md#installation) close to the database. Start MariaDB and the broker before MQTTStore. A local socket simplifies access control. For TCP select the database host and port under `db` and ensure a socket setting does not override them. Protect the network path separately from MQTT TLS.

Use the [Quickstart](quickstart.md) account for a private experiment. For a managed installation, provision the raw schema first and disable automatic table creation. Grant the writer INSERT on the destination tables and only the read access it needs. Keep CREATE and INDEX with the schema owner. Give the analyst SELECT on the reporting tables or a restricted view. Test each account separately.

Store the private configuration under the service identity and limit the file to mode 0600. Convert all relative paths to absolute paths for supervision. Run in the foreground with a dedicated user and a writable private runtime directory. Use the [service example](../../docs/guides/deployment.md#service-supervision) for restart policy.

## 2. Detect loss and drift

Start with the MQTTStore terminal. Check that the broker granted the subscription and, when creation is enabled, that the writer confirmed the raw table. Now switch to the MariaDB prompt. The first query looks only at measurement messages. The second asks how many became climate rows. The third shows the constraints those rows must satisfy.

```sql
SELECT MAX(received_at), COUNT(*)
FROM mqttsuite_demo.mqtt_messages
WHERE topic = 'greenhouse/measurements';
SELECT MAX(received_at), COUNT(*) FROM mqttsuite_demo.climate;
SHOW CREATE TABLE mqttsuite_demo.climate;
```

If the raw table stays empty, run the [MQTTCLI monitor](user-guide.md#1-choose-the-subscription) on the same broker. If the monitor sees reports, check the writer’s subscription and database connection. If both are quiet, follow the sensor back to the broker.

If new raw messages arrive while the climate count stands still, open the newest payload and the projection file side by side. Check the topic and follow each JSON Pointer. Compare the extracted values with the column constraints. Look for the projection name, SQL error and any permission failure in the writer log. Check free disk space, index growth and retention separately.

When an insert fails, retain evidence of the time range and failing SQL operation. Restore connectivity, validate one fresh publication and reconcile missing records explicitly. Reconnecting does not establish that a failed statement succeeded. Avoid replaying an archive onto live control topics.

## 3. Preserve and restore

Open a shell in a new private backup directory. The next command writes `archive.sql` there, so first check that no file with that name exists. Replace `archive_backup` with your backup account. It needs permission to read the tables. Check that they use a transactional engine and keep schema changes out of the backup window.

```bash
umask 077
mariadb-dump --single-transaction -u archive_backup -p \
    mqttsuite_demo > archive.sql
```

Run `echo "$?"` immediately after the dump. If the result is nonzero, inspect the diagnostic and retain your last verified backup. A failed dump can still leave a file. Even a successful dump needs a restore test.

Keep the dump with the projection file, table definitions and service settings that produced those rows. Protect the backup as you would the original data. Keep passwords in the protected credential store.

Copy the dump to a private directory on a separate test server. In its MariaDB client create a fresh database called `recovered`. Confirm the server identity with `SELECT @@hostname, CURRENT_USER()`. Return to the shell on that test server, open the directory containing `archive.sql` and run the following commands with your restore account.

```bash
mariadb -u restore_user -p recovered < archive.sql
mariadb -u restore_user -p recovered \
    -e 'SELECT COUNT(*),MAX(received_at) FROM climate'
```

The last result tells you how many measurements survived and when the newest arrived. Compare it with the counts and time bounds you recorded at backup. Repeat the query with `mqtt_messages` in place of `climate` to check the raw archive as well. The two counts may differ, as the incomplete sample demonstrated.

Finally, point a test writer at `recovered` and connect it to an isolated broker. Send the [morning report](quickstart.md#3-read-the-evidence) and check that both counts increase. Keep the previous backup until you have verified both the restored data and the next write.

## 4. Change a schema

Plan retention for both raw payloads and typed tables. Estimate daily rows from delivered messages per second multiplied by 86,400, then include index sizes and duplicate JSON representations. Measure actual storage under load. Review whether sensitive topics belong in the archive at all.

Before changing a projection, test its mapping and DDL against representative raw samples in isolation. Add compatible columns first, install the matching definition, restart the writer and inspect a new row. Keep the prior configuration and schema backup available for rollback. Pause ingestion for incompatible changes and account for traffic during the interruption.
