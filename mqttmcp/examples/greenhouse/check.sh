#!/usr/bin/env bash
source "$(dirname -- "$0")/environment.bash" || exit 1

exec "$bootstrap" check provisioning/deployment.json "$@"
