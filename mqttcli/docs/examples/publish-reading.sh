#!/usr/bin/env bash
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
