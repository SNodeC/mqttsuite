#!/usr/bin/env bash
set -euo pipefail
SCENARIO=08.1
CASE_DIR=/home/voc/projects/snodec/build/codex/mqttsuite/operator/08.1
source "$(dirname "$0")/../../common/session.bash"

begin 'Start the independent app-server.' 'app-server exited.'
use_thread

use_token agent
run "$CODEX_BIN" app-server --listen "unix://$PROVIDER_SOCKET"
