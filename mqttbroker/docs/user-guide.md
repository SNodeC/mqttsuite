# MQTTBroker — User’s Guide

*Choose topics, delivery and session lifetimes*

Copyright © 2026 Volker Christian · [me@vchrist.at](mailto:me@vchrist.at)

A control room needs the latest position, a maintenance process needs fault events and a data analyst wants history. The same topic tree can support all three when readers agree on what each name and lifetime mean.

![Three kinds of memory](figures/user-guide.svg)

## 1. Design a topic tree

Use a name such as `greenhouse/vent/roof/set` for a requested opening and a distinct `greenhouse/vent/roof/state` for feedback. The final level is part of the name. A subscription to `greenhouse/vent/+/state` covers a single vent name. `greenhouse/#` covers the subtree. Only filters contain wildcards. Case, empty levels and leading slashes matter.

For a warehouse, separate `warehouse/door/7/event` from `warehouse/door/7/state`. Keep a last state for a display and send an event for each crossing. A retained count cannot reconstruct the sequence. Use MQTTStore for that question.

Test the narrower filter before commissioning. Start the private broker from Quickstart, then run this reader.

```bash
mqttcli \
    --config-file /dev/null \
    in-mqtt \
        --disabled=false \
        remote \
            --host 127.0.0.1 \
            --port 18883 \
        session \
            --qos 1 \
        sub \
            --topic greenhouse/vent/roof/set
```

A message on `greenhouse/vent/roof/state` should not appear. Publish the exact target from Quickstart as a positive control. A negative test alone cannot prove the connection works.

## 2. Negotiate delivery

A publisher chooses the incoming QoS. The subscription requests a maximum. Inspect the return code for the granted level. A broker can reduce a request. The outgoing transfer is a separate exchange constrained by the publication and subscription.

| Level | What the peers exchange |
| --- | --- |
| 0 | PUBLISH without an MQTT acknowledgement. Use for replaceable readings when another will arrive. |
| 1 | PUBLISH and PUBACK. A retry can deliver a duplicate. Give business operations their own identity. |
| 2 | PUBLISH, PUBREC, PUBREL and PUBCOMP. The protocol keeps state for this exchange. |

Overlapping filters on one client are combined in the current subscription tree. The highest matching grant is used for that recipient. Two different client IDs are two recipients. Do not equate packet identifiers with a globally unique event ID. A new exchange can reuse an identifier.

## 3. Decide what survives a disconnect

For an occasional observer use a clean session. For an intermittently connected reader assign a unique stable client ID and request session retention. With the private broker running, connect the reader below, wait for the grant and disconnect it cleanly.

```bash
mqttcli \
    --config-file /dev/null \
    in-mqtt \
        --disabled=false \
        remote \
            --host 127.0.0.1 \
            --port 18883 \
        session \
            --client-id archive-reader \
            --qos 1 \
            --retain-session=true \
        sub \
            --topic greenhouse/temperature
```

Publish the non-retained QoS 1 temperature from Quickstart while it is away. Reconnect with the same settings. Inspect the session-present indication and queued delivery. Then compare a clean connection under a different ID. It has no entitlement to the other session.

A second live connection using the same ID replaces the previous owner. Two supervisors with that configuration can keep displacing one another. Correct the identities before tuning retries. For critical clients consider their own local protocol store as well as broker state.

## 4. Signal an unexpected departure

A Last Will is agreed during CONNECT. With a subscriber watching `greenhouse/#`, launch the following simulated sensor. The client also subscribes so it stays connected.

```bash
mqttcli \
    --config-file /dev/null \
    in-mqtt \
        --disabled=false \
        remote \
            --host 127.0.0.1 \
            --port 18883 \
        session \
            --client-id roof \
            --will-topic greenhouse/roof/status \
            --will-message offline \
        sub \
            --topic greenhouse/roof/check
```

A normal MQTT DISCONNECT cancels the Will. A lost connection can cause the broker to publish `offline` when it detects the loss. Detection depends on transport and keepalive. It is not proof of device failure. In an isolated test terminate only that test client abruptly and compare the subscriber output with a normal exit.

When retaining availability, publish the current online state on reconnect so a previous offline snapshot cannot mislead late readers. Use a new topic for maintenance annotations. Overwriting the device status would destroy the evidence a technician needs.

## 5. Confirm the subscription after reconnect

Stop the Will exercise. With the private broker running, reconnect `archive-reader` and wait for its grant. Disconnect only that client with Ctrl+C. Keep the broker process alive. Send a distinct message while the reader is offline.

```bash
mqttcli \
    --config-file /dev/null \
    in-mqtt \
        --disabled=false \
        remote \
            --host 127.0.0.1 \
            --port 18883 \
        socket \
            --reconnect=false \
        session \
            --qos 1 \
        pub \
            --topic greenhouse/temperature \
            --message 26.2
```

Reconnect the reader with the same client ID and session policy. Look for a session-present indication and the value `26.2`. A later subscriber with a new clean identity has no such queued delivery. This is a useful diagnostic because there is no retained value on this topic in a fresh lab.

If the reading is absent, confirm that you reached the same broker, that the first subscription succeeded and that no other process took over the ID. Check both the publication and the granted subscription QoS. The broker’s graceful restart file is a different mechanism. Rehearse it separately with the [Operator’s Guide](operator-guide.md).
