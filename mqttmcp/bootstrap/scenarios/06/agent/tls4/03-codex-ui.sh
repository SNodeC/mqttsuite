#!/usr/bin/env bash
set -euo pipefail
SCENARIO=06.1-tls4
CASE_DIR=/home/voc/projects/snodec/build/codex/mqttsuite/operator/06.1-tls4
source "$(dirname "$0")/../../../common/session.bash"

begin 'Join the bridge from CodexUI.' 'codex-ui exited.'
use_thread

printf 'Select the saved conversation. Claim control to respond while MQTTMCP runs. Use thread %s.\n' "$THREAD_ID" >&2
run "$CODEXUI_BIN" --config-file /dev/null \
  codex-ui-unix --disabled=true \
  codex-ui-tls-ipv4 --disabled=false \
  tls --ca-cert "$RUNTIME_DIR/ca.pem" --sni localhost \
  remote --host 127.0.0.1 --port 4600
