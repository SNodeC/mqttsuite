#!/usr/bin/env bash
set -euo pipefail

exec "$(dirname "$0")/../../docs/build.sh" mqttmcp "$@"
