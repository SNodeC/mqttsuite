#!/usr/bin/env bash
set -euo pipefail
SCENARIO=06.1-https
CASE_DIR=/home/voc/projects/snodec/build/codex/mqttsuite/operator/06.1-https
source "$(dirname "$0")/../../../common/session.bash"

begin 'Start MQTTMCP on HTTPS port 3338.' 'mqttmcp exited.'
use_thread

check_conversation "$RUNTIME_DIR/agent.json"
run "$MQTTMCP_BIN" --config-file /dev/null --daemonize=false \
  session --client-id mm-06.1-https --keep-alive 60 --qos 0 \
  in-mqtt \
  remote --host 127.0.0.1 --port 1883 \
  mcp --broker mqtt --transport https \
  --ack-timeout-ms 10000 --max-messages 256 --max-bytes 1048576 \
  --max-incoming-payload-bytes 65536 --max-outgoing-payload-bytes 65536 \
  --token-file "$RUNTIME_DIR/ordinary.token" \
  --agent-token-file "$RUNTIME_DIR/agent.token" \
  --allow-publish 'test/out/#' \
  --agent-config "$RUNTIME_DIR/agent.json" \
  mcp-https local --host 127.0.0.1 --port 3338 \
  tls --cert "$RUNTIME_DIR/server.pem" --cert-key "$RUNTIME_DIR/server-key.pem" \
  agent-unix \
  remote --sun-path "$BRIDGE_SOCKET" 3>"$RUNTIME_DIR/ready"
