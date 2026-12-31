# MQTTStore — System Guide

*Follow a publication into SQL*

[Guide collection](README.md) · [Install MQTTStore](../README.md#installation) · [Examples](examples/) · [Next · Quickstart](quickstart.md)

Copyright © 2026 Volker Christian · [me@vchrist.at](mailto:me@vchrist.at)

MQTTCLI reports that the broker accepted the measurement, yet the latest row in MariaDB is still yesterday’s. Which part of the trip did that acknowledgement cover? Follow a report from the broker to MQTTStore, then follow the two writes the program can ask MariaDB to make.

Keep [the incomplete sample](quickstart.md#4-test-an-incomplete-sample) beside this guide. It is a useful case because the original message reaches the archive even though the report cannot supply a complete row of measurements.

**Predict before you start.** What happens when the raw insert succeeds and the projection fails?

## 1. Connection and subscription

Start with the `in-mqtt` section of the [Quickstart writer](quickstart.md#2-connect-the-writer). It tells the client which broker to contact, how to identify itself, which messages to request and where to store them. When the transport opens, `onConnected` submits CONNECT with the configured session identity and credentials. After the broker accepts the session, `onConnack` turns each configured filter into a subscription request. The session quality of service (QoS) is the default requested level. Each result in the subscription acknowledgement (SUBACK) tells you what the broker actually granted.

On delivery the client passes the connection name, topic, QoS, retain and duplicate flags, packet identifier and payload to storage. The database connection has a distinct lifecycle. Database readiness and MQTT subscription readiness each require a check. See [Mqtt.cpp](../lib/Mqtt.cpp) and [MariaDbStorage.cpp](../lib/MariaDbStorage.cpp).

Follow [the native factory](../SocketContextFactory.cpp) or [the WebSocket factory](../websocket/SubProtocolFactory.cpp). Each loads the projection file and constructs the same MQTT handler. The handler owns its storage object. A bad projection file can therefore prevent a usable MQTT session before any measurement arrives.

During construction, storage validates the raw table identifier and optionally submits `CREATE TABLE IF NOT EXISTS`. The SNode.C MariaDB client opens the connection on the first statement. If creation is disabled, that statement can be the first raw INSERT after the broker has already granted the subscription. No database connection message before the first delivery is expected in that case.

The state callback reports `MariaDB: connected`. Completion of the optional CREATE reports `ensured raw MQTT table`. A table with an incompatible layout can still produce both messages because CREATE leaves an existing table alone. Check an actual row before treating the archive as ready.

On a signal the MQTT handler requests a disconnect and delegates shutdown to its framework base. A new handler loads the projection from its file and constructs a new storage object. A retained MQTT session can preserve protocol state, but it does not carry the writer’s SQL queue. Check the [last confirmed marker](operator-guide.md#2-detect-loss-and-drift) even if the broker reports a resumed session.

## 2. Build a raw row

For each publication, `onPublish` calls `MariaDbStorage::store`. The writer keeps the bytes in the message envelope while trying to parse JSON. A successful parse adds a serialized representation for queries. Otherwise the writer checks UTF-8 and screens control bytes. A binary payload supplies SQL NULL to both optional columns. For example, a NUL following an otherwise complete JSON object means the whole payload is binary.

The asynchronous SQL interface accepts a complete statement. The writer uses the MariaDB connector to encode byte strings as hexadecimal literals, so quotes, backslashes and NUL bytes survive independently of SQL backslash escaping. Each encoded byte occupies two digits. Check [statement size and column limits](reference/README.md#raw-storage) before accepting large payloads.

![One raw insert is submitted for each delivery](figures/classification.svg)

The arrows show submission. A success callback confirms the statement completed. An error callback identifies the operation and MariaDB error number. Read back the original blob with `OCTET_LENGTH(payload)` and `HEX(payload)`. The parsed copy can have different spacing, key order or numeric representation.

## 3. Resolve the plan

[StoragePlan.cpp](../lib/StoragePlan.cpp) loads the projection definitions and matches topic filters. Storage evaluates projections only for parsed JSON. Several projections can match a single message. Each column reads a literal, a zero-based topic level or a pointer in the parsed JSON.

For Mara’s morning sample, the exact topic matches one projection and five numbers become values in one INSERT. A text assessment still reaches the raw archive but cannot populate that projection. Missing optional sources drop out of the column list. Missing required sources yield NULL. A plan producing no columns is skipped with a diagnostic.

To predict what an optional column will contain, imagine a room sensor with an optional `unit` column whose SQL default is `C`. If the device leaves out `unit`, the column stays out of the INSERT and receives `C`. If the device sends an explicit JSON null, the INSERT includes the column with SQL NULL. A nullable column preserves that distinction. A `NOT NULL` constraint can instead reject the second row in strict mode.

Now look at [the greenhouse plan](examples/greenhouse.json). The `roof` projection marks `humidity` as required. Omit that field and the writer supplies NULL, even though no JSON member was present. A missing field and a null field now have the same SQL effect. The [climate table](examples/climate.sql) rejects both.

Each submission enters the SNode.C MariaDB connection’s command queue. The client starts a command when the connection can run it. The callbacks capture the connection name and, for a projection, its name by value. A completion can therefore identify the originating operation without reading a later publication. The command queue lives in the process. A shutdown can discard queued operations.

## 4. Interpret the outcomes

Storage submits a raw insert and individual projection statements. Success or failure is reported separately. A constraint failure leaves a successful raw insert intact. A successful projection alone cannot prove the raw row exists. Inspect both results independently.

The database owns persistence, indexes and transaction recovery. MQTT owns delivery to the consumer. Neither layer establishes exactly-once insertion across a disconnect. If downstream consumers need deduplication, define a stable source event key and test the uniqueness policy with replayed samples in a separate schema.

![An incomplete measurement](figures/constraint.svg)

The database timestamp is assigned by the insertion statement. A packet ID can recur within a session after an exchange completes. Neither value identifies a measurement across retries. A writer may stop while an acknowledged MQTT delivery is still waiting for a database lock. Verify the last known marker after the database settles.

After repairing the producer, send a complete sample and check that both counts advance. Record any affected interval before deciding whether to backfill. Backfill directly into an isolated copy of the reporting table first. Publishing a corrected archive back to the original topic can trigger fresh automation and create another raw row.

## 5. Exercise a delayed insert

A lock on the raw table gives you a way to ask what a broker acknowledgement can prove. While a test database holds that lock, MQTTStore can acknowledge a QoS 1 delivery to the broker before the corresponding row is visible. The publisher’s own acknowledgement comes from the broker on a separate connection. After the writer stops, the server may finish a statement it already received. A second attempt can then duplicate a measurement.

The [database test](../../tests/mqttstore.py) creates two disposable local servers. It checks that it owns each process and endpoint, verifies stored bytes, delays a raw insert during a controlled stop and measures the outcome after releasing the lock. It also checks a socket source, a TCP target, a backup and the next isolated write. Its MQTT peer is a test fixture. Use the [Quickstart](quickstart.md) for the corresponding broker and MQTTCLI exchange.

Run this optional test as a regular user on Linux with Python 3.10 or later. Put your built `mqttstore`, `mariadbd`, `mariadb-install-db`, `mariadb` and `mariadb-dump` on PATH. The test uses MariaDB 11.8 socket authentication with explicitly mapped test users. Use a short private temporary directory with space for two fresh databases. Start from the checkout root.

```bash
command -v mqttstore mariadbd mariadb-install-db mariadb mariadb-dump
python3 tests/mqttstore.py "$(command -v mqttstore)"
```

Look for a report that the fixture rejected a projection yet kept the raw message. The reverse case temporarily removes the raw table from the test writer’s reach while a valid projection still succeeds. That is why a monitoring job needs independent checks for both tables.

Expect the confirmed marker once, the interrupted marker zero or one time, then a fresh marker. In a MariaDB 11.8 rehearsal the interrupted marker appeared once after the lock was released. That observation explains why the operator must check before replaying anything. Check the final report for verified bytes and measurements on the recovery target. An ownership failure means stop and inspect the private environment. Never substitute a live socket to bypass that check.
