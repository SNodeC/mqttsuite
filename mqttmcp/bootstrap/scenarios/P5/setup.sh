#!/usr/bin/env bash
set -euo pipefail
source "$(dirname "$0")/../common/setup.bash"

prepare_profile P5 "$@"
register_stdio session --client-id "tool-$SCENARIO" \
  in-mqtt remote --host 127.0.0.1 --port 1883 \
  mcp --broker mqtt --transport stdio --subscribe test/in --resource test/in
