# MQTTBridge — Quickstart

*Carry a report to the office and send a reply*

Copyright © 2026 Volker Christian · [me@vchrist.at](mailto:me@vchrist.at)

The office needs Mara’s measurements, but a reader in the office should not have to connect to the greenhouse broker. Each site already has a broker of its own. You will connect the two, send one report to the office and return a note from the next shift.

With both sites on one computer, the clearest way to tell them apart is the port number. Write **site · 18883** and **office · 18884** beside your terminals. The port tells you which broker you are talking to. The topic tells you what you are sending or listening for.

![Two independent routes](figures/quickstart.svg)

## 1. Start two brokers

Open five terminals in the top-level MQTTSuite folder. You need the full MQTTBroker build, MQTTBridge, MQTTCLI, jq and the supplied example files. Check that both ports are free and keep the exercise separate from equipment.

**Terminal 1.** Start the site broker using [private.conf](../../mqttbroker/docs/examples/private.conf). Leave it running.

```bash
mqttbroker --config-file mqttbroker/docs/examples/private.conf
```

**Terminal 2.** Start the office broker using [central.conf](../../mqttbroker/docs/examples/central.conf). It listens on 18884. Leave this terminal open too.

```bash
mqttbroker --config-file mqttbroker/docs/examples/central.conf
```

**Terminal 3.** Open [greenhouse.json](examples/greenhouse.json) from `mqttbridge/docs/examples/` in an editor. Find the two ports and compare the `topics` entries beside each connection. This file gives each client a fixed ID, so run just one copy of the bridge. You can leave web administration off for this exercise.

```bash
mqttbridge \
    --config-file "" \
    bridge \
        --definition mqttbridge/docs/examples/greenhouse.json \
    admin-legacy \
        --disabled=true \
    admin-tls \
        --disabled=true
```

Look for the two connection names `garden+site` and `garden+office`. Wait for both subscriptions. A broker restart can interrupt delivery even when the bridge itself stays up.

## 2. Export a measurement

**Terminal 4.** Listen at the office. The filter starts with `relay/site/office/` because the bridge adds the route to the front of the topic. That makes it possible to tell where a report came from.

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

**Terminal 5.** Once terminal 4 shows that the office broker accepted the subscription, publish the morning report to the site. Check the port in this command. You are sending to 18883 and listening on 18884.

```bash
reading=$(jq -c . mqttcli/docs/examples/morning.json)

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
            --topic greenhouse/measurements \
            --message "$reading"
```

Expect the topic `relay/site/office/greenhouse/measurements`. The payload still has five numbers. A subscriber to just `greenhouse/#` at the office misses this name. A subscriber on the site sees the original name.

## 3. Return a shift report

The office has received the measurements and wants to tell Mara that the shift has checked them. Reverse the roles of the two brokers. In terminal 4 stop the reader with Ctrl+C. Start the next reader on port 18883 so Mara can see what comes back to the site.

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

Wait for the new subscription in terminal 4. In terminal 5 send `checked` to the office broker on 18884. The bridge listens for `reports/#` there, so it should carry this note back to the site.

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

Look for `relay/office/site/reports/shift` with `checked`. No rule consumes this result again. As a negative test publish the same report to the site. It should not be exported, because the site client subscribes only to measurements.

Stop the subscriber, bridge and both brokers. If you see repeated prefixes, disconnect the bridge first and check for broad filters before testing again.
