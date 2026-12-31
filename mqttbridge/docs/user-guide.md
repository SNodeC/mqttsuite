# MQTTBridge — User’s Guide

*Design topic routes across installations*

[Guide collection](README.md) · [Install MQTTBridge](../README.md#installation) · [Examples](examples/) · [Next · Operator’s Guide](operator-guide.md)

Copyright © 2026 Volker Christian · [me@vchrist.at](mailto:me@vchrist.at)

The office can see the greenhouse temperature, but Mara cannot see the office’s reply. Is the bridge broken? It may be working exactly as configured. A measurement and a reply travel in opposite directions, and each needs its own subscription.

Open [the greenhouse definition](examples/greenhouse.json) beside the diagram. Follow one message from the broker where it begins to the name it will have when it arrives. Then try the return journey.

**Predict before you start.** Which part of the destination name comes from the source filter?

## 1. Work out direction

Take the office example. The site’s topic list contains only `greenhouse/measurements`. Publishing a measurement on the office broker does not use this route. The office list selects `reports/#`. Neither list is an outbound permission list.

Read `relay/site/office/greenhouse/measurements` from left to right. The bridge contributes `relay/`, the sending connection adds `site/` and the receiving connection adds `office/`. The rest is the original topic. The slashes come from the prefixes themselves. Leave one out and the destination can still be valid MQTT, but it will have a different name.

A single direction can be useful for monitoring. Keep the receiving side’s subscriptions disjoint from exported traffic. Do not treat a naming convention as access control. Restrict publish and subscribe rights at brokers that support them.

Open five terminals in the top-level MQTTSuite directory on a test computer with MQTTBroker, MQTTBridge and MQTTCLI installed. Start the private brokers from [MQTTBridge Quickstart, chapter 1](quickstart.md#1-start-two-brokers). Run the first command in terminal 1 and the second in terminal 2.

```bash
mqttbroker --config-file mqttbroker/docs/examples/private.conf
mqttbroker --config-file mqttbroker/docs/examples/central.conf
```

Leave each broker running. If the greenhouse bridge is still running, stop it in terminal 3. Keep the same brokers for a workshop example. Call port 18883 **A** and port 18884 **B**.

## 2. Connect a workshop

In terminal 3 open [bridge.json](examples/bridge.json) and compare the prefixes at A and B. Use the private copy below. Reading the definition leaves the file alone. Administration changes replace the selected file. The workshop sends measurements from A to B. You will ask it to turn on a light by sending a command from B to A.

```bash
umask 077
mkdir -p ../mqtt-work
lab=$(mktemp -d ../mqtt-work/bridge.XXXXXXXX)
cp mqttbridge/docs/examples/bridge.json "$lab/lab.json"

mqttbridge \
    --config-file "" \
    --log-component-level=iot.mqtt.client=5 \
    bridge \
        --definition "$lab/lab.json" \
    admin-legacy \
        --disabled=true \
    admin-tls \
        --disabled=true
```

The extra logging lets you see the broker’s answer. Both subscriptions in this exercise request quality of service (QoS) 0. Watch for `Return codes: 0x00` on each bridge connection. A code of `0x80` means the broker refused the request. In MQTTCLI look for `r: 1` when you request QoS 1. The value 128 means refusal.

In terminal 4 start a reader at B. Look at the filter and check that the first two connection names are in the order you expect.

```bash
mqttcli \
    --config-file "" \
    in-mqtt \
        --disabled=false \
        remote \
            --host 127.0.0.1 \
            --port 18884 \
        session \
            --qos 1 \
        sub \
            --topic 'relay/a/b/#'
```

Wait for terminal 4’s subscription grant, the broker’s reply accepting a filter at a particular QoS. The broker replies separately to each client. For a refusal check the filter spelling and access policy.

Predict what will reach B. The publisher asks for QoS 1, but A’s bridge subscription in `bridge.json` requests 0. A delivers at the lower level, 0. The bridge republishes at 0. Even a reader requesting 1 at B gets this message at 0. In the greenhouse example both bridge clients request 1. Compare the grants as well as the publication settings when deciding what a link can deliver.

## 3. Check the reverse path

**Terminal 5.** Start by sending a temperature from A. If this succeeds, you know the link to the workshop is up before you test the light switch in the other direction.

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
            --topic telemetry/temperature \
            --message 21.5
```

In terminal 4 look for `relay/a/b/telemetry/temperature` with the value `21.5`. Stop this reader with Ctrl+C. Start the new reader below in the same terminal. This time it connects to A on 18883.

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
            --topic 'relay/b/a/#'
```

**Terminal 5.** When terminal 4 has its grant, send the switch request to B on 18884.

```bash
mqttcli \
    --config-file "" \
    in-mqtt \
        --disabled=false \
        remote \
            --host 127.0.0.1 \
            --port 18884 \
        socket \
            --reconnect=false \
        session \
            --qos 1 \
        pub \
            --topic commands/light \
            --message on
```

Terminal 4 should show `relay/b/a/commands/light` carrying `on`. The letters in the prefix changed places when you reversed the journey. The payload travelled unchanged. This confirms delivery to the reader. A physical lamp would need an independent state report before Mara could tell whether it actually lit up. If a lamp expects `1` instead of `on`, use a [mapping rule](../../mqttintegrator/docs/user-guide.md#1-make-a-lookup-visible) to translate it.

## 4. Give a late reader a value

Leave the two brokers and bridge running. Imagine a replacement display at B. It starts after the workshop sent the last temperature. Can B still supply that reading?

Stop the reader in terminal 4. Restart the office reader from chapter 2 on port 18884 with the filter `relay/a/b/#`. Wait for its grant. In terminal 5 publish a new temperature to A and ask the broker to retain it.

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
            --topic telemetry/temperature \
            --message 22.5 \
            --retain=true
```

Look for `22.5` with `Retain: false` on the existing display. This was a live delivery. Stop that reader and run it again without sending anything. The new reader should see `22.5` with `Retain: true`. The saved copy can arrive before the grant.

How did B get a saved copy? The example enables `loop_prevention`. That asks each broker to recognise a bridge client through a special bit in its connection request. MQTTBroker preserves the sender’s retain flag on live messages delivered to that client. The bridge passes the flag on to B. B stores the reading and delivers it to its ordinary, already connected reader as live traffic.

Try clearing it. Keep the display on. In terminal 5 repeat the command with `--message ""` and keep `--retain=true`. The display should receive an empty message. Restart it and wait for its grant. This time there should be no saved temperature. Send the ordinary temperature from chapter 3 to confirm the reader still works.

Other brokers may decline the bridge request or treat it differently. With an ordinary subscription at A, the bridge receives a live reading with the retain flag cleared. B can miss the snapshot or its removal. When the bridge subscribes again, it can receive A’s stored copy and forward it as retained. Always check late readers at **both** sites before relying on an updated target. Stop the reader, bridge and both brokers.

## 5. Choose a topology

Suppose a maintenance office wants a copy of the workshop temperature. You could add it as a third member of this bridge. When A sends its next reading, both B and the office will receive it. Now follow the switch request in the other direction. The office receives that too, even if its own topic list contains only maintenance reports.

A member’s subscriptions determine what comes **from** it. If the office should receive only temperatures, give it a separate logical bridge with its own selection of topics.

Give that second bridge its own name, for example `maintenance`. Names must be unique across the file. Within each bridge, give every connection a unique `network.instance_name`. Reusing `site` under different bridges is fine because `garden+site` and `maintenance+site` identify distinct clients. Neither part can contain `+`. Repeating a name even in a disabled group rejects the definition. Separate client IDs also matter at the remote broker. Reusing one there can disconnect another client.

A hub can reduce the number of long-distance connections. It also concentrates failures. A direct pair offers simpler failure isolation. For either design draw every imported namespace and test each against every ingress filter. Include wildcard subscriptions and any transformation that changes a label.

A broker-supported bridge bit can suppress some reflection. It cannot recognize a cycle passing through a third client or a second broker pair. A growing prefix is evidence of a routing problem. Stop the affected route immediately.
