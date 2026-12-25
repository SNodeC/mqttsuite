#!/usr/bin/env bash
set -euo pipefail
SCENARIO=05.1
CASE_DIR=/home/voc/projects/snodec/build/codex/mqttsuite/operator/05.1
source "$(dirname "$0")/../../common/session.bash"

begin 'Start the shared bridge.' 'codex-bridge exited.'
use_thread

run "$BRIDGE_BIN" --config-file /dev/null --daemonize=false codex \
  --bridge-first-frontend-controller=false --bridge-observer-reads=true \
  --app-server-transport stdio --app-server-executable "$CODEX_BIN" --codex-home "$CODEX_PROFILE" \
  codex-bridge --disabled=false local --sun-path "$BRIDGE_SOCKET"
