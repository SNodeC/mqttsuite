#!/usr/bin/env bash
source "$(dirname -- "$0")/environment.bash" || exit 1

# Expose only the finished film alongside the existing dashboard and console.
web_root="$PWD/static"
film=/tmp/greenhouse-film/MQTTMCP-Greenhouse.mp4
if [[ -f $film && -r $film ]] && exec 8<"$film"; then
    if [[ -f /proc/self/fd/8 && -O /proc/self/fd/8 ]] &&
        [[ $(dd if=/proc/self/fd/8 bs=1 skip=4 count=4 status=none) == ftyp ]]; then
        web_root="$PWD/runtime/broker/web"
    fi
fi
broker=(mqttbroker --config-file "$PWD/dashboard.conf" --daemonize=false --log-level=3
        broker --mqtt-session-store "$PWD/runtime/broker/session.json" --html-root "$web_root"
        in-mqtt socket --retry=false in-http socket --retry=false)

if [[ $# == 1 && $1 == --dry-run ]]; then
    printf '%q ' "${broker[@]}"
    printf '\n'
elif [[ $# == 0 ]]; then
    private_home broker
    if [[ $web_root != "$PWD/static" ]]; then
        mkdir -p "$web_root/greenhouse"
        ln -sfn -- "$PWD/static/"{index.html,mqtt-dashboard.css,mqtt-dashboard.js} "$web_root/"
        ln -sfn -- "$PWD/static/greenhouse/"{index.html,documentation.html,documentation.pdf} "$web_root/greenhouse/"
        ln -sfn -- /proc/self/fd/8 "$web_root/greenhouse/MQTTMCP-Greenhouse.mp4"
    fi
    exec "${broker[@]}"
else
    echo "Usage: $0 [--dry-run]" >&2
    exit 2
fi
