#!/usr/bin/env bash
set -euo pipefail
source "$(dirname "$0")/../common/setup.bash"

prepare_profile A5 "$@"
issue_certificate
create_tokens
write_http_agent
register_http http://127.0.0.1:3337/mcp
