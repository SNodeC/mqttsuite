# MQTTStore — Quickstart

*Record a morning measurement*

[Guide collection](README.md) · [Install MQTTStore](../README.md#installation) · [Examples](examples/) · [Next · User’s Guide](user-guide.md)

Copyright © 2026 Volker Christian · [me@vchrist.at](mailto:me@vchrist.at)

By the time Mara opens the greenhouse window on her laptop, the sensor has gone offline. She can no longer ask it how hot the morning was. Can she still find the original report and compare the two sides of the roof?

You will save a single message in MariaDB in two forms. The archive keeps what arrived. A second table gives each measurement its own column, so you can ask for the highest temperature without reading every message by hand. At the end you will deliberately leave out a field and see why the two tables can tell different stories.

**Predict before you start.** Can the archive grow while the climate table stays unchanged?

## 1. Prepare the database

Install [MQTTStore, MQTTBroker and MQTTCLI](../README.md#installation), Bash, GNU coreutils, jq and MariaDB (Debian packages `mariadb-server` and `mariadb-client`). Use a disposable test server separate from real equipment.

Start in the source directory. For packaged programs, open `SNodeC/mqttsuite` on GitHub at the matching tag or commit. Choose **Code → Download ZIP** and extract it. Open each shell in the directory containing `mqttstore/`.

Choose **one** database. For an individual lab [start a private server](#5-run-your-own-private-database) and return here at the SQL identity query. For a managed lab use the next two paragraphs and login block.

**Managed instance.** Agree who owns the disposable server and when the lab ends. The instructor or lab administrator supplies each student an isolated instance, its socket, server ID and data directory, a private administrator login and permission to create the lab database and writer. The names below must be unused. If you have no test instance, stop here and request one. Never substitute a shared production server.

**Database terminal.** In a dedicated Bash terminal at the MQTTSuite root, get the test socket’s absolute path, server ID and data directory from the person or process that provisioned your disposable instance. Use its administrator login in place of `test_admin`. Disable client history in this terminal before entering any private values.

```bash
read -r -p 'Test server socket: ' database_socket
[[ $database_socket == /* && -S $database_socket ]] &&
    MYSQL_HISTFILE=/dev/null mariadb --no-defaults --protocol=SOCKET \
        --socket="$database_socket" -u test_admin -p
```

At the MariaDB prompt identify the server and account. Stop if the results differ from the expected test instance. This exercise needs a strict SQL mode. Check for either `STRICT_TRANS_TABLES` or `STRICT_ALL_TABLES`. Keep this terminal open for the final queries.

```sql
SELECT CURRENT_USER(), @@server_id, @@socket, @@datadir, @@sql_mode;
```

Use a fresh schema and user. Replace the marker with a unique, long random alphanumeric password. Stop on any SQL error. The writer needs CREATE for its archive and INSERT for incoming data. Your administrator session will read the results.

```sql
CREATE DATABASE mqttsuite_demo
  CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

CREATE USER 'mqttstore_demo'@'localhost'
  IDENTIFIED BY 'REPLACE-WITH-A-UNIQUE-PASSWORD';

GRANT CREATE, INSERT ON mqttsuite_demo.*
  TO 'mqttstore_demo'@'localhost';
```

```sql
CREATE TABLE mqttsuite_demo.climate (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,
  received_at TIMESTAMP(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
  temperature DOUBLE NOT NULL,
  humidity DOUBLE NOT NULL,
  soil_moisture DOUBLE NOT NULL,
  solar_east DOUBLE NOT NULL,
  solar_west DOUBLE NOT NULL
) ENGINE=InnoDB;
```

The writer can now create the raw archive when it first connects. You created `climate` yourself because you know what an acceptable greenhouse report looks like. Every measurement column requires a value. Keep that in mind when you send an incomplete report in chapter 4.

## 2. Connect the writer

From another Bash terminal at the MQTTSuite root, create a private working directory and give the verified socket a local name. Paste the absolute name from `@@socket`. Stop on any error. An existing link or private file means you should [check the existing setup](user-guide.md#1-choose-the-subscription) before proceeding.

```bash
umask 077
mkdir -p ../mqtt-work
read -r -p 'Verified socket: ' database_socket
[[ $database_socket == /* && -S $database_socket ]] &&
    ln -sT -- "$database_socket" ../mqtt-work/mariadb.sock
```

In the same shell, open your editor to create `../mqtt-work/store.conf`. Replace the marker with your password. Keep the three lines separate. Check with `ls -l ../mqtt-work/store.conf` that only you can read and write it (`-rw-------`).

```ini
in-mqtt.db.host="localhost"
in-mqtt.db.socket="../mqtt-work/mariadb.sock"
in-mqtt.db.password="REPLACE-WITH-A-UNIQUE-PASSWORD"
```

Verify the writer’s login on that same socket. Enter its password at the prompt.

```bash
mariadb --no-defaults --protocol=SOCKET \
    --socket=../mqtt-work/mariadb.sock -u mqttstore_demo -p \
    mqttsuite_demo -e 'SELECT CURRENT_USER(), @@server_id; SHOW TABLES'
```

Expect `mqttstore_demo@localhost`, the same server ID and `climate`. If any differs, check the socket destination and grants before starting a writer.

### Start the archive

Open three shell terminals at the top of the checkout. Keep the MariaDB prompt from chapter 1 open.

**Terminal 1.** With port 18883 free, start the private broker and leave it running.

```bash
mqttbroker --config-file mqttbroker/docs/examples/private.conf
```

**Terminal 2.** Confirm the loopback listener belongs to the broker you started. Open [greenhouse.json](examples/greenhouse.json) from `mqttstore/docs/examples/`. The rule called `roof` tells MQTTStore which five values to copy into `climate`. Find `temperature` under `columns`. The path `/temperature` means “read the member named temperature at the top of the JSON message”. The column name on the left tells the database where that number belongs.

Start the writer with the rule file. Under `remote` you choose the broker. The client ID under `session` identifies this writer to the broker. Use it for only one running client. The filter `greenhouse/#` asks for all messages in the greenhouse, while the rule selects just the measurement topic. Under `db` you select the database account and schema.

```bash
mqttstore \
    --config-file "../mqtt-work/store.conf" \
    in-mqtt \
        --disabled=false \
        remote \
            --host 127.0.0.1 \
            --port 18883 \
        session \
            --client-id climate-archive \
            --qos 1 \
        sub \
            --topic 'greenhouse/#' \
        db \
            --username mqttstore_demo \
            --database mqttsuite_demo \
            storage \
                --projection-file mqttstore/docs/examples/greenhouse.json
```

Wait for `MariaDB: connected`, `ensured raw MQTT table` and `r: 1`. The first confirms login. The second means the table creation statement succeeded. The third is the broker’s grant of delivery at quality of service (QoS) 1. A result of 128 means refusal. If authentication fails, compare the account host and socket. If the broker port is busy, stop and identify the listener.

## 3. Read the evidence

**Terminal 3.** Once terminal 2 shows that the broker accepted the subscription, open `mqttcli/docs/examples/morning.json`. Find the air temperature and soil moisture. Run the block below to send that file as one MQTT message.

```bash
reading=$(jq -c . mqttcli/docs/examples/morning.json)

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
            --topic greenhouse/measurements \
            --message "$reading"
```

Return to the MariaDB prompt you left open in chapter 1. Run both queries. In the first result find the original message. In the second, look for the same temperature and soil moisture in their own columns.

```sql
SELECT topic, payload_format, payload_text
FROM mqttsuite_demo.mqtt_messages ORDER BY id DESC LIMIT 1;
SELECT temperature, humidity, soil_moisture, solar_east, solar_west
FROM mqttsuite_demo.climate ORDER BY id DESC LIMIT 1;
```

The raw row reports `greenhouse/measurements` and JSON. Read across the typed row. Air temperature is 34.8 °C and relative humidity is 82 percent. Soil moisture is 24 percent. East and west solar radiation are 820 and 180 W/m² respectively. The east side is receiving more sun. The report tells Mara where to look for heat stress. It cannot say whether either shade actually moved.

Run the same publisher a second time. Check both totals after sending the same message twice.

```sql
SELECT COUNT(*) FROM mqttsuite_demo.mqtt_messages;
SELECT COUNT(*) FROM mqttsuite_demo.climate;
```

Each table should now have two rows even though the readings are identical. If either count is lower, check the last SQL error in terminal 2 before sending anything else.

## 4. Test an incomplete sample

Keep this exercise isolated from automation. Send a payload that lacks humidity and the other fields.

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
            --topic greenhouse/measurements \
            --message '{"temperature":26}'
```

Repeat the queries in the database terminal. The newest raw message now contains only a temperature. The newest `climate` row should still be the complete morning report. In terminal 2 look for the failure for `roof`. Starting with empty tables and two complete reports, you should now see three archive rows and two climate rows. Repeat the count queries from chapter 3.

**From the writer terminal.** In this private run the connection number and time have been omitted. The diagnostic number can vary with the failure.

```text
MariaDB: connected
MariaDB: ensured raw MQTT table 'mqtt_messages'
r: 1
MariaDB projection 'roof' insert failed: 1048
```

The raw message tells you exactly which information went missing. If both counts increased, check the active projection file, whether the columns allow NULL and whether the server enforces strict SQL. If neither increased, check the subscription and database connection first.

Once you see the incomplete sample and the separate insert error, stop the writer with Ctrl+C in terminal 2 and then stop the broker in terminal 1. Run the queries once more. This time both programs are offline, yet the database can still answer Mara’s question. Decide with the instance owner what to keep.

- **Continue in chapter 1.** Keep `mqttsuite_demo` and its tables, the writer account, socket link and private configuration. Use the [restart checks](user-guide.md#1-choose-the-subscription) before the next write.
- **Private server.** Follow [Keep or retire](#keep-or-retire) for either choice.
- **Finish a managed lab.** Close the SQL session. Have the owner retire the isolated instance, including its data and the `mqttstore_demo` login. Remove your private `store.conf`, any saved writer secret and the lab’s `mariadb.sock` link. Leave the actual server socket to its owner.

## 5. Run your own private database

Use an ordinary Linux account, Bash, Python 3 and the MariaDB server and client tools. No system service or host configuration is needed. Use a short directory path for Unix sockets. Start at the checkout root in a dedicated database terminal. Keep this shell open. The variables below identify just this exercise. Stop on any error and inspect the private log before retrying.

### Prepare once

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

Record the printed directory privately. For a later session, repeat only the first two lines and set `lab` to that exact directory. Check its owner and mode (your account, 700). Never point this procedure at an existing service.

### Start or resume

The server takes no options from the host, accepts only socket connections and rejects incomplete rows. Save its process ID. The loop gives it up to 20 seconds to become ready.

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

Check the socket peer before logging in. Check the directory, socket, ID, disabled TCP port and strict mode before creating tables or shutting down. An identity failure must leave the server and files alone.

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

At the SQL prompt return to [chapter 1](#1-prepare-the-database) at the identity query. On resumption skip creation and check the existing writer login and totals in the [User’s Guide](user-guide.md#1-choose-the-subscription).

### Keep or retire

Stop the writer and broker first. Exit the SQL client with `quit`. In the same database shell, verify the running server once more. Shutdown must succeed before removing anything.

```bash
check_fixture && "${admin[@]}" -e SHUTDOWN && wait "$server" &&
    printf 'Stopped %s\n' "$lab"
```

To resume later, keep the directory, link and private configuration. The link will resolve again after startup. To retire, first require the **Stopped** line for this exercise. Confirm that `readlink ../mqtt-work/mariadb.sock` matches `$database_socket` and that the configuration is yours. Remove only that link, the lab’s `store.conf`, your saved writer password and the printed private directory. This retires the writer account and both tables with the instance. Never remove the parent folder or a managed instance.
