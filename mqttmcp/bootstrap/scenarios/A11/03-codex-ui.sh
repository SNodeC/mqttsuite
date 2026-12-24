#!/usr/bin/env bash
set -euo pipefail
source "$(dirname "$0")/../common/session.bash"

begin 'Start CodexUI and join the bridge.' 'CodexUI exited.'
use_thread

printf 'Select MQTT %s (%s).\n' "$SCENARIO" "$THREAD_ID" >&2
test -S "$BRIDGE_SOCKET" || { echo "Bridge socket not ready"; exit 1; }
run "$CODEXUI_BIN" --config-file /dev/null codex-ui-unix remote --sun-path "$BRIDGE_SOCKET"
