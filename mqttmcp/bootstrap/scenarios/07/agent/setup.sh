#!/usr/bin/env bash
set -euo pipefail
SCENARIO=07.1
CASE_DIR=/home/voc/projects/snodec/build/codex/mqttsuite/operator/07.1
source "$(dirname "$0")/../../common/setup.bash"

CODEX_BIN=/usr/lib/chatgpt/resources/codex
MQTTMCP_BIN=/home/voc/projects/snodec/build/codex/mqttsuite/agent-v4/mqttmcp/mqttmcp
BRIDGE_BIN=/home/voc/projects/snodec/build/codex/AISuite/agent-v4/sdk/bin/codex-bridge
CODEXUI_BIN=/home/voc/projects/snodec/build/codex/CodexUI/agent-v4/codex-ui
EXISTING_THREAD=''
CODEX_HOME="$CASE_DIR/profile"
WORKSPACE="$CASE_DIR/work"
instructions="$common/agent"
prepare_profile "$@"
activity='binding the saved thread'
run jq --arg id "$THREAD_ID" '.conversation=$id' > "$RUNTIME_DIR/agent.json" <<'JSON'
{
  "transport": "unix",
  "endpoint": "/codex",
  "policy": "turn",
  "startupMs": -1,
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
check_conversation "$RUNTIME_DIR/agent.json"
run "$CODEX_BIN" mcp add mqtt -- "$MQTTMCP_BIN" --config-file /dev/null --daemonize=false \
  session --keep-alive 60 --qos 0 \
  in-mqtt \
  remote --host 127.0.0.1 --port 1883 \
  mcp --broker mqtt --transport stdio \
  --ack-timeout-ms 10000 --max-messages 256 --max-bytes 1048576 \
  --max-incoming-payload-bytes 65536 --max-outgoing-payload-bytes 65536 \
  --allow-publish 'test/out/#' \
  --agent-config "$RUNTIME_DIR/agent.json" \
  agent-unix \
  remote --sun-path "$BRIDGE_SOCKET"
printf '\n[mcp_servers.mqtt.tools.mqtt_publish]\napproval_mode = "approve"\n' >> "$CODEX_HOME/config.toml"
run "$CODEX_BIN" mcp get mqtt
