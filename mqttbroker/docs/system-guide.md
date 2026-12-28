# MQTTBroker — System Guide

*Trace one MQTT publication through the broker*

Copyright © 2026 Volker Christian · [me@vchrist.at](mailto:me@vchrist.at)

One listener accepts the connection. Several clients may receive a publication. One retained value may outlive all of them. Trace the three decisions independently to understand a seemingly inconsistent delivery.

![From socket to subscriber](figures/system-guide.svg)

## 1. Connection ownership

MQTTBroker wires stream listeners and HTTP upgrade handlers to the framework’s MQTT server. On a WebSocket path the HTTP upgrade and subprotocol negotiation precede CONNECT. A successful TCP handshake therefore says little about MQTT readiness. Compare transport logs, CONNACK and SUBACK as three separate observations.

Each connection has a protocol context. Client identity selects a session in the shared broker. If the ID already has a live owner, the previous connection loses ownership. A clean connection discards old subscriptions. A returning persistent client can renew the retained session, receive the session-present indication and resume queued work.

An unexpected loss can activate the Will recorded in CONNECT. An orderly MQTT disconnect clears that intent. Session retention and the Will are independent decisions. A durable session does not disable departure notification.

![A reader joins an active site](figures/session.svg)

Read the exchanges from top to bottom. This example uses a clean session and a new topic with no retained value. With no existing interest, a sensor reading that arrives before subscription can be missed. The sensor does not receive the reader’s SUBACK. Coordinate the teaching exercise by waiting for the grant in the reader’s terminal.

## 2. Resolve recipients

Consider a message on `greenhouse/shade/east/set`. A monitor has `greenhouse/#` at QoS 0 and `greenhouse/shade/+/set` at QoS 1. Traversal can reach both matching nodes. The framework accumulates the maximum matching level for each client ID before dispatch.

The broker then delegates to each destination session. It does not hand the publisher’s network connection to the subscriber. Incoming and outgoing exchanges have different packet lifetimes. This explains why a successful publish can coexist with a downstream subscriber still reconnecting.

Live fan-out and retained lookup are separate operations. A retained publication is distributed to current subscribers and updates the retained tree. A later subscription triggers a lookup against that tree. Sending a zero-length retained value removes the stored answer. A string containing the digit zero has one byte and remains a value.

![A retained target has two delivery paths](figures/snapshot.svg)

A display joining at the bottom of the diagram receives 40. Clearing the retained value with a zero-length retained publication removes that future snapshot. A connected display can still see the clearing publication. Its payload is distinct from the single character `0`. Keep the requested opening and the measured position on separate topics.

## 3. Follow derived traffic

The suite’s MQTT handler extends ordinary protocol delivery with optional mapping. An incoming publication can yield immediate or delayed derived publications. The broker routes mapped output to subscribers and passes it through the mapping path again. A destination that matches an input can therefore feed another rule, including itself.

Draw a directed edge for every input and output before enabling rules. For example, `vendor/roof` to `greenhouse/measurements` has a clear boundary until a bridge reintroduces the derived message as `vendor/roof`. Review the combined graph when a second service is added. A local rule review alone cannot rule out a distributed cycle.

The dashboard model observes broker state through snapshot and event serialization. Its text and binary representations are presentation choices. MQTT delivery and the saved session retain the original bytes. Compare the SSE model with a direct subscriber before diagnosing corruption.

## 4. Understand recovery

At graceful teardown the framework serializes nonempty session, subscription and retained state to the configured path. At startup it reads the file into those structures. An empty or corrupt document can produce an empty start. Opening the file consumes it even when parsing fails.

The file is a shutdown snapshot. There is no continuous sequence of changes from which to reconstruct the last seconds before a crash. A backup taken before an earlier run may restore obsolete retained requests. Validate freshness and physical safety before exposing a restored site.

For implementation review start with [listener registration](../mqttbroker.cpp), [mapping and client events](../lib/Mqtt.cpp) and [the dashboard model](../lib/MqttModel.cpp). Follow the framework broker’s subscription, retained and session objects for routing. The application does not implement a separate broker for every listener.
