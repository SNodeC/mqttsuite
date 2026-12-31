# MQTTIntegrator — Quickstart

*Translate the roof sensor without changing the readers*

[Guide collection](README.md) · [Install MQTTIntegrator](../README.md#installation) · [Examples](examples/) · [Next · User’s Guide](user-guide.md)

Copyright © 2026 Volker Christian · [me@vchrist.at](mailto:me@vchrist.at)

Mara replaces the sensor on the roof. Her display expects a field named `temperature`, but the new instrument sends `t`. The numbers are right and the screen is blank. How can she keep the display, the archive and the greenhouse agent working without changing all three?

You will use MQTTCLI to imitate the new instrument. MQTTIntegrator will read its five measurements and publish them under the names the other programs expect. A second MQTTCLI window will show you exactly what they would receive.

**Predict before you start.** Can a raw message be visible even when the mapped stream stays silent?

## 1. Inspect the input

If you installed binaries, open the [MQTTSuite repository](https://github.com/SNodeC/mqttsuite), select the tag or revision matching your installation and choose **Code → Download ZIP**. Extract it and open the folder containing both `mqttbroker` and `mqttintegrator`. Run the commands from that folder.

Open four terminals in the top-level MQTTSuite folder. You need MQTTBroker, MQTTIntegrator, MQTTCLI, jq and a free local port 18883. Keep this broker separate from equipment. You can try the translation without a database or model.

In your editor open [roof.json](examples/roof.json) and [greenhouse.json](examples/greenhouse.json) from `mqttintegrator/docs/examples/` side by side. The first is a sensor report. In the second, find `message.t` inside `mapping_template`. That expression supplies the number beside `temperature` in the outgoing message.

```json
{
    "east": 820,
    "rh": 82,
    "soil": 24,
    "t": 34.8,
    "west": 180
}
```

Here `t` already means degrees Celsius. The two moisture readings are percentages, and the light readings are in W/m². Renaming a field leaves the units unchanged. If a replacement sensor sent Fahrenheit, you would have to convert the number as well.

**Terminal 1.** Start the full broker on the local computer and leave it running.

```bash
mqttbroker --config-file mqttbroker/docs/examples/private.conf
```

In terminal 4 run `jq empty mqttintegrator/docs/examples/greenhouse.json`. A valid document produces no output. The `connection` section spells out the session settings. Omitting it uses a clean session and a 60-second keepalive. The actual broker address comes from the command in chapter 2. A syntax check cannot catch a misspelled field in the template. You will test that with a real report.

## 2. Start the translator and observer

**Terminal 2.** Start the translator as a separate MQTT client. It reads the names `vendor` and `roof` from the mapping file and subscribes to `vendor/roof` on the broker you started. Leave the two web administration listeners disabled. You will make this test entirely through MQTT.

```bash
mqttintegrator \
    --config-file "" \
    --log-component-level=iot.mqtt.client=5 \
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

The extra logging shows the broker’s reply to each subscription request. Look in terminal 2 for `Return codes: 0x01` after the request for `vendor/roof`. The broker granted quality of service (QoS) 1. In MQTTCLI look for `r: 1`. A grant of 0 means delivery at QoS 0. Stop on `0x80` or `r: 128`, which mean refusal.

**Terminal 3.** Start a reader on the greenhouse side. Wait for the broker to accept the subscription. If you also want to see the manufacturer’s original message, open another terminal and repeat this command with `vendor/#` as the filter.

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

Check the translator’s grant for `vendor/roof` as well as the reader’s grant for `greenhouse/#`. A grant is the broker’s acknowledgement that it accepted a requested subscription. If either is missing, check the selected port and filter before sending. A subscriber on `greenhouse/#` sees no raw vendor topic. Keeping these namespaces separate prevents the output from matching this rule again.

## 3. Exercise both sides

In terminal 4 use `jq -c` to read the five fields from [the sensor file](examples/roof.json) and publish them as one message.

```bash
reading=$(jq -c . mqttintegrator/docs/examples/roof.json)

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
            --topic vendor/roof \
            --message "$reading"
```

Return to terminal 3. Look for `greenhouse/measurements` and compare the five values below with the original report. Follow `rh` in the input to `humidity` in the output. The result should contain the number `82`. A value in quotes would be a string, which can change how a later program evaluates a threshold.

```json
{
    "humidity": 82,
    "soil_moisture": 24,
    "solar_east": 820,
    "solar_west": 180,
    "temperature": 34.8
}
```

Keep both readers listening. In terminal 4 change only the indicated argument for each test. Restore the topic before testing the malformed payload.

| Terminal 4 publishes | Optional reader on `vendor/#` | Terminal 3 on `greenhouse/#` |
| --- | --- | --- |
| Valid sample on `vendor/other` | Sees the other topic and sample | No new measurement |
| `bad-probe` on `vendor/roof` | Sees the invalid text | No new measurement |
| Original sample on `vendor/roof` | Sees the valid sample | New `greenhouse/measurements` with humidity 82 |

If the last row is silent, check the grants and translator log. Silence alone cannot show that a filter worked. Stop the readers, mapper and broker when finished.

**What the two readers saw.** These excerpts omit timestamps and connection IDs. Log wrapping varies.

```text
Vendor reader    MQTT Publish ┬ vendor/other
Vendor reader    MQTT Publish ┬ vendor/roof
                              └ bad-probe
Mapped reader    MQTT Publish ┬ greenhouse/measurements
                              │ "humidity": 82,
```

The final entry appeared only after the valid control. If even that entry is missing, check the translator’s grant and active rule before concluding it rejected the bad sample.
