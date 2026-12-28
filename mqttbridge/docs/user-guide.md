# MQTTBridge — User’s Guide

*Design topic routes across installations*

Copyright © 2026 Volker Christian · [me@vchrist.at](mailto:me@vchrist.at)

A subscription controls entry into a bridge. A prefix controls where the publication lands. Work through each direction on paper before starting clients. A design that is safe with two members can change when a third is added.

![Build a destination name](figures/user-guide.svg)

## 1. Work out direction

Take the office example. The site’s topic list contains only `greenhouse/measurements`. Publishing a measurement on the office broker does not use this route. The office list selects `reports/#`. Neither list is an outbound permission list.

Prefixes are literal strings. Concatenate bridge prefix, origin prefix, destination prefix and the incoming topic. Include the separators you need. Omitting a slash can produce a valid but unintended topic. No expression strips the sensor’s original levels.

A single direction can be useful for monitoring. Keep the receiving side’s subscriptions disjoint from exported traffic. Do not treat a naming convention as access control. Restrict publish and subscribe rights at brokers that support them.

## 2. Connect a workshop

Use [bridge.json](examples/bridge.json) with the two Quickstart brokers and stop the greenhouse bridge. The workshop publishes telemetry at A and receives commands from B.

```bash
mqttbridge \
    --config-file /dev/null \
    bridge \
        --definition mqttbridge/docs/examples/bridge.json \
    admin-legacy \
        --disabled=true \
    admin-tls \
        --disabled=true
```

Start a reader at B.

```bash
mqttcli \
    --config-file /dev/null \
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

Send the temperature from terminal 5 on the following page. Verify the destination prefix before connecting an actual data consumer.

## 3. Check the reverse path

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
            --topic telemetry/temperature \
            --message 21.5
```

Expect `relay/a/b/telemetry/temperature` at B. For the reverse test stop the observer and start this command at A.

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
            --topic 'relay/b/a/#'
```

Publish on B in a separate terminal.

```bash
mqttcli \
    --config-file /dev/null \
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

Expect `relay/b/a/commands/light` at A. The payload is still `on`. Use an integrator if the destination needs a different payload.

## 4. Choose a topology

With three connected members one accepted input can produce two outbound publications. The third member receives the message even if its own ingress filters describe unrelated data. Use separate logical bridges for different recipient sets. Avoid creating a redundant route between two sites without deliberate duplicate handling.

A hub can reduce the number of long-distance connections. It also concentrates failures. A direct pair offers simpler failure isolation. For either design draw every imported namespace and test each against every ingress filter. Include wildcard subscriptions and any transformation that changes a label.

A broker-supported bridge bit can suppress some reflection. It cannot recognize a cycle passing through a third client or a second broker pair. A growing prefix is evidence of a routing problem. Stop the affected route immediately.
