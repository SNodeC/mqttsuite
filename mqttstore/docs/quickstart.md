# MQTTStore — Quickstart

*Record a machine report*

Copyright © 2026 Volker Christian · [me@vchrist.at](mailto:me@vchrist.at)

MQTTStore records messages from an MQTT broker in MariaDB so you can still inspect them after the publisher goes offline. You can also ask it to copy numbers from each message into database columns. A query can then find the highest temperature without unpacking every report again.

You will use MQTTCLI to send readings from a workshop machine to MQTTBroker. MQTTStore will put the original message in one table, the raw archive, and five numbers in another. Once you can find the same reading in both, you will send just the temperature and compare the two tables again.

![One sample in two tables](figures/quickstart.svg)

## 1. Prepare the database

Use an ordinary Linux account and keep the exercise separate from equipment and operational data. Install [MQTTStore, MQTTBroker and MQTTCLI](../README.md#installation) along with Bash, GNU coreutils, Python 3, `jq` and the MariaDB tools. On Debian the database packages are `mariadb-server` and `mariadb-client`.

If you installed packages, choose the matching revision of `SNodeC/mqttsuite` on GitHub and extract the archive from **Code → Download ZIP**. Start each shell in the directory containing `mqttstore/` so the commands can find the examples.

### Choose a disposable server

Reserve one terminal for MariaDB and keep it open. If someone has set up a disposable server for you, ask them for its server ID, data directory and absolute Unix socket path. The socket is the local address you will use to connect. Replace `test_admin` with the supplied administrator. The login below disables client history so that private values stay out of it.

```bash
read -r -p 'Test server socket: ' database_socket
[[ $database_socket == /* && -S $database_socket ]] &&
    MYSQL_HISTFILE=/dev/null mariadb --no-defaults --protocol=SOCKET \
        --socket="$database_socket" -u test_admin -p
```

Once you reach the SQL prompt, go to **Verify the instance**. If you have no test server, use the next three blocks instead. Stop on any error and check the private log before retrying.

### Prepare once

You can run your own MariaDB server without changing system services or host configuration. Choose a short path so the socket name fits. The installer uses your operating system account for administrator access.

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

Record the printed directory privately. When you return, repeat only the first two lines and set `lab` to that exact path. Check that you own the directory and its mode is 700. Never use this procedure with an existing service.

### Start or resume

Start MariaDB without host options or TCP access. Strict SQL mode lets it reject incomplete rows later. The shell saves the process ID in `server` so you can check it before logging in and again at shutdown. The loop gives MariaDB up to 20 seconds to start.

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

A socket path alone cannot tell you which process answered. Before opening the SQL prompt, check that it is the process you just started under your user ID. Then verify the server ID, socket, data directory, disabled TCP port and strict mode. If any check fails, leave the server and files alone.

```bash
check_fixture() {
    local actual
    python3 -c 'import os, socket, struct, sys; \
        peer = socket.socket(socket.AF_UNIX); \
        peer.connect(sys.argv[1]); \
        raw = peer.getsockopt(socket.SOL_SOCKET, \
            socket.SO_PEERCRED, 12); \
        pid, uid, _ = struct.unpack("3i", raw); \
        sys.exit((pid, uid) != (int(sys.argv[2]), os.getuid()) \
            and "Unexpected MariaDB process")' \
        "$database_socket" "$server" &&
    actual=$("${admin[@]}" -NBr -e 'SELECT @@server_id,
        @@socket, @@datadir, @@port, @@sql_mode') &&
    test "$actual" = "$(printf '58317\t%s\t%s/data/\t0\tSTRICT_ALL_TABLES' \
        "$database_socket" "$lab")"
}
check_fixture && "${admin[@]}"
```

### Verify the instance

Whichever server you chose, compare the account and server details below with the values you obtained independently during setup. Stop on any mismatch or if the SQL mode includes neither `STRICT_ALL_TABLES` nor `STRICT_TRANS_TABLES`.

```sql
SELECT CURRENT_USER(), @@server_id, @@socket, @@datadir, @@sql_mode;
```

If you are resuming an archive, skip creation and follow the [login and count checks](user-guide.md#1-choose-the-subscription). For a new archive, create a database and a local account for MQTTStore. The writer needs CREATE to set up the raw table and INSERT to record deliveries. Replace the marker with a unique long random alphanumeric password and stop on any SQL error. Keep this administrator session open to read the results.

```sql
CREATE DATABASE mqttsuite_demo
  CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

CREATE USER 'mqttstore_demo'@'localhost'
  IDENTIFIED BY 'REPLACE-WITH-A-UNIQUE-PASSWORD';

GRANT CREATE, INSERT ON mqttsuite_demo.*
  TO 'mqttstore_demo'@'localhost';
```

The writer will create its own archive, but it needs a table for the five numbers. Load that definition from the checkout at the same prompt.

```sql
source mqttstore/docs/examples/measurements.sql
```

You have just run this statement from `measurements.sql`, so there is no need to enter it again.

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

MariaDB assigns each row a number and an insertion time. Each measurement column specifies `NOT NULL`, so the writer must supply all five numbers. The raw archive that MQTTStore creates when it connects is separate.

## 2. Connect the writer

In another Bash terminal enter the absolute path you verified in `@@socket`. The link gives the writer a stable name for that socket. Stop on errors. If the link or private configuration already exists, [check the existing setup](user-guide.md#1-choose-the-subscription) before proceeding.

```bash
umask 077
mkdir -p ../mqtt-work
read -r -p 'Verified socket: ' database_socket
[[ $database_socket == /* && -S $database_socket ]] &&
    ln -sT -- "$database_socket" ../mqtt-work/mariadb.sock
```

In the same shell open `../mqtt-work/store.conf` in your editor. Put the writer password in place of the marker and keep the three settings on separate lines.

```ini
in-mqtt.db.host="localhost"
in-mqtt.db.socket="../mqtt-work/mariadb.sock"
in-mqtt.db.password="REPLACE-WITH-A-UNIQUE-PASSWORD"
```

Use `ls -l ../mqtt-work/store.conf` to check that you own the file and its permissions are `-rw-------`. Now try the link as the writer and enter its password at the prompt.

```bash
mariadb --no-defaults --protocol=SOCKET \
    --socket=../mqtt-work/mariadb.sock -u mqttstore_demo -p \
    mqttsuite_demo -e 'SELECT CURRENT_USER(), @@server_id; SHOW TABLES'
```

You should see `mqttstore_demo@localhost`, the same server ID and the `measurements` table you created. If anything differs, check where the link points and which hosts the writer account can connect from before continuing.

### Start the archive

Leave the database prompt open and use three terminals at the checkout root. Check that port 18883 is free in **terminal 1**. If it is busy, identify its owner before proceeding. Once it is free, start the private broker.

```bash
mqttbroker --config-file mqttbroker/docs/examples/private.conf
```

Verify that the new broker owns the loopback listener. In **terminal 2** open [workshop.json](examples/workshop.json) to see how MQTTStore fills the table. The rule that copies values to columns is called a projection. Here `machine` selects only `workshop/measurements`. Under `columns`, the path `/temperature` selects the top-level JSON field and the key on the left names the column that receives it.

Start the writer with `remote` pointing to your broker. The `session` section gives it a client ID that only one running client may use. Under `sub` the writer asks the broker to deliver messages whose topics match a filter. The filter `workshop/#` covers the whole workshop. The `db` section tells the writer which account and database to use.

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

Wait for `MariaDB: connected` and `ensured raw MQTT table`. These confirm that the writer logged in and completed the table creation statement. If login fails, check the socket and account host.

The writer also needs a subscription. Wait for `r: 1`, the broker’s grant of quality of service (QoS) 1. Stop if it is missing or different. A return code of 128 means the broker refused. You still need to send a message to verify that the writer can insert rows.

## 3. Read the evidence

In **terminal 3** find the temperature and coolant level in `mqttcli/docs/examples/reading.json` so you can recognise them in the database. Here `jq` puts the report on one line for MQTTCLI to publish as a single message.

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

At the administrator prompt retrieve the latest message from the archive and the latest row from the measurements table.

```sql
SELECT topic, payload_format, payload_text
FROM mqttsuite_demo.mqtt_messages ORDER BY id DESC LIMIT 1;
SELECT temperature, `load`, coolant_level, spindle_power, pump_power
FROM mqttsuite_demo.measurements ORDER BY id DESC LIMIT 1;
```

The first query should return JSON on `workshop/measurements`. Compare its fields with the second result. At sampling time the machine was at 34.8 °C and 82% load with 24% coolant. The spindle drew 820 W and the pump 180 W. A command in the archive alone could not tell you how the machine responded.

To check that the writer records a second delivery even when the readings are identical, publish again in terminal 3 and count the rows.

```sql
SELECT COUNT(*) FROM mqttsuite_demo.mqtt_messages;
SELECT COUNT(*) FROM mqttsuite_demo.measurements;
```

You should now have two rows in each table. If either count is lower, check the last SQL error in terminal 2 before sending another report.

## 4. Test an incomplete sample

Keep automation disconnected. This time publish just the temperature, leaving out the load, coolant level and both power readings.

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

Repeat both pairs of queries from chapter 3. The archive should now end with `{"temperature":26}` while the last typed row still shows all five original readings. If you started with empty tables, you should have three raw rows and two typed rows. Look for `projection 'machine' insert failed` in terminal 2 to confirm which write failed.

If both counts increased, check which projection is active, whether the columns specify `NOT NULL` and whether strict SQL mode is on. If neither increased, check the subscription and the database connection.

Stop the writer with Ctrl+C in terminal 2 and then the broker in terminal 1. Run the queries again to see that MariaDB can still return the stored readings with both programs offline.

### Keep or retire

Leave the SQL prompt with `quit`. If you started the private instance above, return to its original shell so you can check its identity again before requesting shutdown. Use this command only for that instance.

```bash
check_fixture && "${admin[@]}" -e SHUTDOWN && wait "$server" &&
    printf 'Stopped %s\n' "$lab"
```

To continue later, keep the directory, link and private file. The link will resolve again once you start the server. Follow the [restart checks](user-guide.md#1-choose-the-subscription) before writing more data.

To retire your private instance, first wait for **Stopped**. Check that `readlink ../mqtt-work/mariadb.sock` returns `$database_socket` and that the configuration belongs to this lab. Remove only that link, the lab’s `store.conf`, the saved writer password and the printed private directory. Removing that directory also removes the test account and both tables. Never remove the parent directory or a managed instance.
