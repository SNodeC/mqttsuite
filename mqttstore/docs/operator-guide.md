# MQTTStore — Operator’s Guide

*Operate and recover a MariaDB archive*

Copyright © 2026 Volker Christian · [me@vchrist.at](mailto:me@vchrist.at)

MQTTStore receives MQTT messages and writes them to MariaDB. Monitor delivery and database progress separately. A report that repeats the same value for hours may be showing the last successful insert.

Use the archive and typed table from [the Quickstart](quickstart.md) to rehearse startup, fault isolation and recovery. Keep the writer log and an administrator session on the disposable database available. Recovery requires a second, empty test server.

![Operating an archive](figures/operator-guide.svg)

## 1. Choose the installation boundary

Place the [writer](../README.md#installation) near MariaDB. Bring up the database and broker first. For local access use `localhost` and a verified Unix socket. For TCP specify the IP address and port. The connector receives host, port and socket. Test the [server identity and route](reference/README.md#check-the-database-endpoint) with the service account.

MQTT transport encryption covers only the broker connection. Database options provide no trusted certificate authority or server name verification. Keep tests on a socket or private loopback. Grant read access only to the intended filters on brokers with topic permissions. MQTTBroker has no built-in topic access control, so restrict the listener to trusted clients. Protect raw data and backups as potential sources of personal and operational information.

The temporary account has CREATE privileges. For managed use, have the schema owner create both tables. Grant the writer only INSERT on them, set `--auto-create-raw-table=false` under `db storage` and grant SELECT to a separate reporting account. Verify that the writer cannot read a row and the reporting account sees a new measurement.

Run in the foreground with a dedicated identity, a private writable runtime directory and mode 0600 for secrets. Set the working directory explicitly for the configuration, projection and socket paths. Use [service supervision](../../docs/guides/deployment.md#service-supervision) for logs and restart policy.

### Check access as the service

Rehearse from that directory as the intended identity. Check configuration and projection readability, socket access and effective grants without exposing credentials. Start one writer. A second client with the same MQTT ID can displace it repeatedly.

Wait for the subscription grant. With automatic creation disabled the first message initiates the database connection. Publish a sample, look for `MariaDB: connected` and verify new rows in both tables. The login can succeed even when a write fails.

After a controlled service restart repeat the sample and the marker check in chapter 2. Inspect the supervisor journal for frequent logins, denied table operations and restarts. Stop a restart loop before adjusting privileges. Investigate connection failures separately from schema permissions.

## 2. Detect loss and drift

Check the subscription result first. Code 128 indicates refusal. With automatic creation enabled also require `ensured raw MQTT table`. In the verified SQL session compare the latest insertion times and counts for the measurement topic with the typed results. Inspect the table definition for its column constraints.

```sql
SELECT MAX(received_at), COUNT(*)
FROM mqttsuite_demo.mqtt_messages
WHERE topic = 'workshop/measurements';
SELECT MAX(received_at), COUNT(*) FROM mqttsuite_demo.measurements;
SHOW CREATE TABLE mqttsuite_demo.measurements;
```

For an empty archive, run the [MQTTCLI monitor](user-guide.md#1-choose-the-subscription) against the same broker. If neither subscriber sees traffic, trace the publisher’s connection. If the monitor sees reports, check the writer subscription and database connection. A typed insert can succeed alone. For `raw MQTT message insert failed`, record the MariaDB error number and check grants, schema, disk space and statement size.

When only raw rows arrive, check whether the topic matches and the payload is JSON. Follow each field path in the projection and compare the results with the column constraints. The [incomplete sample](quickstart.md#4-test-an-incomplete-sample) gives a new raw row, an unchanged typed count and `projection 'machine' insert failed`.

Before stopping, pause publishers on the isolated broker. Send a [unique check marker](user-guide.md#1-choose-the-subscription) and find that exact value in the raw table. Record ID and time and verify the last expected measurement separately in both tables. Press Ctrl+C in the writer terminal. A disconnect cannot confirm completion of outstanding statements. Allow them to settle and repeat the queries. Record gaps before backup or schema work.

If the marker is missing, use the last confirmed row as the recovery point. Have the administrator check pending operations. Record the affected interval and independent evidence for measurements. A different marker after restart confirms resumed delivery. Reconcile the earlier gap against the source.

## 3. Preserve and restore

Use two private servers on one test host with distinct IDs and absolute socket paths. Keep writers stopped and prohibit all concurrent data and schema changes during the copy. In the source session verify InnoDB for both tables with `SHOW CREATE TABLE`.

Follow the [Quickstart login procedure](quickstart.md#1-prepare-the-database) separately for each server. Verify `@@socket`, `@@server_id`, `@@datadir` and `CURRENT_USER()` against independent records. Stop on any mismatch or creation error. Replace each password marker with a different private random password.

In the source session create a local read-only backup account.

```sql
-- Source administrator
CREATE USER 'archive_backup'@'localhost'
  IDENTIFIED BY 'REPLACE-BACKUP-PASSWORD';
GRANT SELECT ON mqttsuite_demo.* TO 'archive_backup'@'localhost';
```

In the target session create a fresh database. Give the restore account enough access to create and inspect tables. The probe account will only insert.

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

Use a new Bash shell at the checkout root for all remaining backup commands. These settings close the shell on failure and protect existing output files. Supply the verified absolute socket paths and numeric server IDs. Keep both servers up and their socket directories protected.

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

The client ignores option files. Each `-p` prompts for a password. Use the backup password at the source and the restore password at the target. Require the exact combination of account, socket and server ID.

```bash
identity="SELECT CONCAT_WS('|',CURRENT_USER(),@@socket,@@server_id)"
source_identity="archive_backup@localhost|$source_socket|$source_id"
target_identity="archive_restore@localhost|$target_socket|$target_id"
actual=$(mariadb "${source_db[@]}" -NBe "$identity")
[[ $actual == "$source_identity" ]]
actual=$(mariadb "${target_db[@]}" -NBe "$identity")
[[ $actual == "$target_identity" ]]
```

If the shell exits, compare both administrator sessions with the original records. An alias can change the socket spelling and a different host grant can change the account. Resolve the cause with the administrator before starting again. Keep both identity checks.

## 5. Capture a consistent backup

Create a fresh backup directory under the private `../mqtt-work`. A cutoff records count, highest ID and latest insertion time for each table. The label ordering puts the raw row first. The dump uses a single transaction. The write pause makes the independent measurements before and after it comparable.

```bash
backup=$(mktemp -d ../mqtt-work/backup.XXXXXXXX)
printf 'Backup directory %s\n' "$backup"
cutoff="SELECT 'raw',COUNT(*),MAX(id),MAX(UNIX_TIMESTAMP(received_at))
        FROM mqtt_messages
        UNION ALL
        SELECT 'measurements',COUNT(*),MAX(id),MAX(UNIX_TIMESTAMP(received_at))
        FROM measurements ORDER BY 1 DESC"
mariadb "${source_db[@]}" -NB mqttsuite_demo -e "$cutoff" \
    > "$backup/source.tsv"
mariadb-dump "${source_db[@]}" --single-transaction --hex-blob \
    --skip-add-drop-table --skip-add-locks --skip-disable-keys \
    --skip-triggers mqttsuite_demo mqtt_messages measurements \
    > "$backup/archive.sql"
test -s "$backup/archive.sql"
mariadb "${source_db[@]}" -NB mqttsuite_demo -e "$cutoff" \
    > "$backup/after.tsv"
cmp "$backup/source.tsv" "$backup/after.tsv"
cat "$backup/source.tsv"
```

Expect two lines and no output from `cmp`. The two tables can have different counts. Stop for a changed cutoff, unexpected empty table or dump failure. A partial dump may leave a file. Retain the last verified backup.

Check the protected dump for both definitions and data statements. Hexadecimal preserves binary data and remains readable to anyone with access. Keep dumps out of incident reports. Save schema, projections and versions alongside the backup and passwords separately. The test tables have no triggers. Plan separately for additional objects, grants and service settings.

## 6. Restore into an empty database

Immediately before loading, confirm the destination again. The restore account can see every table in `recovered`. An unexpected table, changed identity or client error closes the shell. Investigate any partial restore and have the owner provide a new empty database before retrying.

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

A silent `cmp` confirms the two cutoff lines. Run the following in the target administrator session and use `mqttsuite_demo` in place of `recovered` at the source. Compare the marker bytes, IDs, times on a common clock and all five latest measurements.

```sql
SELECT id, UNIX_TIMESTAMP(received_at), HEX(payload)
FROM recovered.mqtt_messages
WHERE topic = 'workshop/check' ORDER BY id DESC LIMIT 1;
SELECT id, UNIX_TIMESTAMP(received_at), temperature, `load`,
       coolant_level, spindle_power, pump_power
FROM recovered.measurements ORDER BY id DESC LIMIT 1;
```

Matching samples establish that those values survived. To compare all records export both tables in full, in the same order and time zone with binary-safe payloads. The [isolated database test](system-guide.md#5-exercise-a-delayed-insert) checks original topics, bytes and all five typed values throughout its fixture.

If an ID or time differs, keep both writers stopped. Preserve the comparison and cutoff. Inspect endpoints, dump completion, the write pause and storage engines before retrying. Leave rows intact for diagnosis.

## 7. Prove the next write

Keep the source writer stopped. In the backup shell make a separate socket link and require an unused configuration path. Stop and inspect the files on failure.

```bash
ln -sT -- "$target_socket" ../mqtt-work/recovery.sock
test ! -e ../mqtt-work/recovery.conf
```

Create `../mqtt-work/recovery.conf` with mode 0600 and the probe password. Preserve the original configuration.

```ini
in-mqtt.db.host="localhost"
in-mqtt.db.socket="../mqtt-work/recovery.sock"
in-mqtt.db.password="REPLACE-PROBE-PASSWORD"
```

In separate terminals at the checkout root, start the [private broker](quickstart.md#2-connect-the-writer) if needed and verify its loopback listener. Start the recovery writer. Automatic table creation is off.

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
            --topic workshop/measurements \
        db \
            --username archive_probe \
            --database recovered \
            storage \
                --auto-create-raw-table=false \
                --projection-file mqttstore/docs/examples/workshop.json
```

Wait for `r: 1` and send the [machine report](quickstart.md#3-read-the-evidence) once from a third terminal. In the backup shell compare both sets of counts with the cutoff.

```bash
mariadb "${target_db[@]}" -NB recovered -e "$cutoff"
mariadb "${source_db[@]}" -NB mqttsuite_demo -e "$cutoff"
```

Both target counts should increase by one. Both source counts should remain fixed. Check 34.8 °C in the latest target row and stop the probe and private broker. Retain the original backup until the next successful recovery test.

## 8. Change a schema

Before an upgrade compare `SHOW CREATE TABLE mqttsuite_demo.mqtt_messages` with the [raw column reference](reference/README.md#raw-storage). Automatic creation preserves existing tables. Check the maximum UTF-8 topic, four-byte character support and the prefix index size for the selected engine. Insufficient capacity can reject an insert or truncate data in permissive mode.

Rehearse corrections on the restored copy with its writer stopped. The example widens the topic and enables four-byte text, assuming other columns match. Have the schema owner review indexes, collations, free space and conversion warnings. Conversion cannot recover lost bytes.

```sql
ALTER TABLE recovered.mqtt_messages
  MODIFY topic TEXT CHARACTER SET utf8mb4 NOT NULL,
  MODIFY payload_text LONGTEXT CHARACTER SET utf8mb4 NULL;
SHOW WARNINGS;
SHOW CREATE TABLE recovered.mqtt_messages;
```

Recheck cutoffs and bytes. Test the longest expected topic, a four-byte character, binary data and a new complete sample in isolation. After failure keep the source untouched and repeat the corrected procedure on a fresh restoration.

Schedule a write pause, final marker, verified backup and rollback time for managed changes. Retain compatible binary, schema and projection versions together. For rollback restore to a clean database and verify the endpoint and marker before switching back.

Estimate daily rows from deliveries per second multiplied by 86,400. Measure index and payload growth under realistic traffic and plan retention for both tables. Reconcile losses against an independent event log. Never replay archived control traffic on live topics.
