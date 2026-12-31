#!/usr/bin/env bash
# Start one foreground role. Never source the deployment as shell code.
set -euo pipefail

bootstrap_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
dry_run=false
verbose=false
login=()
tls_dir=

fail() {
    printf '%s: %s\n' "${0##*/}" "$*" >&2
    exit 2
}

usage() {
    cat <<EOF
Usage: ${0##*/} ROLE [deployment.json] [options]

Roles
  mqttbroker    Start the selected MQTT listener.
  mqttmcp       Start standalone HTTP(S) MQTTMCP. Codex owns stdio MQTTMCP.
  app-server    Start a Unix or WS app-server. The bridge owns stdio app-servers.
  bridge        Start the bridge and its stdio child or connect to an app-server.
  controller    Run the interactive controller.
  codex-ui      Start the graphical frontend.
  setup         Prepare a dedicated profile and one conversation.
  check         Compare the saved binding and inspect a prepared scenario.
  session       Resume an existing conversation on a Unix app-server.
  certificates  Create short-lived loopback certificates in a new --tls-dir.

Options
  --ROLE-transport TYPE    mqttbroker: tcp                 mqttmcp: stdio, http
                           app-server: stdio, unix, ws     bridge: tcp, ws, unix, rfcomm, stdio
  --ROLE-family FAMILY     ipv4 or ipv6 (IPv6 for bridge and app-server only)
  --ROLE-security MODE     tls or legacy (unencrypted)
  --ROLE-host HOST         IP address or hostname
  --ROLE-port PORT         TCP port, for example --bridge-port 4601
  --tls-dir DIR            Use local test certificates in DIR
  --verbose                Inspect native options and trace launches on stderr
  --device-auth            Use device sign-in during setup
  --with-api-key           Read an OpenAI API key from stdin during setup
  --with-access-token      Read a Codex access token from stdin during setup
  --signed-in              Resume setup after sign-in, before thread creation
  --dry-run                Show the launch command without starting services
  -h, --help               Show this help

Replace ROLE with the endpoint name. Defaults: TCP, IPv4, TLS, loopback.
MQTTMCP and app-server default to stdio. App-server WS requires explicit legacy.
Use identical overrides on both sides. Default file: deployment.json beside this script.
Keep credentials in native configuration files or the environment.
bridge.owner starts the bridge over stdio, optionally alongside a listener.
Private stdio defaults to controller when configured and otherwise to codex-ui.

Example: ${0##*/} bridge --bridge-family ipv6 --bridge-port 4601 --dry-run
EOF
}

load_deployment() {
    local file="$bootstrap_dir/deployment.json" directory option value
    local -a overrides=()

    if [[ $# -gt 0 && $1 != -* ]]; then
        file=$1
        shift
    fi

    while (( $# )); do
        option=${1%%=*}
        [[ $1 != --dry-run=* && $1 != --verbose=* && $1 != --help=* && $1 != -h=* ]] || fail "$option takes no value"
        case $option in
            -h|--help) usage; exit 0 ;;
            --dry-run) dry_run=true ;;
            --verbose) verbose=true ;;
            --device-auth|--signed-in|--with-api-key|--with-access-token)
                [[ $role == setup && $1 == "$option" && ${#login[@]} == 0 ]] ||
                    fail "Choose one setup sign-in method. Never pass credentials as arguments."
                login+=("$option") ;;
            --*)
                [[ $option == --tls-dir || $option =~ ^--(mqttbroker|mqttmcp|app-server|bridge)-(host|port|transport|family|security)$ ]] ||
                    fail "Unknown option '$option'. See --help."
                if [[ $1 == *=* ]]; then
                    value=${1#*=}
                else
                    shift
                    value=${1-}
                fi
                [[ -n $value && $value != -* ]] || fail "Missing value for $option"
                if [[ $option == *-port && ! $value =~ ^[0-9]+$ ]]; then
                    fail "Expected a decimal port for $option"
                fi
                if [[ $option == --tls-dir ]]; then
                    tls_dir=$value
                    if [[ $tls_dir != /* ]]; then
                        tls_dir=$PWD/$tls_dir
                    fi
                else
                    option=${option#--}
                    overrides+=("${option%-*}" "${option##*-}" "$value")
                fi
                ;;
            *) fail "Unknown option '$1'. See --help." ;;
        esac
        shift
    done

    command -v jq >/dev/null || fail "jq is required"
    [[ -f $file && -r $file ]] || fail "Cannot read deployment: $file"
    directory=$(cd -- "$(dirname -- "$file")" && pwd -P)
    deployment=$(jq -ces --arg directory "$directory" --slurpfile schema "$bootstrap_dir/deployment.schema.json" \
        -f "$bootstrap_dir/deployment.jq" \
        --args -- "${overrides[@]}" < "$file") || fail "Invalid deployment: $file"
}

setting() {
    jq -r --arg role "$1" --arg field "$2" '.[$role][$field] // empty' <<< "$deployment"
}

# SNode.C command lines use named instances followed by local or remote.
application() {
    native_config=$(setting "$1" config)
    command_line=("$(setting "$1" command)" --config-file "${native_config:-/dev/null}" --daemonize=false)
    if [[ $dry_run == false && -n $native_config && ( ! -r $native_config || -d $native_config ) ]]; then
        fail "Cannot read $1 configuration: $native_config"
    fi
}

print_command() {
    printf '%q' "$1"
    printf ' %q' "${@:2}"
    printf '\n'
}

run() {
    if [[ $verbose == true ]]; then
        print_command "$@" >&2
    fi
    "$@"
}

# Inspect only launcher arguments. Native files and extra stdio arguments can contain secrets.
inspect_native() {
    local status=0
    if [[ $verbose == true && $dry_run == false ]]; then
        print_command "$@" >&2
        "$1" --config-file /dev/null --command-line=standard "${@:4}" </dev/null >&2 || status=$?
        [[ $status == 0 || $status == 2 ]] || fail "Cannot inspect $1"
    fi
}

launch() {
    if [[ $dry_run == true ]]; then
        print_command "$@"
    else
        if [[ $2 == --config-file ]]; then
            inspect_native "$@"
        elif [[ $verbose == true ]]; then
            if [[ -n $(setting mqttmcp args) ]]; then
                print_command "$1" app-server '<private registration omitted>' >&2
            else
                print_command "$@" >&2
            fi
        fi
        if [[ -n $prepared ]]; then
            "$@"
        else
            exec -- "$@"
        fi
    fi
}

require_loopback() {
    case $(setting "$1" host) in
        127.0.0.1|::1|localhost) ;;
        *) fail "Local test certificates require a loopback host for $1. Use native TLS settings instead." ;;
    esac
}

create_certificates() {
    local role
    local -a servers=()

    [[ -n $tls_dir ]] || fail "Specify a new private directory with --tls-dir DIR."
    for role in mqttbroker mqttmcp bridge; do
        if [[ $(setting "$role" security) == tls ]]; then
            require_loopback "$role"
            servers+=("$role")
        fi
    done
    (( ${#servers[@]} )) || fail "This deployment has no TLS listeners."

    if [[ $dry_run == false ]]; then
        command -v openssl >/dev/null || fail "Certificate creation requires OpenSSL."
        umask 077
        mkdir -m 700 -- "$tls_dir" || fail "Choose a new directory. Existing certificates are never replaced."
    fi

    for role in "${servers[@]}"; do
        if [[ $dry_run == false ]]; then
            run openssl req -x509 -newkey rsa:2048 -sha256 -nodes -days 7 \
                -subj "/CN=localhost" \
                -addext "subjectAltName=DNS:localhost,IP:127.0.0.1,IP:::1" \
                -addext "basicConstraints=critical,CA:FALSE" \
                -addext "extendedKeyUsage=serverAuth" \
                -keyout "$tls_dir/$role.key" -out "$tls_dir/$role.crt"
        fi
        printf '%s: %s/%s.{crt,key}\n' "$role" "$tls_dir" "$role"
    done
}

# Leave provisioned deployments to native TLS configuration. A local test
# client gets only the public certificate for the service it connects to.
tls_options() {
    local role=$1 direction=$2
    if [[ $(setting "$role" security) == tls ]]; then
        if [[ $role == mqttbroker && $direction == remote && -n $(setting mqttbroker ca) ]]; then
            command_line+=(tls --ca-cert "$(setting mqttbroker ca)" --sni "$(setting mqttbroker sni)")
        elif [[ -n $prepared && $role != mqttbroker ]]; then
            require_loopback "$role"
            if [[ $direction == local ]]; then
                command_line+=(tls --cert "$RUNTIME_DIR/server.pem" --cert-key "$RUNTIME_DIR/server-key.pem")
            else
                command_line+=(tls --ca-cert "$RUNTIME_DIR/ca.pem" --sni localhost)
            fi
        elif [[ -n $tls_dir ]]; then
            require_loopback "$role"
            local certificate="$tls_dir/$role.crt" key="$tls_dir/$role.key"
            [[ $dry_run == true || -r $certificate ]] || fail "Cannot read $certificate"
            if [[ $direction == local ]]; then
                [[ $dry_run == true || -r $key ]] || fail "Cannot read $key"
                command_line+=(tls --cert "$certificate" --cert-key "$key")
            else
                command_line+=(tls --ca-cert "$certificate" --ca-cert-accept-unknown=false --sni localhost)
            fi
        elif [[ $direction == local && $dry_run == false && -z $native_config ]]; then
            fail "$role needs a TLS certificate and key. Supply a native config or use certificates and --tls-dir."
        elif [[ $direction == remote && -z $native_config ]]; then
            command_line+=(tls --ca-cert-dir-use-default=true --ca-cert-accept-unknown=false)
        fi
    fi
}

broker_instance() {
    broker_name=in-mqtt
    if [[ $(setting mqttbroker security) == tls ]]; then
        broker_name=in-mqtts
    fi
    broker_address=(--host "$(setting mqttbroker host)" --port "$(setting mqttbroker port)")
}

mcp_transport() {
    if [[ $(setting mqttmcp security) == tls ]]; then
        printf 'https'
    else
        setting mqttmcp transport
    fi
}

# These are native MQTT options. Connection fields come from the endpoint alone.
mqtt_options() {
    local -a options
    mapfile -d '' -t options < <(jq -jr --arg section "$1" '
        .mqttmcp[$section] // {} | to_entries[]
        | .key as $key | .value | if type == "array" then .[] else . end
        | "--", $key, "=", tostring, "\u0000"' <<< "$deployment")
    if [[ $1 == session && ${#options[@]} != 0 ]]; then
        command_line+=(session)
    fi
    command_line+=("${options[@]}")
}

mqttmcp_command() {
    local transport child= native_config
    if [[ $owner == mqttmcp ]]; then
        bridge_child
        child=$encoded
    fi
    transport=$(mcp_transport)
    application mqttmcp
    mqtt_options session
    broker_instance

    command_line+=("$broker_name")
    tls_options mqttbroker remote
    command_line+=(remote "${broker_address[@]}"
                   mcp --broker "${broker_name#in-}" --transport "$transport")
    mqtt_options mcp
    if [[ -n $prepared && $transport != stdio ]]; then
        command_line+=(--token-file "$RUNTIME_DIR/ordinary.token")
        if [[ -n $agent ]]; then
            command_line+=(--agent-token-file "$RUNTIME_DIR/agent.token")
        fi
    fi
    if [[ -n $agent ]]; then
        command_line+=(--agent-config "$agent")
    fi

    if [[ $transport == stdio ]]; then
        local -a extra_args
        mapfile -d '' -t extra_args < <(jq -j '.mqttmcp.args[]? | ., "\u0000"' <<< "$deployment")
        if [[ $dry_run == true && ${#extra_args[@]} -gt 0 ]]; then
            command_line+=("<${#extra_args[@]} configured arguments omitted>")
        else
            command_line+=("${extra_args[@]}")
        fi
    else
        command_line+=("mcp-$transport")
        tls_options mqttmcp local
        command_line+=(local --host "$(setting mqttmcp host)" --port "$(setting mqttmcp port)")
    fi

    if [[ -n $child ]]; then
        command_line+=(agent-stdio remote --exec "$child")
    elif [[ -n $agent ]]; then
        endpoint bridge
        command_line+=("agent-$agent_transport")
        if [[ $instance != unix ]]; then
            command_line+=(--disabled=false)
        fi
        tls_options bridge remote
        command_line+=(remote "${address[@]}")
    fi
}

# One endpoint mapping for each SNode.C listener and its matching client.
endpoint() {
    local role=$1 transport family host security
    transport=$(setting "$role" transport)
    security=$(setting "$role" security)
    family=$(setting "$role" family)
    host=$(setting "$role" host)

    case $transport in
        stdio)
            instance=stdio
            ;;
        unix)
            instance=unix
            address=(--sun-path "$(setting "$role" path)")
            ;;
        rfcomm)
            instance=$transport
            if [[ $security == tls ]]; then
                instance=rfcomm-tls
            fi
            address=(--host "$host" --channel "$(setting "$role" channel)")
            ;;
        *)
            case $transport/$security in
                tcp/legacy) instance=$family ;;
                tcp/tls) instance=tls-$family ;;
                ws/legacy) instance=websocket-$family ;;
                ws/tls) instance=wss-$family ;;
            esac
            address=(--host "$host" --port "$(setting "$role" port)")
            ;;
    esac
}

bridge_endpoint() {
    local direction=$1 prefix=$2 default_instance selected_instance path
    endpoint bridge

    if [[ $instance == websocket-* || $instance == wss-* ]]; then
        path=$(setting bridge endpoint)
        command_line+=(--bridge-websocket-endpoint "${path:-/codex}")
    fi

    default_instance=codex-bridge
    if [[ $direction == remote ]]; then
        default_instance=$prefix-unix
    fi

    selected_instance=$default_instance
    if [[ $instance != unix ]]; then
        command_line+=("$default_instance" --disabled=true)
        selected_instance=$prefix-$instance
    fi
    command_line+=("$selected_instance" --disabled=false)
    if [[ $instance != stdio ]]; then
        tls_options bridge "$direction"
        command_line+=("$direction" "${address[@]}")
    fi
}

start_broker() {
    local listener
    application mqttbroker
    broker_instance

    # The full MQTTSuite build enables all broker listeners by default.
    for listener in {in,in6,un}-{mqtt,mqtts,http,https}; do
        if [[ $listener == "$broker_name" ]]; then
            command_line+=("$listener" --disabled=false)
            tls_options mqttbroker local
            command_line+=(local "${broker_address[@]}")
        else
            command_line+=("$listener" --disabled=true)
        fi
    done

    launch "${command_line[@]}"
}

start_mqttmcp() {
    if [[ $(setting mqttmcp transport) == stdio && $dry_run == false ]]; then
        fail "The Codex app-server starts its own stdio MQTTMCP."
    fi

    mqttmcp_command
    if [[ -n $prepared && -n $agent && $dry_run == false ]]; then
        exec 3>"$RUNTIME_DIR/ready"
    fi
    launch "${command_line[@]}"
}

start_app_server() {
    local host codex_home transport executable arguments url native_config
    local -a command_line server_args=(app-server "$@")

    case $(setting app-server transport) in
        stdio)
            if [[ $dry_run == false && -z ${MQTTMCP_BRIDGE_DEPLOYMENT-} ]]; then
                fail "The bridge starts its own stdio app-server."
            fi
            unset MQTTMCP_BRIDGE_DEPLOYMENT
            ;;
        unix)
            server_args+=(--listen "unix://$(setting app-server path)")
            ;;
        ws)
            host=$(setting app-server host)
            if [[ $(setting app-server family) == ipv6 ]]; then
                host="[$host]"
            fi
            server_args+=(--listen "ws://$host:$(setting app-server port)")
            ;;
    esac

    codex_home=$(setting app-server codex-home)
    if [[ -n $codex_home ]]; then
        if [[ $dry_run == true ]]; then
            printf 'CODEX_HOME=%q ' "$codex_home"
        else
            export CODEX_HOME=$codex_home
        fi
    fi

    # Override only this invocation's connection fields. Leave config.toml intact.
    transport=$(mcp_transport)
    if [[ -z $prepared && $transport == stdio ]]; then
        mqttmcp_command
        executable=$(jq -Rn --arg command "${command_line[0]}" '$command')
        arguments=$(jq -cn --args '$ARGS.positional' -- "${command_line[@]:1}")
        server_args+=(-c "mcp_servers.mqtt.command=$executable" -c "mcp_servers.mqtt.args=$arguments")
    elif [[ -z $prepared ]]; then
        url="$transport://$(setting mqttmcp host):$(setting mqttmcp port)/mcp"
        server_args+=(-c "mcp_servers.mqtt.url=$(jq -Rn --arg url "$url" '$url')"
                      -c 'mcp_servers.mqtt.bearer_token_env_var="MCP_BEARER_TOKEN"')
    fi

    launch "$(setting app-server command)" "${server_args[@]}"
}

bridge_command() {
    local -a app_server_address=()
    application bridge
    command_line+=(codex)
    if [[ -n $agent ]]; then
        command_line+=(--bridge-shared-control=true --bridge-observer-reads=true)
    fi

    if [[ $(setting app-server transport) == stdio && -n $prepared ]]; then
        command_line+=(--app-server-transport stdio --app-server-executable "$(setting app-server command)"
                       --codex-home "$(setting app-server codex-home)")
    elif [[ $(setting app-server transport) == stdio ]]; then
        # The bridge invokes this script with the app-server role and its Codex arguments.
        command_line+=(--app-server-transport stdio --app-server-executable "$bootstrap_dir/bootstrap.sh")
        if [[ $dry_run == true ]]; then
            start_app_server
        else
            export MQTTMCP_BRIDGE_VERBOSE=$verbose MQTTMCP_BRIDGE_DEPLOYMENT="$deployment"
            export MQTTMCP_BRIDGE_TLS_DIR="$tls_dir"
        fi
    else
        endpoint app-server
        command_line+=(--app-server-transport "$instance")
        app_server_address=("codex-bridge-app-server-$instance" remote "${address[@]}")
    fi

    bridge_endpoint local codex-bridge
    if [[ -n $owner && $instance != stdio ]]; then
        command_line+=(codex-bridge-stdio --disabled=false)
    fi
    command_line+=("${app_server_address[@]}")
}

start_bridge() {
    if [[ -n $owner ]]; then
        local parent=$owner
        case $owner in
            codex-ui) parent=CodexUI ;;
            controller) parent=codex-controller ;;
        esac
        [[ $dry_run == true ]] || fail "Start $parent to launch the bridge."
        printf '%s owns %q over stdio. Start the parent.\n' "$parent" "$(setting bridge command)"
    else
        bridge_command
        launch "${command_line[@]}"
    fi
}

bridge_child() {
    local -a command_line
    local native_config
    bridge_command
    inspect_native "${command_line[@]}"
    # ConfigProgram splits double-quoted arguments directly, without a shell.
    encoded=$(jq -nr --args '$ARGS.positional | map(@json) | join(" ")' -- "${command_line[@]}")
}

start_frontend() {
    local prefix=codex-controller
    if [[ $role == codex-ui ]]; then
        prefix=codex-ui
    fi
    [[ -n $(setting "$role" command) ]] || fail "Missing $role in deployment."
    application "$role"
    command_line+=("$prefix")
    if [[ $owner == "$role" ]]; then
        bridge_child
        command_line+=("$prefix-unix" --disabled=true "$prefix-stdio" --disabled=false remote --exec "$encoded")
    else
        [[ $(setting bridge transport) != stdio ]] || fail "Private bridge belongs to $owner."
        bridge_endpoint remote "$prefix"
    fi
    launch "${command_line[@]}"
}

role=${1-}
case ${1-} in
    -h|--help) usage; exit 0 ;;
    '') usage >&2; exit 2 ;;
    mqttbroker) launcher=start_broker ;;
    mqttmcp) launcher=start_mqttmcp ;;
    app-server) launcher=start_app_server ;;
    bridge) launcher=start_bridge ;;
    controller|codex-ui) launcher=start_frontend ;;
    setup|check|session) launcher=start_scenario ;;
    certificates) launcher=create_certificates ;;
    *) fail "Unknown role '$1'. See --help." ;;
esac

if [[ $role == app-server && -n ${MQTTMCP_BRIDGE_DEPLOYMENT-} ]]; then
    deployment=$MQTTMCP_BRIDGE_DEPLOYMENT
    tls_dir=${MQTTMCP_BRIDGE_TLS_DIR-}
    unset MQTTMCP_BRIDGE_TLS_DIR
    verbose=${MQTTMCP_BRIDGE_VERBOSE:-false}
    shift
else
    load_deployment "${@:2}"
    set --
fi

owner=$(setting bridge owner)
agent=$(setting mqttmcp agent)
prepared=$(setting setup directory)
if [[ -n $agent ]]; then
    endpoint bridge
    agent_transport=${instance/websocket/ws}
    agent_transport=${agent_transport/-ipv/}
    agent_transport=${agent_transport/ipv/tcp}
    if [[ $owner == mqttmcp ]]; then
        agent_transport=stdio
    fi
fi

if [[ -n $prepared && $role != certificates ]]; then
    source "$bootstrap_dir/scenarios/common/setup.bash"
    scenario_environment
elif [[ $launcher == start_scenario ]]; then
    fail "$role needs a setup section."
fi
"$launcher" "$@"
