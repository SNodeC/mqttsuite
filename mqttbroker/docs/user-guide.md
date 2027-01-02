# MQTTBroker — User’s Guide

*Choose topics, delivery and session lifetimes*

Copyright © 2026 Volker Christian · [me@vchrist.at](mailto:me@vchrist.at)

When a client reconnects, MQTTBroker can give it the latest value on a topic or deliver messages that waited specifically for that client. It can also tell other clients that a connection was lost. You will use the private broker and two MQTTCLI terminals from the [Quickstart](quickstart.md) to see how each of these arrangements affects a reader.

Start with the workshop display. A machine may still be accelerating when a request for a new speed arrives, or a switch may have stopped it halfway. Giving commands and measurements different topic names lets the display distinguish them even before it reads the payload.

![Broker state and external history](figures/user-guide.svg)

## 1. Design a topic tree

Put the reported mode on `workshop/machine/mode` and physical feedback on `workshop/machine/state`. The slashes divide each name into levels. To follow the feedback from any one machine name, subscribe with the filter `workshop/+/state`. To include every topic in the branch, use `workshop/#`. Wildcards are valid only in filters. When comparing names, pay attention to case, leading slashes and empty levels.

You can separate events from current state in the same way. At a warehouse door, publish each crossing on `warehouse/door/7/event` and keep the latest condition on `warehouse/door/7/state`. A retained count cannot tell you the order of the crossings. Use MQTTStore if you need that history.

Follow [Start in isolation](quickstart.md#1-start-in-isolation) in terminal 1. In terminal 2 subscribe only to the mode so you can check that the display ignores physical feedback on the neighbouring topic.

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
            --topic workshop/machine/mode
```

Once `r: 1` confirms the requested delivery level, run the [mode publisher](quickstart.md#3-the-last-mode-is-remembered) in terminal 3. First replace the final topic level with `state` and send a measured value. The display should stay quiet. Now restore `mode` and `running`. Seeing only the second message verifies the filter. If neither arrives, the display may have lost its connection.

## 2. Negotiate delivery

A message travels first from the publisher to the broker and then separately from the broker to each subscriber. The publisher sets the quality of service (QoS) for the first exchange. Each subscriber requests a maximum for its own delivery. Check the broker’s grant to see whether it accepted that level or lowered it.

| Level | What the peers exchange |
| --- | --- |
| 0 | PUBLISH without an MQTT acknowledgement. Use for replaceable readings when another will arrive. |
| 1 | PUBLISH and PUBACK. A retry can deliver a duplicate. Give business operations their own identity. |
| 2 | PUBLISH, PUBREC, PUBREL and PUBCOMP. The protocol keeps state for this exchange. |

When several filters match for one client ID, the broker uses the highest grant for that client, capped at the publication level. A reader with a level 1 grant therefore receives a level 0 sample at level 0 and misses it entirely when offline.

To see two filters overlap, restart the reader in terminal 2 with `--topic 'workshop/###0' 'workshop/+/mode##1'`. MQTTCLI removes the final two hashes and digit to set each requested level. The first hash of `###0` remains part of the filter.

Check for grants 0 and 1 in that order. Let the saved copies arrive, then publish `standby` at level 1 from terminal 3. Both filters match, yet the display receives one live copy at level 1. Repeat with `--qos 0` and check the header for level 0. A subscriber with a different ID would get its own copy.

Once an exchange on a connection finishes, its packet identifier can be reused. Give the operation its own event identifier if you need to recognise it across retries.

## 3. Decide what survives a disconnect

The workshop display can wait for another temperature reading. An archive may need every reading from a short outage. Stop the mode reader but leave the broker running. In terminal 2 give the archive a stable client ID and ask MQTTBroker to preserve its session so it can receive queued work on return.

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
            --topic workshop/temperature
```

Wait for the grant before pressing Ctrl+C so the broker knows which readings the archive wants. While the reader is offline, run the temperature publisher from [A live message has a moment](quickstart.md#2-a-live-message-has-a-moment) twice in terminal 3 without retention. First use `--qos 0` with `--message 20.1`, then restore `--qos 1` with `--message 34.8`.

Restart the archive reader. You should see `Session present: 1` and only `34.8` because the broker queued the level 1 reading for that ID. A new grant alone cannot establish that the session resumed. MQTTCLI requests its subscription again after connecting, and queued work may arrive before the grant.

If another client connects with this ID, it takes over the session. When two supervisors keep reconnecting their clients, check the IDs before tuning retries. MQTTCLI uses no local session file, so plan separately for the way a production consumer preserves unfinished exchanges at its end.

## 4. Signal an unexpected departure

A sensor can leave a message called a **Last Will** with the broker when it connects. The broker publishes it if the connection ends unexpectedly. To compare a normal shutdown with a sudden loss, stop `archive-reader` and run only the [workshop monitor](../../mqttcli/docs/quickstart.md#1-put-the-observer-in-place) in terminal 2. Wait for its grant, then start this simulated sensor in terminal 3. Its own subscription keeps it connected.

```bash
mqttcli \
    --config-file "" \
    in-mqtt \
        --disabled=false \
        remote \
            --host 127.0.0.1 \
            --port 18883 \
        session \
            --client-id machine \
            --will-topic workshop/machine/status \
            --will-message offline \
            --will-retain=true \
        sub \
            --topic workshop/machine/check
```

Once the sensor gets its grant, press Ctrl+C. MQTTCLI tries to send DISCONNECT, so the monitor should see no `offline` on `workshop/machine/status`. To simulate an abrupt loss, repeat the sensor command with `&` at the end of the last line and immediately save its process ID with `sensor_pid=$!`.

Wait for the grant and compare the job shown by `jobs -l` with `echo "$sensor_pid"`. Run `kill -KILL "$sensor_pid"` in the same shell only after you have verified that the ID belongs to this running simulated sensor. The sensor cannot send DISCONNECT, so terminal 2 should now show `offline`. Restart only the monitor to verify that the retained status reaches a late reader too.

How soon the broker detects a loss depends on the transport and keepalive. Since a network outage can look like a power failure, publish the current online state on reconnect to replace the old snapshot. Keep maintenance notes on a separate topic so the new status leaves them intact.

## 5. Confirm the subscription after reconnect

The broker queues work for a specific client ID. To check which reader can collect it, stop the monitor, repeat the [archive reader command](#3-decide-what-survives-a-disconnect) in terminal 2 and wait for the grant. Disconnect it with Ctrl+C and publish a new temperature in terminal 3. The value below distinguishes this sample from the earlier test.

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
            --topic workshop/temperature \
            --message 26.2
```

Reconnect the archive reader with the same ID and look for `26.2`. Then stop it and reconnect after changing only `--client-id archive-reader` to `--client-id second-reader`. The broker should grant the new reader its subscription and leave it waiting for the next reading.

If the original reader misses the sample, check the broker address, initial grant, ID ownership and both QoS levels. Stop the reader and broker with Ctrl+C. To keep the queue across a broker restart as well, configure a shutdown file as described in the [Operator’s Guide](operator-guide.md).
