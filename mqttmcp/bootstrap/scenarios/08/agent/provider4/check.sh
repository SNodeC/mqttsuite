#!/usr/bin/env bash
set -euo pipefail
SCENARIO=08.1-provider4
CASE_DIR=/home/voc/projects/snodec/build/codex/mqttsuite/operator/08.1-provider4
source "$(dirname "$0")/../../../common/session.bash"

begin 'Show the saved thread and inspect the listener.' 'Compare the ID in CodexUI and confirm broker coverage.'
show_thread
check_conversation "$RUNTIME_DIR/agent.json"
query_broker agent 3337
