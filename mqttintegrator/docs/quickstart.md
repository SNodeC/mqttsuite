# MQTTIntegrator — Quickstart

*Translate machine reports without changing the readers*

Copyright © 2026 Volker Christian · [me@vchrist.at](mailto:me@vchrist.at)

MQTTIntegrator translates MQTT messages according to a file of rules called a mapping. A broker delivers messages to subscribers by topic, the name a publisher assigns to its data. MQTTIntegrator subscribes to the input topic and publishes the translated result on another.

A workshop machine reports `t` where a display, archive and agent expect `temperature`. Translate the report once and the readers can keep their existing field names. One MQTTCLI terminal will stand in for the machine and another for the display.

![One report across two topic names](figures/quickstart.svg)

## 1. Inspect the input

For installed binaries select the matching tag or revision in the [MQTTSuite repository](https://github.com/SNodeC/mqttsuite) and choose **Code → Download ZIP**. Extract the archive and run each terminal from the folder containing `mqttbroker` and `mqttintegrator`. For a source build use that checkout.

Use four terminals on a private host with MQTTBroker, MQTTIntegrator, MQTTCLI, jq and port 18883 free. Keep equipment disconnected. The translation runs without a database or model.

Open [machine.json](examples/machine.json) and [workshop.json](examples/workshop.json) side by side under `mqttintegrator/docs/examples/`. The first is the report below. In the second, `message.t` in `mapping_template` supplies the number for `temperature`.

```json
{
    "cl": 24,
    "ld": 82,
    "pp": 180,
    "sp": 820,
    "t": 34.8
}
```

Temperature `t` is already in °C. Load `ld` and coolant level `cl` are percentages. Spindle power `sp` and pump power `pp` are in watts. Renaming leaves units unchanged. A Fahrenheit reading would require a conversion too.

Start the full broker on loopback in terminal 1 and leave it running.

```bash
mqttbroker --config-file mqttbroker/docs/examples/private.conf
```

In terminal 4 check the rule file with `jq empty mqttintegrator/docs/examples/workshop.json`. Valid JSON produces no output. This checks syntax. A test publication will reveal a misspelt field. The `connection` object defines session settings. Omitting it selects a clean session and a 60-second keepalive. The next command supplies the broker address.

## 2. Start the translator and observer

In terminal 2 start the translator as a separate client. It joins the levels `vendor` and `machine` to form the input subscription. This exercise needs neither web administration listener.

```bash
mqttintegrator \
    --config-file "" \
    --log-component-level=iot.mqtt.client=5 \
    integrator \
        --mqtt-mapping-file mqttintegrator/docs/examples/workshop.json \
    in-http \
        --disabled=true \
    in-https \
        --disabled=true \
    in-mqtt \
        --disabled=false \
        remote \
            --host 127.0.0.1 \
            --port 18883
```

The extra logging shows the broker’s subscription reply. A grant of `Return codes: 0x01` for `vendor/machine` accepts quality of service (QoS) 1. MQTTCLI prints `r: 1`. A grant of 0 limits delivery to level 0. Stop on refusal (`0x80` or `r: 128`) or a missing grant.

Start the display in terminal 3. Its filter `workshop/#` includes the workshop branch. For the original message repeat this command in an additional terminal with `vendor/#` instead.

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

Check both grants before sending. If either is missing, verify port and filter. The display excludes vendor traffic. Separate names also keep this rule from reading its own output.

## 3. Exercise both sides

In terminal 4 compact [the vendor file](examples/machine.json) onto one line with `jq -c` and send the entire object as one argument.

```bash
reading=$(jq -c . mqttintegrator/docs/examples/machine.json)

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
            --topic vendor/machine \
            --message "$reading"
```

Compare terminal 3’s `workshop/measurements` with the input. In particular, `ld` becomes `load` with numeric value `82`. Quotes around the number would make it a string, which can affect later threshold checks.

```json
{
    "coolant_level": 24,
    "load": 82,
    "pump_power": 180,
    "spindle_power": 820,
    "temperature": 34.8
}
```

The same publication works with a literal object. This second copy should give you the same five values.

```bash
reading='{
    "sp": 820,
    "ld": 82,
    "cl": 24,
    "t": 34.8,
    "pp": 180
}'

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
            --topic vendor/machine \
            --message "$reading"
```

Repeat the publication on `vendor/other`. No rule matches that name. Restore `vendor/machine` and replace `"$reading"` with `bad-probe`. The rule cannot parse that text as JSON. Neither test should produce a workshop report. Send the original command again and check for a fresh result before concluding that either input was rejected. Stop the publisher, reader and translator before the broker.
