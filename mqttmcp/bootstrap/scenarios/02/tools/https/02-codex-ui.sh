#!/usr/bin/env bash
set -euo pipefail
SCENARIO=02.2-https
CASE_DIR=/home/voc/projects/snodec/build/codex/mqttsuite/operator/02.2-https
source "$(dirname "$0")/../../../common/session.bash"

begin 'Start CodexUI and launch the bridge.' 'codex-ui exited.'
use_thread

printf 'Select the saved conversation and keep control. Use thread %s.\n' "$THREAD_ID" >&2
use_token ordinary
BRIDGE_COMMAND="$BRIDGE_BIN --config-file /dev/null --daemonize=false codex \
  --app-server-transport stdio --app-server-executable $CODEX_BIN --codex-home $CODEX_PROFILE \
  codex-bridge --disabled=true \
  codex-bridge-stdio --disabled=false"
run "$CODEXUI_BIN" --config-file /dev/null \
  codex-ui-unix --disabled=true \
  codex-ui-stdio --disabled=false remote --exec "$BRIDGE_COMMAND"
