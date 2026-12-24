#!/usr/bin/env bash
set -euo pipefail
source "$(dirname "$0")/../common/session.bash"

begin 'Start MQTTMCP with HTTP on 3337.' 'MQTTMCP exited.'
use_thread

run "$MQTTMCP_BIN" --config-file /dev/null --daemonize=false \
  session --client-id "mm-$SCENARIO" \
  in-mqtt remote --host 127.0.0.1 --port 1883 \
  mcp --broker mqtt --transport http --token-file "$RUNTIME_DIR/ordinary.token" \
  --subscribe test/in --resource test/in \
  mcp-http local --host 127.0.0.1 --port 3337
