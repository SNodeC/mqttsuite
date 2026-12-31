# MQTTBroker — System Guide

*Trace one MQTT publication through the broker*

[Guide collection](README.md) · [Install MQTTBroker](../README.md#installation) · [Examples](examples/) · [Next · Quickstart](quickstart.md)

Copyright © 2026 Volker Christian · [me@vchrist.at](mailto:me@vchrist.at)

The sensor has disconnected. The first display saw its last report as it arrived, the second display can still retrieve it and a third sees nothing. How can one publication have three different outcomes? Follow the connection, the subscription and the lifetime of the retained value separately.

Open [the broker Quickstart](quickstart.md) beside this guide. Its temperature report and vent request give you two concrete messages to follow through the diagrams.

**Predict before you start.** Where can a message disappear between a network read and a subscriber queue?

## 1. Connection ownership

A listener accepts a stream on a local address. [The native factory](../SocketContextFactory.cpp) attaches a protocol handler directly. [The WebSocket factory](../websocket/SubProtocolFactory.cpp) does so after an HTTP upgrade agrees on the `mqtt` subprotocol. Both factories pass a shared broker and mapper to a new handler for that connection. Each client introduces itself with a CONNECT packet.

A successful TCP connection tells you that the listener answered. Look for CONNACK to learn whether the broker accepted the MQTT client, and SUBACK to learn which subscriptions it granted.

Each connection has a protocol context. Client identity selects a session in the shared broker. If the ID already has a live owner, the previous connection loses ownership. A clean connection discards old subscriptions. A returning persistent client can renew the retained session, receive the session-present indication and resume queued work.

An unexpected loss can activate the Will recorded in CONNECT. An orderly MQTT disconnect clears that intent. Session retention and the Will are independent decisions. The broker can keep the session while reporting the departure. During a takeover the dashboard associates the ID with its new handler. The retiring handler can remove only its own entry.

![A reader joins an active site](figures/session.svg)

Read the exchanges from top to bottom. This example uses a clean session and a new topic with no retained value. With no existing interest, a sensor reading that arrives before subscription can be missed. The sensor does not receive the reader’s SUBACK. Coordinate the teaching exercise by waiting for the grant in the reader’s terminal.

## 2. Resolve recipients

Consider a message on `greenhouse/shade/east/set`. A monitor has `greenhouse/#` at QoS 0 and `greenhouse/shade/+/set` at QoS 1. Traversal can reach both matching nodes. The framework accumulates the maximum matching level for each client ID before dispatch.

The broker then delegates to each destination session. It forwards at the lower of the publication’s level and the highest matching grant. Publish at 0 and even this monitor receives 0. When the session is retained but offline, level 0 is dropped and levels 1 and 2 enter its message queue. It does not hand the publisher’s network connection to the subscriber. Incoming and outgoing exchanges have different packet lifetimes. This explains why a successful publish can coexist with a downstream subscriber still reconnecting.

Now imagine a display that connects after the publisher has gone home. It missed the live delivery. If the sender asked the broker to retain the publication, the broker can still match that saved value against the new subscription. A later retained value on the same topic replaces the first. An empty retained payload clears the saved copy. The digit `0` occupies one byte, so a request for zero stays available to the next reader.

![A retained target has two delivery paths](figures/snapshot.svg)

Follow the last arrow to the display already connected. It receives the live `40` with RETAIN 0. A second display subscribing now gets the saved `40` with RETAIN 1. Clearing the retained value with a zero-length retained publication removes that future snapshot. A connected display can still see the clearing publication. Its payload is distinct from the single character `0`. Keep the requested opening and the measured position on separate topics.

The diagram follows an ordinary subscriber. A connection using the nonstandard [bridge bit](../../mqttbridge/docs/reference/topology.md#topology-and-delivery-fields) can also receive RETAIN 1 on a live update. This broker preserves the publisher’s retain flag on that path and suppresses reflection to the same bridge identity.

## 3. Follow derived traffic

Follow `devices/button` through [the example mapping](../../mqttintegrator/docs/examples/mapping.json). A button sends `pressed`. How can the lamp still get `on` if the button has already disconnected?

1. The framework routes the input and calls `Mqtt::onPublish`. The handler updates retained observations and asks the configured mapper to compute outputs.
2. Immediate output goes straight to the shared broker. For a nonnegative `delay` in seconds, the event loop owns a single-shot timer carrying the output, original client ID and references to the broker and mapper.
3. Closing the publisher’s connection destroys its handler. The timer still delivers on expiry. An acknowledgement to the button can precede that delivery. A process restart discards pending timers.

Test this without wiring a lamp. On the isolated host stop the broker. From the repository root in terminal 1 create a private rule file with a two-second delay and start the broker with it.

```bash
umask 077
mkdir -p ../mqtt-work
rule_dir=$(mktemp -d "$PWD/../mqtt-work/rules.XXXXXXXX")
jq --indent 4 '.mapping.topic_level.topic_level.subscription.static.delay = 2' \
    mqttintegrator/docs/examples/mapping.json > "$rule_dir/button.json"
mqttbroker \
    --config-file mqttbroker/docs/examples/private.conf \
    broker \
        --mqtt-mapping-file "$rule_dir/button.json"
```

In terminal 2 use the [Quickstart reader](quickstart.md#2-a-live-message-has-a-moment) with `--topic actuators/light/set`. Wait for the grant. In terminal 3 use that chapter’s temperature publisher with `--topic devices/button --message pressed`. Expect the publisher to finish before `on` appears in terminal 2. Repeat with `released` for `off`. For a connection that stays open, add `sub --topic devices/button` to the publisher. Watch the original press there and the delayed result in terminal 2. Stop clients before the broker.

Repeat with an absent rule file and then a copy containing invalid JSON. Each should fail activation. A listening socket by itself cannot verify the intended rule. In a separate MQTTIntegrator process the transformation depends on that client’s own connection and subscription.

Mapped output passes through the same mapping path again. A self-matching immediate rule can recurse, and a delayed cycle can keep scheduling work. Draw a directed edge for every input and output before enabling rules. For example, `vendor/roof` to `greenhouse/measurements` has a clear boundary until a bridge reintroduces the derived message as `vendor/roof`. Review the combined graph when a second service is added. A local rule review alone cannot rule out a distributed cycle.

## 4. Understand recovery

The dashboard model builds a snapshot from live clients, subscriptions and retained values. Each new stream gets that snapshot. Subsequent retained client and mapped publications update the stream. When a client disappears unexpectedly, the MQTT server publishes its Will during teardown. The application uses the same Will flag to report a retained change to listeners without publishing the message twice. A normal DISCONNECT clears that flag. Broker-generated Wills and administrative releases bypass client mapping rules. To react to those messages, use a separate subscriber.

The stream presents binary data differently from text. MQTT delivery and the saved session retain the original bytes. Compare a live subscriber with the [event contract](reference/README.md#dashboard-event-contract) before diagnosing corruption.

At graceful teardown the framework serializes nonempty session, subscription and retained state to the configured path. At startup it reads the file into those structures. An empty or corrupt document can produce an empty start. Opening the file consumes it even when parsing fails.

The file is a shutdown snapshot. There is no continuous sequence of changes from which to reconstruct the last seconds before a crash. A backup taken before an earlier run may restore obsolete retained requests. Validate freshness and physical safety before exposing a restored site.

For implementation review start with [listener registration](../mqttbroker.cpp), [mapping and client events](../lib/Mqtt.cpp) and [the dashboard model](../lib/MqttModel.cpp). Follow the framework broker’s subscription, retained and session objects for routing. The application does not implement a separate broker for every listener.
