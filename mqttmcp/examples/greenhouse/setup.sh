#!/usr/bin/env bash
source "$(dirname -- "$0")/environment.bash" || exit 1

check_programs

exec "$bootstrap" setup provisioning/deployment.json "$@"
