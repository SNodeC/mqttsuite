# MQTTBroker — User’s Guide

*Choose topics, delivery and session lifetimes*

[Guide collection](README.md) · [Install MQTTBroker](../README.md#installation) · [Examples](examples/) · [Next · Operator’s Guide](operator-guide.md)

Copyright © 2026 Volker Christian · [me@vchrist.at](mailto:me@vchrist.at)

The roof controller received a request to open the vent to 80%. Should the display already show the vent as 80% open? A motor may still be moving, or a switch may have stopped it halfway. A useful topic name lets a reader tell a request from a measurement before it even opens the message.

Keep the [Quickstart](quickstart.md) beside this guide. You will reuse its private broker and two MQTTCLI terminals to see what the broker remembers when a reader leaves and what it tells everyone else when a sensor disappears.

**Predict before you start.** Can a fresh subscriber distinguish a retained value from one the sensor just sent?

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

Wait for `r: 1` in terminal 2. The reader requested a delivery level of 1 and the broker granted it. In terminal 3 use the [vent publisher](quickstart.md#3-a-target-has-a-lifetime). Change the last part of the topic to `state` and send a position reading. Terminal 2 should stay quiet. Now restore `set` and send the request. Seeing `80` only on the second attempt tells you the filter is doing its job. A reader that saw neither message might simply be disconnected.

## 2. Negotiate delivery

When Mara publishes a request, there are two deliveries to consider. Her client sends the request to the broker. The broker then sends a copy to each subscriber. The publisher chooses a quality of service (QoS) for the first exchange. Each subscriber asks for a maximum on the second. Check the broker’s reply because it may grant a lower level.

| Level | What the peers exchange |
| --- | --- |
| 0 | PUBLISH without an MQTT acknowledgement. Use for replaceable readings when another will arrive. |
| 1 | PUBLISH and PUBACK. A retry can deliver a duplicate. Give business operations their own identity. |
| 2 | PUBLISH, PUBREC, PUBREL and PUBCOMP. The protocol keeps state for this exchange. |

For one reader, take the highest matching grant and then the lower of that grant and the publication’s QoS. A reader granted level 1 still receives a level 0 sample at 0. While that reader is offline the broker drops the sample.

Try overlapping filters. Restart terminal 2 with `--topic 'greenhouse/###0' 'greenhouse/vent/+/set##1'`. MQTTCLI removes the last two hashes and digit from each argument to set its requested level. The first hash remains a wildcard. Look for grants 0 and 1 in order. Let the retained copies arrive, then send `40` at level 1 in terminal 3. Expect one live delivery at level 1. Repeat with `--qos 0` and check the receiving header for level 0. The broker combines matches per client ID for live delivery. A second client ID would receive its own copy.

Packet identifiers belong to one exchange on a connection. A later exchange can reuse an identifier. Use a separate event identifier for an operation you need to recognise after a retry.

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

**Terminal 3.** Run the temperature publisher from [A live message has a moment](quickstart.md#2-a-live-message-has-a-moment) twice while the archive is offline. First choose `--qos 0` and `--message 20.1`. Then use the original `--qos 1` and `--message 34.8`. Neither publication requests retention.

Restart the reader in terminal 2. Expect `Session present: 1` and only `34.8`. The broker resumed this ID’s session and delivered the queued level 1 sample. MQTTCLI also requests its subscription again after connection, so a new grant alone cannot establish that the earlier session survived. The queued message can arrive before that grant.

A second live connection using the same ID replaces the previous owner. Two supervisors with that configuration can keep displacing one another. Correct the identities before tuning retries. MQTTCLI does not select a local session file. For a production consumer decide separately how to persist unfinished work on its side of the connection.

## 4. Signal an unexpected departure

How can the display warn Mara that a sensor has lost power? When it connects, the sensor can leave a message with the broker to publish if the connection ends unexpectedly. MQTT calls that message a **Last Will**.

Stop `archive-reader` in terminal 2. Start only the [greenhouse monitor](../../mqttcli/docs/quickstart.md#1-put-the-observer-in-place) on `greenhouse/#` in that terminal. Wait for the grant. Run the simulated sensor below in terminal 3. It subscribes too, so it stays connected.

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
            --will-retain=true \
        sub \
            --topic greenhouse/roof/check
```

Wait for the sensor’s subscription grant. Press Ctrl+C in terminal 3. MQTTCLI attempts an orderly DISCONNECT. Terminal 2 should see no `offline` on `greenhouse/roof/status`. For the abrupt test return to terminal 3 and run the same sensor command with `&` at the end of its final line. Immediately save its process ID with `sensor_pid=$!`.

Wait for the grant, then run `jobs -l` in terminal 3. Confirm that the running job is that simulated sensor and its PID matches `echo "$sensor_pid"`. Only then run `kill -KILL "$sensor_pid"` in that shell. This process cannot send DISCONNECT. Look for `offline` in terminal 2. Restart only the monitor and check that the retained status also reaches a late reader. The broker reports a lost connection. Delayed detection can depend on transport and keepalive, and a network outage can look like a power loss.

When retaining availability, publish the current online state on reconnect so a previous offline snapshot cannot mislead late readers. Use a new topic for maintenance annotations. Overwriting the device status would destroy the evidence a technician needs.

## 5. Confirm the subscription after reconnect

Can a different client collect the archive’s backlog? This time change only the reader’s identity after its first successful recovery. Stop the monitor. Keep the broker in terminal 1. In terminal 2 repeat the [archive reader command](#3-decide-what-survives-a-disconnect). Wait for the grant and disconnect it with Ctrl+C. In terminal 3 send the next sample. We use `26.2` so that a reading from the previous test cannot pass for this one.

```bash
mqttcli \
    --config-file "" \
    in-mqtt \
        --disabled=false \
        remote \
            --host 127.0.0.1 \
            --port 18883 \
        socket \
            --retry=false \
            --reconnect=false \
        session \
            --qos 1 \
        pub \
            --topic greenhouse/temperature \
            --message 26.2
```

Repeat the same reader command in terminal 2. Look for `26.2`. Stop the reader, change only `--client-id archive-reader` to `--client-id second-reader` and connect again. The new reader should receive a grant and then wait. The broker held the offline delivery for one particular client ID.

If the reading is absent, confirm that you reached the same broker, that the first subscription succeeded and that no other process took over the ID. Check both the publication and the granted subscription QoS. The broker’s graceful restart file is a different mechanism. Stop the reader and broker with Ctrl+C and rehearse a restart with the [Operator’s Guide](operator-guide.md).
