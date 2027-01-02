# Shared by the local demo launchers.
set -euo pipefail
umask 077
cd -P -- "$(dirname -- "${BASH_SOURCE[0]}")"

bootstrap="$PWD/bootstrap/bootstrap.sh"
if [[ ! -x $bootstrap ]]; then
    bootstrap="$PWD/../../bootstrap/bootstrap.sh"
fi

export PATH="/usr/bin:/usr/sbin:/bin:/sbin${PATH:+:$PATH}:$HOME/.local/bin"
if [[ ! -f /etc/openwrt_release ]]; then
    PATH="/usr/local/bin:/usr/local/sbin:$PATH"
fi
unset LD_LIBRARY_PATH LD_PRELOAD
unset CODEX_HOME CODEX_THREAD_ID CODEX_SESSION_ID MCP_BEARER_TOKEN
unset OPENAI_API_KEY CODEX_API_KEY CODEX_ACCESS_TOKEN

check_programs() {
    local program executable help missing=()
    for program in bash env mqttbroker mqttmcp codex-bridge codex-ui snodec-mcp-client codex jq openssl python3 \
            cat cp dirname mkdir realpath "$@"; do
        executable=$(type -P -- "$program") || executable=
        [[ -f $executable && -x $executable ]] || missing+=("$program")
    done
    if (( ${#missing[@]} )); then
        printf 'Missing programs: %s\nSee section 2 of static/greenhouse/documentation.html, then run ./start.sh again.\n' "${missing[*]}" >&2
        return 1
    fi
    python3 -c 'import tomllib' 2>/dev/null || { echo 'Install Python 3.11 or later, then run ./start.sh again.' >&2; return 1; }
    help=$(mqttmcp --config-file /dev/null mcp --help 2>&1 || :)
    [[ $help == *--agent-config* && $help == *--agent-token-file* ]] ||
        { echo 'Install an agent-enabled MQTTMCP build (MQTTMCP_AGENT=ON), then run ./start.sh again.' >&2; return 1; }
}

private_home() {
    export HOME="$PWD/runtime/$1"
    mkdir -p "$HOME"
    export XDG_CONFIG_HOME="$HOME" XDG_STATE_HOME="$HOME" XDG_RUNTIME_DIR="$HOME" TMPDIR="$HOME"
}

roles_alive() {
    local pid status=0
    for pid in "$@"; do
        kill -0 "$pid" 2>/dev/null || status=1
    done
    return "$status"
}

# The combined launcher owns this socket-only database and both MQTT subscribers.
archive_database() {
    archive="$PWD/runtime/archive"
    if [[ ! -e $archive && ! -L $archive ]]; then
        local target
        mkdir -p -- "$PWD/runtime" "$HOME/tmp"
        target=$(mktemp -d -- "$HOME/tmp/greenhouse-archive.XXXXXXXX")
        ln -sT -- "$target" "$archive" || { rmdir -- "$target"; return 1; }
    fi
    [[ -d $archive ]] || { echo "The saved archive at $archive is unavailable. Restore its directory before restarting." >&2; return 1; }
    archive=$(realpath -e -- "$archive")
    local data="$archive/data" stage peer writer_password reader_password
    local server_socket="$archive/db.sock"
    [[ -O $archive && $(stat -c %a -- "$archive") == 700 && ! -L $data ]] ||
        { echo "Use a private archive directory owned by your account with mode 0700 and a local data directory." >&2; return 1; }
    if [[ ! -f $data/.greenhouse-archive ]]; then
        [[ ! -e $data ]] || { echo "Unrecognized archive at $data; inspect it before restarting." >&2; return 1; }
        stage=$(mktemp -d "$archive/initialize.XXXXXXXX")
        "$db_install" --no-defaults --datadir="$stage" --skip-test-db \
            --auth-root-authentication-method=socket --auth-root-socket-user="$(id -un)" >"$archive/initialize.log" 2>&1 || {
                grep -m1 -E 'Errcode:|\[ERROR\]' "$archive/initialize.log" >&2 || true
                echo "MariaDB initialization failed. See $archive/initialize.log" >&2
                rmdir -- "$stage" 2>/dev/null || true
                return 1
            }
        touch "$stage/.greenhouse-archive"
        mv -T -- "$stage" "$data"
    fi
    : >"$archive/database.log"
    setsid mariadbd --no-defaults --skip-networking --socket="$server_socket" --datadir="$data" \
        --pid-file="$archive/db.pid" --tmpdir="$archive" --sql-mode=STRICT_ALL_TABLES \
        --innodb-buffer-pool-size=64M --default-time-zone=+00:00 9<&- >"$archive/database.log" 2>&1 &
    database=$!
    SECONDS=0
    until grep -Fq 'ready for connections' "$archive/database.log"; do
        kill -0 "$database" && (( SECONDS < 40 )) || { echo "Check $archive/database.log" >&2; return 1; }
        sleep .2
    done
    python3 - "$server_socket" "$database" <<'PY'
import os, socket, struct, sys
with socket.socket(socket.AF_UNIX) as peer:
    peer.connect(sys.argv[1])
    pid, uid, _ = struct.unpack("3i", peer.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12))
    if (pid, uid) != (int(sys.argv[2]), os.getuid()):
        raise SystemExit("Unexpected archive socket owner")
PY
    archive_sql=(mariadb --no-defaults --protocol=SOCKET --socket="$server_socket"
                 --user="$(id -un)" --default-character-set=utf8mb4 --batch --skip-column-names)
    peer=$("${archive_sql[@]}" -e 'SELECT @@socket, @@datadir, @@skip_networking')
    [[ $peer == "$(printf '%s\t%s/\t1' "$server_socket" "$data")" ]] || { echo 'Unexpected archive server' >&2; return 1; }

    set +x
    writer_password=$(openssl rand -hex 24)
    reader_password=$(openssl rand -hex 24)
    "${archive_sql[@]}" <<SQL
CREATE DATABASE IF NOT EXISTS greenhouse CHARACTER SET utf8mb4;
CREATE USER IF NOT EXISTS 'greenhouse_writer'@'localhost';
ALTER USER 'greenhouse_writer'@'localhost' IDENTIFIED BY '$writer_password';
GRANT INSERT ON greenhouse.* TO 'greenhouse_writer'@'localhost';
GRANT CREATE ON greenhouse.mqtt_messages TO 'greenhouse_writer'@'localhost';
CREATE USER IF NOT EXISTS 'greenhouse_reader'@'localhost';
ALTER USER 'greenhouse_reader'@'localhost' IDENTIFIED BY '$reader_password';
GRANT SELECT ON greenhouse.* TO 'greenhouse_reader'@'localhost';
SQL
    printf 'in-mqtt.db.host="localhost"\nin-mqtt.db.socket="%s"\nin-mqtt.db.password="%s"\n' \
        "$server_socket" "$writer_password" >"$archive/store.conf"
    printf '[client]\nprotocol=SOCKET\nsocket="%s"\nuser=greenhouse_reader\npassword=%s\ndatabase=greenhouse\n' \
        "$server_socket" "$reader_password" >"$archive/reader.cnf"
    archive_schema | "${archive_sql[@]}" greenhouse
}

archive_schema() {
    python3 - "$archive" <<'PY'
import json
import re
import sys
from pathlib import Path

archive = Path(sys.argv[1])
def config(name):
    return json.loads((Path("provisioning") / name).read_text())

sensors = {topic: topic.removeprefix("greenhouse/sensor/") for topic in config("agent.json")["allowSubscribe"]
           if topic.startswith("greenhouse/sensor/")}
destinations = config("deployment.json")["mqttmcp"]["mcp"]["allow-publish"]
tables = {topic: "sensor_" + field for topic, field in sensors.items()}
tables.update({topic: "request_" + topic.removeprefix("greenhouse/").removesuffix("/set").replace("/", "_")
               for topic in destinations if topic.endswith("/set")})
tables["greenhouse/assessment"] = "assessments"
if not all(re.fullmatch(r"[a-z0-9_]+", table) and re.fullmatch(r"[a-z0-9_/]+", topic) for topic, table in tables.items()):
    raise SystemExit("Invalid greenhouse archive topic or table")

# Native MQTTStore projections read object fields. Omitted fields stay SQL NULL.
fields = list(sensors.values())
plan = {"topic": "greenhouse/measurements", "table": "measurement_reports",
        "columns": {field: "/" + field for field in fields}}
(archive / "projections.json").write_text(json.dumps({"projections": [plan]}, indent=2))
timestamp = "received_at TIMESTAMP(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6)"
columns = ", ".join(f"`{field}` DOUBLE NULL" for field in fields)
print(f"CREATE TABLE IF NOT EXISTS measurement_reports (id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY, {timestamp}, {columns});")
single, backfill, combined = [], [], []
for topic, table in tables.items():
    text = table == "assessments"
    value_type = "LONGTEXT" if text else "DOUBLE"
    print(f"CREATE TABLE IF NOT EXISTS {table} (id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY, {timestamp},"
          f" raw_id BIGINT UNSIGNED UNIQUE, report_id BIGINT UNSIGNED, value {value_type} NOT NULL);")
    if topic in sensors:
        field = sensors[topic]
        combined.append(f"IF NEW.`{field}` IS NOT NULL THEN INSERT INTO {table}(received_at, report_id, value)"
                        f" VALUES(NEW.received_at, NEW.id, NEW.`{field}`); END IF;")
    condition = "ROW.payload_text IS NOT NULL" if text else "JSON_TYPE(ROW.payload_json) IN ('INTEGER','DOUBLE')"
    predicate = f"BINARY ROW.topic = '{topic}' AND {condition}"
    value = "payload_text" if text else "payload_json"
    single.append(f"IF {predicate.replace('ROW.', 'NEW.')} THEN INSERT INTO {table}(raw_id, received_at, value)"
                  f" VALUES(NEW.id, NEW.received_at, NEW.{value}); END IF;")
    backfill.append(f"INSERT INTO {table}(raw_id, received_at, value) SELECT m.id, m.received_at, m.{value}"
                    f" FROM mqtt_messages m WHERE m.topic = '{topic}' AND m.id <= @cutoff"
                    f" AND m.id < COALESCE((SELECT MIN(raw_id) FROM {table}), @cutoff + 1)"
                    f" AND {predicate.replace('ROW.', 'm.')} ON DUPLICATE KEY UPDATE raw_id=VALUES(raw_id);")
def trigger(name, table, statements):
    return (f"DELIMITER //\nCREATE TRIGGER IF NOT EXISTS {name} AFTER INSERT ON {table} FOR EACH ROW BEGIN\n"
            + "\n".join(statements) + "\nEND//\nDELIMITER ;\n")
print(trigger("split_report", "measurement_reports", combined))
# MQTTStore creates its own raw table. Recover arrivals between its SUBACK and first trigger installation.
(archive / "raw-projections.sql").write_text(trigger("route_publication", "mqtt_messages", single)
        + "SELECT COALESCE(MAX(id),0) INTO @cutoff FROM mqtt_messages;\n" + "\n".join(backfill))
PY
}

archive_subscribers() {
    local common=(in-mqtt --disabled=false remote --host 127.0.0.1 --port "$mqtt"
                  socket --retry=false --reconnect=false session)
    local client_env=(env "HOME=$archive" "XDG_STATE_HOME=$archive" "XDG_CONFIG_HOME=$archive" "XDG_RUNTIME_DIR=$archive")
    : >"$archive/subscriber.log"
    : >"$archive/store.log"
    setsid "${client_env[@]}" mqttcli --config-file /dev/null "${common[@]}" --client-id greenhouse-independent-reader \
        --qos 1 sub --topic 'greenhouse/#' 9<&- >"$archive/subscriber.log" 2>&1 &
    observer=$!
    setsid "${client_env[@]}" mqttstore --config-file "$archive/store.conf" "${common[@]}" --client-id greenhouse-archive \
        --qos 1 sub --topic 'greenhouse/#' db --username greenhouse_writer --database greenhouse \
        storage --projection-file "$archive/projections.json" 9<&- >"$archive/store.log" 2>&1 &
    store=$!
    SECONDS=0
    local grant='Request: "greenhouse/#".*Granted QoS \(r: 1\)'
    until grep -Eq "$grant" "$archive/subscriber.log" && grep -Eq "$grant" "$archive/store.log" &&
        grep -Fq "ensured raw MQTT table 'mqtt_messages'" "$archive/store.log"; do
        roles_alive "$database" "$broker" "$store" "$observer" && (( SECONDS < 30 )) ||
            { echo "Archive startup failed. Inspect $archive/{database,store,subscriber}.log" >&2; return 1; }
        sleep .2
    done
    "${archive_sql[@]}" greenhouse <"$archive/raw-projections.sql"
}
