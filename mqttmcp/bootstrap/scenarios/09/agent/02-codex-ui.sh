#!/usr/bin/env bash
set -euo pipefail
SCENARIO=09.1
CASE_DIR=/home/voc/projects/snodec/build/codex/mqttsuite/operator/09.1
source "$(dirname "$0")/../../common/session.bash"

begin 'Join the bridge from CodexUI.' 'codex-ui exited.'
use_thread

printf 'Select the saved conversation and leave control with MQTTMCP. Use thread %s.\n' "$THREAD_ID" >&2
run "$CODEXUI_BIN" --config-file /dev/null \
  codex-ui-unix remote --sun-path "$BRIDGE_SOCKET"
