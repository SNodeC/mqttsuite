#!/usr/bin/env -S --default-signal=INT,TERM,HUP bash
source "$(dirname -- "$0")/environment.bash" || exit 1

usage() {
    echo 'Usage: ./start.sh [--dry-run | --device-auth | --with-api-key | --with-access-token]'
    echo 'The first run sends one potentially billable opening turn. Subsequent runs reuse it.'
    echo 'Pass a key or token only at the hidden prompt or on standard input with its option.'
    echo 'Run ./start.sh from a Linux desktop. When it is ready, open the printed Greenhouse controller link.'
    echo 'For installation help, open static/greenhouse/documentation.html (section 2).'
}

method=${1:-}
if (( $# > 1 )); then
    usage >&2
    exit 2
fi
case $method in
    --help|-h) usage; exit 0 ;;
    ''|--dry-run|--device-auth|--with-api-key|--with-access-token) ;;
    *) usage >&2; exit 2 ;;
esac

db_install=mariadb-install-db
if [[ ! -x $(type -P "$db_install") && -x $(type -P mysql_install_db) ]]; then
    db_install=mysql_install_db
fi
check_programs mqttcli mqttstore mariadb mariadbd "$db_install" ss flock setsid pgrep pkill curl timeout \
    cmp grep id ln mktemp mv rmdir sed sleep stat touch
[[ -x $bootstrap ]] || { echo 'The bootstrap launcher is missing. Use the complete greenhouse package or checkout.' >&2; exit 1; }
[[ $("$db_install" --help 2>&1) == *--auth-root-socket-user* ]] ||
    { echo "Install the MariaDB server tools. $db_install must support socket authentication." >&2; exit 1; }
[[ $(mqttstore --config-file /dev/null in-mqtt db storage --help 2>&1) == *--projection-file* ]] ||
    { echo 'Install MQTTStore with SQL projection support from a matching package or source build.' >&2; exit 1; }
if [[ $method == --dry-run ]]; then
    echo 'All required programs are available.'
    echo 'Private MariaDB (Unix socket only); MQTTCLI and MQTTStore subscribe to greenhouse/# at QoS 1 before MQTTMCP.'
    for script in setup 01-mqttbroker 02-mqttmcp check 03-codex-ui; do "./$script.sh" --dry-run; done
    exit 0
fi
[[ $(id -u) != 0 ]] || { echo 'Run ./start.sh as your ordinary desktop user.' >&2; exit 1; }
[[ -n ${DISPLAY:-}${WAYLAND_DISPLAY:-}${QT_QPA_PLATFORM:-} ]] ||
    { echo 'CodexUI needs a display. Open a terminal in your Linux desktop and run ./start.sh there.' >&2; exit 1; }

exec 9< .
flock -n 9 || { echo 'This greenhouse is already starting or running. Its original terminal shows the controller link when ready.' >&2; exit 1; }

http=$(sed -n 's/^in-http.local.port=//p' dashboard.conf)
plan=provisioning/deployment.json
mqtt=$(jq -er .mqttbroker.port "$plan")
mcp=$(jq -er .mqttmcp.port "$plan")
listeners=$(ss -H -ltn "( sport = :$mqtt or sport = :$http or sport = :$mcp )")
if [[ -n $listeners ]]; then
    printf 'A greenhouse port is busy. Close the other demo if it owns this port, then run ./start.sh again.\n%s\n' "$listeners" >&2
    exit 1
fi

case_dir="$PWD/provisioning/case"
profile="$case_dir/profile"
if [[ ! -s $case_dir/thread-id && -e $case_dir/creation ]]; then
    echo "Inspect $case_dir/creation before continuing. No opening turn was repeated." >&2
    exit 1
fi

if [[ ! -d $case_dir ]]; then
    "$bootstrap" setup "$plan" --dry-run >/dev/null
    echo 'Setup will create one private conversation and send one potentially billable opening turn.'
    action=(./setup.sh)
else
    [[ -s $profile/config.toml && -r $case_dir/env.bash ]] ||
        { echo "Incomplete private case. Inspect $case_dir before continuing." >&2; exit 1; }
    action=(env "CODEX_HOME=$profile" codex login)
fi

