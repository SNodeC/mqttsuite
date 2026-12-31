#!/usr/bin/env bash
source "$(dirname -- "$0")/environment.bash" || exit 1

exec "$bootstrap" codex-ui provisioning/deployment.json "$@"
