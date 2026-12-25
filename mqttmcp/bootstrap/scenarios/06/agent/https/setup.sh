#!/usr/bin/env bash
set -euo pipefail
SCENARIO=06.1-https
CASE_DIR=/home/voc/projects/snodec/build/codex/mqttsuite/operator/06.1-https
source "$(dirname "$0")/../../../common/setup.bash"

CODEX_BIN=/usr/lib/chatgpt/resources/codex
MQTTMCP_BIN=/home/voc/projects/snodec/build/codex/mqttsuite/agent-v4/mqttmcp/mqttmcp
BRIDGE_BIN=/home/voc/projects/snodec/build/codex/AISuite/agent-v4/sdk/bin/codex-bridge
CODEXUI_BIN=/home/voc/projects/snodec/build/codex/CodexUI/agent-v4/codex-ui
EXISTING_THREAD=''
CODEX_HOME="$CASE_DIR/profile"
WORKSPACE="$CASE_DIR/work"
instructions="$common/agent"
prepare_profile "$@"
issue_certificate
create_tokens
activity='binding the saved thread'
run jq --arg id "$THREAD_ID" '.conversation=$id' > "$RUNTIME_DIR/agent.json" <<'JSON'
{
  "transport": "unix",
  "endpoint": "/codex",
  "policy": "turn",
  "startupMs": -1,
  "readyFd": 3,
  "capacity": 1,
  "intervalMs": 1000,
  "maxAgeMs": 60000,
  "maxBytes": 8192,
  "maxBackoffSeconds": 60,
  "allowSubscribe": [
    "test/in/#"
  ],
  "commissions": [
    {
      "source": 7,
      "namespace": "mqttmcp",
      "name": "sensor",
      "filter": "test/in/#",
      "qos": 1,
      "retained": false,
      "rawBytes": 4096,
      "documentBytes": 8192
    }
  ]
}
JSON
activity='registering mqtt'
run "$CODEX_BIN" mcp add mqtt --url https://127.0.0.1:3338/mcp \
  --bearer-token-env-var MCP_BEARER_TOKEN
printf '\n[mcp_servers.mqtt.tools.mqtt_publish]\napproval_mode = "approve"\n' >> "$CODEX_HOME/config.toml"
run "$CODEX_BIN" mcp get mqtt
