# MQTTCLI — User’s Guide

*Publish, subscribe and automate*

Copyright © 2026 Volker Christian · [me@vchrist.at](mailto:me@vchrist.at)

MQTTCLI lets you check each end of an MQTT exchange separately. A job that publishes `705 kPa` can finish successfully while the display stays blank. To see the reading, the display needs a subscription that matches the gauge’s topic at the time the gauge sends it.

You will start with the pressure gauge to see how a filter selects messages. Then you will use a machine’s operating mode to compare delivery levels. Before you schedule publications, you will check the input locally so an incomplete machine report cannot leave the host.

![Read the command in layers](figures/user-guide.svg)

## 1. Read one level at a time

Open three terminals at the repository root and start [the private broker](quickstart.md#1-put-the-observer-in-place) in terminal 1. Topic names consist of levels separated by slashes. In terminal 2 subscribe with `factory/+` so the display accepts exactly one level after `factory`.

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

Wait for `r: 0`. The broker has granted quality of service (QoS) 0, which requires no acknowledgement. In terminal 3 send the pressure and its unit together with a space between them.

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

The display should show `705 kPa` on `factory/pressure`. Repeat the command with `--topic factory/line1/pressure`. This time the extra level puts the reading outside the filter.

To include topics further down the tree, stop the reader with Ctrl+C and restart it with `--topic 'factory/#'`. Quote the filter so the shell leaves it intact. Wait for the grant and send the longer name again. The final hash includes descendants, so the display now receives the reading.

## 2. Choose a delivery level per topic

MQTTCLI takes its default QoS from the session. To choose another level for one topic, append `##0`, `##1` or `##2` to its name. MQTTCLI removes the suffix before sending the name to the broker. In `'workshop/###1'` the first hash therefore remains a wildcard. Check the grant to see which level the broker accepted.

Replace the factory reader in terminal 2 with the [workshop subscriber](quickstart.md#1-put-the-observer-in-place). Once it has a grant, send the operating mode from terminal 3 with a suffix that requests level 1 for this publication.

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
            --topic 'workshop/machine/mode##1' \
            --message standby
```

The topic on the display ends in `mode` because MQTTCLI used the suffix to choose the delivery level. Look for `PUBACK received` at the sender and `standby` at the reader. The reader’s grant can still limit its delivery level.

A level 1 retry can deliver a message twice. Repeating a state report has different consequences from starting a machine twice, so check the recipient’s state before retrying an action.

Restart the reader with `--topic 'workshop/###0' 'workshop/+/mode##2'` and look for grants 0 and 2 in order. Both filters match the mode, so the broker uses the higher grant for live delivery up to the publisher’s level. Send again with `##1` and expect one copy at level 1. Try `##0` and `##2` and compare the incoming headers. A malformed suffix such as `##1x` should fail. The [reference](reference/README.md#connection-and-action-fields) gives the full syntax.

## 3. Make input predictable

When you type `'705 kPa'`, single quotes keep the value and unit together. They also preserve a literal such as `'cost $5'`. For a report held in a variable, double quotes let the shell substitute its contents while keeping them in one argument.

Leave terminal 2 listening. In terminal 3 use jq to load [the machine report](examples/reading.json) only if it has the expected keys and five numeric values.

```bash
reading=$(jq -ce '
    select(keys == [
        "coolant_level",
        "load",
        "pump_power",
        "spindle_power",
        "temperature"
    ]) |
    select(all(.[]; type == "number"))
' mqttcli/docs/examples/reading.json)
```

The assignment displays nothing because the shell keeps the output in `reading`. Run `echo "$?"` immediately to check the result. With `-e` a successful selection returns zero. Stop and inspect the file for any other result. The `-c` option keeps the selected object on one line.

Inspect the object with `printf '%s\n' "$reading"` and run just the MQTTCLI publication from [Send the machine report](quickstart.md#2-send-the-machine-report) in terminal 3. Check all five values in terminal 2 without typing into the subscriber. Chapter 5 extends the check to the ranges of those values.

## 4. Retain only replaceable state

When a new reader needs the current state immediately, publish it with `pub --retain=true`. An existing reader sees a live update, so start another reader after publication to verify that the broker saved the value. The [broker exercise](../../mqttbroker/docs/quickstart.md) shows how to replace and remove it.

Sending a retained zero replaces the value with zero. To remove the saved copy, send a retained payload of zero length. Never retain a one-time command such as `start` because a later subscriber could act on it again.

Even a client with a clean session can receive a saved publication. The separate `session --retain-session` setting asks the broker to preserve a particular client’s session under a stable ID. When messages arrive together on reconnect, distinguish queued work from retained snapshots before counting any as fresh measurements.

## 5. Publish a checked file

Leave the broker and [Quickstart monitor](quickstart.md#1-put-the-observer-in-place) running while you open `mqttcli/docs/examples/publish-reading.sh`. The [supplied script](examples/publish-reading.sh) uses Bash, jq and GNU timeout. You can follow its checks below, starting just after the interpreter line. In chapter 6 you will run the file itself.

The script accepts one flat JSON object containing each required key once and five finite numbers. Temperature can take any finite value. Load and coolant level must lie between 0 and 100 inclusive, and neither power reading can be negative.

If jq builds the object first, a repeated key can hide an earlier value. With `--stream`, jq emits one path and value for each of the five fields, then a record containing just the path when the object closes. The `-n` option leaves the first record available to the filter, so `[inputs]` collects every record in the file.

Two complete reports produce twelve records. The length check accepts only six, so jq rejects that file before `fromstream(.[])` reconstructs an object. For unattended publication the script also checks the reconstructed object’s sorted keys, types and ranges.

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
        "coolant_level",
        "load",
        "pump_power",
        "spindle_power",
        "temperature"
    ]) |
    select(all(.[]; type == "number" and isfinite)) |
    select(.load >= 0 and .load <= 100 and
           .coolant_level >= 0 and .coolant_level <= 100 and
           .spindle_power >= 0 and .pump_power >= 0)
' < "$1") || {
    status=$?
    if (( status == 4 || status == 5 )); then
        echo 'Invalid workshop measurement' >&2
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
            --client-id workshop-sensor \
            --qos 1 \
        pub \
            --topic workshop/measurements \
            --message "$reading"
```

## 6. Test the job before scheduling

Test both outcomes in terminal 3 from the repository root. First send a complete sample, then try a file that contains only the load. The second call checks for the specific status that means validation failed.

```bash
bash mqttcli/docs/examples/publish-reading.sh \
    mqttcli/docs/examples/reading.json
umask 077
mkdir -p ../mqtt-work
sample_dir=$(mktemp -d "$PWD/../mqtt-work/sample.XXXXXXXX")
printf '%s\n' '{"load":82}' > "$sample_dir/incomplete.json"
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

Look for `PUBACK received` and one complete report in terminal 2. The second call should print `Incomplete reading rejected`. The script returns 65 for malformed or invalid input and 66 for a missing or unreadable file. It passes through tool failures.

Status 126 or 127 can mean a command could not run or was missing. GNU timeout normally returns 124 on expiry and may return 137 after a forced kill. A timeout leaves delivery uncertain, so inspect the observer before repeating an action.

Before putting the job under supervision, rehearse it on a separate test topic. Set PATH explicitly, run the script from a private working directory and prevent concurrent runs. Give each sensor a distinct ID and allow one producer per ID. When the test is over, stop the subscriber and broker with Ctrl+C.
