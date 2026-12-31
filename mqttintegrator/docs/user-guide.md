# MQTTIntegrator — User’s Guide

*Choose the simplest mapping that fits the message*

Copyright © 2026 Volker Christian · [me@vchrist.at](mailto:me@vchrist.at)

MQTTIntegrator selects a rule by topic and uses it to produce messages for other applications. The form of the input determines how much work the rule needs to do.

A wall switch has two possible messages, so a table can translate both for a lamp. A room thermometer sends varying text. When the sensor also reports humidity in JSON, a template can select individual numbers and decide when to send an alert.

![From a filter to an output](figures/user-guide.svg)

## 1. Make a lookup visible

Use four terminals at the top of the MQTTSuite tree on a private host with MQTTBroker, MQTTIntegrator, MQTTCLI, jq and loopback port 18883 free. Stop any previous mapper and reader with Ctrl+C. Start the broker from [MQTTIntegrator Quickstart, chapter 1](quickstart.md#1-inspect-the-input) in terminal 1.

```bash
mqttbroker --config-file mqttbroker/docs/examples/private.conf
```

Keep it running throughout. Open [mapping.json](examples/mapping.json) under `mqttintegrator/docs/examples/`. Follow the levels `devices` and `button` to the message table. Find `pressed` and its output, then load the file in terminal 2.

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

Component logging shows the broker’s grant for the requested subscription. `Return codes: 0x00` or `0x01` means quality of service (QoS) 0 or 1. Stop on `0x80`, a refusal. MQTTCLI displays the same replies as `r: 0`, `r: 1` and `r: 128`.

In terminal 3 subscribe to the lamp command.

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

Check both grants against the translator’s input and the reader’s output. Establishing a connection alone leaves the subscription unconfirmed.

## 2. Test a missing row

In terminal 4 publish the exact text sent by the switch. Keep terminal 3 open for all four attempts.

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

Expect `on`. Substitute `--message released` to get `off`, then `--message Pressed` to check case sensitivity. The capital P leaves the display quiet. Send `pressed` again. Seeing `on` confirms the path still works.

A lookup compares the entire message and takes the first equal row. Assign one meaning to each input so reordering cannot reverse the action. To update a dashboard and a maintenance counter together, put separate mapping objects in an array. Duplicating the branch would leave only the first matching sibling active. Order wildcard siblings carefully.

### Choose the rule from the input

For a thermometer reading such as `21.5` use a `value` rule if the entire message supplies the desired text. Use `json` when temperature is one of several fields.

Stop the switch mapper and reader. In [raw.json](examples/raw.json) the expression `T={{ message }}` prefixes the complete input with `T=`. Load it in terminal 2.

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

In terminal 3 listen for the summary.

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

Wait for grants on `sensors/room1` and `normalized/room1/summary`. In terminal 4 send the raw temperature.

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

The display receives `T=21.5`. Repeat with `--message unavailable`. The result `T=unavailable` shows why a consumer requiring a number must validate the text.

## 3. Render text from JSON

Stop terminals 2 and 3 with Ctrl+C, keeping the broker running. In [summary.json](examples/summary.json) inspect the expressions in `mapping_template`. They select two fields from one object. Load the mapper in terminal 2 with diagnostics enabled and start the observer in terminal 3.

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

After both grants, send this object to `sensors/room1` from terminal 4.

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

Look for `T=21.5;H=48`. The sensor supplied the numbers and the template added punctuation and labels. A `json` rule parses the input and can still produce plain text.

Repeat with `--message '{"temperature":21.5}'`. The object parses, but the humidity expression lacks its input. Locate the error in the mapper’s debug log and confirm the summary is absent. Send the full object again to verify recovery.

<a id="predict-the-winning-branch"></a>

### Order overlapping branches

If `sensors` has children `room1` for a room summary and `+` for a building summary, both match `sensors/room1`. Place the literal first to select only the room branch. Reverse them to select only the building branch. To send both results use an array on the selected subscription as in chapters 5 and 6.

## 4. Understand expressions

A `value` template treats `message` as text. A `json` template can use the Inja expression `{{ message.temperature }}` to select a parsed value. The condition `{% if message.humidity >= 80 %}humid{% else %}normal{% endif %}` produces `normal` at 79% and `humid` at both 80% and 81%.

For a template the mapper renders the destination first. The payload can refer to it as `mapped_topic`. A static lookup takes its destination literally. The context also includes `topic`, `qos`, `retain` and `package_identifier`. Review which characters and levels can come from untrusted input. Prefer fixed destinations for device requests. Escape arbitrary text safely before inserting it in JSON.

The workshop rule inserts known numbers directly. A valid configuration can still produce invalid application JSON. Test missing values, numeric strings, invalid JSON and extra fields. Consumers remain responsible for their own input requirements.

## 5. Exercise a threshold

Stop the summary mapper and reader. Keep the broker. In [alerts.json](examples/alerts.json) one subscription has two rules. One produces a summary for each complete reading. The other suppresses `normal` and sends the warning. Load these rules in terminal 2.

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

Use a single-level wildcard in terminal 3 to watch both destinations.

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

Wait for the translator’s grant on `sensors/room1` and the observer’s grant on `normalized/room1/+`. The loop in terminal 4 starts a fresh publisher for each humidity value. Parentheses confine failures to a separate shell so an error stops the loop and returns control to your terminal.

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

Inspect the display even if every command succeeds. Expect three summaries and two `humid` alerts. At 79 the rendered word matches the suppression string. Equality at 80 triggers the alert. At 81 it appears again because suppression compares each rendered result independently without remembering the previous one.

For missing alerts check that you loaded `alerts.json` instead of `summary.json`. Check each topic level and filter. Omit humidity on the isolated host and inspect both outputs and the log. Even a valid JSON document can lack a required variable.

Stop the reader in terminal 3, translator in terminal 2 and broker in terminal 1 with Ctrl+C, in that order.
