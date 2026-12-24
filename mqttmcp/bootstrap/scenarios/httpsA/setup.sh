#!/usr/bin/env bash
set -euo pipefail
source "$(dirname "$0")/../common/setup.bash"

prepare_profile A5 "$@"
issue_certificate
create_tokens
write_http_agent
register_http https://127.0.0.1:3338/mcp
