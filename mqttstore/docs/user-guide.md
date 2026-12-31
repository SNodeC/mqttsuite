# MQTTStore — User’s Guide

*Turn publications into a time series*

Copyright © 2026 Volker Christian · [me@vchrist.at](mailto:me@vchrist.at)

MQTTStore can keep the exact message a device sent alongside the numbers you use for analysis. Its subscription tells the broker which messages to deliver. A rule called a projection tells the writer which of those messages supply values for a table. Comparing the archive with that table lets you see how many readings went into an hourly average.

![Choose a useful record](figures/user-guide.svg)

## 1. Choose the subscription

On a first installation, complete the [Quickstart](quickstart.md). If you have already done that, resume the same test server with its database, socket link and private configuration intact. Keep the original server ID and socket path handy so you can check the connection independently. Start each shell at the MQTTSuite root.

Before writing again, check the permissions, follow the socket link and try the writer login without printing its password.

```bash
stat -c '%U %a %n' ../mqtt-work/store.conf
readlink -e ../mqtt-work/mariadb.sock
mariadb --no-defaults --protocol=SOCKET \
    --socket=../mqtt-work/mariadb.sock -u mqttstore_demo -p \
    mqttsuite_demo -e 'SELECT CURRENT_USER(), @@server_id; SHOW TABLES'
```

The file should belong to you with mode 600 and the link should resolve to the original socket. Check for `mqttstore_demo@localhost`, the saved server ID and both tables, `mqtt_messages` and `measurements`. Stop on any discrepancy. A broken link may simply mean the server is down, so check its status and address before replacing the link.

For the lab queries, use the [Quickstart administrator login](quickstart.md#1-prepare-the-database). On a managed installation use a separate reporting account. Record both counts and highest row IDs before restarting so you can distinguish new rows from old ones.

```sql
SELECT COUNT(*), MAX(id) FROM mqttsuite_demo.mqtt_messages;
SELECT COUNT(*), MAX(id) FROM mqttsuite_demo.measurements;
```

If the broker and writer are still running, keep them. Otherwise use the [private broker and writer commands](quickstart.md#start-the-archive) in terminals 1 and 2, starting the broker first. Check that it owns the loopback listener on 18883. Look for `MariaDB: connected` and `ensured raw MQTT table` in the writer’s log and verify that the broker granted the subscription with `r: 1`.

In terminal 3 use MQTTCLI as an independent monitor so you can see what the broker delivers. The filter `workshop/measurements` would show the readings alone. Use `workshop/#` to include operating mode, assessments, requests and restart markers as well.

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

After the grant, publish the [machine report](quickstart.md#3-read-the-evidence) once in terminal 4 and repeat both queries. The machine may send the same values twice, so look for a higher count and ID in each table. Compare the monitor’s five numbers with the newest typed row. If fresh traffic leaves either count unchanged, [check each insert](operator-guide.md#2-detect-loss-and-drift).

To find this restart in the archive later, send a unique string containing the current time in UTC. Run the command once in terminal 4 on the isolated broker. Allow at least a second between markers so their times differ.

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

Compare the string printed in terminal 4 with the message on the monitor and the latest check message in MariaDB.

```sql
SELECT id, received_at, payload_text
FROM mqttsuite_demo.mqtt_messages
WHERE topic = 'workshop/check' ORDER BY id DESC LIMIT 1;
```

Save the ID, time and marker for your next restart. Only the archive should grow because the projection excludes this topic.

The session requests quality of service (QoS) 1. To request that level for a single subscription, append `##1` to its filter. This turns `normalized/#` into `'normalized/###1'`. The actual delivery level also depends on the publisher’s QoS and the broker’s grant.

A broker may send a saved value as soon as you subscribe. Before treating it as fresh, inspect `retain_flag` and the device timestamp. The workshop report carries no timestamp of its own, so you only know when MariaDB inserted it.

Once the marker arrives, use Ctrl+C to stop the monitor, writer and broker in that order. Keep the SQL prompt open for the remaining queries.

## 2. Design a projection

Open [workshop.json](examples/workshop.json) beside [measurements.sql](examples/measurements.sql) to trace a number from the combined report to its column. The projection selects the report by `topic`. Under `columns` a JSON Pointer gives the path to a value in the document. For example, `/spindle_power` supplies the number for `spindle_power`. Keeping spindle and pump readings separate in their original units lets you calculate averages in the query.

A room sensor can supply a temperature without naming the room in every message. The next projection takes the room from the topic and uses a constant for the source.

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

To use this object as a plan, enclose it in an array. Give the table text columns `room` and `source` and a numeric column `degrees`.

Follow `{"value":21.5}` on `normalized/room1/temperature`. Counting the slash-separated levels from zero gives `room1` at level 1. The pointer supplies 21.5 and the literal supplies `indoor`. Changing the room in the topic changes only the first value. The [room temperature walkthrough](reference/temperature.md#banner) gives you a complete second exercise.

## 3. Check the shape of a reading

To select the load of the first machine in an array, use `/machines/0/load`. Within a member name, encode a slash as `~1` and a tilde as `~0`. Choose column types and sizes to fit the actual messages and check SQL mode. Digits in quotes are strings, while arrays and objects reach the database as serialised values.

In the [incomplete sample](quickstart.md#4-test-an-incomplete-sample) the projection requires `load`. When that field is missing, the writer supplies SQL NULL. MariaDB rejects it for a `NOT NULL` column, but the raw insert succeeds independently.

If a missing field is optional, the writer normally omits its column from the INSERT so a database default can apply. An explicit JSON null supplies SQL NULL instead. If there are no columns left to insert, the writer skips that projection.

Retrieve the original messages to see which fields the machine actually sent. If newer reports have pushed the incomplete one out of the results, increase the limit in this private exercise.

```sql
SELECT id, received_at, payload_text
FROM mqttsuite_demo.mqtt_messages
WHERE topic = 'workshop/measurements'
ORDER BY id DESC LIMIT 5;
```

A machine sending `{"temperature":26,"load":null}` explicitly reports that the load is unknown. That violates the same constraint. A measured zero satisfies the load constraint if the other four values are present, though you still need to check whether it makes physical sense.

Even a nullable column can hide a missing reading if its default is zero. When reporting an average, compare the total row count with the number of non-null samples that contributed to it.

## 4. Analyse an afternoon

To find the hottest hour, group the rows by insertion time in UTC and compare the peak, mean, sample count and average pump power. Look at the count alongside the peak because one high reading just before a sensor goes offline tells you little about the rest of the hour.

```sql
SET time_zone = '+00:00';
SELECT DATE_FORMAT(received_at, '%Y-%m-%d %H:00') AS hour_utc,
       COUNT(*) AS samples, AVG(temperature) AS mean_c,
       MAX(temperature) AS peak_c, AVG(pump_power) AS pump_w
FROM mqttsuite_demo.measurements
GROUP BY hour_utc ORDER BY hour_utc;
```

With only the complete workshop samples you should get 34.8 °C for both the mean and the peak. When the peak rises above the mean, look for operating mode messages and assessments from that hour.

```sql
SELECT received_at, topic, payload_text
FROM mqttsuite_demo.mqtt_messages
WHERE topic LIKE 'workshop/%/mode'
   OR topic = 'workshop/assessment'
ORDER BY received_at, id;
```

If you ran only the Quickstart, this query returns no rows. You cannot infer `standby` from silence. To find out whether the machine acted on the last request, look for a mode report from the machine itself.

To match a request to its reading reliably, put a common event ID and sensor timestamp in the messages and store both. Each table numbers its own rows, so equal row IDs alone cannot establish that connection.
