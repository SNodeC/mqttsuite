#!/usr/bin/env bash
set -euo pipefail
source "$(dirname "$0")/../common/session.bash"

begin 'Start Codex bridge and connect to the app-server.' 'Codex bridge exited.'
use_thread

run "$BRIDGE_BIN" --config-file /dev/null --daemonize=false \
  codex --bridge-first-frontend-controller=false --app-server-transport websocket-ipv4 \
  codex-bridge-app-server-websocket-ipv4 remote --host 127.0.0.1 --port 4500 \
  codex-bridge --disabled=false local --sun-path "$BRIDGE_SOCKET"
