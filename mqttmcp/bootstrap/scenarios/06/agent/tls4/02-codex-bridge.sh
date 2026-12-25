#!/usr/bin/env bash
set -euo pipefail
SCENARIO=06.1-tls4
CASE_DIR=/home/voc/projects/snodec/build/codex/mqttsuite/operator/06.1-tls4
source "$(dirname "$0")/../../../common/session.bash"

begin 'Start the shared bridge.' 'codex-bridge exited.'
use_thread

use_token agent
run "$BRIDGE_BIN" --config-file /dev/null --daemonize=false codex \
  --bridge-first-frontend-controller=false --bridge-observer-reads=true \
  --app-server-transport stdio --app-server-executable "$CODEX_BIN" --codex-home "$CODEX_PROFILE" \
  codex-bridge --disabled=true \
  codex-bridge-tls-ipv4 --disabled=false \
  tls --cert "$RUNTIME_DIR/server.pem" --cert-key "$RUNTIME_DIR/server-key.pem" \
  local --host 127.0.0.1 --port 4600
