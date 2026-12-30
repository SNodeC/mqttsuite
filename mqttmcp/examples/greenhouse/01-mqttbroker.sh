#!/usr/bin/env bash
source "$(dirname -- "$0")/environment.bash" || exit 1

# Serve the MQTTBroker dashboard and Greenhouse Console from the same HTTP listener.
broker=(mqttbroker --config-file "$PWD/dashboard.conf" --daemonize=false --log-level=3
        broker --mqtt-session-store "$PWD/runtime/broker/session.json" --html-root "$PWD/static"
        in-mqtt socket --retry=false in-http socket --retry=false)

if [[ $# == 1 && $1 == --dry-run ]]; then
    printf '%q ' "${broker[@]}"
    printf '\n'
elif [[ $# == 0 ]]; then
    private_home broker
    exec "${broker[@]}"
else
    echo "Usage: $0 [--dry-run]" >&2
    exit 2
fi
