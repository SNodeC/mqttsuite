# MQTTIntegrator — User’s Guide

*Choose the simplest mapping that fits the message*

Copyright © 2026 Volker Christian · [me@vchrist.at](mailto:me@vchrist.at)

A push button, a text sensor and a JSON instrument need different treatments. Start with a lookup when the input alphabet is small. Render a template when the output depends on several values.

![From a filter to an output](figures/user-guide.svg)

## 1. Make a lookup visible

Use the Quickstart’s private broker and stop its mapper. Start this instance in terminal 2.

```bash
mqttintegrator \
    --config-file /dev/null \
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

In terminal 3 subscribe to the light command.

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
            --topic actuators/light/set
```

Use terminal 4 on the next page. Keep all commands in the repository root. Read [mapping.json](examples/mapping.json) alongside the test. The topic tree identifies the button, and the message table identifies which command to emit.

## 2. Test a missing row

```bash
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
            --topic devices/button \
            --message pressed
```

The subscriber receives `on`. Change `pressed` to `released` to obtain `off`. Try `Pressed` with a capital P. The exact string comparison has no such row. In a lookup array the first equal message wins. Use unique inputs so rule order never decides between contradictory commands.

A separate mapping object in an array can produce another output. Use that for fan-out, for example to update a dashboard and a maintenance counter. Avoid duplicating the same branch at the same topic level. Traversal stops at the first matching branch. Order wildcard siblings with care.

## 3. Render text from JSON

Stop the button mapper. Use [the room example](examples/summary.json) with the same broker. Start the new mapper and then the observer in separate terminals.

```bash
mqttintegrator \
    --config-file /dev/null \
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
    --config-file /dev/null \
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

Send this reading to `sensors/room1` as in the [mapping reference](reference/mapping.md).

```json
{
    "humidity": 48,
    "temperature": 21.5
}
```

Expect `T=21.5;H=48`. The `json` field describes how the input is read. It does not force the output to be JSON.

## 4. Understand expressions

In a `value` rule the variable `message` is text. In a `json` rule it is parsed data. The Inja expression `{{ message.temperature }}` selects a property. A conditional such as `{% if message.humidity >= 80 %}humid{% else %}normal{% endif %}` chooses a string. Check behavior below, at and above the threshold.

The rendering context also contains `topic`, `qos`, `retain` and `package_identifier`. A templated destination is powerful. Review which characters and levels can come from untrusted data. Prefer a fixed output topic for a device request. Never insert arbitrary text into JSON without safe escaping.

The greenhouse template inserts known numeric values directly. A schema-valid template can still create invalid application JSON. Test missing values, numeric strings, invalid JSON and extra fields. A mapper transforms data. The recipient still enforces its own contract.

## 5. Exercise a threshold

Stop the summary mapper and leave its broker running. Start the [alert definition](examples/alerts.json) in terminal 2. Two rules share one input. The first reports every reading. The second renders `humid` at or above 80 and suppresses the literal result `normal`.

```bash
mqttintegrator \
    --config-file /dev/null \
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
    --config-file /dev/null \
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

Use this loop in terminal 4. Each iteration starts a separate publisher. The loop stops if the shell reports an error. Check the observer even when all processes exit successfully.

```bash
for humidity in 79 80 81; do
    sample=$(jq -cn --argjson rh "$humidity" \
        '{
            humidity: $rh,
            temperature: 21.5
        }') || exit 1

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
                --topic sensors/room1 \
                --message "$sample" || exit 1
done
```

Expect three summaries and two `humid` alerts. There is no alert for 79. For 80 the comparison includes equality. For 81 the same rendered value is sent again. Suppression compares a configured string with the rendered payload on each publication. It does not remember the previous value.

If the alerts are absent, check whether you launched `alerts.json` or `summary.json`. If a level is missing, inspect the rule’s input name and the subscriber filter. For isolated tests also try removing the humidity field. A missing variable can fail rendering even with a valid JSON message. Watch the mapper log and check both outputs independently.
