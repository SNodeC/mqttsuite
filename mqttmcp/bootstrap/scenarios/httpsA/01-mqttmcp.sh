#!/usr/bin/env bash
set -euo pipefail
source "$(dirname "$0")/../common/session.bash"

begin 'Start MQTTMCP with HTTPS on 3338.' 'MQTTMCP exited.'
use_thread

check_conversation "$RUNTIME_DIR/agent.json"
run "$MQTTMCP_BIN" --config-file /dev/null --daemonize=false \
  session --client-id "mm-$SCENARIO" \
  in-mqtt remote --host 127.0.0.1 --port 1883 \
  mcp --broker mqtt --transport https --token-file "$RUNTIME_DIR/ordinary.token" \
  --agent-token-file "$RUNTIME_DIR/agent.token" "${MQTT_PUBLISH_OPTIONS[@]}" --agent-config "$RUNTIME_DIR/agent.json" \
  mcp-https local --host 127.0.0.1 --port 3338 \
    tls --cert "$RUNTIME_DIR/server.pem" --cert-key "$RUNTIME_DIR/server-key.pem" \
  agent-unix remote --sun-path "$BRIDGE_SOCKET" 3>"$RUNTIME_DIR/ready"
