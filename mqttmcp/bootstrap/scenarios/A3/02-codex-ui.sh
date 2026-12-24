#!/usr/bin/env bash
set -euo pipefail
source "$(dirname "$0")/../common/session.bash"

begin 'Start CodexUI and launch the bridge.' 'CodexUI exited.'
use_thread

printf 'Select MQTT %s (%s).\n' "$SCENARIO" "$THREAD_ID" >&2
use_token agent
BRIDGE_COMMAND="$BRIDGE_BIN --config-file /dev/null --daemonize=false codex \
--bridge-first-frontend-controller=false --bridge-observer-reads=true \
--app-server-transport stdio --app-server-executable $CODEX_BIN --codex-home $CODEX_PROFILE \
codex-bridge --disabled=false local --sun-path $BRIDGE_SOCKET \
codex-bridge-stdio --disabled=false"
run "$CODEXUI_BIN" --config-file /dev/null codex-ui-unix --disabled=true \
  codex-ui-stdio --disabled=false remote --exec "$BRIDGE_COMMAND"
