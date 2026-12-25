#!/usr/bin/env bash
set -euo pipefail
SCENARIO=08.2
CASE_DIR=/home/voc/projects/snodec/build/codex/mqttsuite/operator/08.2
source "$(dirname "$0")/../../common/session.bash"

begin 'Show the saved thread and inspect the listener.' 'Compare the ID in CodexUI and confirm broker coverage.'
show_thread
query_broker ordinary 3337
