#!/usr/bin/env bash
set -euo pipefail
SCENARIO=11.1
CASE_DIR=/home/voc/projects/snodec/build/codex/mqttsuite/operator/11.1
source "$(dirname "$0")/../../common/session.bash"

begin 'Resume the saved conversation without sending a prompt.' 'session-client exited.'
use_thread

export PROVIDER_SOCKET THREAD_ID
run python3 "$common/resume.py"
