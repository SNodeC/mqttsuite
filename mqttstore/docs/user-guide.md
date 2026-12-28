# MQTTStore — User’s Guide

*Turn publications into a time series*

Copyright © 2026 Volker Christian · [me@vchrist.at](mailto:me@vchrist.at)

Mara wants to know what the sensor actually sent at midday and how often the greenhouse got too hot. For the first question she needs the original messages. For the second she needs numbers she can group by hour. MQTTStore can keep both, and you decide which messages belong in each table.

![Choose a useful record](figures/user-guide.svg)

## 1. Choose the subscription

Complete the [Quickstart](quickstart.md) first so that you have a test database and some rows to examine. For the live check, restart its broker and writer as shown in [Connect the writer](quickstart.md#2-connect-the-writer). Start the reader below from the top of the checkout in a separate terminal.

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

After the grant, open [Read the evidence](quickstart.md#3-read-the-evidence) in a second window. Run its publisher from another shell at the repository root. Compare the five numbers on the reader with the newest `climate` row in MariaDB. You can now distinguish the message delivered by the broker from the values the writer chose to store.

The Quickstart requests QoS 1 for the session. To request that level for one subscription, append `##1`. For example, `'normalized/###1'` combines the filter `normalized/#` and the suffix. Delivery also depends on the publisher’s QoS and the grant returned by the broker.

A retained value may arrive immediately on subscription. Check `retain_flag` and the sample’s own timestamp before using it as a new observation. For the sample payload, receive time is the only available clock.

## 2. Design a projection

Open [greenhouse.json](examples/greenhouse.json) and [climate.sql](examples/climate.sql) side by side in `mqttstore/docs/examples/`. Follow one value across the two files. The `topic` first selects the combined measurement. Inside `columns`, the JSON Pointer `/solar_east` finds the number in the message. The name `solar_east` tells the writer which column should receive it.

This set of instructions is a **projection**. It keeps the east and west readings separate. If you need an average, calculate it when you query the table. The projection leaves the units unchanged.

For another application, consider meters publishing on `normalized/room1/temperature`. This fragment extracts the room from the topic, the reading from JSON and a fixed source label.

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

Put the object in a projections array and create a table with compatible columns. For a complete second exercise, use the [room temperature walkthrough](reference/temperature.md#banner).

## 3. Check the shape of a reading

Use a pointer such as `/beds/0/moisture` for an array element. Escape a slash in a member name as `~1` and a tilde as `~0`. Choose SQL types according to what the device actually sends. Quoted digits are strings. JSON objects and arrays arrive as serialised values. Check column sizes and the server SQL mode.

Return to the [incomplete sample](quickstart.md#4-test-an-incomplete-sample). It contains a temperature and no humidity. The projection marks humidity as `required`, so the writer supplies SQL NULL for that missing value. The `humidity` column in `climate.sql` says `NOT NULL`. That explains why the database can accept the raw message and reject the climate row.

For an optional field the writer normally leaves an absent column out of the INSERT, allowing a database default to apply. An explicit JSON null produces SQL NULL. If the writer has no columns to insert, it skips the projection row.

At the MariaDB prompt, run this query and look for the report containing only a temperature. Compare it with the complete report on either side of it.

```sql
SELECT id, received_at, payload_text
FROM mqttsuite_demo.mqtt_messages
WHERE topic = 'greenhouse/measurements'
ORDER BY id DESC LIMIT 5;
```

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
