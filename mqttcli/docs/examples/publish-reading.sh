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
