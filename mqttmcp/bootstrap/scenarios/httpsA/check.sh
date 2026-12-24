#!/usr/bin/env bash
set -euo pipefail
source "$(dirname "$0")/../common/session.bash"

begin 'Show the thread and agent readiness file.' 'Readiness file shown. Check broker coverage separately.'
show_thread
run cat "$RUNTIME_DIR/ready"
