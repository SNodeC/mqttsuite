# MQTTStore — User’s Guide

*Turn publications into a time series*

Copyright © 2026 Volker Christian · [me@vchrist.at](mailto:me@vchrist.at)

MQTTStore can keep the exact message a device sent and a series of numbers for analysis. A subscription determines what reaches the writer. A projection specifies which of those messages contribute values to a table. You can compare the two records to see how much data supports an hourly average.

![Choose a useful record](figures/user-guide.svg)

## 1. Choose the subscription

For a first installation complete the [Quickstart](quickstart.md). Otherwise resume the same test server with its database, socket link and private configuration intact. Use the original server ID and socket path as independent checks. Start each shell at the MQTTSuite root.

Inspect the link, file permissions and writer login without printing the password.

```bash
stat -c '%U %a %n' ../mqtt-work/store.conf
readlink -e ../mqtt-work/mariadb.sock
mariadb --no-defaults --protocol=SOCKET \
    --socket=../mqtt-work/mariadb.sock -u mqttstore_demo -p \
    mqttsuite_demo -e 'SELECT CURRENT_USER(), @@server_id; SHOW TABLES'
```

Require your account, mode 600, the original socket, `mqttstore_demo@localhost`, the saved server ID and both `mqtt_messages` and `measurements`. Stop on any discrepancy. A broken link can mean the server is down. Check status and address before replacing the link.

