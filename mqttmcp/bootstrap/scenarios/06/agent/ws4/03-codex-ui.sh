#!/usr/bin/env bash
set -eu
directory=$(dirname -- "$0")
exec "$directory/../../../../bootstrap.sh" codex-ui "$directory/deployment.json" "$@"
