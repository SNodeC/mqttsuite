# MQTTBroker — Quickstart

*Give a late subscriber a useful answer*

Copyright © 2026 Volker Christian · [me@vchrist.at](mailto:me@vchrist.at)

MQTTBroker distributes messages between clients. A publisher sends data, called the payload, under a name called a topic. A subscriber tells the broker which topic names to match. For data that should still be available when a subscriber joins later, the publisher can ask the broker to save the latest value as a **retained message**.

A workshop display can wait for the next temperature reading, but it needs the machine’s operating mode as soon as it starts. MQTTCLI will play both the sender and the display. Leave equipment disconnected. Never retain a one-time command such as `start`. A controller that reconnects could act on it again.

Install the programs from [signed packages](../../docs/guides/packages.md) or a [source build](../../docs/guides/build-from-source.md). Check both paths with `command -v mqttbroker mqttcli`. For a package installation, select the matching source tag or commit on [MQTTSuite on GitHub](https://github.com/SNodeC/mqttsuite) and choose **Code → Download ZIP**. Extract the entire archive to keep the offline links between guides, examples and PDFs intact. If you compiled the programs, use that checkout. Start each terminal in the directory containing `mqttbroker/` and `mqttcli/`.

![A late reader tests two deliveries](figures/quickstart.svg)

## 1. Start in isolation

Start with three terminals on a private Linux host. Check `ss -ltn` for a free port 18883. If another service occupies it, change the port in a private copy of the profile and in every client command. Open [private.conf](examples/private.conf) in a text editor. It keeps one IPv4 listener on this computer and disables the other eleven in a full build. Compare the instance names with `mqttbroker --help` if a transport is missing.

In terminal 1 run the broker with that profile.

```bash
mqttbroker --config-file mqttbroker/docs/examples/private.conf
```

Leave it running after `listener started` for `in-mqtt`. In terminal 2 confirm `127.0.0.1:18883` with `ss -ltn`. The startup line can omit the address. Stop if the binding differs.

The following command spells out the same listener selection. Read it if the file is already in use. An empty filename suppresses personal settings. Each named instance represents one connection type. Here `in-mqtt local` sets the IPv4 address at which the broker accepts clients.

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

In terminal 2 use MQTTCLI as a temperature sensor. The client chooses its destination under `remote`. Disabling both socket retries and reconnects keeps this a single attempt. The session’s quality of service (QoS) sets the delivery protocol. Level 1 asks for acknowledgement. Use `pub` to send a message before starting the display.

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

`PUBACK received` confirms that the broker accepted the publication even though no display was listening. In terminal 3 start MQTTCLI as the display. The `sub` action requests a filter. The exact name `workshop/temperature` selects one topic. The final `#` in this filter includes the whole branch.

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

Look for the grant `r: 1`. A grant of 0 limits delivery to level 0. A reply of 128 means refusal. Resolve a refusal or a missing reply before sending again.

The first reading is absent. If anything arrives immediately, check for an older retained value or another publisher and start on a fresh port if necessary. Repeat the command in terminal 2. Terminal 3 now shows `workshop/temperature`, `34.8` and `Retain: false`. Its timestamp records when the client observed the message. The sensor supplied no time. Stop only the display with Ctrl+C.

## 3. A target has a lifetime

In terminal 2 send the operating mode with `--retain=true` so the broker will keep it while the display is off.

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

After `PUBACK received`, start a fresh subscription to the exact topic in terminal 3.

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

Expect `r: 1` and `running` with `Retain: true` on `workshop/machine/mode`. The saved copy can arrive before the grant. It records the last reported mode. Confirm physical motion separately.

Leave the display connected and repeat the publication with `--message standby`. The live update has `Retain: false`. Stop and restart only terminal 3. The same `standby` now arrives with `Retain: true` because the broker replaced the saved value.

## 4. Remove a snapshot

Stop terminal 3. When the machine leaves service, clear its saved mode by publishing an empty retained payload to the same topic in terminal 2.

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

Repeat the chapter 3 subscription. You should get a grant and no mode. Repeat the `running` publication to check that live delivery still works. The digit `0` can be a valid target and occupies one byte. Only a zero-length retained payload clears the copy. Silence gives the display no new instruction.

Stop the subscriber and then the broker with Ctrl+C. To repeat, start at chapter 1. This profile has no shutdown file, so even the last mode disappears.
