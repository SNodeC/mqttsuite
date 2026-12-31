# MQTTStore — Quickstart

*Record a morning measurement*

Copyright © 2026 Volker Christian · [me@vchrist.at](mailto:me@vchrist.at)

By the time Mara opens the greenhouse window on her laptop, the sensor has gone offline. She can no longer ask it how hot the morning was. Can she still find the original report and compare the two sides of the roof?

You will save a single message in MariaDB in two forms. The archive keeps what arrived. A second table gives each measurement its own column, so you can ask for the highest temperature without reading every message by hand. At the end you will deliberately leave out a field and see why the two tables can tell different stories.

![One sample in two tables](figures/quickstart.svg)

## 1. Prepare the database

Install [MQTTStore, MQTTBroker and MQTTCLI](../README.md#installation), Bash, GNU coreutils, jq and MariaDB (Debian packages `mariadb-server` and `mariadb-client`). Use a disposable test server separate from real equipment.

Start in the source directory. For packaged programs, open `SNodeC/mqttsuite` on GitHub at the matching tag or commit. Choose **Code → Download ZIP** and extract it. Open each shell in the directory containing `mqttstore/`.

**Database terminal.** In a dedicated Bash terminal at the MQTTSuite root, get the test socket’s absolute path, server ID and data directory from the person or process that provisioned your disposable instance. Use its administrator login in place of `test_admin`. Disable client history in this terminal before entering any private values.

```bash
read -r -p 'Test server socket: ' database_socket
[[ $database_socket == /* && -S $database_socket ]] &&
    MYSQL_HISTFILE='' mariadb --no-defaults --protocol=SOCKET \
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

The writer can now create the raw archive when it first connects. You created `measurements` yourself because you know what an acceptable greenhouse report looks like. Every measurement column requires a value. Keep that in mind when you send an incomplete report in chapter 4.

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

Expect `mqttstore_demo@localhost`, the same server ID and `measurements`. If any differs, check the socket destination and grants before starting a writer.

### Start the archive

Open three shell terminals at the top of the checkout. Keep the MariaDB prompt from chapter 1 open.

**Terminal 1.** With port 18883 free, start the private broker and leave it running.

```bash
mqttbroker --config-file mqttbroker/docs/examples/private.conf
```

**Terminal 2.** Confirm the loopback listener belongs to the broker you started. Open [workshop.json](examples/workshop.json) from `mqttstore/docs/examples/`. The rule called `roof` tells MQTTStore which five values to copy into `measurements`. Find `temperature` under `columns`. The path `/temperature` means “read the member named temperature at the top of the JSON message”. The column name on the left tells the database where that number belongs.

Start the writer with the rule file. Under `remote` you choose the broker. The client ID under `session` identifies this writer to the broker. Use it for only one running client. The filter `workshop/#` asks for all messages in the greenhouse, while the rule selects just the measurement topic. Under `db` you select the database account and schema.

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

Wait for `MariaDB: connected`, `ensured raw MQTT table` and `r: 1`. The first confirms login. The second means the table creation statement succeeded. The third is the broker’s grant of delivery at quality of service (QoS) 1. A result of 128 means refusal. If authentication fails, compare the account host and socket. If the broker port is busy, stop and identify the listener.

## 3. Read the evidence

**Terminal 3.** Once terminal 2 shows that the broker accepted the subscription, open `mqttcli/docs/examples/reading.json`. Find the air temperature and soil moisture. Run the block below to send that file as one MQTT message.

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

Return to the MariaDB prompt you left open in chapter 1. Run both queries. In the first result find the original message. In the second, look for the same temperature and soil moisture in their own columns.

```sql
SELECT topic, payload_format, payload_text
FROM mqttsuite_demo.mqtt_messages ORDER BY id DESC LIMIT 1;
SELECT temperature, `load`, coolant_level, spindle_power, pump_power
FROM mqttsuite_demo.measurements ORDER BY id DESC LIMIT 1;
```

The raw row reports `workshop/measurements` and JSON. Read across the typed row. Air temperature is 34.8 °C and relative load is 82 percent. Soil moisture is 24 percent. East and west solar radiation are 820 and 180 W/m² respectively. The east side is receiving more sun. The report tells Mara where to look for heat stress. It cannot say whether either shade actually moved.

Run the same publisher a second time. Check both totals after sending the same message twice.

```sql
SELECT COUNT(*) FROM mqttsuite_demo.mqtt_messages;
SELECT COUNT(*) FROM mqttsuite_demo.measurements;
```

Each table should now have two rows even though the readings are identical. If either count is lower, check the last SQL error in terminal 2 before sending anything else.

## 4. Test an incomplete sample

Keep this exercise isolated from automation. Send a payload that lacks load and the other fields.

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

Repeat the queries in the database terminal. The newest raw message now contains only a temperature. The newest `measurements` row should still be the complete morning report. In terminal 2 look for the failure for `roof`. Starting with empty tables and two complete reports, you should now see three archive rows and two measurements rows. Repeat the count queries from chapter 3.

The raw message tells you exactly which information went missing. If both counts increased, check the active projection file, whether the columns allow NULL and whether the server enforces strict SQL. If neither increased, check the subscription and database connection first.

Once you see the incomplete sample and the separate insert error, stop the writer with Ctrl+C in terminal 2 and then stop the broker in terminal 1. Run the queries once more. This time both programs are offline, yet the database can still answer Mara’s question. To return another day, use the [restart checks](user-guide.md#1-choose-the-subscription) with the same private file.
