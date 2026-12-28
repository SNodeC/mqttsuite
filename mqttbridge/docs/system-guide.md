# MQTTBridge — System Guide

*Trace membership and fan-out*

Copyright © 2026 Volker Christian · [me@vchrist.at](mailto:me@vchrist.at)

Two reports leave the greenhouse a second apart. The first reaches the office and the second stays at the site. The definition file has not changed. What else determines where the reports can go?

Open [greenhouse.json](examples/greenhouse.json) and follow its two connections through the diagram. The file names the brokers that could take part. Each time a message arrives, the bridge has to decide which of those brokers it can reach at that moment.

![Which peers receive a publication?](figures/system-guide.svg)

## 1. From document to client

The [bridge store](../lib/BridgeStore.cpp) reads the definition. Each named logical bridge owns routing policy. Each broker entry supplies connection settings, MQTT session options, ingress filters and an optional session file. A dynamically composed name identifies the instance to the framework.

The application selects a compiled client for the network family, encryption and transport. A JSON schema can describe choices outside the compiled client set. Check the concrete instance before deployment. An HTTP upgrade for a broker connection is independent of the web editor’s administration HTTP server.

## 2. From acceptance to fan-out

When the office broker accepts the connection, it sends a CONNACK packet. The [client](../lib/Mqtt.cpp) tells the bridge store it is connected and asks the broker for the configured subscriptions.

Now a site reading arrives. The [delivery loop](../lib/Bridge.cpp) visits the clients connected to this logical bridge. It skips the one that received the reading and builds the outgoing topic for every other connected client. If the office connection has gone away, there is no office client to send this reading to.

For N connected members there are at most N minus one immediate destinations per input. The input filter belongs to the origin. A destination’s own subscriptions do not provide a second output filter. Topic construction keeps the original name as a suffix. The payload, received QoS and received retain flag pass to the outgoing publish call.

The incoming MQTT exchange can finish independently of any outgoing acknowledgement. A remote consumer’s processing is a further step. Correlate a marker across these boundaries when investigating loss.

![One logical bridge, two distinct inputs](figures/directions.svg)

The subscription lines abbreviate the site filter `greenhouse/measurements` and the office filter `reports/#`. Concatenation preserves the complete input name. For example, the last output is `relay/office/site/reports/shift`. An office filter of `#` would also see exported measurements and deserves a separate loop analysis.

## 3. From update to restart

The administration handler accepts a JSON Patch against the topology, applies it through the store and initiates bridge closure after success. Active connection controllers can delay restart. A further patch during restart receives a conflict. The browser’s SSE stream reports lifecycle changes.

The persisted document describes configuration. An event indicates a state transition. A successful subscriber reading proves data reached one destination. Keep all three observations when qualifying a live change.

Back-to-back traffic in a mesh can re-enter as a different client. Skipping the origin object has no global view of that route. Prefix separation, broker policy and topology review remain necessary.

![Losing one destination](figures/reconnect.svg)

Here B arrives after removal of the office connection. No operation in the diagram queues B for that destination. A retained input or a persistent session can produce later deliveries on a subscribed connection. Count those separately when investigating a gap. To confirm restoration, publish a distinguishable fresh C and check it on the office broker.
