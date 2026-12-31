# MQTTCLI — User’s Guide

*Publish, subscribe and automate*

[Guide collection](README.md) · [Install MQTTCLI](../README.md#installation) · [Examples](examples/) · [Next · Operator’s Guide](operator-guide.md)

Copyright © 2026 Volker Christian · [me@vchrist.at](mailto:me@vchrist.at)

A maintenance engineer sends `705 kPa` from a test gauge. One display shows the reading, another stays blank and a scheduled job reports success. Before looking for a fault, ask what each of the three programs was meant to do. The gauge sends one message. A display sees it only if its subscription matches at the right moment.

You will use the same commands to check a pressure gauge and a greenhouse vent. Then you will turn a manual publication into a script that rejects an incomplete reading before it connects.

**Predict before you start.** Which setting changes the connection, and which one changes just the publication?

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

Wait for `r: 0` in terminal 2. The broker accepted the filter at quality of service (QoS) 0. At this level the broker sends a matching reading without waiting for an acknowledgement. In terminal 3 publish a value with a space in it.

```bash
mqttcli \
    --config-file "" \
    in-mqtt \
        --disabled=false \
        remote \
            --host 127.0.0.1 \
            --port 18883 \
        socket \
            --retry=false \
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

The session provides a default QoS for the connection. A final `##0`, `##1` or `##2` overrides the default for one topic. The suffix is consumed by MQTTCLI. For a subtree at level 1 use `'greenhouse/###1'`. The first hash belongs to the filter. Inspect the returned grant.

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
            --retry=false \
            --reconnect=false \
        session \
            --qos 0 \
        pub \
            --topic 'greenhouse/vent/roof/set##1' \
            --message 40
```

The reader sees a name ending in `set`. MQTTCLI used the suffix for the delivery level. The subscriber’s own grant can still limit that level. Look for `PUBACK received` in terminal 3 and the live `40` in terminal 2. With QoS 1 a retry may deliver the same request twice. Asking the vent to stay at 40% twice is very different from giving a plant two doses of water. Check the recipient’s state before repeating an action.

Try two filters on the same connection. Restart terminal 2 with `--topic 'greenhouse/###0' 'greenhouse/vent/+/set##2'`. Expect two grants in order. With grants of 0 and 2, the broker uses the higher match for a live vent request, capped by the publisher’s level. Send `40` with `##1` as above and expect one copy at level 1. Change the publication suffix to `##0` and then `##2`. Check each incoming header. A malformed suffix such as `##1x` should fail. See the [reference](reference/README.md#connection-and-action-fields) for the full set of rules.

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

The script accepts one file. It requires exactly one flat JSON object, one occurrence of each expected field and five finite numbers. Temperature has no agronomic range check. Relative humidity and soil moisture must each be between 0 and 100 inclusive. Neither radiation reading may be negative.

A normal JSON parser can hide a repeated key. Here `--stream` exposes five values and one closing record. With `-n`, the filter itself reads the stream. `[inputs]` collects the records before `select(length == 6)`. Try the collection step alone.

```bash
sample=mqttcli/docs/examples/morning.json
jq --stream -cn '[inputs] | length' "$sample"
cat "$sample" "$sample" | jq --stream -cn '[inputs] | length'
```

Expect 6 and 12. The script rejects the second input with exit status 65 before invoking MQTTCLI. Even six records must pass the key and value checks after `fromstream` rebuilds the object.

```bash
set -eu
if [[ $# != 1 || ! -f $1 || ! -r $1 ]]; then
    echo 'Supply one readable measurement file' >&2
    exit 66
fi

reading=$(jq --stream -cne '
    [inputs] | select(length == 6) | fromstream(.[]) |
    select(type == "object") |
    select(keys == [
        "humidity",
        "soil_moisture",
        "solar_east",
        "solar_west",
        "temperature"
    ]) |
    select(all(.[]; type == "number" and isfinite)) |
    select(.humidity >= 0 and .humidity <= 100 and
           .soil_moisture >= 0 and .soil_moisture <= 100 and
           .solar_east >= 0 and .solar_west >= 0)
' < "$1") || {
    status=$?
    if (( status == 4 || status == 5 )); then
        echo 'Invalid greenhouse measurement' >&2
        exit 65
    fi
    exit "$status"
}

timeout -k 2s 10s mqttcli \
    --config-file "" \
    in-mqtt \
        --disabled=false \
        remote \
            --host 127.0.0.1 \
            --port 18883 \
        socket \
            --retry=false \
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
    status=$?
    if [ "$status" -eq 65 ]; then
        echo 'Incomplete reading rejected'
    else
        echo "Unexpected status $status"
    fi
fi
```

Expect `PUBACK received` and one report in terminal 2. The second invocation must print `Incomplete reading rejected`. The script returns 65 for malformed or invalid data, 66 for a missing or unreadable file and preserves tool failures. A 126 or 127 can mean the command could not be run or found. GNU timeout normally returns 124 on expiry. A forced kill can return 137. A timeout leaves delivery uncertain. Check the observer before repeating an action.

For supervised use, set an explicit PATH, name the script from a private working directory and prevent overlapping jobs. Use one producer per client ID. Give independent sensors distinct IDs. Rehearse on a separate test topic. Stop the subscriber and broker with Ctrl+C when finished.
