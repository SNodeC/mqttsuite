#!/usr/bin/env bash
set -euo pipefail
SCENARIO=08.1-provider6
CASE_DIR=/home/voc/projects/snodec/build/codex/mqttsuite/operator/08.1-provider6
source "$(dirname "$0")/../../../common/session.bash"

begin 'Start the shared bridge.' 'codex-bridge exited.'
use_thread

run "$BRIDGE_BIN" --config-file /dev/null --daemonize=false codex \
  --bridge-first-frontend-controller=false --bridge-observer-reads=true \
  --app-server-transport websocket-ipv6 \
  codex-bridge-app-server-websocket-ipv6 remote --host ::1 --port 4500 \
  codex-bridge --disabled=false local --sun-path "$BRIDGE_SOCKET"
