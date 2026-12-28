# Shared by setup, check and the independent foreground terminals.
common=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
umask 077

finish() {
    local status=$1

    case $status in
        0) printf '[%s] %s\n' "$scenario_key" "$summary" >&2 ;;
        130|143|241|254) printf '[%s] Stopped %s (exit %s).\n' "$scenario_key" "$activity" "$status" >&2 ;;
        *) printf '[%s] Failed (exit %s) — %s\n' "$scenario_key" "$status" "$activity" >&2 ;;
    esac
}

begin() {
    activity=$role
    summary=$2
    trap 'finish "$?"' EXIT
    trap 'exit 130' INT
    trap 'exit 143' TERM
    printf '[%s] %s\n' "$scenario_key" "$1" >&2
}

load_profile() {
    local directory=$CASE_DIR
    if [[ ! -r $directory/env.bash ]]; then
        printf 'Missing %s/env.bash. Run the setup role first.\n' "$directory" >&2
        exit 1
    fi

    unset THREAD_ID
    source "$directory/env.bash"
    if [[ $CASE_DIR != "$directory" || $SCENARIO != "$scenario_key" || $(realpath -m "$CODEX_HOME") == "$(realpath -m "$HOME/.codex")" || $CODEX_PROFILE != "$CODEX_HOME" ]]; then
        printf 'Wrong profile in %s/env.bash.\n' "$directory" >&2
        exit 1
    fi
}

use_thread() {
    load_profile
    if [[ -z ${THREAD_ID:-} ]]; then
        printf 'No saved thread in %s. Inspect setup before continuing.\n' "$CASE_DIR" >&2
        exit 1
    fi
}

use_token() {
    MCP_BEARER_TOKEN=$(<"$RUNTIME_DIR/$1.token")
    test -n "$MCP_BEARER_TOKEN" || { printf 'Empty %s token.\n' "$1" >&2; exit 1; }
    export MCP_BEARER_TOKEN
}

check_conversation() {
    if ! run jq -e --arg id "$THREAD_ID" '.conversation == $id' "$1" >/dev/null; then
        printf 'Cannot confirm thread %s in %s.\n' "$THREAD_ID" "$1" >&2
        exit 1
    fi
}

query_broker() {
    local tool
    use_token "$1"
    for tool in mqtt_status mqtt_subscriptions; do
        activity=$tool
        launch snodec-mcp-client --config-file /dev/null --log-console stderr \
            mcp-client-http remote --host "$(setting mqttmcp host)" --port "$(setting mqttmcp port)" \
            client --command call --name "$tool"
    done
}
