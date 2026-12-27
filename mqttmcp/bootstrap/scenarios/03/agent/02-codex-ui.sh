#!/usr/bin/env bash
set -euo pipefail
SCENARIO=03.1
CASE_DIR=/home/voc/projects/snodec/build/codex/mqttsuite/operator/03.1
source "$(dirname "$0")/../../common/session.bash"

begin 'Start CodexUI and launch the bridge.' 'codex-ui exited.'
use_thread

printf 'Claim control and select the saved row to resume. MQTTMCP can keep running. Use thread %s.\n' "$THREAD_ID" >&2
BRIDGE_COMMAND="$BRIDGE_BIN --config-file /dev/null --daemonize=false codex \
  --bridge-shared-control=true --bridge-observer-reads=true \
  --app-server-transport unix \
  codex-bridge-app-server-unix remote --sun-path $PROVIDER_SOCKET \
  codex-bridge --disabled=false local --sun-path $BRIDGE_SOCKET \
  codex-bridge-stdio --disabled=false"
run "$CODEXUI_BIN" --config-file /dev/null \
  codex-ui-unix --disabled=true \
  codex-ui-stdio --disabled=false remote --exec "$BRIDGE_COMMAND"
