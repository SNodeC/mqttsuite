#!/usr/bin/env bash
set -euo pipefail
source "$(dirname "$0")/../common/setup.bash"

prepare_profile P2 "$@"
issue_certificate
create_tokens
register_http https://127.0.0.1:3338/mcp
