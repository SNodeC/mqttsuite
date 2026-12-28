# MQTTStore — Quickstart

*Record a morning measurement*

Copyright © 2026 Volker Christian · [me@vchrist.at](mailto:me@vchrist.at)

By the time Mara opens the greenhouse window on her laptop, the sensor has gone offline. She can no longer ask it how hot the morning was. Can she still find the original report and compare the two beds?

You will save a single message in MariaDB in two forms. The archive keeps what arrived. A second table gives each measurement its own column, so you can ask for the highest temperature without reading every message by hand. At the end you will deliberately leave out a field and see why the two tables can tell different stories.

![One sample in two tables](figures/quickstart.svg)

## 1. Prepare the database

Install [MQTTStore, MQTTBroker and MQTTCLI](../README.md#installation), jq and a local MariaDB server and client. On a Debian development host the database packages are `mariadb-server` and `mariadb-client`. Use a disposable test server separate from all real equipment.

**Database terminal.** Open the MariaDB command-line client for the isolated server with a test administrator account. Run the SQL below at the MariaDB prompt. Check the host and account before creating anything. Write down the socket path for chapter 2 and leave this session open for the final queries.

```sql
SELECT CURRENT_USER(), @@socket, @@hostname;
```

Substitute a unique password for the example marker. Use a fresh database. If the schema already exists, inspect it before issuing any creation commands.

```sql
CREATE DATABASE mqttsuite_demo
  CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

CREATE USER 'mqttstore_demo'@'localhost'
  IDENTIFIED BY 'REPLACE-WITH-A-UNIQUE-PASSWORD';

GRANT CREATE, INSERT, SELECT, INDEX ON mqttsuite_demo.*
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
);
```

The writer can now create the raw archive when it first connects. You created `climate` yourself because you know what an acceptable greenhouse report looks like. Every measurement column requires a value. Keep that in mind when you send an incomplete report in chapter 4.

## 2. Connect the writer

From the MQTTSuite root, give the database socket a local name. At the prompt paste the full socket name reported by `@@socket` on your test server. The link leaves the server in place. If the link exists, check its destination before reusing it.

```bash
umask 077
mkdir -p ../mqtt-work
read -r -p 'Test server socket: ' database_socket
test -S "$database_socket" &&
    ln -s -- "$database_socket" ../mqtt-work/mariadb.sock
```

Create `../mqtt-work/store.conf` with mode 0600. Insert the password you chose and keep this file private.

```ini
in-mqtt.db.socket="../mqtt-work/mariadb.sock"
in-mqtt.db.password="REPLACE-WITH-A-UNIQUE-PASSWORD"
```

Verify the login interactively using the same socket path as the file. The client prompts for the password.

```bash
mariadb --no-defaults --socket=../mqtt-work/mariadb.sock \
    -u mqttstore_demo -p mqttsuite_demo -e 'SHOW TABLES'
```

The login check should list `climate`. The raw archive will appear when the writer starts. Open three shell terminals in the top-level MQTTSuite folder. Keep the MariaDB prompt from chapter 1 in its own window.

**Terminal 1.** With port 18883 free, start the private broker and leave it running.

```bash
mqttbroker --config-file mqttbroker/docs/examples/private.conf
```

**Terminal 2.** Open [greenhouse.json](examples/greenhouse.json) from `mqttstore/docs/examples/`. The rule called `roof` tells MQTTStore which five values to copy into `climate`. Start the writer with that file.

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

Look for the MariaDB connection, the raw table confirmation and `r: 1` for the subscription. If authentication fails, compare the account host and socket. If a port is busy, stop and identify the listener.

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

The raw row reports `greenhouse/measurements` and JSON. Read across the typed row. Air temperature is 34.8 °C and relative humidity is 82 percent. Soil moisture is 24 percent. The east and west readings are 820 and 180. Publish a second time and check that the row count increases even though the readings are identical.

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

Repeat the queries in the database terminal. The newest raw message now contains only a temperature. The newest `climate` row should still be the complete morning report. In terminal 2 look for the failure for `roof`. If you had watched only the archive count you might have thought the whole report arrived.

Stop the writer with Ctrl+C in terminal 2 and then stop the broker in terminal 1. Run the queries once more. This time both programs are offline, yet the database can still answer Mara’s question.
