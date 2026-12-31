# MQTTBridge — Quickstart

*Carry a report to the office and send a reply*

Copyright © 2026 Volker Christian · [me@vchrist.at](mailto:me@vchrist.at)

MQTTBridge allows clients at different sites to exchange messages while each stays on its own broker. A publisher gives each message a topic name. The bridge subscribes to selected names at one broker and publishes the messages it receives to the other.

Here the workshop sends measurements to the office and the office sends a shift report back. Both brokers run on one computer. Port **18883** identifies the site and **18884** the office. The topic identifies the data within each broker.

![Two independent routes](figures/quickstart.svg)

## 1. Start two brokers

For installed binaries select the matching tag or revision in the [MQTTSuite repository](https://github.com/SNodeC/mqttsuite) and choose **Code → Download ZIP**. Extract the archive and run each terminal from the folder containing `mqttbroker` and `mqttbridge`. For a source build use that checkout.

Use five terminals, the full MQTTBroker build, MQTTBridge, MQTTCLI, jq and the supplied examples. Check that both ports are free and keep equipment disconnected.

In terminal 1 start the site broker with [private.conf](../../mqttbroker/docs/examples/private.conf).

```bash
mqttbroker --config-file mqttbroker/docs/examples/private.conf
```

Keep it running. In terminal 2 start the office broker on 18884 with [central.conf](../../mqttbroker/docs/examples/central.conf). Leave both open.

```bash
mqttbroker --config-file mqttbroker/docs/examples/central.conf
```

Open [workshop.json](examples/workshop.json) under `mqttbridge/docs/examples/`. Match each port to its `topics` list. Each client has a fixed ID, so run just one bridge. Startup reads the definition without rewriting it. Give terminal 3 a private copy so a later editor session cannot overwrite the example. Here both administration listeners stay off.

```bash
umask 077
mkdir -p ../mqtt-work
lab=$(mktemp -d ../mqtt-work/bridge.XXXXXXXX)
cp mqttbridge/docs/examples/workshop.json "$lab/lab.json"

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

For both `workshop+site` and `workshop+office` check the subscription acknowledgement (SUBACK) in terminal 3. The extra logging shows `Return codes: 0x01` for quality of service (QoS) 1. MQTTCLI reports `r: 1`. A grant of 0 limits delivery to level 0. Stop on `0x80` or `r: 128`, which indicate refusal.

## 2. Export a measurement

In terminal 4 listen at the office. The bridge adds `relay/`, the sending endpoint adds `site/` and the receiving endpoint adds `office/`. The filter ends with `#` to include all topics under that route.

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
            --topic 'relay/site/office/#'
```

Wait for the grant on 18884. In terminal 5 send one complete workshop report to 18883.

```bash
reading=$(jq -c . mqttcli/docs/examples/reading.json)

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
            --topic workshop/measurements \
            --message "$reading"
```

Look for all five numbers unchanged on `relay/site/office/workshop/measurements`. A site subscriber sees the original name. An office subscriber using only `workshop/#` misses the prefixed name.

## 3. Return a shift report

To return a shift report, stop the office reader in terminal 4 with Ctrl+C and start a site reader on 18883.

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
            --topic 'relay/office/site/#'
```

Wait for the grant. In terminal 5 send `checked` to the office broker on 18884. Its bridge client subscribes to `reports/#`.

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
            --topic reports/shift \
            --message checked
```

Expect `checked` on `relay/office/site/reports/shift`. Neither input filter matches this result again.

Return terminal 4 to the office reader from chapter 2. Wait for its grant and send the measurement again. Once it arrives, keep this reader connected. In terminal 5 publish a shift report to the **site** broker.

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
            --topic reports/shift \
            --message site-only
```

There should be no `relay/site/office/reports/shift` because the site connection selects only measurements. To check that the reader still works, set `reading=$(jq -c '.load = 81' mqttcli/docs/examples/reading.json)` in terminal 5. Repeat only the measurement’s `mqttcli` command. Expect load 81 at the office. Two successful deliveries around the absent one distinguish a selective route from a broken connection.

Stop the subscriber, bridge and both brokers with Ctrl+C. If prefixes repeat, disconnect the bridge first and check for filters accepting their own output.
