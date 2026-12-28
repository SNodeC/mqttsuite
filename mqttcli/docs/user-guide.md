# MQTTCLI — User’s Guide

*Publish, subscribe and automate*

Copyright © 2026 Volker Christian · [me@vchrist.at](mailto:me@vchrist.at)

A maintenance engineer tests a pressure gauge before connecting a dashboard. A greenhouse operator then uses the same commands to verify a control topic. The filters and payloads change while the connection model stays the same.

![Read the command in layers](figures/user-guide.svg)

## 1. Read one level at a time

Start the Quickstart broker in terminal 1. In terminal 2 subscribe to all direct children of `factory`.

```bash
mqttcli \
    --config-file /dev/null \
    in-mqtt \
        --disabled=false \
        remote \
            --host 127.0.0.1 \
            --port 18883 \
        session \
            --qos 0 \
        sub \
            --topic factory/+
```

In terminal 3 publish a value with a space in it.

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
            --qos 0 \
        pub \
            --topic factory/pressure \
            --message '705 kPa'
```

Expect one entry on `factory/pressure` with `705 kPa`. Try `factory/line1/pressure`. The filter misses it because `+` matches one level. Choose `factory/#` for an entire subtree. Put wildcards only in subscriptions and quote them so the shell cannot expand them.

## 2. Choose a delivery level per topic

A session QoS provides the default. A final `##0`, `##1` or `##2` overrides the default for one topic. The suffix is consumed by MQTTCLI. For a subtree at level 1 use `'greenhouse/###1'`. The first hash belongs to the filter. Inspect the returned grant.

Start the greenhouse subscriber from Quickstart. In a separate shell send a vent request with an override.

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
            --qos 0 \
        pub \
            --topic 'greenhouse/vent/roof/set##1' \
            --message 40
```

The subscriber receives the concrete name ending in `set`. Its own grant can further limit delivery. A level 1 publication may be redelivered. For a non-idempotent dose never infer permission to resend from a missing terminal message.

## 3. Make input predictable

The message option takes one argument. Use single quotes for literal text such as `'cost $5'` and double quotes for a shell variable. Command substitution removes trailing newlines. Choose a file format that tolerates it. For structured data parse and validate before sending.

```bash
reading=$(jq -ce '
    select(keys == [
        "humidity",
        "soil_moisture",
        "solar_east",
        "solar_west",
        "temperature"
    ]) |
    select(all(.[]; type == "number"))
' mqttcli/docs/examples/morning.json)
```

The `-c` option writes one compact object. With `-e`, jq returns a nonzero status if the filter rejects the input. Check that status before publishing. This test verifies keys and types only. The greenhouse skill checks acceptable ranges. Do not pipe arbitrary sensor text into a shell for execution. An interactive exercise consists of a running subscriber and commands you issue in another terminal. There is no need to type into the subscriber.

## 4. Retain only replaceable state

Set `pub --retain=true` for a snapshot a new reader needs immediately. Verify with a subscriber started after publication. An already connected reader sees live delivery and cannot by itself establish what a late reader gets. See the [broker drill](../../mqttbroker/docs/quickstart.md) for setting and clearing the snapshot.

A retained zero is an explicit value. An empty retained payload clears the value. Leave commands that request a single physical action unretained. A clean client can still receive a retained message on subscription.

For a long-lived observer choose a stable ID and inspect `session --retain-session`. Clean connection policy concerns broker session state. It is independent of retaining an individual publication. With a persistent observer, compare resumed work and retained snapshots before interpreting a burst as fresh telemetry.

## 5. Publish a checked file

Keep the private broker and Quickstart monitor running. Use [publish-reading.sh](examples/publish-reading.sh) for an unattended sensor simulation. This Bash example uses jq and GNU timeout. It requires one object and rejects missing, additional or out-of-range values before invoking MQTTCLI. Read the script before connecting it to a scheduler.

```bash
#!/usr/bin/env bash
set -eu
sample=${1:?Pass the path to one measurement file}
reading=$(jq -ces '
    select(length == 1) | .[0] |
    select(type == "object") |
    select(keys == [
        "humidity",
        "soil_moisture",
        "solar_east",
        "solar_west",
        "temperature"
    ]) |
    select(all(.[]; type == "number")) |
    select(.humidity >= 0 and .humidity <= 100 and
           .soil_moisture >= 0 and .soil_moisture <= 100 and
           .solar_east >= 0 and .solar_west >= 0)
' "$sample")

timeout 10s mqttcli \
    --config-file /dev/null \
    in-mqtt \
        --disabled=false \
        remote \
            --host 127.0.0.1 \
            --port 18883 \
        socket \
            --reconnect=false \
        session \
            --client-id greenhouse-sensor \
            --qos 1 \
        pub \
            --topic greenhouse/measurements \
            --message "$reading"
```

## 6. Test the job before scheduling

From the repository root, send one good sample. Confirm the five numbers on the monitor. Next try a file with only one property.

```bash
bash mqttcli/docs/examples/publish-reading.sh \
    mqttcli/docs/examples/morning.json
sample_dir=$(mktemp -d)
printf '%s\n' '{"humidity":82}' > "$sample_dir/incomplete.json"
if bash mqttcli/docs/examples/publish-reading.sh \
        "$sample_dir/incomplete.json"; then
    echo 'Unexpected success'
else
    echo 'Incomplete reading rejected'
fi
```

The second invocation exits unsuccessfully before opening a connection. Confirm the message `Incomplete reading rejected` and the absence of a second delivery. A timeout is a different failure. The broker may already have the publication. Check the observer before repeating an action.

For supervised use, set an explicit PATH, an absolute script path and a private working directory. Use one producer per client ID. Give each independent sensor a distinct ID and keep concurrently executing jobs from displacing one another. Send observations to a separate test topic when rehearsing automation.
