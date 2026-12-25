# The entry point supplies the recipe, private directory and executable paths.
source "${BASH_SOURCE[0]%/*}/session.bash"

create_profile() {
    run mkdir -p "${CASE_DIR%/*}"
    run mkdir -m 700 "$CASE_DIR"
    run mkdir -m 700 "$CASE_DIR"/{run,ui}
    if [[ -z $EXISTING_THREAD ]]; then
        run mkdir -m 700 "$CASE_DIR"/{profile,work}
    fi
    {
        printf 'umask 077\n'
        local key
        for key in SCENARIO CASE_DIR CODEX_BIN MQTTMCP_BIN BRIDGE_BIN CODEXUI_BIN CODEX_HOME WORKSPACE; do
            printf '%s=%q\n' "$key" "${!key}"
        done
        cat <<'ENV'
export CODEX_HOME
export CODEXUI_SETTINGS_DIRECTORY="$CASE_DIR/ui"
unset CODEX_THREAD_ID CODEX_SESSION_ID CODEXUI_MANAGER_SOCKET
unset CODEXUI_PROFILE_NAME CODEXUI_PROFILE_ID MCP_BEARER_TOKEN
CODEX_PROFILE="$CODEX_HOME"
RUNTIME_DIR="$CASE_DIR/run"
BRIDGE_SOCKET="$RUNTIME_DIR/bridge.sock"
PROVIDER_SOCKET="$RUNTIME_DIR/provider.sock"
if test -f "$CASE_DIR/thread-id"; then
    THREAD_ID=$(<"$CASE_DIR/thread-id")
fi
if test -f "$RUNTIME_DIR/trust.pem"; then
    export SSL_CERT_FILE="$RUNTIME_DIR/trust.pem"
fi
cd "$WORKSPACE"
ENV
    } > "$CASE_DIR/env.bash"
    load_profile

    if [[ -z $EXISTING_THREAD ]]; then
        activity='writing the profile instructions'
        run cp "$instructions/base.md" "$CASE_DIR/base.md"
        run cp "$instructions/AGENTS.md" "$WORKSPACE/AGENTS.md"
        run cp "$instructions/first-turn.md" "$CASE_DIR/first-turn.md"
        if [[ -f $instructions/SKILL.md ]]; then
            local skill="$WORKSPACE/.agents/skills/mqtt-reading"
            run mkdir -p "$skill"
            run cp "$instructions/SKILL.md" "$skill/SKILL.md"
        fi
        local developer
        developer=$(run jq -Rs . "$instructions/developer.md")
        cat > "$CODEX_HOME/config.toml" <<CONFIG
cli_auth_credentials_store = "file"
approval_policy = "never"
sandbox_mode = "read-only"
model_instructions_file = "$CASE_DIR/base.md"
developer_instructions = $developer
[projects."$WORKSPACE"]
trust_level = "trusted"
CONFIG
    fi
}

prepare_profile() {
    if [[ $# -gt 1 || ( $# -eq 1 && $1 != --device-auth && $1 != --signed-in ) ]]; then
        printf 'Usage: %s [--device-auth | --signed-in]\n' "$0" >&2
        exit 2
    fi

    if [[ -n $EXISTING_THREAD ]]; then
        begin 'Verify an existing thread and register mqtt in the selected private profile. No opening turn.' 'Setup complete.'
        test -d "$CODEX_HOME" && test -d "$WORKSPACE" && test -f "$CODEX_HOME/config.toml" ||
            { echo 'Missing isolated profile or workspace.' >&2; exit 1; }
    else
        begin 'Sign in, create one thread, send one opening turn and register mqtt.' 'Setup complete.'
    fi

    activity='checking paths and tools'
    for binary in "$CODEX_BIN" "$MQTTMCP_BIN" "$BRIDGE_BIN" "$CODEXUI_BIN"; do
        test -x "$binary" || { printf 'Missing executable %s\n' "$binary" >&2; exit 1; }
    done
    for tool in python3 jq openssl; do
        command -v "$tool" >/dev/null || { printf 'Missing %s\n' "$tool" >&2; exit 1; }
    done
    if [[ -d $CASE_DIR && ( ${1:-} == --signed-in || ${1:-} == --device-auth ) ]]; then
        load_profile
        test -s "$CODEX_HOME/config.toml" || { echo 'Incomplete profile.' >&2; exit 1; }
    else
        activity="creating $CASE_DIR"
        create_profile
    fi
    if [[ -e $CASE_DIR/creation || -e $CASE_DIR/thread-id ]]; then
        printf 'Existing thread or creation attempt in %s. Inspect it before proceeding.\n' "$CASE_DIR" >&2
        exit 1
    fi

    activity='Codex sign-in'
    if [[ ${1:-} != --signed-in && -z $EXISTING_THREAD ]]; then
        run "$CODEX_BIN" login "$@"
    fi
    run "$CODEX_BIN" login status

    activity='checking the conversation. Inspect the profile before retrying.'
    run mkdir "$CASE_DIR/creation"
    export CODEX_BIN CASE_DIR WORKSPACE SCENARIO EXISTING_THREAD
    run python3 "$common/thread.py"
    THREAD_ID=$(<"$CASE_DIR/thread-id")
    test -n "$THREAD_ID"
    summary="Saved $THREAD_ID and registered mqtt. Start terminal 01."
    set -C
}

issue_certificate() {
    activity='issuing and verifying the loopback certificate'
    (
        cd "$RUNTIME_DIR"
        run mkdir issuer
        cd issuer
        run openssl req -x509 -newkey rsa:2048 -nodes -days 30 -sha256 \
          -subj '/CN=MQTTMCP local CA' -keyout ca.key -out ../ca.pem \
          -addext 'basicConstraints=critical,CA:TRUE' \
          -addext 'keyUsage=critical,keyCertSign,cRLSign'
        run openssl req -new -newkey rsa:2048 -nodes -sha256 -subj '/CN=localhost' \
          -keyout ../server-key.pem -out server.csr
        cat > extensions <<'EXT'
subjectAltName=DNS:localhost,IP:127.0.0.1,IP:::1
basicConstraints=critical,CA:FALSE
extendedKeyUsage=serverAuth
EXT
        run openssl x509 -req -in server.csr -CA ../ca.pem -CAkey ca.key \
          -CAcreateserial -out ../server.pem -days 30 -sha256 -extfile extensions
        cd ..
        run openssl verify -purpose sslserver -CAfile ca.pem -verify_hostname localhost server.pem
        run openssl verify -purpose sslserver -CAfile ca.pem -verify_ip 127.0.0.1 server.pem
        run openssl verify -purpose sslserver -CAfile ca.pem -verify_ip ::1 server.pem
        run cat /etc/ssl/certs/ca-certificates.crt ca.pem > trust.pem
    )
    export SSL_CERT_FILE="$RUNTIME_DIR/trust.pem"
}

create_tokens() {
    activity='generating HTTP credentials'
    run openssl rand -hex 32 > "$RUNTIME_DIR/ordinary.token"
    run openssl rand -hex 32 > "$RUNTIME_DIR/agent.token"
}
