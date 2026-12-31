# MQTTIntegrator — User’s Guide

*Choose the simplest mapping that fits the message*

Copyright © 2026 Volker Christian · [me@vchrist.at](mailto:me@vchrist.at)

MQTTIntegrator uses the topic of an incoming message to find the rule that will translate it for other applications. To choose a rule, look first at what the sender puts in the message.

A wall switch sends just two different messages, so you can list both in a table alongside the commands for a lamp. A room thermometer sends a different value as the room warms up. If the sensor also reports humidity in JSON, a template can pick out the two numbers and decide when to send an alert.

![From a filter to an output](figures/user-guide.svg)

## 1. Make a lookup visible

Open four terminals at the top of the MQTTSuite tree on a private host with MQTTBroker, MQTTIntegrator, MQTTCLI and jq. Stop any previous mapper and reader with Ctrl+C. With loopback port 18883 free, start the broker from [chapter 1 of the Quickstart](quickstart.md#1-inspect-the-input) in terminal 1.

```bash
mqttbroker --config-file mqttbroker/docs/examples/private.conf
```

Leave the broker running throughout these exercises. Open [mapping.json](examples/mapping.json) under `mqttintegrator/docs/examples/` and follow the topic levels `devices` and `button` to the message table. Find the entry for `pressed` and the command it produces, then load the file in terminal 2.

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

The component log shows how the broker answered the subscription request. A reply of `Return codes: 0x00` or `0x01` grants quality of service (QoS) 0 or 1. Stop if the broker refuses with `0x80`. In MQTTCLI you will see the same three replies as `r: 0`, `r: 1` and `r: 128`.

Use terminal 3 to listen on the topic where the lamp expects its command.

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

Before pressing the simulated switch, verify both grants. The translator needs the switch topic and the reader needs the lamp topic. A connection alone tells you nothing about either subscription.

## 2. Test a missing row

In terminal 4 publish the exact text the switch sends. Keep terminal 3 open so you can compare all four attempts on the same connection.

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

The reader should show `on`. Change the argument to `--message released` and you should see `off`. Now try `--message Pressed`. The capital P prevents a match, so the reader stays quiet. Send `pressed` again and look for `on` to confirm the path still works.

A lookup compares the whole message and uses the first equal row. Give each input one meaning so changing the order cannot reverse an action.

To update a dashboard and a maintenance counter together, put both mapping objects in an array. Duplicating the branch would activate only the first matching sibling. The order also matters when siblings contain wildcards.

### Choose the rule from the input

If a thermometer sends `21.5` as the entire message, a `value` rule can use that text directly. Choose `json` when you need to pick the temperature out of several fields.

Stop the switch mapper and reader. In [raw.json](examples/raw.json) the expression `T={{ message }}` puts `T=` in front of the complete input. Load that rule in terminal 2.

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

Start the reader in terminal 3 on the topic where the rule publishes its summary.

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

Wait for grants on `sensors/room1` and `normalized/room1/summary` so both ends are ready. Send the temperature from terminal 4.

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

The display should show `T=21.5`. Repeat with `--message unavailable` and you will see `T=unavailable`. The template accepts either text, so a consumer that requires a number must validate the result.

## 3. Render text from JSON

Leave the broker running and press Ctrl+C in terminals 2 and 3. This time the sensor sends two readings together. Open [summary.json](examples/summary.json) and find the two expressions in `mapping_template` that select them. Start the mapper with diagnostics in terminal 2 and the observer in terminal 3.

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

Once both subscriptions have grants, use terminal 4 to publish this object on `sensors/room1`.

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

The display should show `T=21.5;H=48`. The sensor supplied the two numbers and the template added the labels and punctuation. A `json` rule parses the input even when its output is plain text.

Try `--message '{"temperature":21.5}'`. The object still parses, but the humidity expression has no value to read. Find the error in the mapper’s debug log and verify that no summary arrived. Send the complete object again to check that the next summary comes through.

<a id="predict-the-winning-branch"></a>

### Order overlapping branches

Suppose `sensors` has a child `room1` for a room summary and another child `+` for a building summary. Both match `sensors/room1`. Put the literal first and only the room branch runs. Reverse the order and only the building branch runs. For both results use an array on the selected subscription, as in chapters 5 and 6.

## 4. Understand expressions

In a `value` template, `message` is text. In a `json` template the Inja expression `{{ message.temperature }}` selects a parsed value. You can also use a number in a condition. For example, `{% if message.humidity >= 80 %}humid{% else %}normal{% endif %}` gives `normal` at 79% and `humid` at both 80% and 81%.

The mapper renders the destination first so the payload template can refer to it as `mapped_topic`. A static lookup uses its destination literally. Templates also have access to `topic`, `qos`, `retain` and `package_identifier`. Check which characters and topic levels an untrusted sender could supply. Prefer fixed destinations for device requests and escape arbitrary text before inserting it in JSON.

The workshop template inserts known numbers directly. Even if the configuration is valid, the resulting JSON may be invalid for the application. Test missing values, numeric strings, invalid JSON and extra fields. Each consumer still needs to enforce its own input requirements.

## 5. Exercise a threshold

Stop the summary mapper and reader, leaving the broker running. In [alerts.json](examples/alerts.json) two rules share one subscription. The first sends a summary for every complete reading. The second suppresses the word `normal` so only the warning goes out. Load both rules in terminal 2.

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

The two destination names differ at one level, so you can follow both in terminal 3 with a single-level wildcard.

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

Wait for the translator’s grant on `sensors/room1` and the observer’s grant on `normalized/room1/+`. In terminal 4 the loop starts a fresh publisher for each humidity value. The parentheses run the loop in a separate shell so an error stops the loop and returns control to your terminal.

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

Even if every publisher succeeds, check the display for three summaries and two `humid` alerts. At 79 the template produces `normal`, the word the rule suppresses. At 80 the reading meets the threshold. At 81 you get another alert because the rule compares each result independently of the previous one.

If the alerts are missing, check which file you loaded. Only `alerts.json` includes the warning rule. If `summary.json` is still active, switch files and check each topic level against the filter. On the isolated host, leave out humidity and compare both outputs with the log. A document can be valid JSON and still lack a variable the template needs.

When you finish, press Ctrl+C in terminal 3 to stop the reader, then in terminal 2 to stop the translator. Stop the broker last in terminal 1.
