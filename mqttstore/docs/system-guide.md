# MQTTStore — System Guide

*Follow a publication into SQL*

Copyright © 2026 Volker Christian · [me@vchrist.at](mailto:me@vchrist.at)

MQTTCLI reports that the broker accepted the measurement, yet the latest row in MariaDB is still yesterday’s. Which part of the trip did that acknowledgement cover? Follow a report from the broker to MQTTStore, then follow the two writes the program can ask MariaDB to make.

Keep [the incomplete sample](quickstart.md#4-test-an-incomplete-sample) beside this guide. It is a useful case because the original message reaches the archive even though the report cannot supply a complete row of measurements.

![Independent write outcomes](figures/system-guide.svg)

## 1. Connection and subscription

Start with the `in-mqtt` section of the [Quickstart writer](quickstart.md#2-connect-the-writer). It tells the client which broker to contact, how to identify itself, which messages to request and where to store them. Once the broker accepts the connection, the client asks for the configured filters. Each result in the subscription acknowledgement (SUBACK) tells you what the broker actually granted.

On delivery the client passes the connection name, topic, QoS, retain and duplicate flags, packet identifier and payload to storage. The database connection has a distinct lifecycle. Database readiness and MQTT subscription readiness each require a check. See [Mqtt.cpp](../lib/Mqtt.cpp) and [MariaDbStorage.cpp](../lib/MariaDbStorage.cpp).

## 2. Build a raw row

When the database connection opens, the storage object checks table identifiers and can create the raw table. The SQL instruction `CREATE TABLE IF NOT EXISTS` leaves an existing table alone. That explains a surprising failure after a schema change. The connection succeeds, but the first INSERT can still fail if a column is missing.

The raw row carries the original bytes. JSON parsing supplies a separate representation for queries. The text test rejects NUL and certain control bytes. Treat that test as a classification aid and retain the original blob for byte-exact analysis. A database timestamp records arrival at storage. Packet identifiers can recur across sessions and are unsuitable as global event keys.

![One archive row for each delivered payload](figures/classification.svg)

The order in the diagram describes submissions. It does not impose commit order across separate writers. Use the raw table for byte comparisons and the typed table for ranges and aggregates. The parsed copy may differ in spacing from the payload. Query the blob length with `OCTET_LENGTH(payload)` when comparing a sample with a packet trace.

## 3. Resolve the plan

[StoragePlan.cpp](../lib/StoragePlan.cpp) loads the projection definitions and matches topic filters. Storage evaluates projections only for parsed JSON. Several projections can match a single message. Each column reads a literal, a zero-based topic level or a pointer in the parsed JSON.

For Mara’s morning sample, the exact topic matches one projection and five numbers become values in one INSERT. A text assessment still reaches the raw archive but cannot populate that projection. Missing optional sources drop out of the column list. Missing required sources yield NULL. A plan producing no columns is skipped with a diagnostic.

## 4. Interpret the outcomes

Storage submits a raw insert and individual projection statements. Success or failure is reported separately. A constraint failure leaves a successful raw insert intact. A successful projection alone cannot prove the raw row exists. Inspect both results independently.

The database owns persistence, indexes and transaction recovery. MQTT owns delivery to the consumer. Neither layer establishes exactly-once insertion across a disconnect. If downstream consumers need deduplication, define a stable source event key and test the uniqueness policy with replayed samples in a separate schema.

![An incomplete measurement](figures/constraint.svg)

After repairing the producer, send a complete sample and check that both counts advance. Record any affected interval before deciding whether to backfill. Backfill directly into an isolated copy of the reporting table first. Publishing a corrected archive back to the original topic can trigger fresh automation and create another raw row.
