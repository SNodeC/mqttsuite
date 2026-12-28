# MQTTBridge — Quickstart

*Carry a report to the office and send a reply*

Copyright © 2026 Volker Christian · [me@vchrist.at](mailto:me@vchrist.at)

Simulate a greenhouse and a central installation on one machine. Use MQTTBroker, MQTTBridge and MQTTCLI. Watch the broker port as carefully as the topic. The office and site can use the same names without sharing subscriptions.

![Two independent routes](figures/quickstart.svg)

## 1. Start two brokers

Check that 18883 and 18884 are free. Use the full listener build. In separate shells at the repository root run these commands. The first is the site. The second is the office.

```bash
mqttbroker --config-file mqttbroker/docs/examples/private.conf
```

```bash
mqttbroker --config-file mqttbroker/docs/examples/central.conf
```

Inspect [the definition](examples/greenhouse.json). It assigns fixed MQTT client IDs to the two connections. Run a single bridge process for this exercise. In terminal 3 start it without web administration.

```bash
mqttbridge \
    --config-file /dev/null \
    bridge \
        --definition mqttbridge/docs/examples/greenhouse.json \
    admin-legacy \
        --disabled=true \
    admin-tls \
        --disabled=true
```

Look for the two connection names `garden+site` and `garden+office`. Wait for both subscriptions. A broker restart can interrupt delivery even when the bridge itself stays up.

## 2. Export a measurement

In terminal 4 observe the office side.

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
            --topic 'relay/site/office/#'
```

Wait for the grant. In terminal 5 send one complete synthetic reading to the site.

```bash
reading=$(jq -c . mqttcli/docs/examples/morning.json)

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
            --topic greenhouse/measurements \
            --message "$reading"
```

Expect the topic `relay/site/office/greenhouse/measurements`. The payload still has five numbers. A subscriber to just `greenhouse/#` at the office misses this name. A subscriber on the site sees the original name.

## 3. Return a shift report

Stop the terminal 4 reader and reconnect it to the site with a reverse filter.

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
            --topic 'relay/office/site/#'
```

Use terminal 5 to send a message through the office connection.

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
            --topic reports/shift \
            --message checked
```

Look for `relay/office/site/reports/shift` with `checked`. No rule consumes this result again. As a negative test publish the same report to the site. It should not be exported, because the site client subscribes only to measurements.

Stop the subscriber, bridge and both brokers. If you see repeated prefixes, disconnect the bridge first and check for broad filters before testing again.
