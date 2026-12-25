#!/usr/bin/env bash
set -euo pipefail
SCENARIO=02.2-https
CASE_DIR=/home/voc/projects/snodec/build/codex/mqttsuite/operator/02.2-https
source "$(dirname "$0")/../../../common/setup.bash"

CODEX_BIN=/usr/lib/chatgpt/resources/codex
MQTTMCP_BIN=/home/voc/projects/snodec/build/codex/mqttsuite/agent-v4/mqttmcp/mqttmcp
BRIDGE_BIN=/home/voc/projects/snodec/build/codex/AISuite/agent-v4/sdk/bin/codex-bridge
CODEXUI_BIN=/home/voc/projects/snodec/build/codex/CodexUI/agent-v4/codex-ui
EXISTING_THREAD=''
CODEX_HOME="$CASE_DIR/profile"
WORKSPACE="$CASE_DIR/work"
instructions="$common/tools"
prepare_profile "$@"
issue_certificate
create_tokens
activity='registering mqtt'
run "$CODEX_BIN" mcp add mqtt --url https://127.0.0.1:3338/mcp \
  --bearer-token-env-var MCP_BEARER_TOKEN
run "$CODEX_BIN" mcp get mqtt
