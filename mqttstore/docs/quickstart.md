# MQTTStore — Quickstart

*Record a machine report*

Copyright © 2026 Volker Christian · [me@vchrist.at](mailto:me@vchrist.at)

MQTTStore records the messages it receives from an MQTT broker in a MariaDB database. When the publisher goes offline you can still inspect the original messages. If you also store the numbers from each report in separate columns, a database query can find the highest temperature without reading every message again.

Here MQTTCLI publishes a workshop machine’s readings to MQTTBroker. MQTTStore writes the original message to an archive and copies five numbers into a second table. You will see what happens to each table when the machine sends only a temperature.

![One sample in two tables](figures/quickstart.svg)

## 1. Prepare the database

Install [MQTTStore, MQTTBroker and MQTTCLI](../README.md#installation), Bash, GNU coreutils, Python 3, `jq` and the MariaDB tools (`mariadb-server` and `mariadb-client` on Debian). Use an ordinary Linux account and keep this exercise separate from equipment and operational data.

Run each shell from the directory containing `mqttstore/`. For packaged binaries, get the matching revision of `SNodeC/mqttsuite` on GitHub with **Code → Download ZIP** and extract it first.

### Choose a disposable server

Keep a dedicated database terminal open. If someone has provisioned a disposable instance for you, obtain its absolute Unix socket path, server ID and data directory from them. The socket is the local address of the database. Replace `test_admin` with the supplied administrator and disable client history before entering private values.

```bash
read -r -p 'Test server socket: ' database_socket
[[ $database_socket == /* && -S $database_socket ]] &&
    MYSQL_HISTFILE='' mariadb --no-defaults --protocol=SOCKET \
        --socket="$database_socket" -u test_admin -p
```

If the prompt opens, skip to **Verify the instance**. If you have no test instance, use the next three blocks instead. Stop on any error and check the private log before retrying.

### Prepare once

This procedure leaves system services and host configuration alone. Use a short path so the socket name fits. The installer ties administrator access to your operating system account.

```bash
umask 077
export PATH="$PATH:/usr/sbin" MYSQL_HISTFILE=/dev/null
test "$(id -u)" -ne 0 &&
    mkdir -p ../mqtt-work &&
    lab=$(mktemp -d "$(realpath ../mqtt-work)/store.XXXXXXXX") &&
    mariadb-install-db --no-defaults --datadir="$lab/data" \
        --skip-test-db --auth-root-authentication-method=socket \
        --auth-root-socket-user="$(id -un)" &&
    printf 'Private directory %s\n' "$lab"
```

Save the printed directory privately. To return later, repeat only the first two lines and set `lab` to that exact path. Verify that you own it and its mode is 700. Never use an existing service for this procedure.

### Start or resume

Start a server without host options or TCP access. Strict SQL mode lets the database reject incomplete rows. Keep its process ID in this shell. The loop waits up to 20 seconds for startup.

```bash
database_socket="$lab/db.sock"
admin=(mariadb --no-defaults --protocol=SOCKET
       --socket="$database_socket" --user="$(id -un)")
mariadbd --no-defaults --skip-networking --server-id=58317 \
    --socket="$database_socket" --datadir="$lab/data" \
    --pid-file="$lab/server.pid" --tmpdir="$lab" \
    --sql-mode=STRICT_ALL_TABLES >"$lab/server.log" 2>&1 &
server=$!
deadline=$((SECONDS + 20))
while (( SECONDS < deadline )) && kill -0 "$server" &&
    ! grep -q 'ready for connections' "$lab/server.log"; do
    sleep 0.2
done
```

Before logging in, check that the socket belongs to the process you just started and runs under your user ID. Then check the server ID, socket, data directory, disabled TCP port and strict mode. If any check fails, leave the server and files alone.

```bash
check_fixture() {
    local actual
    python3 - "$database_socket" "$server" <<'PY' &&
import os, socket, struct, sys
with socket.socket(socket.AF_UNIX) as peer:
    peer.connect(sys.argv[1])
    raw = peer.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12)
    pid, uid, _ = struct.unpack("3i", raw)
    if (pid, uid) != (int(sys.argv[2]), os.getuid()):
        sys.exit("Unexpected MariaDB process")
PY
    actual=$("${admin[@]}" -NBr -e 'SELECT @@server_id,
        @@socket, @@datadir, @@port, @@sql_mode') &&
    test "$actual" = "$(printf '58317\t%s\t%s/data/\t0\tSTRICT_ALL_TABLES' \
        "$database_socket" "$lab")"
}
check_fixture && "${admin[@]}"
```

### Verify the instance

For either route, compare the account and server details with the independent values from setup. Stop on any mismatch. Require `STRICT_ALL_TABLES` or `STRICT_TRANS_TABLES` in the SQL mode.

```sql
SELECT CURRENT_USER(), @@server_id, @@socket, @@datadir, @@sql_mode;
```

If resuming an existing archive, skip creation and follow the [login and count checks](user-guide.md#1-choose-the-subscription). Otherwise create a fresh database and local writer. Use a unique long random alphanumeric password in place of the marker. Stop on any SQL error. The writer needs CREATE to set up its archive and INSERT for deliveries. Keep the administrator session for reading results.

```sql
CREATE DATABASE mqttsuite_demo
  CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

CREATE USER 'mqttstore_demo'@'localhost'
  IDENTIFIED BY 'REPLACE-WITH-A-UNIQUE-PASSWORD';

GRANT CREATE, INSERT ON mqttsuite_demo.*
  TO 'mqttstore_demo'@'localhost';
```

Load the table definition from the checkout at the same prompt.

```sql
source mqttstore/docs/examples/measurements.sql
```

This runs the following statement from `measurements.sql`. Read it here without running it twice.

```sql
CREATE TABLE mqttsuite_demo.measurements (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,
  received_at TIMESTAMP(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
  temperature DOUBLE NOT NULL,
  `load` DOUBLE NOT NULL,
  coolant_level DOUBLE NOT NULL,
  spindle_power DOUBLE NOT NULL,
  pump_power DOUBLE NOT NULL
) ENGINE=InnoDB;
```

The table assigns a row number and time to each insert. All five numbers must be present because each column specifies `NOT NULL`. MQTTStore creates the separate raw archive on connection.

## 2. Connect the writer

Use another Bash terminal. Give the verified socket a stable local name by entering the absolute path from `@@socket`. Stop on errors. If the link or private configuration already exists, [check the existing setup](user-guide.md#1-choose-the-subscription).

```bash
umask 077
mkdir -p ../mqtt-work
read -r -p 'Verified socket: ' database_socket
[[ $database_socket == /* && -S $database_socket ]] &&
    ln -sT -- "$database_socket" ../mqtt-work/mariadb.sock
```

In the same shell use your editor to create `../mqtt-work/store.conf`. Enter the writer password in place of the marker and keep all three lines separate.

```ini
in-mqtt.db.host="localhost"
in-mqtt.db.socket="../mqtt-work/mariadb.sock"
in-mqtt.db.password="REPLACE-WITH-A-UNIQUE-PASSWORD"
```

Verify ownership and `-rw-------` with `ls -l ../mqtt-work/store.conf`. Check that the writer reaches the same server through the link. Enter its password when asked.

```bash
mariadb --no-defaults --protocol=SOCKET \
    --socket=../mqtt-work/mariadb.sock -u mqttstore_demo -p \
    mqttsuite_demo -e 'SELECT CURRENT_USER(), @@server_id; SHOW TABLES'
```

Look for `mqttstore_demo@localhost`, the verified server ID and `measurements`. On a mismatch inspect the link and account host grants before going further.

### Start the archive

Use three terminals at the checkout root and leave the database prompt open. In **terminal 1**, check that port 18883 is free. If it is busy identify its owner before proceeding. Start the private broker.

```bash
mqttbroker --config-file mqttbroker/docs/examples/private.conf
```

Verify that your broker owns the loopback listener. In **terminal 2** inspect [workshop.json](examples/workshop.json). A projection tells the writer which values to copy into columns. The `machine` projection matches only the topic `workshop/measurements`. Under `columns`, the path `/temperature` selects the top-level JSON field. The key on the left names its destination column.

Start the writer. The `remote` section selects the broker and `session` assigns a client ID that only one running client may use. A subscription asks the broker to deliver messages whose topics match a filter. The filter `workshop/#` includes the whole workshop. The `db` section selects the account and database.

```bash
mqttstore \
    --config-file "../mqtt-work/store.conf" \
    in-mqtt \
        --disabled=false \
        remote \
            --host 127.0.0.1 \
            --port 18883 \
        session \
            --client-id measurements-archive \
            --qos 1 \
        sub \
            --topic 'workshop/#' \
        db \
            --username mqttstore_demo \
            --database mqttsuite_demo \
            storage \
                --projection-file mqttstore/docs/examples/workshop.json
```

Wait for `MariaDB: connected` and `ensured raw MQTT table`. These confirm login and completion of the table creation statement. Check the socket and account host if authentication fails. Wait also for `r: 1`, the broker’s grant of quality of service (QoS) 1. Stop if the grant is missing or different. A return code of 128 means refusal. Only a test write can confirm that inserts work.

## 3. Read the evidence

In **terminal 3**, inspect `mqttcli/docs/examples/reading.json`. Locate the temperature and coolant level. The `jq` command puts the report on one line so MQTTCLI can publish it as one message.

```bash
reading=$(jq -c . mqttcli/docs/examples/reading.json)

mqttcli \
    --config-file "" \
    in-mqtt \
        --disabled=false \
        remote \
            --host 127.0.0.1 \
            --port 18883 \
        socket \
            --reconnect=false \
        session \
            --qos 1 \
        pub \
            --topic workshop/measurements \
            --message "$reading"
```

In the administrator session retrieve the latest raw message and the latest typed row.

```sql
SELECT topic, payload_format, payload_text
FROM mqttsuite_demo.mqtt_messages ORDER BY id DESC LIMIT 1;
SELECT temperature, `load`, coolant_level, spindle_power, pump_power
FROM mqttsuite_demo.measurements ORDER BY id DESC LIMIT 1;
```

The first result should show JSON on `workshop/measurements`. Compare its fields with the second result. The machine is at 34.8 °C and 82% load with 24% coolant. Its spindle draws 820 W and its pump 180 W. This describes the machine at sampling time. A command in the archive alone could never confirm a physical response.

Repeat the publisher in terminal 3 and count both sets of rows.

```sql
SELECT COUNT(*) FROM mqttsuite_demo.mqtt_messages;
SELECT COUNT(*) FROM mqttsuite_demo.measurements;
```

Two identical reports should produce two rows in each table. If either count is lower, inspect the last SQL error in terminal 2 before publishing again.

## 4. Test an incomplete sample

Keep automation disconnected. Publish a report with a temperature but no load, coolant level or power values.

```bash
mqttcli \
    --config-file "" \
    in-mqtt \
        --disabled=false \
        remote \
            --host 127.0.0.1 \
            --port 18883 \
        socket \
            --reconnect=false \
        session \
            --qos 1 \
        pub \
            --topic workshop/measurements \
            --message '{"temperature":26}'
```

Repeat both pairs of queries from chapter 3. The latest raw message now contains only `{"temperature":26}`. The latest typed row should still have all five original readings. Starting with empty tables gives three raw rows and two typed rows. Look for `projection 'machine' insert failed` in terminal 2.

If both counts advance, verify the active projection, the `NOT NULL` constraints and strict SQL mode. If neither advances, check the subscription and database connection.

Press Ctrl+C in terminal 2 and then in terminal 1. Run the queries again. MariaDB can answer even with the writer and broker offline.

### Keep or retire

Leave the SQL prompt with `quit`. Only if you started the private instance above, use the original database shell to check its identity again before requesting shutdown.

```bash
check_fixture && "${admin[@]}" -e SHUTDOWN && wait "$server" &&
    printf 'Stopped %s\n' "$lab"
```

For a later session keep the directory, link and private file. The link will resolve after startup. Use the [restart checks](user-guide.md#1-choose-the-subscription) when you return.

To retire this private instance require the **Stopped** line first. Verify that `readlink ../mqtt-work/mariadb.sock` equals `$database_socket` and the configuration belongs to this lab. Remove only that link, the lab’s `store.conf`, the saved writer password and the printed private directory. This also removes the test account and both tables. Never remove the parent directory or a managed instance.
