# MQTTStore — System Guide

*Follow a publication into SQL*

Copyright © 2026 Volker Christian · [me@vchrist.at](mailto:me@vchrist.at)

MQTTStore connects an MQTT subscription to a MariaDB archive. A publisher can receive an acknowledgement from the broker while a database statement is still pending. To interpret that interval, follow the handler that accepts a message and the storage object that submits each write.

Use [the incomplete sample](quickstart.md#4-test-an-incomplete-sample) to distinguish the two inserts. Its original bytes can reach the archive even when the typed row violates a database constraint.

![Independent write outcomes](figures/system-guide.svg)

## 1. Connection and subscription

The [Quickstart writer](quickstart.md#2-connect-the-writer) selects a broker, session identity, topic filters and database under `in-mqtt`. Both [the native factory](../SocketContextFactory.cpp) and [the WebSocket factory](../websocket/SubProtocolFactory.cpp) load the projection file and construct the same MQTT handler. The handler owns its storage object. A bad plan can prevent a usable session before any delivery.

When the transport opens, `onConnected` submits CONNECT with the configured identity and credentials. On acceptance, `onConnack` requests the configured subscriptions. The session quality of service (QoS) sets the default requested level. Each result in the subscription acknowledgement (SUBACK) reports the broker’s decision.

On delivery [Mqtt.cpp](../lib/Mqtt.cpp) supplies [MariaDbStorage.cpp](../lib/MariaDbStorage.cpp) with the connection name, topic, QoS, retain and duplicate flags, packet identifier and payload. The database connection has its own lifecycle.

Storage validates the raw table identifier during construction and optionally submits `CREATE TABLE IF NOT EXISTS`. The SNode.C MariaDB client opens the connection on the first statement. With creation disabled the first raw INSERT may come after a successful subscription. In that case expect no database connection message before delivery.

The state callback reports `MariaDB: connected` and a successful CREATE reports `ensured raw MQTT table`. An incompatible existing table can survive that statement. Check the subscription and read back a real row.

On a signal the handler requests an MQTT disconnect and delegates shutdown to its framework base. A new handler reloads the file and constructs fresh storage. A resumed MQTT session can preserve protocol state while the process loses its SQL queue. Verify the [last confirmed marker](operator-guide.md#2-detect-loss-and-drift) after a restart.

## 2. Build a raw row

For every publication `onPublish` calls `MariaDbStorage::store`. The original bytes stay in the message envelope during JSON parsing. A successful parse adds a serialised representation for queries. On failure the writer checks UTF-8 and screens control bytes. Binary input gives SQL NULL in both optional columns. Even a trailing NUL after an otherwise valid JSON object makes the entire payload binary.

The asynchronous SQL interface accepts a complete statement. The MariaDB connector encodes byte strings as hexadecimal literals, preserving quotes, backslashes and NUL independently of SQL backslash escaping. Each byte takes two digits. Check [statement size and column limits](reference/README.md#raw-storage) for large messages.

![One raw insert is submitted for each delivery](figures/classification.svg)

The arrows indicate submission. A success callback confirms completion. An error identifies the operation and MariaDB error number. Inspect `OCTET_LENGTH(payload)` and `HEX(payload)` for the original bytes. Spacing, key order and number representation can change in the parsed copy.

## 3. Resolve the plan

[StoragePlan.cpp](../lib/StoragePlan.cpp) loads definitions and matches topic filters. Storage evaluates projections for parsed JSON only. Multiple rules can match one delivery. Each column takes a literal, a zero-based topic level or a value selected by a JSON Pointer.

In [the workshop plan](examples/workshop.json), the `machine` rule selects one exact topic and supplies five numbers to one INSERT. A text assessment reaches only the archive. Missing optional sources drop out of the column list. Missing required sources supply NULL. A projection with no columns produces a diagnostic and no row.

For example, an optional `unit` column with default `C` receives the default when the member is absent. An explicit JSON null includes SQL NULL in the statement. A nullable column preserves the difference. Strict mode can reject the latter case for a `NOT NULL` column.

The plan requires `load`. An absent value and an explicit null both supply NULL, which the [measurements table](examples/measurements.sql) rejects.

Each submission joins the SNode.C MariaDB connection’s command queue. The client starts each command when the connection can execute it. Callbacks capture the connection name and any projection name by value so a later publication cannot change the identity of the operation. Shutdown can discard pending commands in the process.

## 4. Interpret the outcomes

The raw insert and each projection have separate results. A constraint failure leaves a successful archive row intact. A typed row can also exist without its raw counterpart. Check each outcome.

MariaDB manages persistence, indexes and transaction recovery. MQTT handles delivery to the consumer. Neither guarantees exactly one insert across disconnects. For deduplication specify a stable event key at the source and test the uniqueness policy by replaying samples in a separate schema.

![An incomplete measurement](figures/constraint.svg)

The insertion statement assigns database time. A packet ID can recur after an exchange finishes in the same session. Neither identifies a sample across retries. A writer can stop while an acknowledged delivery waits on a lock. Let the server settle before checking the last marker.

After correcting a producer publish a complete sample and check both counts. Record the affected interval before deciding on backfill. Try any repair directly in an isolated copy of the reporting table. Republishing on the original topic can trigger automation and another raw insert.

## 5. Exercise a delayed insert

A lock on the raw table delays insertion while MQTTStore can acknowledge QoS 1 delivery to the broker. The broker acknowledges the publisher over a separate connection. MariaDB may complete an already submitted statement after the writer exits. A retry can then duplicate a measurement.

The [database test](../../tests/mqttstore.py) owns two disposable servers and verifies process and endpoint identity. It checks bytes, holds a raw insert during a controlled stop and measures the outcome after releasing the lock. It exercises a socket source, TCP target, backup, restore and isolated next write. A test peer supplies MQTT. Use the [Quickstart](quickstart.md) for a broker and MQTTCLI.

For this optional Linux test use a regular account, Python 3.10 or later and MariaDB 11.8 with socket authentication and explicitly mapped test users. Provide a short private temporary path with space for two databases. At the checkout root verify that PATH finds the built writer and all database tools before starting.

```bash
command -v mqttstore mariadbd mariadb-install-db mariadb mariadb-dump
python3 tests/mqttstore.py "$(command -v mqttstore)"
```

Expect a rejected projection with a successful raw insert. The reverse test temporarily makes the raw table unavailable and verifies that the typed insert succeeds.

Look for one confirmed marker, zero or one interrupted marker and a fresh marker. In a MariaDB 11.8 rehearsal the interrupted marker appeared once after lock release. Check before replay and verify the final target bytes and measurements. On ownership failure stop and inspect the private environment. Never bypass that check with a live socket.
