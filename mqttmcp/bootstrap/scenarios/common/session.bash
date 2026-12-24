# Shared by the setup, check and foreground terminal scripts.
scenario_directory=$(cd -- "$(dirname -- "$0")" && pwd)
scenario_key=${scenario_directory##*/}
BUILD_ROOT=/home/voc/projects/snodec/build/codex
CASE_DIR="$BUILD_ROOT/mqttsuite/operator/$scenario_key"
umask 077

run() {
    local argument line=
    for argument in "$@"; do
        if [[ $argument =~ ^[a-zA-Z0-9_./:=,+@%-]+$ ]]; then
            line+=" $argument"
        else
            line+=" ${argument@Q}"
        fi
    done
    printf '+%s\n' "$line" >&2
    "$@"
}

finish() {
    local status=$1

    case $status in
        0) printf '[%s] %s\n' "$scenario_key" "$summary" >&2 ;;
        130|143) printf '[%s] Stopped %s (exit %s).\n' "$scenario_key" "$activity" "$status" >&2 ;;
        *) printf '[%s] Failed (exit %s) — %s\n' "$scenario_key" "$status" "$activity" >&2 ;;
    esac
}

begin() {
    activity=${0##*/}
    summary=$2
    trap 'finish "$?"' EXIT
    trap 'exit 130' INT
    trap 'exit 143' TERM
    printf '[%s] %s\n' "$scenario_key" "$1" >&2
}

load_profile() {
    local directory=$CASE_DIR
    if [[ ! -r $directory/env.bash ]]; then
        printf 'Missing %s/env.bash. Run setup.sh first.\n' "$directory" >&2
        exit 1
    fi

    unset THREAD_ID MQTT_INPUT_PREFIX MQTT_REPLY_PREFIX MQTT_PUBLISH_OPTIONS
    source "$directory/env.bash"
    if [[ $CASE_DIR != "$directory" || $CODEX_HOME != "$directory/profile" || $CODEX_PROFILE != "$CODEX_HOME" ]]; then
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

show_thread() {
    use_thread
    run printf 'MQTT %s   %s\n' "$SCENARIO" "$THREAD_ID"
    if [[ -n ${MQTT_INPUT_PREFIX:-} ]]; then
        printf 'Subscribe to %s/#. Send 705 kPa to %s/line1/pressure.\n' "$MQTT_REPLY_PREFIX" "$MQTT_INPUT_PREFIX"
    fi
}

query_broker() {
    local tool
    use_token "$1"
    for tool in mqtt_status mqtt_subscriptions; do
        activity=$tool
        run snodec-mcp-client --config-file /dev/null --log-console stderr \
            mcp-client-http remote --host 127.0.0.1 --port 3337 \
            client --command call --name "$tool"
    done
}
