#!/usr/bin/env bash
source "$(dirname -- "$0")/environment.bash" || exit 1

if [[ " $* " != *" --dry-run "* ]]; then
    private_home mqttmcp
fi
exec "$bootstrap" mqttmcp provisioning/deployment.json "$@"
