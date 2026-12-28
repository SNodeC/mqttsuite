# MQTTBroker — System Guide

*Trace one MQTT publication through the broker*

Copyright © 2026 Volker Christian · [me@vchrist.at](mailto:me@vchrist.at)

The sensor has disconnected. The first display saw its last report as it arrived, the second display can still retrieve it and a third sees nothing. How can one publication have three different outcomes? Follow the connection, the subscription and the lifetime of the retained value separately.

Open [the broker Quickstart](quickstart.md) beside this guide. Its temperature report and vent request give you two concrete messages to follow through the diagrams.

![From socket to subscriber](figures/system-guide.svg)

## 1. Connection ownership

Begin with the client that sends the report. With native MQTT, the listener passes the stream to the SNode.C MQTT server. A WebSocket client has an extra step. It asks the HTTP server to upgrade the connection and agree on the MQTT subprotocol. Only then can it send the MQTT CONNECT packet.

A successful TCP connection tells you that the listener answered. Look for CONNACK to learn whether the broker accepted the MQTT client, and SUBACK to learn which subscriptions it granted.

Each connection has a protocol context. Client identity selects a session in the shared broker. If the ID already has a live owner, the previous connection loses ownership. A clean connection discards old subscriptions. A returning persistent client can renew the retained session, receive the session-present indication and resume queued work.

An unexpected loss can activate the Will recorded in CONNECT. An orderly MQTT disconnect clears that intent. Session retention and the Will are independent decisions. A durable session does not disable departure notification.

![A reader joins an active site](figures/session.svg)

Read the exchanges from top to bottom. This example uses a clean session and a new topic with no retained value. With no existing interest, a sensor reading that arrives before subscription can be missed. The sensor does not receive the reader’s SUBACK. Coordinate the teaching exercise by waiting for the grant in the reader’s terminal.

## 2. Resolve recipients

Consider a message on `greenhouse/shade/east/set`. A monitor has `greenhouse/#` at QoS 0 and `greenhouse/shade/+/set` at QoS 1. Traversal can reach both matching nodes. The framework accumulates the maximum matching level for each client ID before dispatch.

The broker then delegates to each destination session. It does not hand the publisher’s network connection to the subscriber. Incoming and outgoing exchanges have different packet lifetimes. This explains why a successful publish can coexist with a downstream subscriber still reconnecting.

Now imagine a display that connects after the publisher has gone home. It missed the live delivery. If the sender asked the broker to retain the publication, the broker can still match that saved value against the new subscription. A later retained value on the same topic replaces the first. An empty retained payload clears the saved copy. The digit `0` occupies one byte, so a request for zero stays available to the next reader.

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
