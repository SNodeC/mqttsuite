#!/usr/bin/env bash
set -euo pipefail

python3 -B "$(dirname "$0")/src/check_examples.py"
exec "$(dirname "$0")/../../docs/build.sh" mqttmcp "$@"
