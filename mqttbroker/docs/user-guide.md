# MQTTBroker — User’s Guide

*Choose topics, delivery and session lifetimes*

Copyright © 2026 Volker Christian · [me@vchrist.at](mailto:me@vchrist.at)

MQTTBroker can hold a value for any new reader, queue work for one returning client and report a lost connection to other clients. These functions serve different purposes. Use the private broker and two MQTTCLI terminals from the [Quickstart](quickstart.md) to see which state belongs to whom.

In the workshop, a machine may still be accelerating or a switch may have stopped it before it reached the requested speed. Give commands and measurements different topic names so a display can tell them apart before reading the payload.

![Broker state and external history](figures/user-guide.svg)

## 1. Design a topic tree

Use `workshop/machine/mode` for the reported mode and `workshop/machine/state` for separate physical feedback. Slashes divide a topic into levels. In a subscription filter `workshop/+/state` accepts one machine name and `workshop/#` includes the whole branch. Only filters allow wildcards. Case, leading slashes and empty levels affect matching.

The same separation works for a warehouse. Publish each crossing on `warehouse/door/7/event` and keep the latest condition on `warehouse/door/7/state`. A retained count cannot recover the order of crossings. For a history use MQTTStore.

Start terminal 1 as described in [Start in isolation](quickstart.md#1-start-in-isolation). In terminal 2 subscribe to the mode alone so you can test the boundary between two names.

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

After `r: 1` confirms the requested delivery level, run the [mode publisher](quickstart.md#3-a-target-has-a-lifetime) in terminal 3 with the final topic level changed to `state` and a measured value. The display stays quiet. Restore `mode` and `running`. Seeing only the second message verifies the filter. Missing both could indicate a lost connection.

## 2. Negotiate delivery

A publication involves one exchange from sender to broker and a separate exchange to each reader. The sender selects the first quality of service (QoS). Each reader asks for a maximum on its subscription. Check the actual grant because the broker can lower it.

| Level | What the peers exchange |
| --- | --- |
| 0 | PUBLISH without an MQTT acknowledgement. Use for replaceable readings when another will arrive. |
| 1 | PUBLISH and PUBACK. A retry can deliver a duplicate. Give business operations their own identity. |
| 2 | PUBLISH, PUBREC, PUBREL and PUBCOMP. The protocol keeps state for this exchange. |

For each client ID the broker takes the highest matching grant and then the lower of that value and the publication level. A level 1 reader receives a level 0 sample at 0 and misses it entirely when offline.

Restart terminal 2 with `--topic 'workshop/###0' 'workshop/+/mode##1'`. MQTTCLI strips the last two hashes and digit from each argument to set its level. The first hash remains a wildcard. Confirm grants 0 and 1 in order. Let the saved copies arrive before sending `standby` at level 1 in terminal 3. Both filters match, yet the client receives one live copy at level 1. Repeat with `--qos 0` and check the header for level 0. Another ID would receive its own copy.

Packet identifiers can be reused after a connection’s exchange completes. Assign a separate event identifier to recognise the same operation across retries.

## 3. Decide what survives a disconnect

A display can wait for the next temperature, whereas an archive may need observations published during a brief outage. Stop the mode reader and keep the broker running. In terminal 2 give the archive a stable client ID and ask the broker to preserve its session.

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

Wait for the grant and press Ctrl+C. In terminal 3 run the temperature publisher from [A live message has a moment](quickstart.md#2-a-live-message-has-a-moment) twice without retention. Use `--qos 0` with `--message 20.1` first and then the original `--qos 1` with `--message 34.8`.

Restart the archive. Expect `Session present: 1` and only `34.8`. The broker queued that sample for this ID. MQTTCLI requests the subscription again after connecting, so the new grant alone cannot prove recovery. Queued work may arrive first.

A new live connection with this ID replaces the previous owner. If supervisors repeatedly displace each other, fix their identities before adjusting retries. MQTTCLI selects no local session file. Plan separately how a production consumer will preserve unfinished work at its end.

## 4. Signal an unexpected departure

A sensor can supply a **Last Will** during connection. The broker publishes it if the connection ends unexpectedly. Stop `archive-reader` and run the [workshop monitor](../../mqttcli/docs/quickstart.md#1-put-the-observer-in-place) alone in terminal 2. After its grant start this simulated sensor in terminal 3. Its own subscription keeps it connected.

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

After the sensor’s grant press Ctrl+C. MQTTCLI attempts an orderly DISCONNECT. The monitor should see no `offline` on `workshop/machine/status`. For an abrupt loss repeat the sensor command with `&` at the end of the final line and immediately save `sensor_pid=$!`.

Wait for the grant. Compare `jobs -l` with `echo "$sensor_pid"`. Only after confirming the running job is that simulated sensor, issue `kill -KILL "$sensor_pid"` in the same shell. The process cannot send DISCONNECT. Expect `offline` in terminal 2. Restart only the monitor and check that the retained status reaches a late reader.

Transport and keepalive affect detection time. A power failure and a network outage can look alike. Publish the current online state on reconnect to replace the old snapshot. Put maintenance notes on a separate topic to preserve evidence.

## 5. Confirm the subscription after reconnect

The archive’s backlog belongs to its ID. To check that association, stop the monitor, repeat the [archive reader command](#3-decide-what-survives-a-disconnect) in terminal 2, wait for the grant and disconnect it with Ctrl+C. Publish a distinct reading in terminal 3 so it cannot be confused with the previous test.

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

Reconnect the same archive and look for `26.2`. Stop it, replace only `--client-id archive-reader` with `--client-id second-reader` and reconnect. The second reader should get a grant and wait.

If the original reader missed the sample, check the broker address, initial grant, ID ownership and both QoS levels. Stop the reader and broker with Ctrl+C. Recovery across a broker restart also requires a shutdown file, covered in the [Operator’s Guide](operator-guide.md).
