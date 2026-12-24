#!/usr/bin/env bash
set -euo pipefail
source "$(dirname "$0")/../common/setup.bash"

prepare_profile A11 "$@"
write_stdio_agent stdio
BRIDGE_COMMAND="$BRIDGE_BIN --config-file /dev/null --daemonize=false codex \
--bridge-first-frontend-controller=false --bridge-observer-reads=true \
--app-server-transport unix \
codex-bridge-app-server-unix remote --sun-path $PROVIDER_SOCKET \
codex-bridge --disabled=false local --sun-path $BRIDGE_SOCKET \
codex-bridge-stdio --disabled=false"
check_conversation "$RUNTIME_DIR/agent.json"
register_stdio in-mqtt remote --host 127.0.0.1 --port 1883 \
  mcp --broker mqtt --transport stdio "${MQTT_PUBLISH_OPTIONS[@]}" --agent-config "$RUNTIME_DIR/agent.json" \
  agent-stdio remote --exec "$BRIDGE_COMMAND"
