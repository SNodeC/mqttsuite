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