if [[ ! -s $profile/config.toml ]] || ! CODEX_HOME="$profile" codex login status >/dev/null 2>&1; then
    if [[ -z $method ]]; then
        [[ -t 0 ]] || { echo 'First sign-in needs a terminal. Run ./start.sh in your desktop terminal or use a sign-in option from ./start.sh --help.' >&2; exit 2; }
        echo 'Choose how to sign in to this private Codex profile.'
        echo '1  ChatGPT in a browser'
        echo '2  Device code, including from an SSH terminal'
        echo '3  OpenAI Platform API key'
        echo '4  Codex workspace access token'
        read -rp 'Press Enter for browser sign-in, choose 1–4, or enter q to cancel: ' choice
        case $choice in
            ''|1) method='' ;;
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
echo 'Starting the private database and MQTT broker…'
archive_database
SECONDS=0
setsid ./01-mqttbroker.sh 9<&- >runtime/broker.log 2>&1 &
broker=$!
until curl -q --noproxy '*' -fs --max-time 2 "$dashboard" | cmp -s static/index.html - &&
      curl -q --noproxy '*' -fs --max-time 2 "$url" | cmp -s static/greenhouse/index.html - &&
      curl -q --noproxy '*' -fs --max-time 2 "${url%/*}/documentation.html" | cmp -s static/greenhouse/documentation.html -; do
    kill -0 "$broker" && (( SECONDS < 15 )) || { echo 'The broker could not serve the controller. Check runtime/broker.log.' >&2; exit 1; }
    sleep 0.2
done

echo 'Connecting the archive and checking its MQTT subscription…'
archive_subscribers

SECONDS=0
echo 'Connecting the greenhouse agent and checking its sensor subscriptions…'
setsid ./02-mqttmcp.sh 9<&- >runtime/gateway.log 2>&1 &
gateway=$!

# A bridge socket can exist before MQTTMCP has control and all commissioned subscriptions.
ready() {
    [[ -S provisioning/case/run/bridge.sock ]] &&
        timeout -k 1 4 ./check.sh </dev/null 2>/dev/null | sed '1d' | jq -se --slurpfile binding provisioning/case/run/agent.json '
            map(.structuredContent) | length == 2 and (.[1].subscriptions | type == "array") and
            (.[0] | .connected and .mcpReady and .agent.controller and .agent.bindingReady and .agent.providerReady
             and .agent.conversation == $binding[0].conversation)
            and (.[1].subscriptions as $live | all($binding[0].commissions[];
                . as $input | any($live[]; .filter == $input.filter and .state == "active" and .grantedQos == $input.qos)))
        ' >/dev/null
}

until ready; do
    if ! roles_alive "$broker" "$database" "$store" "$observer" "$gateway" || (( SECONDS >= 90 )); then
        echo 'The greenhouse agent did not become ready. Check runtime/gateway.log and the connection settings in section 2 of the handbook.' >&2
        exit 1
    fi
    sleep 1
done

SECONDS=0
echo 'Opening the conversation in CodexUI…'
setsid ./03-codex-ui.sh 9<&- >runtime/codex-ui.log 2>&1 &
monitor=$!
until ss -xHn state established | grep -F "$case_dir/run/bridge.sock " >/dev/null; do
    if ! roles_alive "$monitor" "$gateway" "$broker" "$database" "$store" "$observer" || (( SECONDS >= 20 )); then
        echo 'CodexUI could not join the greenhouse conversation. Check runtime/codex-ui.log and runtime/gateway.log.' >&2
        exit 1
    fi
    sleep .2
done

roles_alive "$monitor" "$gateway" "$broker" "$database" "$store" "$observer"
printf 'Independent MQTTCLI: tail -f %q\nArchive SQL: mariadb --defaults-file=%q\n' "$archive/subscriber.log" "$archive/reader.cnf"
printf '\nAI-Driven MQTT Greenhouse ready.\nBroker dashboard: %s\nDocumentation: %s/documentation.html\n2D controller: %s#2d\n' "$dashboard" "${url%/*}" "$url"
echo 'Keep this terminal open. To stop the greenhouse, press Ctrl+C here or close CodexUI.'
echo 'Open the link below in a browser on this computer. Wait for Connected before sending a reading.'
printf '\nGreenhouse controller (3D): %s#3d\n' "$url"

status=0
wait -n || status=$?
for role in broker gateway database store observer monitor; do
    if ! roles_alive "${!role}"; then
        case $role in
            monitor) (( status == 0 )) && exit 0; log=runtime/codex-ui.log ;;
            database|store) log="$archive/$role.log" ;;
            observer) log="$archive/subscriber.log" ;;
            *) log="runtime/$role.log" ;;
        esac
        printf 'The %s service stopped. Shutting down this run. Check %s, then run ./start.sh again.\n' "$role" "$log" >&2
        exit 1
    fi
done
exit 1
