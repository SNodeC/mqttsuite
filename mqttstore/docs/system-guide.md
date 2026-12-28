# MQTTStore — System Guide

*Follow a publication into SQL*

Copyright © 2026 Volker Christian · [me@vchrist.at](mailto:me@vchrist.at)

A broker acknowledgement and a database commit describe different events. Follow the connection, the plan and the two write paths to understand where to investigate an incomplete archive.

![Independent write outcomes](figures/system-guide.svg)

## 1. Connection and subscription

An enabled transport instance supplies the broker address, session parameters, subscriptions and database configuration. The MQTT client starts the session and examines the broker response. A rejected connection or an empty subscription set cannot supply records. On acceptance the client requests the configured filters. Inspect SUBACK for each requested QoS.

On delivery the client passes the connection name, topic, QoS, retain and duplicate flags, packet identifier and payload to storage. The database connection has a distinct lifecycle. Database readiness and MQTT subscription readiness each require a check. See [Mqtt.cpp](../lib/Mqtt.cpp) and [MariaDbStorage.cpp](../lib/MariaDbStorage.cpp).

## 2. Build a raw row

The storage object checks table identifiers and can create the raw table on database connection. A CREATE IF NOT EXISTS operation leaves an existing schema intact. A mismatch can surface on a later INSERT.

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
