# MQTTIntegrator — Quickstart

*Translate machine reports without changing the readers*

Copyright © 2026 Volker Christian · [me@vchrist.at](mailto:me@vchrist.at)

MQTTIntegrator translates messages using a file of rules called a mapping. When an MQTT client publishes data, it gives the message a name called a topic. The broker delivers it to clients that subscribed to that name. MQTTIntegrator uses one topic to receive the original message and another to publish the translation.

In the workshop a machine calls its temperature `t`. The display, archive and agent all expect `temperature`. By translating the report once you can keep the field names all three readers expect. You will use MQTTCLI in one terminal to stand in for the machine and in another to watch what the display receives.

![One report across two topic names](figures/quickstart.svg)

## 1. Inspect the input

If you installed the programs, select the matching tag or revision in the [MQTTSuite repository](https://github.com/SNodeC/mqttsuite) and choose **Code → Download ZIP**. Extract it and open each terminal in the folder containing `mqttbroker` and `mqttintegrator`. If you built from source, use your checkout.

You will need four terminals on a private host with MQTTBroker, MQTTIntegrator, MQTTCLI, jq and port 18883 free. Keep equipment disconnected. You can follow the entire translation without a database or a model.

Open [machine.json](examples/machine.json) and [workshop.json](examples/workshop.json) side by side in `mqttintegrator/docs/examples/`. Find `t` in the report below, then find `message.t` in the rule’s `mapping_template`. That expression supplies the number for `temperature`.

```json
{
    "cl": 24,
    "ld": 82,
    "pp": 180,
    "sp": 820,
    "t": 34.8
}
```

The machine already measures `t` in °C, reports load `ld` and coolant level `cl` as percentages and gives spindle power `sp` and pump power `pp` in watts. Renaming is enough here because both sides use the same units. A Fahrenheit reading would also need a conversion.

Start the full broker on loopback in terminal 1. Leave it running so the translator and both clients can connect.

```bash
mqttbroker --config-file mqttbroker/docs/examples/private.conf
```

Before loading the rule, run `jq empty mqttintegrator/docs/examples/workshop.json` in terminal 4. Silence means the JSON syntax is valid. You need a test message to catch a misspelt field.

The `connection` object in the file sets up the MQTT session. Without it the client uses a clean session and a 60-second keepalive. You will give it the broker address in the next command.

## 2. Start the translator and observer

Start MQTTIntegrator as a separate client in terminal 2. It joins the topic levels `vendor` and `machine` to form the subscription. Both web administration listeners can stay off because you are loading a file.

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

The extra logging shows the broker’s reply for `vendor/machine`. Wait for `Return codes: 0x01`, a grant of quality of service (QoS) 1. MQTTCLI displays that grant as `r: 1`. A grant of 0 limits delivery to level 0. Stop if you get no reply or a refusal (`0x80` or `r: 128`).

In terminal 3 start the display with `workshop/#` so it receives the whole workshop branch. To watch the original messages as well, run a second copy in another terminal with `vendor/#` instead.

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

Wait for both the translator and the display to receive their grants. If either is missing, verify the port and filter. Keeping the two topic branches separate excludes vendor traffic from the display and prevents the translator from reading its own output.

## 3. Exercise both sides

In terminal 4 use `jq -c` to put [the vendor report](examples/machine.json) on one line. The quotes around the variable let you send the entire object as one argument.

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

Compare the report on `workshop/measurements` in terminal 3 with the input. The number `82` should now appear under `load` instead of `ld`. Quotes around 82 would turn the number into a string and could change how a later threshold test behaves.

```json
{
    "coolant_level": 24,
    "load": 82,
    "pump_power": 180,
    "spindle_power": 820,
    "temperature": 34.8
}
```

You can also send the object directly. The display should show the same five values as it did when jq read the file.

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

Now send the same report on `vendor/other`. No rule matches that topic, so the display should stay quiet. Restore `vendor/machine` and replace `"$reading"` with `bad-probe`. This time the topic matches but the rule cannot parse the text as JSON. Again there should be no report.

Repeat the original command and look for a fresh translation to rule out a lost connection during the tests. Stop the publisher, reader and translator before stopping the broker.
