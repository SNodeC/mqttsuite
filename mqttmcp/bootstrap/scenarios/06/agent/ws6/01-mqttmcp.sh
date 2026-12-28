#!/usr/bin/env bash
set -eu
directory=$(dirname -- "$0")
exec "$directory/../../../../bootstrap.sh" mqttmcp "$directory/deployment.json" "$@"
