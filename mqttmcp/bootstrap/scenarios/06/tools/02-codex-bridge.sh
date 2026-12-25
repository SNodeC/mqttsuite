#!/usr/bin/env bash
set -euo pipefail
SCENARIO=06.2
CASE_DIR=/home/voc/projects/snodec/build/codex/mqttsuite/operator/06.2
source "$(dirname "$0")/../../common/session.bash"

begin 'Start the shared bridge.' 'codex-bridge exited.'
use_thread

use_token ordinary
run "$BRIDGE_BIN" --config-file /dev/null --daemonize=false codex \
  --app-server-transport stdio --app-server-executable "$CODEX_BIN" --codex-home "$CODEX_PROFILE" \
  codex-bridge --disabled=false local --sun-path "$BRIDGE_SOCKET"
