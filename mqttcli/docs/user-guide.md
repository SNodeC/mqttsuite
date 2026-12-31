# MQTTCLI — User’s Guide

*Publish, subscribe and automate*

Copyright © 2026 Volker Christian · [me@vchrist.at](mailto:me@vchrist.at)

MQTTCLI lets you test a sender, a subscriber and an automated job separately. A job that exits successfully after publishing `705 kPa` can still leave a display blank. The display has to be listening at the right time with a filter that matches the gauge’s topic.

Start with a pressure reading, then use a machine’s operating mode to compare delivery levels. Finally, put the input checks ahead of the connection so an incomplete machine report cannot leave the host.

![Read the command in layers](figures/user-guide.svg)

## 1. Read one level at a time

Open three terminals at the repository root. Start [the private broker](quickstart.md#1-put-the-observer-in-place) in terminal 1. In terminal 2 use `factory/+` to select topics with exactly one level after `factory`. A slash separates levels.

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

Wait for `r: 0`. The broker granted quality of service (QoS) 0, so delivery requires no acknowledgement. Send a value with a space from terminal 3.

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

Expect `705 kPa` on `factory/pressure`. Repeat with `--topic factory/line1/pressure`. The extra level excludes the second message. Stop terminal 2 with Ctrl+C, restart with `--topic 'factory/#'` and wait for the grant. Send the longer name again. The final hash includes descendants, so the reading arrives. Quote filters to keep the shell from expanding them.

## 2. Choose a delivery level per topic

A session sets the default QoS. Append `##0`, `##1` or `##2` to override it for one name. MQTTCLI removes that suffix. In `'workshop/###1'` the first hash remains a wildcard. Always inspect the grant.

Replace the factory reader in terminal 2 with the [workshop subscriber](quickstart.md#1-put-the-observer-in-place). After its grant, publish the machine’s operating mode in terminal 3 with a per-topic override.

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

The received topic ends in `mode`. Expect `PUBACK received` at the sender and `standby` at the reader. A subscriber’s grant can still cap delivery. A level 1 retry may repeat a message. Repeating a state report differs from starting a machine twice. Check the recipient’s state before retrying an action.

Restart the subscriber with `--topic 'workshop/###0' 'workshop/+/mode##2'`. Confirm grants 0 and 2 in order. The broker takes the higher match for a live delivery, capped by the publisher’s level. Send again with `##1` and expect one copy at level 1. Try `##0` and `##2` and inspect both incoming headers. A malformed suffix such as `##1x` should fail. See the [reference](reference/README.md#connection-and-action-fields) for the complete syntax.

## 3. Make input predictable

Single quotes keep `'705 kPa'` together and preserve a literal such as `'cost $5'`. Double quotes let the shell substitute a variable while keeping the result in one argument.

Leave terminal 2 listening. In terminal 3 load [the machine report](examples/reading.json) only if it has the expected keys and five numbers.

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

The assignment is quiet. Immediately check `echo "$?"`. Option `-e` lets the shell distinguish a successful selection by status zero. On any other result stop and inspect the file. Option `-c` keeps the object on one line.

Inspect the result with `printf '%s\n' "$reading"` and run only the MQTTCLI publication from [Send the machine report](quickstart.md#2-send-the-machine-report) in terminal 3. Check all five values in terminal 2 without typing into the subscriber. Chapter 5 adds range checks.

## 4. Retain only replaceable state

Use `pub --retain=true` for the latest value a new subscriber needs immediately. Verify it by starting a reader after publication. An existing reader sees a live delivery. The [broker drill](../../mqttbroker/docs/quickstart.md) covers replacement and removal.

A retained zero is a value. A zero-length retained payload removes the saved copy. Never retain one-time commands such as `start`.

A clean client can receive a saved publication. The separate `session --retain-session` setting asks the broker to preserve session state for a stable client ID. On reconnection distinguish queued work and retained snapshots before treating a burst of messages as new measurements.

## 5. Publish a checked file

Keep the broker and [Quickstart monitor](quickstart.md#1-put-the-observer-in-place) running. Open `mqttcli/docs/examples/publish-reading.sh`. The [supplied script](examples/publish-reading.sh) uses Bash, jq and GNU timeout. Its body appears below without the interpreter line. Run the file itself in chapter 6.

The file must contain one flat JSON object, each required key once and five finite numbers. Temperature can be any such number. Load and coolant level range from 0 to 100 inclusive. Spindle and pump power must be nonnegative.

Creating a JSON object first can hide duplicate keys. With `--stream`, jq emits a path and value for each of the five fields and a final record containing just a path when the object closes. Option `-n` starts the filter without consuming the first record. `[inputs]` collects all records from the entire file. Two complete reports produce twelve records, so the length check rejects them. Only six records reach `fromstream(.[])`. The script then checks the reconstructed object, its sorted keys, types and ranges. Use these checks for unattended input.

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

In terminal 3 at the repository root send a complete sample, then try a file containing just the load. The second call checks for the specific validation status.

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

Expect `PUBACK received` and one complete report in terminal 2. Require `Incomplete reading rejected` for the second call. The script returns 65 for malformed or invalid input and 66 for a missing or unreadable file. It passes through tool failures. Status 126 or 127 can mean the command could not run or was missing. GNU timeout normally returns 124 on expiry and may return 137 after a forced kill. A timeout leaves delivery uncertain. Inspect the observer before repeating an action.

For supervised work set PATH explicitly, invoke the script from a private working directory and prevent concurrent runs. Assign each sensor a distinct ID with one producer per ID. Rehearse on a separate test topic. Stop the subscriber and broker with Ctrl+C.
