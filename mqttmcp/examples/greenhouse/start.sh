#!/usr/bin/env -S --default-signal=INT,TERM,HUP bash
source "$(dirname -- "$0")/environment.bash" || exit 1

usage() {
    echo 'Usage: ./start.sh [--dry-run | --device-auth | --with-api-key | --with-access-token]'
    echo 'The first run sends one potentially billable opening turn. Subsequent runs reuse it.'
    echo 'Pass a key or token only at the hidden prompt or on standard input with its option.'
    echo 'Open static/greenhouse/documentation.html for the complete handbook.'
}

method=${1:-}
if (( $# > 1 )); then
    usage >&2
    exit 2
fi
case $method in
    --help|-h) usage; exit 0 ;;
    --dry-run)
        echo 'Private MariaDB (Unix socket only); MQTTCLI and MQTTStore subscribe to greenhouse/# at QoS 1 before MQTTMCP.'
        echo 'Archive: runtime/archive/data; projections: sensor readings, actuator requests and assessments.'
        for script in setup 01-mqttbroker 02-mqttmcp check 03-codex-ui; do
            "./$script.sh" --dry-run
        done
        exit 0 ;;
    ''|--device-auth|--with-api-key|--with-access-token) ;;
    *) usage >&2; exit 2 ;;
esac

export PATH="$PATH:/usr/sbin:/sbin"
[[ $(id -u) != 0 ]] || { echo 'Run the private desktop installation as an ordinary user.' >&2; exit 1; }
for program in ss flock setsid pgrep pkill curl timeout jq python3 codex openssl mqttcli mqttstore mariadb mariadb-install-db mariadbd; do
    command -v "$program" >/dev/null || { echo "Missing $program" >&2; exit 1; }
done

exec 9< .
flock -n 9 || { echo "This installation is already starting or running." >&2; exit 1; }

http=$(sed -n 's/^in-http.local.port=//p' dashboard.conf)
plan=provisioning/deployment.json
mqtt=$(jq -er .mqttbroker.port "$plan")
mcp=$(jq -er .mqttmcp.port "$plan")
listeners=$(ss -H -ltn "( sport = :$mqtt or sport = :$http or sport = :$mcp )")
if [[ -n $listeners ]]; then
    printf 'A greenhouse port is already in use. No services started.\n%s\n' "$listeners" >&2
    exit 1
fi

case_dir="$PWD/provisioning/case"
profile="$case_dir/profile"
if [[ ! -s $case_dir/thread-id && -e $case_dir/creation ]]; then
    echo "Inspect $case_dir/creation before continuing. No opening turn was repeated." >&2
    exit 1
fi

if [[ ! -d $case_dir ]]; then
    ./setup.sh --dry-run >/dev/null
    echo 'Setup will create one private conversation and send one potentially billable opening turn.'
    action=(./setup.sh)
else
    [[ -s $profile/config.toml && -r $case_dir/env.bash ]] ||
        { echo "Incomplete private case. Inspect $case_dir before continuing." >&2; exit 1; }
    action=(env "CODEX_HOME=$profile" codex login)
fi

if [[ ! -s $profile/config.toml ]] || ! CODEX_HOME="$profile" codex login status >/dev/null 2>&1; then
    if [[ -z $method ]]; then
        [[ -t 0 ]] || { usage >&2; exit 2; }
        echo 'Choose how to sign in to this private Codex profile.'
        echo '1  ChatGPT in a browser'
        echo '2  Device code, including from an SSH terminal'
        echo '3  OpenAI Platform API key'
        echo '4  Codex workspace access token'
        read -rp 'Sign-in method [1-4] or q to cancel: ' choice
        case $choice in
            1) method='' ;;
            2) method=--device-auth ;;
            3) method=--with-api-key ;;
            4) method=--with-access-token ;;
            *) echo 'Cancelled.'; exit 1 ;;
        esac
    fi

    case $method in
        --with-api-key)
            echo 'Select your billed project at https://platform.openai.com/api-keys'
            echo 'Choose Create new secret key, name it, check model access and save the key privately.' ;;
        --with-access-token)
            echo 'Open https://chatgpt.com/admin/access-tokens in your Business or Enterprise workspace.'
            echo 'Create a named token for Codex, choose a short lifetime and save it privately.'
            echo 'If unavailable, ask the workspace administrator about token creation and local Codex access.' ;;
        --device-auth) echo 'Use the verification page and code shown by Codex on a trusted device.' ;;
    esac

    if [[ $method == --with-* ]]; then
        set +x
        unset credential
        IFS= read -rs -p 'Paste the credential and press Enter: ' credential || [[ -n $credential ]]
        echo
        [[ -n $credential ]] || { echo 'Empty credential.' >&2; exit 1; }
        printf '%s\n' "$credential" | "${action[@]}" "$method"
        unset credential
    else
        "${action[@]}" ${method:+"$method"}
    fi
fi

if [[ ! -s $case_dir/thread-id ]]; then
    ./setup.sh --signed-in
fi

# A saved conversation retains its opening instructions across restarts.
python3 - <<'PYTHON'
import json
import tomllib
from pathlib import Path

