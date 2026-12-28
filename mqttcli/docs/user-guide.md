# MQTTCLI — User’s Guide

*Publish, subscribe and automate*

Copyright © 2026 Volker Christian · [me@vchrist.at](mailto:me@vchrist.at)

A maintenance engineer sends `705 kPa` from a test gauge. One display shows the reading, another stays blank and a scheduled job reports success. Before looking for a fault, ask what each of the three programs was meant to do. The gauge sends one message. A display sees it only if its subscription matches at the right moment.

You will use the same commands to check a pressure gauge and a greenhouse vent. Then you will turn a manual publication into a script that rejects an incomplete reading before it connects.

![Read the command in layers](figures/user-guide.svg)

## 1. Read one level at a time

Open three terminals at the top of the MQTTSuite checkout. In terminal 1 start [the private broker](quickstart.md#1-put-the-observer-in-place) and leave it running. In terminal 2 subscribe to `factory/+`. The plus sign stands for exactly one part of a topic name, which gives us a prediction to test.

```bash
mqttcli \
    --config-file "" \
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
    --config-file "" \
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

Look for `705 kPa` on `factory/pressure` in terminal 2. Now repeat the publication in terminal 3 with `--topic factory/line1/pressure`. Nothing should appear. The level `line1` has put the gauge one level deeper than the filter allows.

In terminal 2 stop the reader with Ctrl+C. Replace its filter with `--topic 'factory/#'` and start it again. Wait for the grant, then send the longer name once more. Now you should see the reading. Quote filters so the shell leaves the wildcard characters for MQTTCLI.

## 2. Choose a delivery level per topic

A session QoS provides the default. A final `##0`, `##1` or `##2` overrides the default for one topic. The suffix is consumed by MQTTCLI. For a subtree at level 1 use `'greenhouse/###1'`. The first hash belongs to the filter. Inspect the returned grant.

Stop the factory reader with Ctrl+C. In terminal 2 run the [greenhouse subscriber](quickstart.md#1-put-the-observer-in-place) and wait for its subscription to succeed. In terminal 3 send the vent request below. Read the topic on the receiving side carefully. Which part of the command did MQTTCLI use for delivery, and which part became the topic?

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
            --qos 0 \
        pub \
            --topic 'greenhouse/vent/roof/set##1' \
            --message 40
```

The reader sees a name ending in `set`. MQTTCLI used the suffix for the delivery level. The subscriber’s own grant can still limit that level. With QoS 1 a retry may deliver the same request twice. Asking the vent to stay at 80% twice is very different from giving a plant two doses of water. Check the recipient’s state before repeating an action.

## 3. Make input predictable

Why did the quotation marks around `'705 kPa'` matter? The shell would otherwise pass two words to MQTTCLI. Use single quotes for literal text such as `'cost $5'` and double quotes for the value of a variable.

**Terminal 3.** Read the five fields from [the morning report](examples/morning.json) into a variable. Leave the subscriber running in terminal 2. You will send the report after you have checked it.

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

The assignment is quiet on success. Run `echo "$?"` straight away. A zero means jq found the expected keys and five numbers. A different result means you should stop and inspect the file. The `-e` option makes that distinction visible to the shell. The `-c` option keeps the object on one line.

On success, inspect `reading` with `printf '%s\n' "$reading"`. Then run only the MQTTCLI publisher in [Send the morning report](quickstart.md#2-send-the-morning-report) in this terminal. Watch the five numbers appear in terminal 2. You never need to type into the subscriber. Chapter 5 shows how to check the ranges as well.

## 4. Retain only replaceable state

Set `pub --retain=true` for a snapshot a new reader needs immediately. Verify with a subscriber started after publication. An already connected reader sees live delivery and cannot by itself establish what a late reader gets. See the [broker drill](../../mqttbroker/docs/quickstart.md) for setting and clearing the snapshot.

A retained zero is an explicit value. An empty retained payload clears the value. Leave commands that request a single physical action unretained. A clean client can still receive a retained message on subscription.

For a long-lived observer choose a stable ID and inspect `session --retain-session`. Clean connection policy concerns broker session state. It is independent of retaining an individual publication. With a persistent observer, compare resumed work and retained snapshots before interpreting a burst as fresh telemetry.

## 5. Publish a checked file

Keep the private broker and the [Quickstart monitor](quickstart.md#1-put-the-observer-in-place) running. Open `mqttcli/docs/examples/publish-reading.sh` in your editor. The [supplied script](examples/publish-reading.sh) appears below from the first line after the Bash interpreter directive so you can follow what happens to one reading. You do not need to type it again. It uses Bash, jq and GNU timeout.

The script accepts one file. It checks for exactly one JSON object with all five numeric fields, checks the ranges and sends the result as one argument. A missing field stops the job before the publisher starts. Chapter 6 shows how to verify both outcomes.

```bash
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
    --config-file "" \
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

In terminal 3, at the repository root, send one good sample. Confirm the five numbers in terminal 2. Then try a file with only one property.

```bash
bash mqttcli/docs/examples/publish-reading.sh \
    mqttcli/docs/examples/morning.json
umask 077
mkdir -p ../mqtt-work
sample_dir=$(mktemp -d "$PWD/../mqtt-work/sample.XXXXXXXX")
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
