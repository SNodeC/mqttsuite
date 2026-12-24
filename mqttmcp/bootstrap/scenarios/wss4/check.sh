#!/usr/bin/env bash
set -euo pipefail
source "$(dirname "$0")/../common/session.bash"

begin 'Show the thread, broker status and subscriptions.' 'Status returned. Check connection and the active input filter.'
show_thread
query_broker agent
