# MQTTStore — User’s Guide

*Turn publications into a time series*

[Guide collection](README.md) · [Install MQTTStore](../README.md#installation) · [Examples](examples/) · [Next · Operator’s Guide](operator-guide.md)

Copyright © 2026 Volker Christian · [me@vchrist.at](mailto:me@vchrist.at)

Mara wants to know what the sensor actually sent at midday and how often the greenhouse got too hot. For the first question she needs the original messages. For the second she needs numbers she can group by hour. MQTTStore can keep both, and you decide which messages belong in each table.

**Predict before you start.** Which question needs the original payload, and which can a numeric column answer?

## 1. Choose the subscription

On a new installation, complete the [Quickstart](quickstart.md) first. Reuse a previous lab only with its owner’s agreement. If it was retired, request a fresh test instance and repeat setup. Start every shell at the MQTTSuite root. You will need the server ID and socket path you verified during setup.

**Returning to the archive.** For a stopped private server, first [resume the same data directory](quickstart.md#start-or-resume). Keep the verified SQL session for the queries below. Check the file owner and mode, inspect the link destination and log in using the writer account. Never print the password from the file.

```bash
stat -c '%U %a %n' ../mqtt-work/store.conf
readlink -e ../mqtt-work/mariadb.sock
mariadb --no-defaults --protocol=SOCKET \
    --socket=../mqtt-work/mariadb.sock -u mqttstore_demo -p \
    mqttsuite_demo -e 'SELECT CURRENT_USER(), @@server_id; SHOW TABLES'
```

Look for your own user, mode 600, the expected socket, `mqttstore_demo@localhost`, the original server ID and both `mqtt_messages` and `climate`. Stop on a mismatch. A broken link can mean the server is down. Check its status and address before replacing anything.

**Database terminal.** Use the [Quickstart administrator login](quickstart.md#1-prepare-the-database) again for the test queries. In a managed archive use a separate reporting account. Record these two results before the restart.

```sql
SELECT COUNT(*), MAX(id) FROM mqttsuite_demo.mqtt_messages;
SELECT COUNT(*), MAX(id) FROM mqttsuite_demo.climate;
```

**Terminals 1 and 2.** If the broker and writer are still running, leave them in place. Otherwise run the [private broker and writer commands](quickstart.md#start-the-archive) in that order. Confirm that the broker owns the loopback listener on port 18883, the writer reports `MariaDB: connected` and `ensured raw MQTT table`, and the broker grants `r: 1`.

**Terminal 3.** Start a second subscriber to observe what the broker delivers. You will compare it with a fresh row in the archive.

Which messages would you miss if you subscribed only to `greenhouse/measurements`? You would see the weather but miss Mara’s assessment and the requests for the vent and shades. The wider filter `greenhouse/#` includes those, too. Choose the narrower filter when you only need the measurements.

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
            --topic 'greenhouse/#'
```

### Check a fresh reading

**Terminal 4.** After the grant, send the [morning report](quickstart.md#3-read-the-evidence) once. A repeated value could be yesterday’s sample. How would you tell? Run both count queries again and look for a higher ID in each table. Compare the five numbers in terminal 3 with the latest `climate` row. If the reader sees a new message but a count stays still, [check each insert](operator-guide.md#2-detect-loss-and-drift) before continuing.

Send the following in terminal 4 to mark this restart with the current UTC time. Send it only once within that second so the marker is unique in your experiment. Keep the exercise on your isolated broker.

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
            --topic greenhouse/check \
            --message "$marker"
```

Compare the printed value with the monitor and this database result. Write down the ID, time and marker for your next restart. No climate row should appear for this topic.

```sql
SELECT id, received_at, payload_text
FROM mqttsuite_demo.mqtt_messages
WHERE topic = 'greenhouse/check' ORDER BY id DESC LIMIT 1;
```

The Quickstart requests QoS 1 for the session. To request that level for one subscription, append `##1`. For example, `'normalized/###1'` combines the filter `normalized/#` and the suffix. Delivery also depends on the publisher’s QoS and the grant returned by the broker.

A retained value may arrive immediately on subscription. Check `retain_flag` and the sample’s own timestamp before using it as a new observation. For the sample payload, database insert time is the only available clock. Stop the monitor, writer and broker with Ctrl+C in that order when the last marker is visible. Leave the database session open for the queries below.

## 2. Design a projection

Open [greenhouse.json](examples/greenhouse.json) and [climate.sql](examples/climate.sql) side by side in `mqttstore/docs/examples/`. Follow one value across the two files. The `topic` first selects the combined measurement. Inside `columns`, the JSON Pointer `/solar_east` finds the number in the message. The name `solar_east` tells the writer which column should receive it.

This set of instructions is a **projection**. It keeps the east and west readings separate. If you need an average, calculate it when you query the table. The projection leaves the units unchanged.

For another application, consider room sensors publishing on `normalized/room1/temperature`. This fragment extracts the room from the topic, the reading from JSON and a fixed source label.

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

This illustrates the mapping choices. A complete plan wraps the object in an array. A matching table would need `room` and `source` as text columns and `degrees` as a number. Try tracing a publication on `normalized/room1/temperature` with the message `{"value":21.5}`. In order, the topic levels are `normalized`, `room1` and `temperature`. Counting from zero, level 1 gives `room1`. The pointer gives 21.5 and the literal supplies `indoor`. Changing the room in the topic changes just the first of those results. For a complete second exercise, use the [room temperature walkthrough](reference/temperature.md#banner).

## 3. Check the shape of a reading

Use a pointer such as `/beds/0/moisture` for an array element. Escape a slash in a member name as `~1` and a tilde as `~0`. Choose SQL types according to what the device actually sends. Quoted digits are strings. JSON objects and arrays arrive as serialised values. Check column sizes and the server SQL mode.

Return to the [incomplete sample](quickstart.md#4-test-an-incomplete-sample). It contains a temperature and no humidity. The projection marks humidity as `required`, so the writer supplies SQL NULL for that missing value. The `humidity` column in `climate.sql` says `NOT NULL`. That explains why the database can accept the raw message and reject the climate row.

For an optional field the writer normally leaves an absent column out of the INSERT, allowing a database default to apply. An explicit JSON null produces SQL NULL. If the writer has no columns to insert, it skips the projection row.

At the MariaDB prompt, run this query and look for the report containing only a temperature. Compare it with a complete report. If other readings have pushed it outside the newest five, increase the limit in this private exercise.

```sql
SELECT id, received_at, payload_text
FROM mqttsuite_demo.mqtt_messages
WHERE topic = 'greenhouse/measurements'
ORDER BY id DESC LIMIT 5;
```

Imagine the producer now sends `{"temperature":26,"humidity":null}`. Humidity is present and explicitly unknown. The projection still supplies NULL, so the same climate constraint rejects it. A measured humidity of zero is different. If the other four values are present, zero meets this column’s constraint. Whether the reading makes physical sense is a separate question.

When you design a new table, decide which distinctions matter. A nullable column with a default of zero can hide the difference between a missing reading and a real zero. A count of all reports next to a count of non-null readings lets a reader judge how much evidence supports an average.

## 4. Analyse an afternoon

At what hour did the greenhouse get hottest? In the MariaDB client run the following query against the test database. It groups readings by hour in UTC. Read the sample count alongside each average. A high temperature recorded once before the sensor went offline tells you much less about the hour than a full series of measurements.

```sql
SET time_zone = '+00:00';
SELECT DATE_FORMAT(received_at, '%Y-%m-%d %H:00') AS hour_utc,
       COUNT(*) AS samples, AVG(temperature) AS mean_c,
       MAX(temperature) AS peak_c, AVG(solar_west) AS west
FROM mqttsuite_demo.climate
GROUP BY hour_utc ORDER BY hour_utc;
```

With only Mara’s morning sample, the mean and peak should both be 34.8 °C. In a working greenhouse you might see a high peak with a much lower mean. Did anyone ask for shade around that time? Run the second query in the same session and compare the timestamps with the hour you just identified.

```sql
SELECT received_at, topic, payload_text
FROM mqttsuite_demo.mqtt_messages
WHERE topic LIKE 'greenhouse/shade/%'
   OR topic = 'greenhouse/assessment'
ORDER BY received_at, id;
```

An empty result is expected if you ran only the Quickstart. The sensor supplied measurements and nobody published a decision. In the complete greenhouse, a shade target of `0` means “open the shade”. Silence leaves the last request unresolved.

To connect a particular request to the reading that prompted it, carry a common event identifier and sensor timestamp in the messages and store them in the database. The two tables assign their own row numbers. Equal numbers alone cannot tell you that two rows belong together.
