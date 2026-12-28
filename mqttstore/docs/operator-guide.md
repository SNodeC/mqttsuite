# MQTTStore — Operator’s Guide

*Operate and recover a MariaDB archive*

Copyright © 2026 Volker Christian · [me@vchrist.at](mailto:me@vchrist.at)

Mara wants to keep recording when a reporting job is offline and to notice when a schema change disrupts ingestion. Separate writer responsibilities from analysis and prove the recovery procedure before depending on it.

![Operating an archive](figures/operator-guide.svg)

## 1. Choose the installation boundary

Install the [writer](../README.md#installation) close to the database. Start MariaDB and the broker before MQTTStore. A local socket simplifies access control. For TCP select the database host and port under `db` and ensure a socket setting does not override them. Protect the network path separately from MQTT TLS.

Use the [Quickstart](quickstart.md) account for a private experiment. For a managed installation, provision the raw schema first and disable automatic table creation. Grant the writer INSERT on the destination tables and only the read access it needs. Keep CREATE and INDEX with the schema owner. Give the analyst SELECT on the reporting tables or a restricted view. Test each account separately.

Store the private configuration under the service identity and limit the file to mode 0600. Convert all relative paths to absolute paths for supervision. Run in the foreground with a dedicated user and a writable private runtime directory. Use the [service example](../../docs/guides/deployment.md#service-supervision) for restart policy.

## 2. Detect loss and drift

Check the subscription result at startup and the raw table confirmation when creation is enabled. Compare the newest expected sample in both tables and the publisher cadence. A single last-value display can hide a gap.

```sql
SELECT MAX(received_at), COUNT(*)
FROM mqttsuite_demo.mqtt_messages
WHERE topic = 'greenhouse/measurements';
SELECT MAX(received_at), COUNT(*) FROM mqttsuite_demo.climate;
SHOW CREATE TABLE mqttsuite_demo.climate;
```

An empty raw table calls for a broker-side check with MQTTCLI and a database connection check. A growing raw table alongside a stationary climate table points to the topic selector, JSON shape, pointer values, grants or constraints. Inspect the projection name and SQL error in the log. Review database disk space, index growth and retention separately.

When an insert fails, retain evidence of the time range and failing SQL operation. Restore connectivity, validate one fresh publication and reconcile missing records explicitly. Reconnecting does not establish that a failed statement succeeded. Avoid replaying an archive onto live control topics.

## 3. Preserve and restore

Set a private backup directory. Use a database backup account with sufficient read privileges and substitute its name below. Keep DDL changes out of a transactional dump. Verify that the tables use a transactional engine.

```bash
umask 077
mariadb-dump --single-transaction -u archive_backup -p \
    mqttsuite_demo > archive.sql
```

Check the exit status and file size. Store the dump securely alongside the matching projection, table DDL, service configuration and recovery instructions. Keep secrets in the protected credential store.

On a separate test server, create a fresh database named `recovered`. Load the dump using an account authorised for restoration. Confirm the client destination before redirecting input.

```bash
mariadb -u restore_user -p recovered < archive.sql
mariadb -u restore_user -p recovered \
    -e 'SELECT COUNT(*),MAX(received_at) FROM climate'
```

Compare raw counts, typed counts and time bounds with the backup point. Reconnect a test writer with the restored schema selected and publish a fresh simulated sample. Rotate backups only after a successful recovery check.

## 4. Change a schema

Plan retention for both raw payloads and typed tables. Estimate daily rows from delivered messages per second multiplied by 86,400, then include index sizes and duplicate JSON representations. Measure actual storage under load. Review whether sensitive topics belong in the archive at all.

Before changing a projection, test its mapping and DDL against representative raw samples in isolation. Add compatible columns first, install the matching definition, restart the writer and inspect a new row. Keep the prior configuration and schema backup available for rollback. Pause ingestion for incompatible changes and account for traffic during the interruption.
