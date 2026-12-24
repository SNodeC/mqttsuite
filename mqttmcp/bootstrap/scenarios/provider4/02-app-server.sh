#!/usr/bin/env bash
set -euo pipefail
source "$(dirname "$0")/../common/session.bash"

begin 'Start Codex app-server on loopback port 4500.' 'Codex app-server exited.'
use_thread

use_token agent
run "$CODEX_BIN" app-server --listen ws://127.0.0.1:4500
