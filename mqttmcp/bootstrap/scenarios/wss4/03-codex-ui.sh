#!/usr/bin/env bash
set -euo pipefail
source "$(dirname "$0")/../common/session.bash"

begin 'Start CodexUI and join the bridge.' 'CodexUI exited.'
use_thread

printf 'Select MQTT %s (%s).\n' "$SCENARIO" "$THREAD_ID" >&2
run "$CODEXUI_BIN" --config-file /dev/null \
  codex-ui --bridge-websocket-endpoint /codex \
  codex-ui-unix --disabled=true \
  codex-ui-wss-ipv4 --disabled=false \
  tls --ca-cert "$RUNTIME_DIR/ca.pem" --sni localhost \
  remote --host 127.0.0.1 --port 4600
