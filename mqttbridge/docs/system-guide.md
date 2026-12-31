# MQTTBridge — System Guide

*Trace membership and fan-out*

[Guide collection](README.md) · [Install MQTTBridge](../README.md#installation) · [Examples](examples/) · [Next · Quickstart](quickstart.md)

Copyright © 2026 Volker Christian · [me@vchrist.at](mailto:me@vchrist.at)

Two reports leave the greenhouse a second apart. The first reaches the office and the second stays at the site. The definition file has not changed. What else determines where the reports can go?

Open [greenhouse.json](examples/greenhouse.json) and follow its two connections through the diagram. The file names the brokers that could take part. Each time a message arrives, the bridge has to decide which of those brokers it can reach at that moment.

**Predict before you start.** Which connection owns the return route?

## 1. From document to client

The [bridge store](../lib/BridgeStore.cpp) reads the definition. Each named logical bridge owns routing policy. Each broker entry supplies connection settings, MQTT session options, ingress filters and an optional session file. The store validates the whole candidate before building any group. A group called `garden` with member `site` produces the SNode.C instance `garden+site`. Repeated group names could mix traffic from two supposed installations. The store rejects those names and repeated effective instances before changing any routes. Loading leaves the supplied bytes alone. A malformed definition stops startup with an error.

The application selects a compiled client for the network family, encryption and transport. The schema permits IPv4, IPv6 and Unix sockets. Validation also checks availability in this build. Unix clients use `un.path` for streams and WebSockets with either encryption setting. An HTTP upgrade for a broker connection is independent of the web editor’s administration HTTP server.

## 2. From acceptance to fan-out

When the office broker accepts the connection, it sends a CONNACK packet. The [client](../lib/Mqtt.cpp) tells the bridge store it is connected and asks the broker for the configured subscriptions.

A resumed session can deliver work queued under an earlier subscription. The client requests the current filters again and tests each incoming name against them before forwarding. Omitted filters can remain on the remote broker, which has no MQTT 3.1.1 operation for listing a client’s earlier subscriptions. Remove them at the broker or retire the old session after accounting for queued work. The bridge has no in-place filter editor. A saved change restarts all groups.

Now a site reading arrives. The [delivery loop](../lib/Bridge.cpp) visits the clients connected to this logical bridge. It skips the one that received the reading and builds the outgoing topic for every other connected client. If the office connection has gone away, there is no office client to send this reading to.

For N connected members there are at most N minus one immediate destinations per input. The input filter belongs to the origin. A destination’s own subscriptions do not provide a second output filter. Topic construction keeps the original name as a suffix. The payload, received QoS and received retain flag pass to the outgoing publish call.

The incoming MQTT exchange can finish independently of any outgoing acknowledgement. A remote consumer’s processing is a further step. Correlate a marker across these boundaries when investigating loss.

![One logical bridge, two distinct inputs](figures/directions.svg)

The subscription lines abbreviate the site filter `greenhouse/measurements` and the office filter `reports/#`. Concatenation preserves the complete input name. For example, the last output is `relay/office/site/reports/shift`. An office filter of `#` would also see exported measurements and deserves a separate loop analysis.

## 3. From update to restart

The [administration handler](../mqttbridge.cpp) asks the store to patch a candidate derived from the active document. The same validation used at startup checks every group. A successful write flushes a private temporary file in the same directory and renames it over the definition. On a write error the handler returns 500 and leaves the working groups alone.

A 200 response acknowledges the saved definition. The handler then asks **all** clients to disconnect. The final client controller releases its registered name before the store swaps in the staged definition and creates the replacement clients. With no existing clients this can happen immediately. During the wait GET can still show the old definition and PATCH returns 409. A process stopped after the rename will read the saved file on the next start.

The server-sent event stream reports lifecycle changes. Reconnection replays buffered events since the last start, even with a last-event ID. The connected event and membership count precede the request to subscribe. Inspect each grant, then compare fresh messages in both directions as in the [MQTTBridge Operator’s Guide, chapter 2](operator-guide.md#2-apply-one-change).

## 4. Explain a gap

The persisted document describes configuration. An event indicates a state transition. A successful subscriber reading proves data reached one destination. Keep all three observations when qualifying a live change.

Back-to-back traffic in a mesh can re-enter as a different client. Skipping the origin object has no global view of that route. Prefix separation, broker policy and topology review remain necessary.

![Losing one destination](figures/reconnect.svg)

Here B arrives after removal of the office connection. No operation in the diagram queues B for that destination. A retained input or a persistent session can produce later deliveries on a subscribed connection. Count those separately when investigating a gap. To confirm restoration, publish a distinguishable fresh C and check it on the office broker.

Check where the route ended. If A reaches the site observer but the bridge received no publication, inspect the site grant and filter. If the bridge accepted A and the office client was present, compare the constructed destination name with the office subscription. A broker acknowledgement for one hop leaves downstream processing unconfirmed.

A report that appears after reconnection can be a fresh reading, delivery from an existing session or a retained result following the new subscription. Record an application-level sample ID and the observation time at each end. MQTT packet identifiers belong to one protocol exchange and can be reused. Deduplicate replayed measurements by their sample IDs. Review equipment requests separately before any replay.
