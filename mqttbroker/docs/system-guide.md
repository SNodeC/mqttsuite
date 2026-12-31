# MQTTBroker — System Guide

*Trace one MQTT publication through the broker*

Copyright © 2026 Volker Christian · [me@vchrist.at](mailto:me@vchrist.at)

MQTTBroker separates the lifetime of a connection from that of a session and of a saved publication. The same report can reach a live client, remain available to a later subscriber or disappear before another client connects. The temperature and mode publications in [the broker Quickstart](quickstart.md) illustrate those paths.

![From socket to subscriber](figures/system-guide.svg)

## 1. Connection ownership

A listener accepts a stream at a local address. [The native factory](../SocketContextFactory.cpp) attaches an MQTT handler directly. [The WebSocket factory](../websocket/SubProtocolFactory.cpp) attaches one after an HTTP upgrade negotiates subprotocol `mqtt`. Each connection has its own protocol context and handler. The factories supply the same broker and mapper across listeners.

A TCP connection establishes transport. The client then identifies itself in CONNECT. CONNACK reports acceptance at the MQTT layer, and SUBACK reports individual subscription grants.

The client ID selects the session. A second owner displaces a live connection. A clean connection discards previous subscriptions. A returning persistent client can receive the session-present indication and resume queued work. During takeover the dashboard tracks the new handler. A retiring handler can remove only its own entry.

CONNECT can also register a Will, a publication for unexpected loss. An orderly MQTT disconnect cancels it. The broker can keep the session while reporting the loss because these choices are independent.

![A reader joins an active site](figures/session.svg)

The sequence starts with a clean session and no saved value. A reading sent before subscription can be missed. The publisher never receives the reader’s SUBACK, so wait for the grant at the receiving terminal before sending.

## 2. Resolve recipients

The broker traverses matching subscription levels and accumulates the maximum granted quality of service (QoS) for each ID. For `workshop/machine/mode`, the same monitor may match `workshop/#` at 0 and `workshop/+/mode` at 1. Its destination session takes the lower of the publication level and the highest match. A level 0 publication therefore arrives at 0.

A persistent offline session drops level 0 and queues levels 1 and 2. Each session owns its outgoing protocol exchange independently of the publisher’s connection. The publisher can receive acknowledgement while a subscriber is still reconnecting.

Separately, a retained publication replaces the value saved under its exact name. The broker matches that copy against new subscriptions even after the publisher disconnects.

![A retained mode has two delivery paths](figures/snapshot.svg)

A connected display receives `standby` with RETAIN 0. Another display joining later gets `standby` with RETAIN 1. A zero-length retained publication removes the saved copy and can still reach connected readers. The character `0` occupies one byte and remains available if retained. Distinguish a requested setting from measured feedback with separate topics.

The nonstandard [bridge bit](../../mqttbridge/docs/reference/topology.md#topology-and-delivery-fields) changes live forwarding. The broker preserves the publisher’s retain flag, so even a live update can have RETAIN 1. It suppresses reflection to the same bridge identity.

## 3. Follow derived traffic

With [the example mapping](../../mqttintegrator/docs/examples/mapping.json) a `pressed` publication on `devices/button` produces `on` for a lamp. The framework routes the input and calls `Mqtt::onPublish`. The handler updates retained observations and invokes the mapper. Immediate results return directly to the shared broker.

For a nonnegative `delay` in seconds, the event loop owns a single-shot timer with the result, original client ID and references to the mapper and broker. The timer survives destruction of the connection handler. The publisher may receive acknowledgement and exit before expiry. Restarting the process loses outstanding timers.

On an isolated host, stop the broker. From the repository root in terminal 1 create a private mapping with a two-second delay and load it at startup.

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

Start the [Quickstart reader](quickstart.md#2-a-live-message-has-a-moment) in terminal 2 with `--topic actuators/light/set`. After the grant, run that chapter’s temperature publisher in terminal 3 with `--topic devices/button --message pressed`. It should exit before `on` arrives. Repeat with `released` for `off`. Add `sub --topic devices/button` to a publisher to keep the connection open. Compare the original press there with the delayed result in terminal 2. Stop clients before the broker.

Try startup with a missing file and then with invalid JSON. Both should fail activation. A listening socket cannot establish that a rule works. When mapping runs in a separate MQTTIntegrator process, it also depends on that client’s connection and subscription.

Derived messages re-enter mapping. An immediate rule matching its own output can recurse. A delayed cycle can schedule indefinitely. Draw the input and output of each rule together with every bridge route. Mapping `vendor/machine` to `workshop/measurements` becomes cyclic if another service returns the result as `vendor/machine`. Review the combined routes whenever a service joins.

## 4. Understand recovery

Each dashboard stream begins with a snapshot of clients, subscriptions and retained values. Retained client and mapped publications update it. During unexpected teardown the MQTT server publishes the Will. The application uses the Will flag to mirror a retained change without publishing again. DISCONNECT clears that flag. Broker-generated Wills and administrative releases bypass client rules. Process them with a separate subscriber.

Binary presentation differs from text in the stream. Delivery and saved sessions preserve bytes. Compare a live reader with the [event contract](reference/README.md#dashboard-event-contract) before diagnosing corruption.

At graceful shutdown the framework writes nonempty session, subscription and retained state to the configured path. Startup reads those structures and consumes the opened file even on a parse failure. Empty or damaged input can leave the broker empty. There is no continuous record to recover changes immediately before a crash. A backup can restore obsolete requests. Verify freshness and physical safety before opening the site.

Review [listener registration](../mqttbroker.cpp), [mapping and client events](../lib/Mqtt.cpp) and [the dashboard model](../lib/MqttModel.cpp) alongside the framework broker’s subscription, retained and session objects. Those shared objects implement routing for every listener.
