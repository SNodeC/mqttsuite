#!/usr/bin/env bash
set -euo pipefail
source "$(dirname "$0")/../common/setup.bash"

prepare_profile P8 "$@"
create_tokens
register_http http://127.0.0.1:3337/mcp
