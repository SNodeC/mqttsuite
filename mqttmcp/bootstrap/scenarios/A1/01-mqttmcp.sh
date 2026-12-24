#!/usr/bin/env bash
set -euo pipefail
source "$(dirname "$0")/../common/session.bash"

begin 'Start MQTTMCP with HTTP on 3337 and launch its bridge.' 'MQTTMCP exited.'
use_thread

run jq '.transport="stdio"' "$RUNTIME_DIR/agent.json" > "$RUNTIME_DIR/stdio.json"
use_token agent
BRIDGE_COMMAND="$BRIDGE_BIN --config-file /dev/null --daemonize=false codex \
--bridge-first-frontend-controller=false --bridge-observer-reads=true \
--app-server-transport stdio --app-server-executable $CODEX_BIN --codex-home $CODEX_PROFILE \
codex-bridge --disabled=false local --sun-path $BRIDGE_SOCKET \
codex-bridge-stdio --disabled=false"
check_conversation "$RUNTIME_DIR/stdio.json"
run "$MQTTMCP_BIN" --config-file /dev/null --daemonize=false \
  session --client-id "mm-$SCENARIO" \
  in-mqtt remote --host 127.0.0.1 --port 1883 \
  mcp --broker mqtt --transport http --token-file "$RUNTIME_DIR/ordinary.token" \
  --agent-token-file "$RUNTIME_DIR/agent.token" "${MQTT_PUBLISH_OPTIONS[@]}" --agent-config "$RUNTIME_DIR/stdio.json" \
  mcp-http local --host 127.0.0.1 --port 3337 \
  agent-stdio remote --exec "$BRIDGE_COMMAND" 3>"$RUNTIME_DIR/ready"
