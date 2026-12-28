# MQTTBroker — Quickstart

*Give a late subscriber a useful answer*

Copyright © 2026 Volker Christian · [me@vchrist.at](mailto:me@vchrist.at)

Mara plugs in a replacement display after the greenhouse has already asked for the roof vent to open. What should the screen show while she waits for the next measurement? If the last request is still useful, the sender can ask the broker to keep a copy. MQTT calls this a **retained message**.

You will try the same late arrival twice. First, let a temperature report pass while the display is off. Then leave a vent request with the broker and reconnect the display. MQTTCLI plays both the sensor and the display, so you can watch the difference without connecting equipment.

![When a reader arrives late](figures/quickstart.svg)

## 1. Start in isolation

Open three terminals in the top-level MQTTSuite directory, the folder containing `mqttbroker/` and `mqttcli/`. Use a private test host with port 18883 free. Check `command -v mqttbroker mqttcli`. You can install both programs from [signed packages](../../docs/guides/packages.md) or [build them from source](../../docs/guides/build-from-source.md).

**Terminal 1.** Open [private.conf](examples/private.conf) in a text editor. It leaves one MQTT listener on this computer and turns off the others. The file assumes the full set of listeners. Compare the instance names with `mqttbroker --help` if your build omits a transport. Start the broker with this file.

```bash
mqttbroker --config-file mqttbroker/docs/examples/private.conf
```

Leave the broker running and look for `127.0.0.1:18883` in its log. The longer command below is an alternative way of starting the same listener. If you have already used the file, read the command to see how each line corresponds to a setting and go straight to chapter 2.

```bash
mqttbroker \
    --config-file "" \
    in-mqtt \
        local \
            --host 127.0.0.1 \
            --port 18883 \
    in-mqtts \
        --disabled=true \
    in6-mqtt \
        --disabled=true \
    in6-mqtts \
        --disabled=true \
    un-mqtt \
        --disabled=true \
    un-mqtts \
        --disabled=true \
    in-http \
        --disabled=true \
    in-https \
        --disabled=true \
    in6-http \
        --disabled=true \
    in6-https \
        --disabled=true \
    un-http \
        --disabled=true \
    un-https \
        --disabled=true
```

## 2. A live message has a moment

In terminal 2 send a non-retained sample before anyone subscribes.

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
            --topic greenhouse/temperature \
            --message 34.8
```

**Terminal 3.** Start the display by asking MQTTCLI to subscribe to the temperature topic. Look for an acknowledgement such as `r: 1`. This tells you the broker has accepted the subscription. Will the earlier reading appear?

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
            --topic 'greenhouse/#'
```

There is no earlier sample waiting for this new subscription. Repeat the command from terminal 2 once. The display should show the exact topic, payload 34.8 and `Retain: false`. The timestamp in a client log describes that observation. It is not a sensor timestamp.

Stop terminal 3 with Ctrl+C. Keep the broker running. If the subscriber received a value immediately, check for an older retained value or another publisher before continuing. Start fresh on an unused port if necessary.

## 3. A target has a lifetime

Send the following in terminal 2 while the display is offline.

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
            --topic greenhouse/vent/roof/set \
            --message 80 \
            --retain=true
```

Start a fresh subscriber in terminal 3.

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
            --topic greenhouse/vent/roof/set
```

Look for `greenhouse/vent/roof/set` and `80`. This time the broker delivers the snapshot at subscription. A fresh reader can use it as the last requested position. It says nothing about the actual angle of a physical vent.

## 4. Remove a snapshot

Stop the display in terminal 3 with Ctrl+C. Suppose Mara has taken the vent out of service. She wants a replacement display to start with no target. In terminal 2 send an empty retained payload to the same topic. The empty value tells the broker to remove its saved copy.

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
            --topic greenhouse/vent/roof/set \
            --message "" \
            --retain=true
```

In terminal 3 run the vent subscriber from chapter 3 again. The broker should acknowledge the subscription and the display should remain quiet. To check that the connection still works, repeat the `80` publication from chapter 3 in terminal 2 while the display is listening. Look for a fresh delivery.

A payload of `0` is a perfectly meaningful target. An empty retained publication clears a snapshot. Silence provides no new instruction. Keep these cases separate in any display or rule. Stop clients before the broker. Without a session file this exercise has no durable broker state.
