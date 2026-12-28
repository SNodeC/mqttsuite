# MQTTBroker — User’s Guide

*Choose topics, delivery and session lifetimes*

Copyright © 2026 Volker Christian · [me@vchrist.at](mailto:me@vchrist.at)

The roof controller received a request to open the vent to 80%. Should the display already show the vent as 80% open? A motor may still be moving, or a switch may have stopped it halfway. A useful topic name lets a reader tell a request from a measurement before it even opens the message.

Keep the [Quickstart](quickstart.md) beside this guide. You will reuse its private broker and two MQTTCLI terminals to see what the broker remembers when a reader leaves and what it tells everyone else when a sensor disappears.

![Three kinds of memory](figures/user-guide.svg)

## 1. Design a topic tree

Use a name such as `greenhouse/vent/roof/set` for a requested opening and a distinct `greenhouse/vent/roof/state` for feedback. The final level is part of the name. A subscription to `greenhouse/vent/+/state` covers a single vent name. `greenhouse/#` covers the subtree. Only filters contain wildcards. Case, empty levels and leading slashes matter.

For a warehouse, separate `warehouse/door/7/event` from `warehouse/door/7/state`. Keep a last state for a display and send an event for each crossing. A retained count cannot reconstruct the sequence. Use MQTTStore for that question.

From the repository root, follow [Start in isolation](quickstart.md#1-start-in-isolation) in terminal 1. In terminal 2 run the following reader. Its filter names the requested position exactly. Leave it listening while you send a message from terminal 3.

```bash
mqttcli \
    --config-file "" \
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

In terminal 3 use the [vent publisher](quickstart.md#3-a-target-has-a-lifetime). Change the last part of the topic to `state` and send a position reading. Terminal 2 should stay quiet. Now restore `set` and send the request. Seeing `80` only on the second attempt tells you the filter is doing its job. A reader that saw neither message might simply be disconnected.

## 2. Negotiate delivery

When Mara publishes a request, there are two deliveries to consider. Her client sends the request to the broker. The broker then sends a copy to each subscriber. The publisher chooses a quality of service (QoS) for the first exchange. Each subscriber asks for a maximum on the second. Check the broker’s reply because it may grant a lower level.

| Level | What the peers exchange |
| --- | --- |
| 0 | PUBLISH without an MQTT acknowledgement. Use for replaceable readings when another will arrive. |
| 1 | PUBLISH and PUBACK. A retry can deliver a duplicate. Give business operations their own identity. |
| 2 | PUBLISH, PUBREC, PUBREL and PUBCOMP. The protocol keeps state for this exchange. |

Overlapping filters on one client are combined in the current subscription tree. The highest matching grant is used for that recipient. Two different client IDs are two recipients. Do not equate packet identifiers with a globally unique event ID. A new exchange can reuse an identifier.

## 3. Decide what survives a disconnect

The packing room screen can wait for the next temperature. The archive must also catch readings that arrived during a brief outage. To try the second case, stop the vent reader in terminal 2 and leave the private broker running in terminal 1.

Start the reader below in terminal 2. Its client ID lets the broker recognise it later. The session setting asks the broker to keep its subscription while it is away. Wait for the grant and press Ctrl+C in terminal 2.

```bash
mqttcli \
    --config-file "" \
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

**Terminal 3.** Run just the temperature publisher from [A live message has a moment](quickstart.md#2-a-live-message-has-a-moment). Once it exits, repeat the reader command in terminal 2. Look for `34.8`. The publisher left no retained copy. The broker could deliver the reading because this particular reader already had a subscription when it disconnected.

A second live connection using the same ID replaces the previous owner. Two supervisors with that configuration can keep displacing one another. Correct the identities before tuning retries. For critical clients consider their own local protocol store as well as broker state.

## 4. Signal an unexpected departure

How can the display warn Mara that a sensor has lost power? When it connects, the sensor can leave a message with the broker to publish if the connection ends unexpectedly. MQTT calls that message a **Last Will**.

Stop `archive-reader` in terminal 2. Start only the [greenhouse monitor](../../mqttcli/docs/quickstart.md#1-put-the-observer-in-place) on `greenhouse/#` in that terminal. Run the simulated sensor below in terminal 3. It subscribes too, so it stays connected.

```bash
mqttcli \
    --config-file "" \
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

Stop the sensor and monitor. Keep the broker in terminal 1. In terminal 2 repeat the [archive reader command](#3-decide-what-survives-a-disconnect). Wait for the grant and disconnect it with Ctrl+C. In terminal 3 send the next sample. We use `26.2` so that a reading from the previous test cannot pass for this one.

```bash
mqttcli \
    --config-file "" \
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

Repeat the same reader command in terminal 2. Look for `26.2`. Stop the reader, change only `--client-id archive-reader` to `--client-id second-reader` and connect again. The new reader should receive a grant and then wait. The broker held the offline delivery for one particular client ID.

If the reading is absent, confirm that you reached the same broker, that the first subscription succeeded and that no other process took over the ID. Check both the publication and the granted subscription QoS. The broker’s graceful restart file is a different mechanism. Rehearse it separately with the [Operator’s Guide](operator-guide.md).
