# MQTTIntegrator — Quickstart

*Translate the roof sensor without changing the readers*

Copyright © 2026 Volker Christian · [me@vchrist.at](mailto:me@vchrist.at)

The manufacturer supplies five short field names. Mara’s software expects descriptive names. Use MQTTBroker, MQTTCLI, MQTTIntegrator and the supplied JSON files to exercise a complete transformation without a database or model.

![One report across two topic names](figures/quickstart.svg)

## 1. Inspect the input

From the repository root open [the payload](examples/roof.json) and [mapping](examples/greenhouse.json). The field names are short, but their meaning matters. Temperature is in °C, the two moisture values are percentages and irradiance is in W/m². The mapping assumes those units. A sensor reporting Fahrenheit needs a conversion before joining this contract.

```json
{
    "east": 820,
    "rh": 82,
    "soil": 24,
    "t": 34.8,
    "west": 180
}
```

In terminal 1 run the full broker on loopback. Keep this exercise separate from actuators.

```bash
mqttbroker --config-file mqttbroker/docs/examples/private.conf
```

Use `jq empty mqttintegrator/docs/examples/greenhouse.json` to catch JSON syntax errors. It cannot verify spelling inside a template. The live test does that.

## 2. Start the translator and observer

In terminal 2 select the independent client. It makes one connection to the broker on 18883. Both administration listeners are disabled. The standalone service subscribes from the mapping tree.

```bash
mqttintegrator \
    --config-file /dev/null \
    integrator \
        --mqtt-mapping-file mqttintegrator/docs/examples/greenhouse.json \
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

In terminal 3 observe the destination. Wait for the grant. If necessary use a second reader on `vendor/#` to confirm the incoming document separately.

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

A subscriber on `greenhouse/#` sees no raw vendor topic. Keeping these namespaces separate prevents the output from matching this rule again.

## 3. Exercise both sides

In terminal 4 use `jq -c` to read the five fields from [the sensor file](examples/roof.json) and publish them as one message.

```bash
reading=$(jq -c . mqttintegrator/docs/examples/roof.json)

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
            --topic vendor/roof \
            --message "$reading"
```

Look for `greenhouse/measurements` and compare the five values below. The mapped payload must parse as JSON with numeric fields. A string such as `"82"` looks similar in a terminal and can behave differently in a comparison.

```json
{
    "humidity": 82,
    "soil_moisture": 24,
    "solar_east": 820,
    "solar_west": 180,
    "temperature": 34.8
}
```

Try the same publication on `vendor/other`. It should produce no output. Then restore the exact topic and publish the text `bad-probe`. The JSON rule cannot parse it. Send a valid reading again to distinguish a rejected sample from a stalled service. Stop the publisher, observer, mapper and broker when finished.