Use the [Quickstart administrator login](quickstart.md#1-prepare-the-database) for the lab queries. A managed installation should provide a separate reporting account. Record both counts and highest row IDs before restarting.

```sql
SELECT COUNT(*), MAX(id) FROM mqttsuite_demo.mqtt_messages;
SELECT COUNT(*), MAX(id) FROM mqttsuite_demo.measurements;
```

Keep a running broker and writer in place or use the [private broker and writer commands](quickstart.md#start-the-archive) in terminals 1 and 2, in that order. Verify broker ownership of the loopback listener on port 18883, the messages `MariaDB: connected` and `ensured raw MQTT table` and the subscription grant `r: 1`.

In terminal 3 run an independent MQTTCLI subscriber. A filter of `workshop/measurements` would suffice for the readings alone. Use `workshop/#` to include operating mode, assessments, requests and restart markers.

```bash
mqttcli \
    --config-file "" \
    in-mqtt \
        --disabled=false \
        remote \
            --host 127.0.0.1 \
            --port 18883 \
        session \
            --qos 1 \
        sub \
            --topic 'workshop/#'
```

### Check a fresh reading

After the grant, publish the [machine report](quickstart.md#3-read-the-evidence) once from terminal 4. Repeat the two queries. A repeated value may be old, so require a higher count and ID in each table. Compare the monitor’s five numbers with the latest typed row. If a count stands still despite fresh traffic, [check each insert](operator-guide.md#2-detect-loss-and-drift).

Mark the restart on the isolated broker with a unique string containing the current time in UTC. Run this once in terminal 4 and allow at least a second before generating another marker.

```bash
marker="restart-$(date -u +%Y%m%dT%H%M%SZ)"
printf '%s\n' "$marker"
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
            --topic workshop/check \
            --message "$marker"
```

Compare the printed string with the monitor and the latest check message.

```sql
SELECT id, received_at, payload_text
FROM mqttsuite_demo.mqtt_messages
WHERE topic = 'workshop/check' ORDER BY id DESC LIMIT 1;
```

Record ID, time and marker for the next restart. The projection excludes this topic, so only the archive should grow.

The session requests quality of service (QoS) 1. You can request that level for one subscription by appending `##1`. For example, `'normalized/###1'` combines `normalized/#` with the suffix. Delivery also depends on the publisher’s QoS and the broker’s grant.

A broker can immediately send a stored value when a subscriber joins. Inspect `retain_flag` and the device timestamp before counting such a delivery as fresh. The workshop report has no clock of its own, so only database insertion time is available. Once the marker arrives, stop the monitor, writer and broker with Ctrl+C in that order. Keep the SQL prompt open.

## 2. Design a projection

Open [workshop.json](examples/workshop.json) alongside [measurements.sql](examples/measurements.sql). The projection selects the combined report by `topic`. In `columns` a JSON Pointer is a path to a value within a JSON document. The path `/spindle_power` supplies the number for column `spindle_power`. Pump and spindle readings stay separate and retain their original units. Calculate averages in the query.

A room sensor illustrates two other ways of filling columns. One part of the topic identifies the room and a constant identifies the source.

```json
{
    "columns": {
        "degrees": {
            "json_pointer": "/value",
            "required": true
        },
        "room": {
            "topic_level": 1
        },
        "source": {
            "literal": "indoor"
        }
    },
    "table": "room_log",
    "topic": "normalized/+/temperature"
}
```

Wrap this object in an array for a plan. The table needs text columns `room` and `source` and a numeric `degrees` column. For `{"value":21.5}` on `normalized/room1/temperature`, count the slash-separated levels from zero. Level 1 yields `room1`, the pointer gives 21.5 and the literal supplies `indoor`. Changing the room in the topic changes only the first value. The [room temperature walkthrough](reference/temperature.md#banner) gives a complete second exercise.

## 3. Check the shape of a reading

A pointer can also select an array element, as in `/machines/0/load`. In a member name encode a slash as `~1` and a tilde as `~0`. Choose column types and sizes for the actual messages and check SQL mode. Quoted digits are strings. Arrays and objects arrive as serialised values.

In the [incomplete sample](quickstart.md#4-test-an-incomplete-sample), the projection marks `load` as required. An absent required member supplies SQL NULL. MariaDB rejects that value for a `NOT NULL` column while retaining the independent raw insert. An absent optional member normally leaves the column out of the INSERT so a database default can apply. An explicit JSON null supplies SQL NULL. The writer skips a projection that has no columns to insert.

Compare the original payloads in the database. Increase the limit in this private exercise if newer reports have displaced the incomplete one.

```sql
SELECT id, received_at, payload_text
FROM mqttsuite_demo.mqtt_messages
WHERE topic = 'workshop/measurements'
ORDER BY id DESC LIMIT 5;
```

In `{"temperature":26,"load":null}` the producer explicitly reports an unknown load. It triggers the same constraint. A measured zero meets the load constraint if the other four values are supplied. Physical plausibility needs a separate check.

A default of zero can hide the difference between absence and a real zero even in a nullable column. Compare the total count with the count of non-null samples when presenting an average.

## 4. Analyse an afternoon

To find the hottest hour, group insertion times in UTC and compare the peak, mean, number of readings and average pump power. A single high value just before a sensor goes offline tells you little about the rest of the hour.

```sql
SET time_zone = '+00:00';
SELECT DATE_FORMAT(received_at, '%Y-%m-%d %H:00') AS hour_utc,
       COUNT(*) AS samples, AVG(temperature) AS mean_c,
       MAX(temperature) AS peak_c, AVG(pump_power) AS pump_w
FROM mqttsuite_demo.measurements
GROUP BY hour_utc ORDER BY hour_utc;
```

With only the complete workshop samples both mean and peak are 34.8 °C. For a peak above the mean, compare the hour with operating mode messages and assessments.

```sql
SELECT received_at, topic, payload_text
FROM mqttsuite_demo.mqtt_messages
WHERE topic LIKE 'workshop/%/mode'
   OR topic = 'workshop/assessment'
ORDER BY received_at, id;
```

The Quickstart alone yields no such messages. An explicit `standby` value and silence have different meanings. Silence leaves the last request unresolved. A request still needs device feedback to establish its effect.

For reliable correlation include a common event ID and sensor timestamp in the messages and store both. Each table assigns its own row numbers. Equal IDs by themselves cannot connect a request to its reading.
