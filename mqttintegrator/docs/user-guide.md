# MQTTIntegrator — User’s Guide

*Choose the simplest mapping that fits the message*

[Guide collection](README.md) · [Install MQTTIntegrator](../README.md#installation) · [Examples](examples/) · [Next · Operator’s Guide](operator-guide.md)

Copyright © 2026 Volker Christian · [me@vchrist.at](mailto:me@vchrist.at)

A wall switch sends `pressed` and `released`. A lamp expects `on` and `off`. With just two answers, you can write down every possible translation in a small table. A room sensor is different. You need to build a fresh sentence from the temperature and humidity in each report.

Start with the switch. Once you can predict when the lamp should stay silent, use the same test broker to explore templates and decide when a humid room deserves an alert.

**Predict before you start.** Which fields survive the change from a vendor payload to a greenhouse report?

## 1. Make a lookup visible

Use MQTTBroker, MQTTIntegrator, MQTTCLI and jq on a private host with loopback port 18883 free. Start the broker from [MQTTIntegrator Quickstart, chapter 1](quickstart.md#1-inspect-the-input) in terminal 1.

```bash
mqttbroker --config-file mqttbroker/docs/examples/private.conf
```

Leave it running throughout the exercises. Stop any previous mapper and reader with Ctrl+C. Start all four terminals in the top-level MQTTSuite folder.

**Terminal 2.** Open [mapping.json](examples/mapping.json) from `mqttintegrator/docs/examples/`. Find the row for `pressed`, then start the translator below.

```bash
mqttintegrator \
    --config-file "" \
    --log-component-level=iot.mqtt.client=5 \
    integrator \
        --mqtt-mapping-file mqttintegrator/docs/examples/mapping.json \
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

The extra log setting tells you how the broker answered a subscription request. Look for `Return codes: 0x00` or `0x01` for quality of service (QoS) 0 or 1. A code of `0x80` means refusal. MQTTCLI prints these as `r: 0`, `r: 1` and `r: 128`.

In terminal 3 subscribe to the light command.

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
            --topic actuators/light/set
```

Wait for two subscription grants, the acknowledgements from the broker for the translator’s input and the reader’s output. Check each topic. A connection alone does not establish a subscription. In chapter 2 you will send the button event from terminal 4. Before you do, follow the topic levels in `mapping.json` to the button, then read across the message table to predict what the lamp should receive.

## 2. Test a missing row

**Terminal 4.** Pretend you are the button on the workshop wall. Send its usual spelling first. Leave the reader in terminal 3 running for all four attempts.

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
            --topic devices/button \
            --message pressed
```

Terminal 3 should show `on`. Run the command again with `--message released` to get `off`. Now try `--message Pressed` with a capital P. The reader should stay quiet. Send `pressed` once more. If `on` reappears, you know the connection still works and the spelling made the difference.

The lookup compares the whole message and uses the first equal entry. Give each input one meaning so that changing the order of the rows cannot turn the light off when someone presses the button.

A separate mapping object in an array can produce another output. Use that for fan-out, for example to update a dashboard and a maintenance counter. Avoid duplicating the same branch at the same topic level. Traversal stops at the first matching branch. Order wildcard siblings with care.

### Choose the rule from the input

What would you do with a thermometer sending `21.5`? The switch has a finite vocabulary, so a table works. A thermometer can report a different value tomorrow. When the entire message is the desired text, choose a `value` rule. When the temperature is one field among others, choose `json` and select that field.

Stop the button mapper and reader. Leave the broker running. In terminal 2 open [raw.json](examples/raw.json). The expression `T={{ message }}` copies the whole text after the literal `T=`. Start this translator.

```bash
mqttintegrator \
    --config-file "" \
    --log-component-level=iot.mqtt.client=5 \
    integrator \
        --mqtt-mapping-file mqttintegrator/docs/examples/raw.json \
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

In terminal 3 open the display.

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
            --topic normalized/room1/summary
```

Wait for the grants on `sensors/room1` and `normalized/room1/summary`. In terminal 4 publish the raw reading.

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
            --topic sensors/room1 \
            --message 21.5
```

Expect `T=21.5`. Repeat with `--message unavailable`. The display says `T=unavailable` because copying text imposes no numeric constraint. A recipient that depends on a number should validate it.

## 3. Render text from JSON

Stop the raw mapper in terminal 2 and its reader in terminal 3. Keep the broker. Open [summary.json](examples/summary.json) and find `mapping_template`. Compare its two expressions with the fields in the reading below. Start the new mapper in terminal 2 and the observer in terminal 3.

```bash
mqttintegrator \
    --config-file "" \
    --log-component-level=iot.mqtt.client=5 \
    --log-component-level=mqttsuite.mapping=5 \
    integrator \
        --mqtt-mapping-file mqttintegrator/docs/examples/summary.json \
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
            --topic normalized/room1/summary
```

Wait for both grants again. In terminal 4 send this object to `sensors/room1`. Which parts of the line on the display will come from the sensor?

```json
{
    "humidity": 48,
    "temperature": 21.5
}
```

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
            --topic sensors/room1 \
            --message '{"humidity":48,"temperature":21.5}'
```

Look for `T=21.5;H=48`. The sensor supplied two numbers. The template supplied the labels and punctuation. The word `json` in the rule tells MQTTIntegrator how to read the input. That still leaves you free to produce a line of plain text for a small display.

Repeat the publication with `--message '{"temperature":21.5}'`. Parsing succeeds, but the humidity expression cannot find its input. Look for an error location in the translator’s debug output and a missing summary in terminal 3. Repeat with the complete object to verify recovery.

### Predict the winning branch

Suppose `sensors` has two children. One is named `room1` and publishes a room summary. The other is named `+` and publishes a building summary. Both match `sensors/room1`. Put the literal first and only the room branch runs. Reverse them and only the building branch runs. To emit two outputs on purpose put both rules in the same subscription as an array. Chapters 5 and 6 show this pattern with a summary and an alert.

## 4. Understand expressions

A `value` rule sees `message` as text. A `json` rule parses it first, so the Inja expression `{{ message.temperature }}` can pick out just the temperature.

Suppose the reader wants a warning when humidity reaches 80%. The expression `{% if message.humidity >= 80 %}humid{% else %}normal{% endif %}` chooses one of two words. Predict which one it will choose at 79, 80 and 81. Chapter 5 prepares the test. Chapter 6 sends the three readings.

For a template the mapper renders `mapped_topic` first. The payload template can refer to that result as `mapped_topic`. A static lookup uses its destination literally. The rendering context also contains `topic`, `qos`, `retain` and `package_identifier`. A templated destination is powerful. Review which characters and levels can come from untrusted data. Prefer a fixed output topic for a device request. Never insert arbitrary text into JSON without safe escaping.

The greenhouse template inserts known numeric values directly. A schema-valid template can still create invalid application JSON. Test missing values, numeric strings, invalid JSON and extra fields. A mapper transforms data. The recipient still enforces its own contract.

## 5. Exercise a threshold

Stop the summary mapper in terminal 2 and its reader in terminal 3. Leave the broker running. Open [alerts.json](examples/alerts.json) and look for the two rules on the same input. One writes a summary for every reading. The other decides whether to draw attention to the humidity. Start this mapper in terminal 2.

```bash
mqttintegrator \
    --config-file "" \
    --log-component-level=iot.mqtt.client=5 \
    --log-component-level=mqttsuite.mapping=5 \
    integrator \
        --mqtt-mapping-file mqttintegrator/docs/examples/alerts.json \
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

Watch both outputs in terminal 3.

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
            --topic normalized/room1/+
```

## 6. Check the boundary values

Wait for the translator’s grant on `sensors/room1` and terminal 3’s grant on `normalized/room1/+`. Use this loop in terminal 4. Each iteration starts a separate publisher. The parentheses run the loop in a separate shell. An error stops the loop and returns you to your terminal. Check the observer even when all processes exit successfully.

```bash
(
for humidity in 79 80 81; do
    sample=$(jq -cn --argjson rh "$humidity" \
        '{
            humidity: $rh,
            temperature: 21.5
        }') || exit 1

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
                --topic sensors/room1 \
                --message "$sample" || exit 1
done
)
```

Expect three summaries and two `humid` alerts. There is no alert for 79. For 80 the comparison includes equality. For 81 the same rendered value is sent again. Suppression compares a configured string with the rendered payload on each publication. It does not remember the previous value.

If the alerts are absent, check whether you launched `alerts.json` or `summary.json`. If a level is missing, inspect the rule’s input name and the subscriber filter. For isolated tests also try removing the humidity field. A missing variable can fail rendering even with a valid JSON message. Watch the mapper log and check both outputs independently.

Finish by stopping the reader in terminal 3 and the translator in terminal 2 with Ctrl+C. Stop the broker in terminal 1 last.