source = Path("provisioning")
case = source / "case"
config = tomllib.loads((case / "profile/config.toml").read_text())
agent = json.loads((case / "run/agent.json").read_text())
template = json.loads((source / "agent.json").read_text())

for target in ("base.md", "first-turn.md", "work/AGENTS.md", "work/.agents/skills/mqtt-reading/SKILL.md"):
    if (case / target).read_bytes() != (source / Path(target).name).read_bytes():
        raise SystemExit(f"Saved greenhouse instructions differ at {target}. Refresh provisioning before starting.")

if config.get("developer_instructions") != (source / "developer.md").read_text():
    raise SystemExit("Saved developer instructions differ. Refresh provisioning before starting.")

if agent.get("conversation") != (case / "thread-id").read_text().strip() or any(agent.get(k) != v for k, v in template.items()):
    raise SystemExit("Saved MQTT agent binding differs. Refresh provisioning before starting.")
PYTHON

stop() {
    trap '' INT TERM HUP
    local sid attempt limit

    # Each foreground role owns a separate session, including any nested process groups.
    for sid in ${monitor:-} ${gateway:-} ${store:-} ${observer:-} ${broker:-} ${database:-}; do
        limit=50
        if [[ $sid == "${database:-}" ]]; then limit=600; fi
        # Let MQTTMCP close the bridge and its app-server before escalating to the session.
        if [[ $sid == "${gateway:-}" ]]; then
            pkill -TERM -s "$sid" -x mqttmcp || kill -TERM -- "-$sid" 2>/dev/null || true
        else
            kill -TERM -- "-$sid" 2>/dev/null || true
        fi
        attempt=0
        while pgrep -s "$sid" -r R,S,D,T,I >/dev/null && (( attempt < limit )); do
            if (( attempt == 30 )); then
                pkill -TERM -s "$sid" || true
            fi
            sleep .1
            (( ++attempt ))
        done

        if (( attempt == limit )); then
            echo "Forcing shutdown of remaining processes in session $sid." >&2
            pkill -KILL -s "$sid" || true
        fi
        wait "$sid" 2>/dev/null || true
    done
}

unset broker gateway monitor store observer database
trap stop EXIT
trap 'exit 130' INT
trap 'exit 143' TERM HUP

dashboard=http://127.0.0.1:$http/clients/index.html
url=http://127.0.0.1:$http/clients/greenhouse/index.html
archive_database
SECONDS=0
setsid ./01-mqttbroker.sh 9<&- &
broker=$!
until curl -q --noproxy '*' -fs --max-time 2 "$dashboard" | cmp -s static/index.html - &&
      curl -q --noproxy '*' -fs --max-time 2 "$url" | cmp -s static/greenhouse/index.html - &&
      curl -q --noproxy '*' -fs --max-time 2 "${url%/*}/documentation.html" | cmp -s static/greenhouse/documentation.html -; do
    kill -0 "$broker" && (( SECONDS < 15 )) || { echo "Broker startup failed." >&2; exit 1; }
    sleep 0.2
done

archive_subscribers

SECONDS=0
setsid ./02-mqttmcp.sh 9<&- &
gateway=$!

# A bridge socket can exist before MQTTMCP has control and all commissioned subscriptions.
ready() {
    [[ -S provisioning/case/run/bridge.sock ]] &&
        timeout -k 1 4 ./check.sh 2>/dev/null | sed '1d' | jq -se --slurpfile binding provisioning/case/run/agent.json '
            map(.structuredContent) |
            (.[0] | .connected and .mcpReady and .agent.controller and .agent.bindingReady and .agent.providerReady
             and .agent.conversation == $binding[0].conversation)
            and (.[1].subscriptions as $live | all($binding[0].commissions[];
                . as $input | any($live[]; .filter == $input.filter and .state == "active" and .grantedQos == $input.qos)))
        ' >/dev/null
}

until ready; do
    if ! roles_alive "$broker" "$database" "$store" "$observer" "$gateway" || (( SECONDS >= 90 )); then
        echo "Agent startup failed. Inspect the logs above and the saved profile." >&2
        exit 1
    fi
    sleep 1
done

SECONDS=0
setsid ./03-codex-ui.sh 9<&- &
monitor=$!
until ss -xHn state established | grep -F "$case_dir/run/bridge.sock " >/dev/null; do
    if ! roles_alive "$monitor" "$gateway" "$broker" "$database" "$store" "$observer" || (( SECONDS >= 20 )); then
        echo "CodexUI did not join the private bridge. Check the desktop and monitor logs above." >&2
        exit 1
    fi
    sleep .2
done

roles_alive "$monitor" "$gateway" "$broker" "$database" "$store" "$observer"
printf 'Independent MQTTCLI: tail -f %q\nArchive SQL: mariadb --defaults-file=%q\n' "$archive/subscriber.log" "$archive/reader.cnf"
printf '\nAI-Driven MQTT Greenhouse ready. Select MQTT Greenhouse in CodexUI.\nBroker  %s\n3D  %s#3d\n2D  %s#2d\nDocumentation  %s/documentation.html\nClose CodexUI or press Ctrl+C to stop.\n' "$dashboard" "$url" "$url" "${url%/*}"
wait -n
