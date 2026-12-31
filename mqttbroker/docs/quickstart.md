# MQTTBroker — Quickstart

*Give a late subscriber a useful answer*

Copyright © 2026 Volker Christian · [me@vchrist.at](mailto:me@vchrist.at)

MQTTBroker passes messages from one client to another. The client sending the data is the publisher. It puts the data, or payload, on a named topic. A subscriber tells the broker which topic names it wants to hear from. Usually it starts with the next message. If the publisher asks the broker to save the latest value, a new subscriber can also receive that **retained message**.

In the workshop a display can wait for the next temperature reading. It needs the machine’s operating mode as soon as you switch it on, even if the mode last changed hours ago. You will use MQTTCLI for both the machine and the display. Keep equipment disconnected. Never retain a one-time command such as `start` because a controller could execute it again on reconnect.

Install MQTTBroker and MQTTCLI from [signed packages](../../docs/guides/packages.md) or a [source build](../../docs/guides/build-from-source.md) and check their paths with `command -v mqttbroker mqttcli`. If you installed packages, open [MQTTSuite on GitHub](https://github.com/SNodeC/mqttsuite) at the matching tag or commit and choose **Code → Download ZIP**. Extract the entire archive so the offline links between guides, examples and PDFs work. For a source build use your checkout. Start each terminal in the directory containing `mqttbroker/` and `mqttcli/`.

![A late reader tests two deliveries](figures/quickstart.svg)

## 1. Start in isolation

Open three terminals on a private Linux host. The exercise uses port 18883, so check with `ss -ltn` that it is free. If another service is using it, choose a free port in a private copy of [private.conf](examples/private.conf) and use that port in every client command.

Open the profile in a text editor. It keeps one IPv4 listener on this computer and disables the other eleven in a full build. If your build lacks a transport, compare the instance names with `mqttbroker --help`.

Start MQTTBroker in terminal 1 and leave it running so the other two terminals can connect to it.

```bash
mqttbroker --config-file mqttbroker/docs/examples/private.conf
```

When `in-mqtt` reports `listener started`, use `ss -ltn` in terminal 2 to verify `127.0.0.1:18883`. The startup message can omit the address. Stop if the broker is listening elsewhere.

**The following command is optional.** If the broker is running with the profile, go straight to chapter 2.

To select the same listener from the command line instead, pass an empty filename to suppress personal settings. Each named instance represents one connection type. Under `in-mqtt local` you set the IPv4 address where the broker accepts clients.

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

MQTTCLI now plays the temperature sensor in terminal 2. Under `remote` you tell it where the broker is. With retries and reconnects switched off, it makes exactly one attempt. The session’s quality of service (QoS) determines how MQTT delivers the message. With `--qos 1` the broker confirms that it has accepted the message. Use `pub` to send the reading before you start the display.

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
            --topic workshop/temperature \
            --message 34.8
```

The sensor reports `PUBACK received` even though no display was listening. The broker accepted the reading. Now start MQTTCLI as the display in terminal 3. With `sub` you supply a filter for the topics you want. The exact name `workshop/temperature` would select just the temperature. The final `#` below includes the whole workshop branch.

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
            --topic 'workshop/#'
```

Wait for `r: 1`, which means the broker granted level 1. A grant of 0 limits delivery to level 0 and 128 means the broker refused the subscription. Resolve a refusal or a missing reply before publishing again.

The display missed the first reading. If a value appears immediately, check for another publisher or an older retained message and use a fresh port if necessary.

Repeat the sensor command in terminal 2. This time terminal 3 should show `workshop/temperature`, `34.8` and `Retain: false`. The timestamp tells you when MQTTCLI saw the reading because the sensor supplied no time. Press Ctrl+C in terminal 3 to stop just the display.

<a id="3-a-target-has-a-lifetime"></a>

## 3. The last mode is remembered

With the display off again, send the operating mode from terminal 2. Adding `--retain=true` asks the broker to remember this value for the next subscriber.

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
            --topic workshop/machine/mode \
            --message running \
            --retain=true
```

Wait for `PUBACK received` so you know the broker has the mode. Then start the display in terminal 3, subscribing to that topic alone.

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
            --topic workshop/machine/mode
```

You should see both `r: 1` and `running` on `workshop/machine/mode`. The saved copy carries `Retain: true` and may arrive before the grant. It tells you the last mode reported by the machine. You need independent feedback to confirm motion.

Keep the display connected and publish again with `--message standby`. The display sees `Retain: false` because it received the update live. Stop and restart only the display in terminal 3. Now `standby` arrives with `Retain: true` because the broker replaced its saved copy of `running`.

## 4. Remove a snapshot

When you take a machine out of service, its last mode can mislead a new reader. Stop the display in terminal 3 and clear that value from terminal 2 by publishing an empty retained payload on the same topic.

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
            --topic workshop/machine/mode \
            --message "" \
            --retain=true
```

Repeat the subscription from chapter 3. The broker grants it without sending a mode. Publish `running` again to confirm that the display still receives live updates.

The digit `0` can be a valid target and takes one byte. Only a retained payload of zero length clears the saved copy. A display that receives nothing has no new instruction.

Stop the subscriber and then the broker with Ctrl+C. This profile uses no shutdown file, so even the last mode disappears. To repeat the exercise, start at chapter 1.
