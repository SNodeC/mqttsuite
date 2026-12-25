#!/usr/bin/env bash
set -euo pipefail
SCENARIO=09.1
CASE_DIR=/home/voc/projects/snodec/build/codex/mqttsuite/operator/09.1
source "$(dirname "$0")/../../common/session.bash"

begin 'Start MQTTMCP on HTTP port 3337.' 'mqttmcp exited.'
use_thread

check_conversation "$RUNTIME_DIR/agent.json"
BRIDGE_COMMAND="$BRIDGE_BIN --config-file /dev/null --daemonize=false codex \
  --bridge-first-frontend-controller=false --bridge-observer-reads=true \
  --app-server-transport stdio --app-server-executable $CODEX_BIN --codex-home $CODEX_PROFILE \
  codex-bridge --disabled=false local --sun-path $BRIDGE_SOCKET \
  codex-bridge-stdio --disabled=false"
use_token agent
run "$MQTTMCP_BIN" --config-file /dev/null --daemonize=false \
  session --client-id mm-09.1 --keep-alive 60 --qos 0 \
  in-mqtt \
  remote --host 127.0.0.1 --port 1883 \
  mcp --broker mqtt --transport http \
  --ack-timeout-ms 10000 --max-messages 256 --max-bytes 1048576 \
  --max-incoming-payload-bytes 65536 --max-outgoing-payload-bytes 65536 \
  --token-file "$RUNTIME_DIR/ordinary.token" \
  --agent-token-file "$RUNTIME_DIR/agent.token" \
  --allow-publish 'test/out/#' \
  --agent-config "$RUNTIME_DIR/agent.json" \
  mcp-http local --host 127.0.0.1 --port 3337 \
  agent-stdio remote --exec "$BRIDGE_COMMAND" 3>"$RUNTIME_DIR/ready"
