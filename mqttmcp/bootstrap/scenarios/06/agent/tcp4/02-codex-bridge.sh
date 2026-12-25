#!/usr/bin/env bash
set -euo pipefail
SCENARIO=06.1-tcp4
CASE_DIR=/home/voc/projects/snodec/build/codex/mqttsuite/operator/06.1-tcp4
source "$(dirname "$0")/../../../common/session.bash"

begin 'Start the shared bridge.' 'codex-bridge exited.'
use_thread

use_token agent
run "$BRIDGE_BIN" --config-file /dev/null --daemonize=false codex \
  --bridge-first-frontend-controller=false --bridge-observer-reads=true \
  --app-server-transport stdio --app-server-executable "$CODEX_BIN" --codex-home "$CODEX_PROFILE" \
  codex-bridge --disabled=true \
  codex-bridge-ipv4 --disabled=false \
  local --host 127.0.0.1 --port 4600
