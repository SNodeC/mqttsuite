#!/usr/bin/env bash
set -euo pipefail
source "$(dirname "$0")/../common/session.bash"

begin 'Show the thread for CodexUI.' 'Thread ID shown. Compare it with the selected row.'
show_thread
