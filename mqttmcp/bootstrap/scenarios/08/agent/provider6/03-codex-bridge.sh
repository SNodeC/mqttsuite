#!/usr/bin/env bash
set -eu
directory=$(dirname -- "$0")
exec "$directory/../../../../bootstrap.sh" bridge "$directory/deployment.json" "$@"
