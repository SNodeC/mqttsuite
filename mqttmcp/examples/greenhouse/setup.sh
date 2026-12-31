#!/usr/bin/env bash
source "$(dirname -- "$0")/environment.bash" || exit 1

for program in mqttbroker mqttmcp codex-bridge codex-ui snodec-mcp-client codex jq openssl python3; do
    command -v "$program" >/dev/null || { echo "Missing $program" >&2; exit 1; }
done

help=$(mqttmcp --config-file /dev/null mcp --help 2>&1 || :)
if [[ $help != *--agent-config* || $help != *--agent-token-file* ]]; then
    echo "The installed MQTTMCP needs MQTTMCP_AGENT=ON." >&2
    exit 1
fi

exec "$bootstrap" setup provisioning/deployment.json "$@"
