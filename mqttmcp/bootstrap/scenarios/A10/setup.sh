#!/usr/bin/env bash
set -euo pipefail
source "$(dirname "$0")/../common/setup.bash"

prepare_profile A10 "$@"
write_stdio_agent unix
check_conversation "$RUNTIME_DIR/agent.json"
register_stdio in-mqtt remote --host 127.0.0.1 --port 1883 \
  mcp --broker mqtt --transport stdio "${MQTT_PUBLISH_OPTIONS[@]}" --agent-config "$RUNTIME_DIR/agent.json" \
  agent-unix remote --sun-path "$BRIDGE_SOCKET"
