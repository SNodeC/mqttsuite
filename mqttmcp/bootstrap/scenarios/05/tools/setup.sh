#!/usr/bin/env bash
set -euo pipefail
SCENARIO=05.2
CASE_DIR=/home/voc/projects/snodec/build/codex/mqttsuite/operator/05.2
source "$(dirname "$0")/../../common/setup.bash"

CODEX_BIN=/usr/lib/chatgpt/resources/codex
MQTTMCP_BIN=/home/voc/projects/snodec/build/codex/mqttsuite/agent-v4/mqttmcp/mqttmcp
BRIDGE_BIN=/home/voc/projects/snodec/build/codex/AISuite/agent-v4/sdk/bin/codex-bridge
CODEXUI_BIN=/home/voc/projects/snodec/build/codex/CodexUI/agent-v4/codex-ui
EXISTING_THREAD=''
CODEX_HOME="$CASE_DIR/profile"
WORKSPACE="$CASE_DIR/work"
instructions="$common/tools"
prepare_profile "$@"
activity='registering mqtt'
run "$CODEX_BIN" mcp add mqtt -- "$MQTTMCP_BIN" --config-file /dev/null --daemonize=false \
  session --client-id mm-05.2 --keep-alive 60 --qos 0 \
  in-mqtt \
  remote --host 127.0.0.1 --port 1883 \
  mcp --broker mqtt --transport stdio \
  --ack-timeout-ms 10000 --max-messages 256 --max-bytes 1048576 \
  --max-incoming-payload-bytes 65536 --max-outgoing-payload-bytes 65536 \
  --subscribe 'test/in' --resource 'test/in'
run "$CODEX_BIN" mcp get mqtt
