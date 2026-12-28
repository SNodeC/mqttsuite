# MQTTBridge — User’s Guide

*Design topic routes across installations*

Copyright © 2026 Volker Christian · [me@vchrist.at](mailto:me@vchrist.at)

The office can see the greenhouse temperature, but Mara cannot see the office’s reply. Is the bridge broken? It may be working exactly as configured. A measurement and a reply travel in opposite directions, and each needs its own subscription.

Open [the greenhouse definition](examples/greenhouse.json) beside the diagram. Follow one message from the broker where it begins to the name it will have when it arrives. Then try the return journey.

![Build a destination name](figures/user-guide.svg)

## 1. Work out direction

Take the office example. The site’s topic list contains only `greenhouse/measurements`. Publishing a measurement on the office broker does not use this route. The office list selects `reports/#`. Neither list is an outbound permission list.

Read `relay/site/office/greenhouse/measurements` from left to right. The bridge contributes `relay/`, the sending connection adds `site/` and the receiving connection adds `office/`. The rest is the original topic. The slashes come from the prefixes themselves. Leave one out and the destination can still be valid MQTT, but it will have a different name.

A single direction can be useful for monitoring. Keep the receiving side’s subscriptions disjoint from exported traffic. Do not treat a naming convention as access control. Restrict publish and subscribe rights at brokers that support them.

## 2. Connect a workshop

Follow [Start two brokers](quickstart.md#1-start-two-brokers) in terminals 1 and 2. If the greenhouse bridge is still running, stop it in terminal 3. Keep the same brokers for a workshop example. Call port 18883 **A** and port 18884 **B**.

In terminal 3 open [bridge.json](examples/bridge.json) and start the bridge below. The workshop sends measurements from A to B. You will ask it to turn on a light by sending a command from B to A.

```bash
mqttbridge \
    --config-file "" \
    bridge \
        --definition mqttbridge/docs/examples/bridge.json \
    admin-legacy \
        --disabled=true \
    admin-tls \
        --disabled=true
```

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

Wait for the reader in terminal 4 to receive its subscription grant. Keep it running for the first command in chapter 3.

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

Terminal 4 should show `relay/b/a/commands/light` carrying `on`. The letters in the prefix changed places when you reversed the journey. The payload travelled unchanged. If a lamp expects `1` instead of `on`, use a [mapping rule](../../mqttintegrator/docs/user-guide.md#1-make-a-lookup-visible) to translate it. Stop the reader and bridge, then both brokers.

## 4. Choose a topology

Suppose a maintenance office wants a copy of the workshop temperature. You could add it as a third member of this bridge. When A sends its next reading, both B and the office will receive it. Now follow the switch request in the other direction. The office receives that too, even if its own topic list contains only maintenance reports.

A member’s subscriptions determine what comes **from** it. If the office should receive only temperatures, give it a separate logical bridge with its own selection of topics.

A hub can reduce the number of long-distance connections. It also concentrates failures. A direct pair offers simpler failure isolation. For either design draw every imported namespace and test each against every ingress filter. Include wildcard subscriptions and any transformation that changes a label.

A broker-supported bridge bit can suppress some reflection. It cannot recognize a cycle passing through a third client or a second broker pair. A growing prefix is evidence of a routing problem. Stop the affected route immediately.
