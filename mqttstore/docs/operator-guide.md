# MQTTStore — Operator’s Guide

*Operate and recover a MariaDB archive*

[Guide collection](README.md) · [Install MQTTStore](../README.md#installation) · [Examples](examples/) · [Next · System Guide](system-guide.md)

Copyright © 2026 Volker Christian · [me@vchrist.at](mailto:me@vchrist.at)

Yesterday’s report printed the same temperature for three hours. Did the greenhouse really stay that steady, or did the reporting job keep showing an old row? Check the raw archive and the climate table separately before restarting the writer.

Use the two tables from [the Quickstart](quickstart.md). Keep a database client open on that disposable installation and the writer’s log visible beside it. You will need both to distinguish a gap in delivery from a report the database could not accept. For the recovery exercise you will also need an independent, empty test server.

**Predict before you start.** How do you stop the writer and still verify the last insertion?

## 1. Choose the installation boundary

Install the [writer](../README.md#installation) close to the database. Start MariaDB and the broker before MQTTStore. A local socket simplifies access control. Use `localhost` and the verified socket for local access. On TCP choose an explicit IP address and port. The connector receives all three values. Check the [server identity and route](reference/README.md#check-the-database-endpoint) with the actual account before starting the writer.

Protect the database path independently of MQTT TLS. The database options do not configure a trusted CA or verify a server name. Keep the exercise on a local socket or private loopback. If your broker enforces topic permissions, grant read access only to the filters you intend to archive. MQTTBroker has no built-in topic access control. Restrict its listener to trusted clients. Raw payloads and backups can reveal personal or operational information.

The Quickstart gives its temporary user permission to create tables. In a managed service, have the schema owner provision both tables first. Give the writer INSERT on those tables, disable automatic creation under `db storage` and use a separate account with SELECT for reporting. Test the privileges separately. An INSERT-only account should fail a read of a climate row. Confirm a fresh measurement through the reporting account.

Run the service in the foreground with a dedicated identity. Make its working directory explicit so the private configuration, projection and socket names resolve to the intended files. Protect secrets with mode 0600. Provide a writable private runtime directory and use [service supervision](../../docs/guides/deployment.md#service-supervision) for restart policy and logs.

With automatic creation disabled, the first incoming message triggers the database connection. Wait for a subscription grant before sending a test report. Look for `MariaDB: connected` and then check both tables. A running process and a successful login can coexist with a failing INSERT.

### Check access as the service

Before switching to the supervised process, run the private test as that service identity from the intended working directory. Check it can read its configuration and projection and reach the socket. Have the administrator check effective grants without exposing any credentials. Start one writer only. A second client using the same MQTT ID can disconnect the first and make a healthy service look unstable.

After a controlled service restart, check a fresh sample in both tables. Send a unique text marker on the isolated check topic as described in chapter 2 and verify it in the raw archive. Review the supervisor’s journal for repeated logins, denied table operations and restarts. Stop a restart loop before adjusting account grants. A connection error alone gives no reason to grant schema privileges.

## 2. Detect loss and drift

Check the subscription result in the writer terminal. A value of 128 means the broker refused that filter. If automatic creation is enabled, look for `ensured raw MQTT table`. In the verified database session compare the latest measurement time and count with the climate results. The third query shows the constraints each climate row must satisfy.

```sql
SELECT MAX(received_at), COUNT(*)
FROM mqttsuite_demo.mqtt_messages
WHERE topic = 'greenhouse/measurements';
SELECT MAX(received_at), COUNT(*) FROM mqttsuite_demo.climate;
SHOW CREATE TABLE mqttsuite_demo.climate;
```

If the raw table stays empty, run the [MQTTCLI monitor](user-guide.md#1-choose-the-subscription) on the same broker. If both are quiet, follow the sensor back to the broker. If the monitor sees reports, check the writer’s subscription and database connection. A climate row without a raw row is possible. Look for `raw MQTT message insert failed` and the MariaDB error number. Check permissions, schema, available space and the statement size limit.

If only the archive grows, open the newest payload and the projection file side by side. Check the topic and follow each JSON Pointer. Compare the values with the column constraints. For the [incomplete sample](quickstart.md#4-test-an-incomplete-sample) the expected result is a new archive row, no new climate row and `projection 'roof' insert failed`. A skipped projection can also mean that the payload was text or the topic did not match.

**Before stopping.** Pause the isolated test publishers. Send the [unique check marker](user-guide.md#1-choose-the-subscription) and wait for its exact value in the raw table. Record the row ID and time and check the last expected measurement separately in both tables. Stop the writer with Ctrl+C. A disconnect cannot tell you whether the last outstanding statement finished. Let pending work settle, repeat the queries and record any gap before taking a backup or changing the schema.

If the marker is missing after shutdown, keep the last confirmed row as the recovery point. Check for an outstanding database operation with the administrator. Record the time window and which measurements have independent evidence. After restart send a different marker. Seeing the second one establishes that delivery resumed. It leaves the original gap open until you reconcile it against the source.

## 3. Preserve and restore

A recovery rehearsal asks two questions. Can you reproduce the last confirmed sample on another server? Can a new measurement arrive there without changing the source? Run this exercise on two private MariaDB instances with distinct server IDs and absolute socket names on one test host. Leave all writers stopped and prohibit concurrent data or schema changes throughout the copy. The two tables should use InnoDB. Confirm this with `SHOW CREATE TABLE` in the source session.

**Prepare the accounts.** Follow the [Quickstart login procedure](quickstart.md#1-prepare-the-database) in separate source and target administrator terminals. Compare `@@socket`, `@@server_id`, `@@datadir` and `CURRENT_USER()` with independent provisioning records on each side. Stop on any mismatch. Use a different randomly generated password for each marker below and keep them private.

In the verified **source** session grant read access to the exercise database. In the verified **target** session create a new database and two local accounts. The restore account can build and inspect the tables. The writer will only insert new rows. Stop on any creation error.

```sql
-- Source administrator
CREATE USER 'archive_backup'@'localhost'
  IDENTIFIED BY 'REPLACE-BACKUP-PASSWORD';
GRANT SELECT ON mqttsuite_demo.* TO 'archive_backup'@'localhost';
```

```sql
-- Target administrator
CREATE DATABASE recovered CHARACTER SET utf8mb4;
CREATE USER 'archive_restore'@'localhost'
  IDENTIFIED BY 'REPLACE-RESTORE-PASSWORD';
CREATE USER 'archive_probe'@'localhost'
  IDENTIFIED BY 'REPLACE-PROBE-PASSWORD';
GRANT CREATE, INSERT, SELECT ON recovered.*
  TO 'archive_restore'@'localhost';
GRANT INSERT ON recovered.* TO 'archive_probe'@'localhost';
```

## 4. Verify both endpoints

Open a fresh Bash shell at the MQTTSuite root. Run the remaining backup blocks in that same shell. The commands stop the shell on failure. Enter the absolute socket names and numeric IDs you verified. Keep the sockets in protected directories and the servers running throughout.

```bash
set -euo pipefail
set -C
umask 077
read -r -p 'Source socket: ' source_socket
read -r -p 'Source server ID: ' source_id
read -r -p 'Target socket: ' target_socket
read -r -p 'Target server ID: ' target_id
[[ $source_socket == /* && -S $source_socket ]]
[[ $target_socket == /* && -S $target_socket ]]
[[ $source_id != "$target_id" ]]
[[ ! $source_socket -ef $target_socket ]]
source_db=(--no-defaults --protocol=SOCKET
           --socket="$source_socket" -u archive_backup -p)
target_db=(--no-defaults --protocol=SOCKET
           --socket="$target_socket" -u archive_restore -p)
```

The flag `-p` asks for a password each time. Use the backup password for the source and the restore password for the target. Each identity check combines the login, socket and server ID. No command consults option files. A successful query with the wrong identity must also stop the rehearsal.

```bash
identity="SELECT CONCAT_WS('|',CURRENT_USER(),@@socket,@@server_id)"
source_identity="archive_backup@localhost|$source_socket|$source_id"
target_identity="archive_restore@localhost|$target_socket|$target_id"
actual=$(mariadb "${source_db[@]}" -NBe "$identity")
[[ $actual == "$source_identity" ]]
actual=$(mariadb "${target_db[@]}" -NBe "$identity")
[[ $actual == "$target_identity" ]]
```

If either comparison closes your shell, return to the two administrator sessions. A different socket can mean you entered an alias. A different account can indicate that the connector matched a different host grant. Resolve the discrepancy with the administrator and start again. Keep the identity checks intact.

## 5. Capture a consistent backup

Use the private `../mqtt-work` directory from the Quickstart. The first command makes a new backup folder for each attempt. The cutoff records counts, the highest ID and the latest database time for **each** table. The query orders the results by label so the raw row comes first. The two counts may differ. You are comparing each table with its own restored copy. The single transaction covers the dump. A quiet source makes the separate cutoff queries comparable.

```bash
backup=$(mktemp -d ../mqtt-work/backup.XXXXXXXX)
printf 'Backup directory %s\n' "$backup"
cutoff="SELECT 'raw',COUNT(*),MAX(id),MAX(UNIX_TIMESTAMP(received_at))
        FROM mqtt_messages
        UNION ALL
        SELECT 'climate',COUNT(*),MAX(id),MAX(UNIX_TIMESTAMP(received_at))
        FROM climate ORDER BY 1 DESC"
mariadb "${source_db[@]}" -NB mqttsuite_demo -e "$cutoff" \
    > "$backup/source.tsv"
mariadb-dump "${source_db[@]}" --single-transaction --hex-blob \
    --skip-add-drop-table --skip-add-locks --skip-disable-keys \
    --skip-triggers mqttsuite_demo mqtt_messages climate \
    > "$backup/archive.sql"
test -s "$backup/archive.sql"
mariadb "${source_db[@]}" -NB mqttsuite_demo -e "$cutoff" \
    > "$backup/after.tsv"
cmp "$backup/source.tsv" "$backup/after.tsv"
cat "$backup/source.tsv"
```

Expect two lines and no difference from `cmp`. Stop on a changed cutoff, an empty table that should contain samples or a dump error. A partial dump can still leave a file. Keep the last verified backup.

Hexadecimal output preserves binary payloads. These demo tables have no triggers. A site with additional objects needs its own backup plan for them, grants and service settings. Keep the matching projection, schema and version information with the protected backup. Store passwords separately.

Check that the archive contains both tables before relying on it. Look for each table definition and its data statements in the protected file. Avoid pasting the dump into an incident report. Even hexadecimal data can reveal the original message to anyone who can read the file.

## 6. Restore into an empty database

Recheck the target just before loading. The target account can see every table in `recovered`. An unexpected table, a changed identity or a client error stops the shell. Never retry a partial restore into the same schema. Investigate it first and have the target owner prepare a fresh empty destination.

```bash
actual=$(mariadb "${target_db[@]}" -NBe "$identity")
[[ $actual == "$target_identity" ]]
tables=$(mariadb "${target_db[@]}" -NBe 'SHOW TABLES FROM recovered')
[[ -z $tables ]]
mariadb "${target_db[@]}" recovered < "$backup/archive.sql"
mariadb "${target_db[@]}" -NB recovered -e "$cutoff" \
    > "$backup/restored.tsv"
cmp "$backup/source.tsv" "$backup/restored.tsv"
cat "$backup/restored.tsv"
```

Silence from `cmp` means both rows match the recorded cutoff. Confirm the last marker in both administrator sessions. Use the following in the target session and substitute `mqttsuite_demo` for `recovered` in the source session. Compare ID, time in the same time zone and the original bytes.

```sql
SELECT id, UNIX_TIMESTAMP(received_at), HEX(payload)
FROM recovered.mqtt_messages
WHERE topic = 'greenhouse/check' ORDER BY id DESC LIMIT 1;
SELECT id, UNIX_TIMESTAMP(received_at), temperature, humidity,
       soil_moisture, solar_east, solar_west
FROM recovered.climate ORDER BY id DESC LIMIT 1;
```

A matching marker proves a particular byte sequence survived. The climate query checks all five numbers in the latest typed sample. Neither comparison proves that every row matches. For a full rehearsal compare ordered, complete exports of both tables under the same time zone and use binary-safe representations of raw payloads. The [isolated database test](system-guide.md#5-exercise-a-delayed-insert) compares the original topics and bytes and the five projected values for every sample in its fixture.

If a restored time or ID differs, leave both installations stopped. Check server identity, dump completion, the write pause and engine selection before retrying. Preserve the failed comparison and its cutoff. Avoid adjusting rows by hand to make the totals agree.

## 7. Prove the next write

Keep the source writer stopped. In the backup shell, give the verified target socket a new name. Check that the recovery configuration is unused. If either command fails, stop and inspect the existing files.

```bash
ln -sT -- "$target_socket" ../mqtt-work/recovery.sock
test ! -e ../mqtt-work/recovery.conf
```

Now create `../mqtt-work/recovery.conf` with mode 0600. Supply the probe password. Leave the source configuration untouched.

```ini
in-mqtt.db.host="localhost"
in-mqtt.db.socket="../mqtt-work/recovery.sock"
in-mqtt.db.password="REPLACE-PROBE-PASSWORD"
```

In separate terminals at the repository root, start the [private broker](quickstart.md#2-connect-the-writer) if needed and run this writer. Confirm the broker owns the loopback listener. Automatic creation is disabled, so wait for `r: 1` and send the [morning report](quickstart.md#3-read-the-evidence) once from a third terminal.

```bash
mqttstore \
    --config-file "../mqtt-work/recovery.conf" \
    in-mqtt \
        --disabled=false \
        remote \
            --host 127.0.0.1 \
            --port 18883 \
        session \
            --client-id recovery-probe \
            --qos 1 \
        sub \
            --topic greenhouse/measurements \
        db \
            --username archive_probe \
            --database recovered \
            storage \
                --auto-create-raw-table=false \
                --projection-file mqttstore/docs/examples/greenhouse.json
```

In the backup shell compare both sets of counts with the saved cutoff.

```bash
mariadb "${target_db[@]}" -NB recovered -e "$cutoff"
mariadb "${source_db[@]}" -NB mqttsuite_demo -e "$cutoff"
```

Each target count should increase by one. Both source counts should be unchanged. Check the target climate temperature of 34.8 °C. Stop the probe and private broker. Keep the original backup until the next recovery test succeeds.

## 8. Change a schema

Before upgrading, check `SHOW CREATE TABLE mqttsuite_demo.mqtt_messages` against the [raw column reference](reference/README.md#raw-storage). Automatic creation leaves an existing table alone. Check that `topic` can hold your largest UTF-8 topic, the text columns can accept four-byte characters and the required prefix index fits the chosen engine. An undersized column can reject the entire insert or truncate data under permissive SQL settings.

For example, if the topic is too narrow or the text copy lacks four-byte support, first rehearse the following on the recovered copy with its writer stopped. The example assumes the other columns match the reference. Have the schema owner review indexes, collations, free space and conversion warnings. A character conversion cannot recover bytes already lost.

```sql
ALTER TABLE recovered.mqtt_messages
  MODIFY topic TEXT CHARACTER SET utf8mb4 NOT NULL,
  MODIFY payload_text LONGTEXT CHARACTER SET utf8mb4 NULL;
SHOW WARNINGS;
SHOW CREATE TABLE recovered.mqtt_messages;
```

Verify the cutoff and exact bytes again. Try your longest expected topic, a four-byte character, binary data and a new complete measurement in isolation. If a rehearsal fails, keep the source untouched. Correct the schema and repeat on a fresh restoration. For a managed change, schedule a write pause, record a final marker, take a verified backup and allow time for rollback. Retain the compatible binary, schema and projection as a set. Restore into a clean database and verify the endpoint and marker before switching back.

Plan retention for both raw payloads and typed tables. Estimate daily rows from delivered messages per second multiplied by 86,400, then measure index and payload growth under realistic traffic. Reconcile any missing records from an independent event log. Never replay a collection of archived control messages onto live topics.
