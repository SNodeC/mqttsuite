# MQTTStore — User’s Guide

*Turn publications into a time series*

Copyright © 2026 Volker Christian · [me@vchrist.at](mailto:me@vchrist.at)

A greenhouse operator needs an answer to two questions. What arrived from the network and how long did the plants experience high temperatures? Use the archive for the first question and typed observations for the second.

![Choose a useful record](figures/user-guide.svg)

## 1. Choose the subscription

Complete the [Quickstart](quickstart.md) first. Use `greenhouse/#` for an archive of measurements, assessments and requests. Use `greenhouse/measurements` alone to minimise data collection. The database never sees publications that the broker does not deliver. Compare what MQTTCLI sees on the same filter.

```bash
mqttcli \
    --config-file /dev/null \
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

The session QoS in the Quickstart requests level 1. Append `##1` to an individual subscription to request that level for just that filter. For example, `normalized/###1` combines `normalized/#` with the suffix. Quote the entire value. Delivery also depends on the publisher’s QoS and the subscription granted by the broker.

A retained value may arrive immediately on subscription. Check `retain_flag` and the sample’s own timestamp before using it as a new observation. For the sample payload, receive time is the only available clock.

## 2. Design a projection

Read [greenhouse.json](examples/greenhouse.json) alongside [climate.sql](examples/climate.sql). The `topic` selects a subset of delivered messages. Each key in `columns` names a table column. The JSON Pointer `/solar_east` selects the east sensor independently of `/solar_west`. No averaging or unit conversion occurs.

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

An absent source normally leaves a column out of the INSERT so a default may apply. With `required` set, absence produces SQL NULL. An explicit JSON null also produces SQL NULL. A non-nullable column can make that insert fail. If all columns are omitted there is no projection row. Raw bytes still provide a way to inspect the publication.

```sql
SELECT id, received_at, payload_text
FROM mqttsuite_demo.mqtt_messages
WHERE topic = 'greenhouse/measurements'
ORDER BY id DESC LIMIT 5;
```

## 4. Analyse an afternoon

Set a consistent reporting time zone. Group samples by hour and include the count to spot gaps. The two identical Quickstart samples produce the same mean and maximum.

```sql
SET time_zone = '+00:00';
SELECT DATE_FORMAT(received_at, '%Y-%m-%d %H:00') AS hour_utc,
       COUNT(*) AS samples, AVG(temperature) AS mean_c,
       MAX(temperature) AS peak_c, AVG(solar_west) AS west
FROM mqttsuite_demo.climate
GROUP BY hour_utc ORDER BY hour_utc;
```

Look for decisions near the peak. Expand the filter to include vent and watering requests when needed.

```sql
SELECT received_at, topic, payload_text
FROM mqttsuite_demo.mqtt_messages
WHERE topic LIKE 'greenhouse/shade/%'
   OR topic = 'greenhouse/assessment'
ORDER BY received_at, id;
```

The instrument-only exercise produces no decisions. In the complete greenhouse, a zero shade target is a real request and silence supplies no new target. For causal analysis include an application event identifier and a sensor timestamp in the messages and schema. Independent auto-increment values cannot join the two tables.
