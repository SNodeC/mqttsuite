#!/usr/bin/env bash
set -euo pipefail
SCENARIO=08.1-provider4
CASE_DIR=/home/voc/projects/snodec/build/codex/mqttsuite/operator/08.1-provider4
source "$(dirname "$0")/../../../common/session.bash"

begin 'Start the independent app-server.' 'app-server exited.'
use_thread

use_token agent
run "$CODEX_BIN" app-server --listen 'ws://127.0.0.1:4500'
