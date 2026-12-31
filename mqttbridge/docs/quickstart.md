# MQTTBridge — Quickstart

*Carry a report to the office and send a reply*

Copyright © 2026 Volker Christian · [me@vchrist.at](mailto:me@vchrist.at)

MQTTBridge carries messages between MQTT brokers so that applications at each site can keep using their local broker. When an application publishes a message, it gives it a name called a topic. The bridge subscribes to selected topics at one broker and publishes the messages it receives at the other.

You will send a measurement from a workshop to an office and return a shift report. Both brokers run on your computer, so the port tells you which one you are using. The site listens on **18883** and the office on **18884**. Within each broker the topic tells you what the message contains.

![Two independent routes](figures/quickstart.svg)

## 1. Start two brokers

If you installed the programs, select the matching tag or revision in the [MQTTSuite repository](https://github.com/SNodeC/mqttsuite) and choose **Code → Download ZIP**. Extract the archive and open each terminal in the folder containing `mqttbroker` and `mqttbridge`. For a source build, work from that checkout.

You will use five terminals to run the full MQTTBroker build, MQTTBridge, MQTTCLI and jq with the supplied examples. Make sure both ports are free and keep equipment disconnected.

Start the workshop broker in terminal 1. The settings in [private.conf](../../mqttbroker/docs/examples/private.conf) put it on 18883.

```bash
mqttbroker --config-file mqttbroker/docs/examples/private.conf
```

Leave it running and start the office broker in terminal 2. With [central.conf](../../mqttbroker/docs/examples/central.conf) it listens on 18884, so both brokers can stay open.

```bash
mqttbroker --config-file mqttbroker/docs/examples/central.conf
```

To see which messages the bridge takes from each broker, open [workshop.json](examples/workshop.json) in `mqttbridge/docs/examples/` and compare the `topics` lists for the two ports. Run only one bridge because each client has a fixed ID.

In terminal 3 start it with a private copy. Startup only reads the file and both administration listeners stay off here. Using a copy protects the example if you later change the definition in the editor.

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

In terminal 3 look for a subscription acknowledgement (SUBACK) from each broker. The extra logging should show `Return codes: 0x01` for both `workshop+site` and `workshop+office`. That grants quality of service (QoS) 1. MQTTCLI shows the same grant as `r: 1`. A grant of 0 limits delivery to level 0. Stop on `0x80` or `r: 128` because the broker refused the subscription.

## 2. Export a measurement

To catch the measurement at the office, you need to allow for the prefixes the bridge adds. The name starts with `relay/` for the bridge, then `site/` for the sender and `office/` for the receiver. In terminal 4 use `#` to listen for every topic under that route.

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

Once the office broker on 18884 grants the subscription, use terminal 5 to send a complete report to the site on 18883.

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

In terminal 4 you should see all five numbers unchanged on `relay/site/office/workshop/measurements`. A reader at the site still sees the original name. At the office a reader listening only to `workshop/#` would miss the message because the name now starts with `relay/`.

## 3. Return a shift report

The report will travel in the opposite direction. Stop the office reader with Ctrl+C in terminal 4 and listen at the site on 18883. In the filter, `office/` now comes before `site/`.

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

After the grant, use terminal 5 to send `checked` to the office broker on 18884. The bridge picks it up there because `reports/shift` matches `reports/#`.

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

Look for `checked` on `relay/office/site/reports/shift`. The new name matches neither input filter, so the message stops here.

Now send a report from the **site** to see whether it stays there. First restart the office reader from chapter 2 in terminal 4. Wait for its grant and send the measurement again. Once you see it, keep that reader connected and publish the report from terminal 5.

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

You should see nothing on `relay/site/office/reports/shift` because the bridge takes only measurements from the site. To check the connection, set `reading=$(jq -c '.load = 81' mqttcli/docs/examples/reading.json)` in terminal 5 and repeat only the measurement’s `mqttcli` command. If load 81 arrives, the office received measurements both before and after the report that stayed on site.

Stop the reader, bridge and both brokers with Ctrl+C. If any prefix repeats, disconnect the bridge first and check whether a filter accepts its own output.
