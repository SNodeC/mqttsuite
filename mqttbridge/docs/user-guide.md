# MQTTBridge — User’s Guide

*Design topic routes across installations*

Copyright © 2026 Volker Christian · [me@vchrist.at](mailto:me@vchrist.at)

MQTTBridge subscribes to messages independently at each broker. When the office receives a workshop measurement, you know the outward route works. To send a reply back, the bridge also needs a subscription at the office.

Open [the workshop definition](examples/workshop.json) beside the diagram and follow the topic from the publisher’s broker to the reader. The three prefixes tell you how it got there.

![Build a destination name](figures/user-guide.svg)

## 1. Work out direction

At the site the bridge subscribes only to `workshop/measurements`. Publishing that topic at the office has no effect on this route because the office subscription selects `reports/#`. Each list controls what the bridge takes from that broker. It places no limit on what the bridge sends there.

Read `relay/site/office/workshop/measurements` from the left. The group contributes `relay/`, the origin `site/` and the destination `office/`. The original topic follows unchanged. Include the slash in each prefix because leaving one out can give you a different but valid MQTT name.

For one-way monitoring, keep the receiving side’s subscriptions clear of the exported names. Since names alone cannot restrict access, enforce publish and subscribe rights wherever the brokers support them.

Use five terminals in the top-level MQTTSuite directory on a test host with MQTTBroker, MQTTBridge and MQTTCLI. You need the two private brokers from [chapter 1 of the MQTTBridge Quickstart](quickstart.md#1-start-two-brokers). Start the first in terminal 1 and the second in terminal 2.

```bash
mqttbroker --config-file mqttbroker/docs/examples/private.conf
mqttbroker --config-file mqttbroker/docs/examples/central.conf
```

Leave both brokers running and stop any previous bridge in terminal 3. The next definition calls the broker on 18883 **A** and the one on 18884 **B**.

## 2. Connect a workshop

In terminal 3 open [bridge.json](examples/bridge.json) and compare the prefixes for measurements going from A to B with those for a light command coming back. Start the bridge with a private copy because later administration can replace the selected file even though startup leaves it intact.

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

Both connections request quality of service (QoS) 0. The extra logging lets you check that each broker acknowledged its subscription with `Return codes: 0x00`. If either replies with `0x80`, it refused the request.

To watch measurements arrive at B, use the prefixes for the route from A to B in terminal 4.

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

This reader asks B for its own grant. Wait for `r: 1` before continuing. If you see `r: 128`, check the filter and broker permissions.

The publisher will send at level 1, but A can deliver to the bridge only at the lower level 0. The bridge therefore republishes at 0 and the reader at B receives level 0 despite its grant of 1. Compare the publication and the actual grant at each step with the Quickstart, where both bridge clients request 1.

## 3. Check the reverse path

Before trying the light switch, send a temperature from terminal 5 so you can check the delivery level on the outward route.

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

In terminal 4 look for `21.5` on `relay/a/b/telemetry/temperature`. To see the switch request, stop that reader with Ctrl+C and listen at A on 18883.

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

Once A grants the subscription, use terminal 5 to send the request to B on 18884.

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

You should see `on` on `relay/b/a/commands/light`. The two broker prefixes have traded places but the command itself is unchanged. If the lamp expects `1`, use a [mapping rule](../../mqttintegrator/docs/user-guide.md#1-make-a-lookup-visible) to translate `on`. You still need separate feedback to know whether a physical lamp lit.

## 4. Give a late reader a value

Leave the brokers and bridge running. In terminal 4 listen at B on `relay/a/b/#` as in chapter 2. After the grant, publish a temperature at A from terminal 5. This time ask the broker to retain it so a reader that connects later can recover it.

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

The display is already listening, so it receives `22.5` with `Retain: false`. Restart it without publishing again. Now you should see the saved copy with `Retain: true`, possibly before the grant.

Both brokers can keep a copy because this definition enables `loop_prevention`. A special bit in the connection request tells MQTTBroker that the client is a bridge. A therefore preserves the publisher’s retain flag on live messages to that client. The bridge passes the flag to B, which saves the reading and delivers it live to the ordinary reader.

To clear the saved reading, leave the display connected and repeat the command with `--message ""` and `--retain=true`. The display receives an empty message. Restart it and wait for its grant. You should see no saved temperature. Send the ordinary reading from chapter 3 to confirm that live delivery still works.

Other brokers may reject the special request or interpret it differently. With an ordinary subscription at A the bridge receives live messages with the retain flag cleared, so B can miss an update or a removal. If the bridge subscribes again, it can pick up A’s saved copy and forward it as retained. Check late readers at **both** sites before relying on an updated target. Then stop the reader, bridge and both brokers.

## 5. Choose a topology

If you add a maintenance office to this group, it will receive both A’s temperature and B’s switch requests even if it subscribes only to maintenance reports. To send just the temperature, define a separate logical bridge that selects it.

Give the group a unique name such as `maintenance` and each member a unique `network.instance_name` within its group. You can reuse `site` because `workshop+site` and `maintenance+site` identify different connections. Neither part may contain `+`. Duplicate names invalidate the file even in disabled groups. Give each connection a distinct client ID at the remote broker so it cannot displace another client.

A hub can save long-distance connections, but a failure there affects several routes. A direct pair makes faults easier to isolate. In either arrangement compare the names of all imported topics with every input filter, allowing for wildcards and rules that rename topics.

The bridge bit can prevent some messages from coming straight back. It cannot detect a cycle through a third client or another broker pair, so stop the affected route immediately if the prefixes keep growing.
