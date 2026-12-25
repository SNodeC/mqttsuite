#!/usr/bin/env bash
set -euo pipefail
SCENARIO=11.1
CASE_DIR=/home/voc/projects/snodec/build/codex/mqttsuite/operator/11.1
source "$(dirname "$0")/../../common/session.bash"

begin 'Show the saved thread.' 'Compare the ID in CodexUI and confirm broker coverage.'
show_thread
check_conversation "$RUNTIME_DIR/agent.json"
