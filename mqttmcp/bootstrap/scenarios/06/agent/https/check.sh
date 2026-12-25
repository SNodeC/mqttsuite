#!/usr/bin/env bash
set -euo pipefail
SCENARIO=06.1-https
CASE_DIR=/home/voc/projects/snodec/build/codex/mqttsuite/operator/06.1-https
source "$(dirname "$0")/../../../common/session.bash"

begin 'Show the saved thread and inspect the listener.' 'Compare the ID in CodexUI and confirm broker coverage.'
show_thread
check_conversation "$RUNTIME_DIR/agent.json"
run cat "$RUNTIME_DIR/ready"
