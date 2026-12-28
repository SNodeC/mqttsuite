# MQTTBroker — Quickstart

*Give a late subscriber a useful answer*

Copyright © 2026 Volker Christian · [me@vchrist.at](mailto:me@vchrist.at)

Mara’s replacement display comes online after the vent request. Will it have to wait for tomorrow’s first measurement? Try one event and one snapshot. You need a full MQTTBroker build, MQTTCLI, three terminals and the repository examples.

![When a reader arrives late](figures/quickstart.svg)

## 1. Start in isolation

Work from the repository root in every shell. Use a private test host with port 18883 free. Check `command -v mqttbroker mqttcli` and compare the compiled listeners with the configuration. Use the signed broker and CLI packages or the suite build. The examples require no sign-in, equipment or database.

```bash
mqttbroker --config-file mqttbroker/docs/examples/private.conf
```

Leave terminal 1 open. Inspect the listener log. The equivalent native command below shows why the configuration is longer than a local client address. Use one launch method only.

```bash
mqttbroker \
    --config-file /dev/null \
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
            --topic greenhouse/temperature \
            --message 34.8
```

Now start terminal 3. Wait for a grant such as `r: 1`.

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
            --topic 'greenhouse/#'
```

There is no earlier sample waiting for this new subscription. Repeat the command from terminal 2 once. The display should show the exact topic, payload 34.8 and `Retain: false`. The timestamp in a client log describes that observation. It is not a sensor timestamp.

Stop terminal 3 with Ctrl+C. Keep the broker running. If the subscriber received a value immediately, check for an older retained value or another publisher before continuing. Start fresh on an unused port if necessary.

## 3. A target has a lifetime

Send the following in terminal 2 while the display is offline.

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
            --topic greenhouse/vent/roof/set \
            --message 80 \
            --retain=true
```

Start a fresh subscriber in terminal 3.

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
            --topic greenhouse/vent/roof/set
```

Look for `greenhouse/vent/roof/set` and `80`. This time the broker delivers the snapshot at subscription. A fresh reader can use it as the last requested position. It says nothing about the actual angle of a physical vent.

## 4. Remove a snapshot

Stop the subscriber. Publish an empty retained payload to the same concrete topic.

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
            --topic greenhouse/vent/roof/set \
            --message "" \
            --retain=true
```

Restart the subscriber from the previous page. The grant should arrive without the old target. To distinguish an idle link from an empty retained tree, send the 80 command once more with the subscriber connected. Observe the live delivery.

A payload of `0` is a perfectly meaningful target. An empty retained publication clears a snapshot. Silence provides no new instruction. Keep these cases separate in any display or rule. Stop clients before the broker. Without a session file this exercise has no durable broker state.
