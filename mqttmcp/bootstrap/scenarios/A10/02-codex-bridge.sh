#!/usr/bin/env bash
set -euo pipefail
source "$(dirname "$0")/../common/session.bash"

begin 'Start Codex bridge and connect to the app-server.' 'Codex bridge exited.'
use_thread

run "$BRIDGE_BIN" --config-file /dev/null --daemonize=false codex \
  --bridge-first-frontend-controller=false --bridge-observer-reads=true \
  --app-server-transport unix \
  codex-bridge-app-server-unix remote --sun-path "$PROVIDER_SOCKET" \
  codex-bridge --disabled=false local --sun-path "$BRIDGE_SOCKET"
