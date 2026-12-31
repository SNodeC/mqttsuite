# MQTTBridge — System Guide

*Trace membership and fan-out*

Copyright © 2026 Volker Christian · [me@vchrist.at](mailto:me@vchrist.at)

MQTTBridge uses a definition to establish possible routes. Delivery depends on which clients are connected to a logical bridge when a message arrives. Two reports a second apart can therefore have different destinations without any configuration change.

Follow the connections in [workshop.json](examples/workshop.json) through selection and forwarding.

![Which peers receive a publication?](figures/system-guide.svg)

## 1. From document to client

The [bridge store](../lib/BridgeStore.cpp) validates the entire candidate before constructing groups. A named logical bridge owns routing policy. Its broker entries specify network settings, MQTT session options, input filters and optional session files.

The group `workshop` and member `site` form SNode.C instance `workshop+site`. Repeated group names could mix independent routes. The store rejects duplicate groups and effective instances before changing any route. Loading preserves the original file bytes. A malformed definition stops startup with an error.

The application selects a compiled client by family, transport and encryption. The schema accepts IPv4, IPv6 and Unix sockets. Validation also checks availability in this build. Unix streams and WebSockets both use `un.path` with either encryption setting. A broker-side HTTP upgrade is independent of the administration server serving the editor.

## 2. From acceptance to fan-out

When the broker accepts the connection with CONNACK, the [client](../lib/Mqtt.cpp) registers its membership and requests the configured subscriptions.

A resumed session can deliver work queued under a previous subscription. The client requests its current filters again and checks each incoming topic against them. Earlier filters can remain at the broker. MQTT 3.1.1 cannot list a client’s previous subscriptions. Remove them at the broker or retire the session after accounting for queued work. There is no in-place filter editor. Saving a change restarts all groups.

The [delivery loop](../lib/Bridge.cpp) skips the client that received the input and visits every other connected member of its group. With N members there are at most N minus one immediate destinations. A disconnected member is absent. Only the origin’s filter selects traffic. A destination’s own subscriptions impose no further output filter.

The bridge concatenates group, origin and destination prefixes with the complete original name. It passes the received payload, quality of service (QoS) and retain flag to the outgoing publish call. The incoming exchange can finish independently of any outgoing acknowledgement. Application processing is another step. Trace one marker across all three boundaries.

![One logical bridge, two distinct inputs](figures/directions.svg)

The diagram abbreviates the site subscription `workshop/measurements` and office filter `reports/#`. The last delivery uses `relay/office/site/reports/shift`. An office filter of `#` could also accept exported measurements. Check the return path for cycles before widening it.

## 3. From update to restart

The [administration handler](../mqttbridge.cpp) asks the store to patch a candidate derived from the active document. Startup validation applies to every group. The store flushes a private temporary file in the same directory and renames it over the definition. A write failure returns HTTP 500 and preserves running groups.

HTTP 200 acknowledges the saved definition. The handler then requests disconnection of all clients. The final controller releases its registered name before the store installs the staged definition and creates replacement clients. Without existing clients activation can be immediate. While waiting, GET may still show the previous document and PATCH returns 409. A process stopped after rename reads the saved file on restart.

Reconnecting to the server-sent event stream replays buffered events since the last start even with a last-event ID. Connection events and membership counts precede subscription requests. Verify grants and new deliveries both ways as in [MQTTBridge Operator’s Guide, chapter 2](operator-guide.md#2-apply-one-change).

## 4. Explain a gap

Record the saved definition, lifecycle events and a new observation at the destination. They establish configuration, state changes and receipt respectively.

In a mesh, traffic forwarded by another client can re-enter immediately. Skipping one origin object provides no global cycle detection. Separate prefixes, broker policy and review of all routes remain necessary.

![Losing one destination](figures/reconnect.svg)

B arrives after the office connection has left. The bridge queues nothing for that missing destination. A retained input or existing session can cause later deliveries on a subscribed connection. Count those separately. Send a distinct C and verify it at the office to confirm restoration.

If A reaches the site observer alone, inspect the bridge’s site grant and filter. If the bridge received A with the office client present, compare the constructed topic with the office subscription. A broker acknowledgement covers one hop.

After reconnection distinguish new readings from session work and retained copies. Record an application sample ID and the observation time at each end. MQTT packet identifiers can be reused after their exchange. Deduplicate replayed measurements by sample ID. Review equipment requests separately before any replay.
