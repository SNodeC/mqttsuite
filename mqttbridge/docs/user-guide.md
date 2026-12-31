# MQTTBridge — User’s Guide

*Design topic routes across installations*

Copyright © 2026 Volker Christian · [me@vchrist.at](mailto:me@vchrist.at)

MQTTBridge selects input separately at each broker. Receiving a measurement in one direction establishes only that route. To return a reply you also need a subscription where the reply originates.

Open [the workshop definition](examples/workshop.json) alongside the diagram. Follow the name from the publishing broker through the three prefixes to the receiving subscriber.

![Build a destination name](figures/user-guide.svg)

## 1. Work out direction

The site supplies only `workshop/measurements`. Publishing that name at the office cannot use the same route. The office supplies `reports/#`. Each list selects incoming traffic for the bridge. Neither list limits the outputs a member receives.

In `relay/site/office/workshop/measurements` the group supplies `relay/`, the origin adds `site/` and the destination adds `office/`. The original topic follows unchanged. Each slash belongs to the configured prefix. Omitting one can produce a valid but different MQTT name.

For one-way monitoring keep receiving subscriptions disjoint from exported names. Enforce publish and subscribe rights at brokers that support them. Naming alone provides no access control.

Use five terminals in the top-level MQTTSuite directory on a test host with MQTTBroker, MQTTBridge and MQTTCLI. Start the private brokers in [MQTTBridge Quickstart, chapter 1](quickstart.md#1-start-two-brokers). Run the first command in terminal 1 and the second in terminal 2.

```bash
mqttbroker --config-file mqttbroker/docs/examples/private.conf
mqttbroker --config-file mqttbroker/docs/examples/central.conf
```

Keep both brokers. Stop any previous bridge in terminal 3. For this second definition call 18883 **A** and 18884 **B**.

## 2. Connect a workshop

In terminal 3 compare the prefixes in [bridge.json](examples/bridge.json). A sends measurements to B and B sends a light command to A. Use a private copy because later administration replaces the selected file even though startup leaves it intact.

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

The extra logging shows both subscription acknowledgements. Each bridge connection requests quality of service (QoS) 0. Require `Return codes: 0x00` on each. A code of `0x80` is a refusal.

In terminal 4 select the route from A to B by its ordered prefixes.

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

Each client receives its own grant. Check for `r: 1` on this reader. On `r: 128` inspect the filter and broker permissions before continuing.

The publisher will request 1, but A delivers to its bridge client at the lower level 0. The bridge republishes at 0, so B’s reader receives 0 despite its grant of 1. The machine example in the Quickstart requests 1 on both bridge connections. Compare publication levels and actual grants at every step.

## 3. Check the reverse path

Use terminal 5 to check the forward route with a temperature before testing the switch.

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

In terminal 4 verify `21.5` on `relay/a/b/telemetry/temperature`. Stop this reader with Ctrl+C and connect to A on 18883.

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

After its grant, publish the switch request to B on 18884 from terminal 5.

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

The display receives `on` on `relay/b/a/commands/light`. The prefix order reversed and the data stayed intact. Only separate feedback can confirm that a physical lamp lit. For a lamp expecting `1` use a [mapping rule](../../mqttintegrator/docs/user-guide.md#1-make-a-lookup-visible) to translate `on`.

## 4. Give a late reader a value

Keep both brokers and the bridge. Restart terminal 4 at B with `relay/a/b/#` as in chapter 2. After its grant publish a temperature from terminal 5 to A with retention enabled so late readers can recover it.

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

The current display receives `22.5` with `Retain: false`. Restart it without sending again. The saved copy has `Retain: true` and can precede the grant.

This definition enables `loop_prevention`. A special bit in the connection request identifies a bridge to MQTTBroker. It preserves the publisher’s retain flag on live messages to that client. The bridge forwards the flag to B. B stores the reading and delivers it live to an ordinary connected reader.

Keep the display running. Repeat with `--message ""` and `--retain=true`. The display receives an empty publication. Restart it and wait for its grant. No saved temperature should arrive. Confirm live delivery with the ordinary chapter 3 temperature.

Other brokers may reject the special request or interpret it differently. An ordinary subscription at A receives live messages with retention cleared. B can miss a snapshot or its removal. A renewed bridge subscription can receive A’s stored copy and forward it as retained. Check late readers at **both** sites before relying on an updated target. Stop reader, bridge and both brokers.

## 5. Choose a topology

Adding a maintenance office to this group sends it A’s temperature and B’s switch requests, even if its own list mentions only maintenance reports. For temperature alone create a separate logical bridge with its own selection.

Give the group a unique name such as `maintenance` and each member a unique `network.instance_name` within the group. Reusing `site` in another group creates distinct instances `workshop+site` and `maintenance+site`. Neither part may contain `+`. Duplicate names invalidate the file even in disabled groups. Give connections distinct client IDs at the remote broker to avoid displacing existing clients.

A hub can reduce long-distance connections but concentrates failures. A direct pair simplifies fault isolation. Compare every imported namespace with all input filters, including wildcards and transformations that rename topics.

The bridge bit can suppress some reflection. It cannot detect cycles through a third client or another broker pair. Stop the affected route immediately if prefixes grow.
