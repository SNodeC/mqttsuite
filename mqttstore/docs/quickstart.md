# MQTTStore — Quickstart

*Record a morning measurement*

Copyright © 2026 Volker Christian · [me@vchrist.at](mailto:me@vchrist.at)

Mara wants to reconstruct one hot morning even if the probe goes offline. Start with a disposable MariaDB database, a local broker and a simulated measurement. Leave real equipment disconnected.

![One sample in two tables](figures/quickstart.svg)

## 1. Prepare the database

Install MQTTStore, MQTTBroker and MQTTCLI using the [installation links](../README.md#installation). Install `jq` and a local MariaDB server and client. For a Debian development host the database packages are `mariadb-server` and `mariadb-client`. Use an isolated test server. Connect with its administrative account and check the destination.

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

The first set of grants allows MQTTStore to create its raw archive. The climate table belongs to this experiment. Its constraints protect the report from partial measurements.

## 2. Connect the writer

Create `$HOME/.config/mara/store.conf` outside the checkout. Use `umask 077`, create the parent with `mkdir -p "$HOME/.config/mara"` and edit a new file with the following content. Replace the socket with the server’s `socket` value and the password with the one you selected. Limit the file to mode 0600.

```ini
in-mqtt.db.socket="/run/mysqld/mysqld.sock"
in-mqtt.db.password="REPLACE-WITH-A-UNIQUE-PASSWORD"
```

Verify the login interactively using the same socket path as the file. The client prompts for the password.

```bash
mariadb --no-defaults --socket=/run/mysqld/mysqld.sock \
    -u mqttstore_demo -p mqttsuite_demo -e 'SHOW TABLES'
```

Expect `climate`. In three terminals, work from the MQTTSuite repository root. Start the loopback broker in terminal 1 on port 18883.

```bash
mqttbroker --config-file mqttbroker/docs/examples/private.conf
```

Start MQTTStore in terminal 2.

```bash
mqttstore \
    --config-file "$HOME/.config/mara/store.conf" \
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

Publish in terminal 3 only after the subscription succeeds.

```bash
reading=$(jq -c . mqttcli/docs/examples/morning.json)

mqttcli \
    --config-file /dev/null \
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

In the database session run these queries.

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
    --config-file /dev/null \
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

Repeat the queries. The raw row changes, the typed row stays the same and the writer logs a failed insert for `roof`. This demonstrates why monitoring just the raw count misses data quality problems. Stop the writer with Ctrl+C and then stop the broker. Repeat the queries to check that the data remains in MariaDB.
