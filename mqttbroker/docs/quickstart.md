# MQTTBroker — Quickstart

*Give a late subscriber a useful answer*

[Guide collection](README.md) · [Install MQTTBroker](../README.md#installation) · [Examples](examples/) · [Next · User’s Guide](user-guide.md)

Copyright © 2026 Volker Christian · [me@vchrist.at](mailto:me@vchrist.at)

Mara plugs in a replacement display after the greenhouse has already asked for the roof vent to open. What should the screen show while she waits for the next measurement? If the last request is still useful, the sender can ask the broker to keep a copy. MQTT calls this a **retained message**.

You will try the same late arrival twice. First, let a temperature report pass while the display is off. Then leave a vent request with the broker and reconnect the display. MQTTCLI plays both the sensor and the display, so you can watch the difference without connecting equipment.

The broker and client come from the same suite. Use `command -v mqttbroker mqttcli` to check what each shell will run. For a package installation, open [MQTTSuite on GitHub](https://github.com/SNodeC/mqttsuite), select the tag or commit that matches the package source, then choose **Code → Download ZIP**. Extract the whole tree so relative links between books, examples and PDFs work offline. For a source build, use the checkout you built. In each terminal start in the directory containing `mqttbroker/` and `mqttcli/`.

**Predict before you start.** Which of the two publications can a replacement display see after the sender disconnects?

## 1. Start in isolation

Open three terminals in the top-level MQTTSuite directory on a private host. Use `ss -ltn` on Linux to check that port 18883 is free. If it is occupied, choose a free port in a private copy of the profile and in every client command. The two programs are available as [signed packages](../../docs/guides/packages.md) or from a [source build](../../docs/guides/build-from-source.md).

**Terminal 1.** Open [private.conf](examples/private.conf) in a text editor. It leaves one MQTT listener on this computer and turns off the others. The file assumes the full set of listeners. Compare the instance names with `mqttbroker --help` if your build omits a transport. Start the broker with this file.

```bash
mqttbroker --config-file mqttbroker/docs/examples/private.conf
```

Look for `listener started` for `in-mqtt`. Leave terminal 1 running. In terminal 2 use `ss -ltn` and confirm `127.0.0.1:18883`. Stop if you see a different binding. The ordinary startup message does not need to include the address.

Send the first reading in terminal 2. The [expanded profile](#5-expanded-profile) is optional.

## 2. A live message has a moment

In terminal 2 become the sensor. On a client, `remote` chooses the broker and `socket` controls retries. For a one-time publication we disable retries and reconnects. The `session` section sets the default quality of service (QoS). Here level 1 asks the broker to acknowledge the publication. The `pub` action names the topic and message.

Send this ordinary reading while nobody is listening. Expect `PUBACK received` in terminal 2. That acknowledgement tells you the broker accepted the message even if there were no displays to receive it.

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
            --topic greenhouse/temperature \
            --message 34.8
```

**Terminal 3.** Start the display. The `sub` action asks for a filter. The exact filter `greenhouse/temperature` would match just one topic. The final `#` in `greenhouse/#` includes the whole subtree. This reader requests level 1. Look for `r: 1` or a lower grant of 0. If you see 128 the broker refused the subscription. Resolve that before publishing again. Will the earlier reading appear?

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
            --retry=false \
            --reconnect=false \
        session \
            --qos 1 \
        pub \
            --topic greenhouse/vent/roof/set \
            --message 80 \
            --retain=true
```

Wait for `PUBACK received` in terminal 2. Start a fresh subscriber in terminal 3.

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

Look for `greenhouse/vent/roof/set` and `80` with `Retain: true`. A snapshot can appear before the grant. This time the broker delivers the snapshot at subscription. A fresh reader can use it as the last requested position. It says nothing about the actual angle of a physical vent.

**From the late reader.** These fields came from the local run. Times, packet IDs and wrapping vary. A live subscriber can receive the same number with the retain flag clear.

```text
MQTT Publish ┬ greenhouse/vent/roof/set │ QoS: 1 │ Retain: true
             └ 80
```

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
            --retry=false \
            --reconnect=false \
        session \
            --qos 1 \
        pub \
            --topic greenhouse/vent/roof/set \
            --message "" \
            --retain=true
```

In terminal 3 run the vent subscriber from chapter 3 again. The broker should acknowledge the subscription and the display should remain quiet. To check that the connection still works, repeat the `80` publication from chapter 3 in terminal 2 while the display is listening. Look for a fresh delivery.

A payload of `0` is a perfectly meaningful target. An empty retained publication clears a snapshot. Silence provides no new instruction. Keep these cases separate in any display or rule. Stop terminal 3 and then terminal 1 with Ctrl+C. Start again at chapter 1 to repeat the test. This profile does not select a shutdown file, so even the final retained target is gone.

## 5. Expanded profile

Only use this alternative after stopping the first broker. Compare the instance names with `mqttbroker --help` and omit options for absent instances. Confirm the same single loopback listener before sending.

The longer command below is an alternative to the file. The empty configuration filename suppresses personal settings. A named *instance* selects one connection type. Here `in-mqtt` selects IPv4 and its `local` section sets the listening address. If you already used the file, read the equivalent settings and go straight to chapter 2.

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
