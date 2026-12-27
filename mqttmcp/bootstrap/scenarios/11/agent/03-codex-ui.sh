#!/usr/bin/env bash
set -euo pipefail
SCENARIO=11.1
CASE_DIR=/home/voc/projects/snodec/build/codex/mqttsuite/operator/11.1
source "$(dirname "$0")/../../common/session.bash"

begin 'Join the bridge from CodexUI.' 'codex-ui exited.'
use_thread

printf 'Select the saved conversation. Claim control to respond while MQTTMCP runs. Use thread %s.\n' "$THREAD_ID" >&2
test -S "$BRIDGE_SOCKET" || { echo "Bridge socket not ready" >&2; exit 1; }
run "$CODEXUI_BIN" --config-file /dev/null \
  codex-ui-unix remote --sun-path "$BRIDGE_SOCKET"
