#!/usr/bin/env bash
set -euo pipefail
source "$(dirname "$0")/../common/session.bash"

begin 'Start Codex app-server on the Unix socket.' 'Codex app-server exited.'
use_thread

use_token ordinary
run "$CODEX_BIN" app-server --listen "unix://$PROVIDER_SOCKET"
