#!/usr/bin/env bash
set -euo pipefail
SCENARIO=05.2
CASE_DIR=/home/voc/projects/snodec/build/codex/mqttsuite/operator/05.2
source "$(dirname "$0")/../../common/session.bash"

begin 'Show the saved thread.' 'Compare the ID in CodexUI and confirm broker coverage.'
show_thread
