#!/usr/bin/env bash
set -eu
directory=$(dirname -- "$0")
exec "$directory/../../../../bootstrap.sh" app-server "$directory/deployment.json" "$@"
