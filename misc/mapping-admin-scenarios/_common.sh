#!/usr/bin/env bash
set -euo pipefail

umask 077
if [[ -n "${BASE_URL-}${INTEGRATOR_CMD-}${MAPPING_FILE-}${ADMIN_STORAGE_ROOT-}${PID_FILE-}" ]]; then
    echo "External services, launch commands, files and PID overrides are not allowed." >&2
    exit 2
fi

ADMIN_USER="admin"
ADMIN_PASS="admin"

HTTP_STATUS=""
HTTP_BODY=""
HTTP_BODY_FILE=""
HTTP_HEADERS_FILE=""

log() {
    printf '[%s] %s\n' "$(date -u +%H:%M:%S)" "$*"
}

fail() {
    printf 'ERROR: %s\n' "$*" >&2
    if [[ -n "${HTTP_STATUS}" ]]; then
        printf 'HTTP status: %s\n' "${HTTP_STATUS}" >&2
    fi
    exit 1
}

require_tools() {
    local missing=0
    local tools=(curl jq mktemp awk date cmp python3)
    local t=""
    for t in "${tools[@]}"; do
        if ! command -v "${t}" >/dev/null 2>&1; then
            printf 'Missing required tool: %s\n' "${t}" >&2
            missing=1
        fi
    done

    if [[ "${missing}" -ne 0 ]]; then
        exit 1
    fi
}

cleanup_http_artifacts() {
    if [[ -n "${HTTP_BODY_FILE}" && -f "${HTTP_BODY_FILE}" ]]; then
        rm -f "${HTTP_BODY_FILE}"
    fi
    if [[ -n "${HTTP_HEADERS_FILE}" && -f "${HTTP_HEADERS_FILE}" ]]; then
        rm -f "${HTTP_HEADERS_FILE}"
    fi

    HTTP_BODY_FILE=""
    HTTP_HEADERS_FILE=""
    HTTP_BODY=""
    HTTP_STATUS=""
}

request_json() {
    local method="${1:?method required}"
    local path="${2:?path required}"
    local body="${3:-}"

    owns_listener || fail "Private listener lost"
    cleanup_http_artifacts

    HTTP_BODY_FILE="$(mktemp)"
    HTTP_HEADERS_FILE="$(mktemp)"

    local -a curl_args
    curl_args=(
        -q --noproxy "*" --max-time 5
        -sS
        -u "${ADMIN_USER}:${ADMIN_PASS}"
        -D "${HTTP_HEADERS_FILE}"
        -o "${HTTP_BODY_FILE}"
        -w "%{http_code}"
        -X "${method}"
        "${BASE_URL}${path}"
    )

    if [[ -n "${body}" ]]; then
        curl_args+=(
            -H "Content-Type: application/json"
            --data "${body}"
        )
    fi

    HTTP_STATUS="$(curl "${curl_args[@]}")"
    HTTP_BODY="$(cat "${HTTP_BODY_FILE}")"
}

assert_status() {
    local expected="${1:?expected status required}"
    local context="${2:-request}"

    if [[ "${HTTP_STATUS}" != "${expected}" ]]; then
        fail "${context} expected HTTP ${expected}, got ${HTTP_STATUS}"
    fi
}

json_get() {
    local jq_expr="${1:?jq expression required}"
    jq -r "${jq_expr}" "${HTTP_BODY_FILE}"
}

json_must_get() {
    local jq_expr="${1:?jq expression required}"
    local value
    if ! value="$(jq -er "${jq_expr}" "${HTTP_BODY_FILE}" 2>/dev/null)"; then
        fail "Missing JSON field: ${jq_expr}"
    fi
    printf '%s\n' "${value}"
}

json_contains() {
    local jq_expr="${1:?jq expression required}"
    local needle="${2:?needle required}"
    local haystack
    haystack="$(jq -r "${jq_expr}" "${HTTP_BODY_FILE}")"
    [[ "${haystack}" == *"${needle}"* ]]
}

header_get() {
    local name="${1:?header name required}"

    awk -F': ' -v key="${name}" '
        tolower($1) == tolower(key) {
            gsub("\\r", "", $2)
            print $2
        }
    ' "${HTTP_HEADERS_FILE}" | tail -n 1
}

now_ms() {
    date +%s%3N
}

owns_listener() {
    python3 -IB - "${SCRIPT_DIR}/../../tests" "${integrator_pid}" "${port}" <<'PYTHON'
from types import SimpleNamespace
import sys
sys.path.insert(0, sys.argv[1])
from broker_smoke import listeners
sys.exit(("127.0.0.1", int(sys.argv[3])) not in listeners(SimpleNamespace(pid=int(sys.argv[2]))))
PYTHON
}

stop_integrator() {
    if [[ -n "${integrator_pid-}" ]] && jobs -pr | grep -Fxq "${integrator_pid}"; then
        kill "${integrator_pid}"
        wait "${integrator_pid}" || true
    fi
    integrator_pid=""
}

start_integrator() {
    "${executable}" --config-file "" integrator --mqtt-mapping-file "${MAPPING_FILE}" \
        in-https --disabled=true in-http local --host 127.0.0.1 --port "${port}" \
        socket --retry=false >>"${tmp_dir}/integrator.log" 2>&1 &
    integrator_pid=$!
    local deadline=$((SECONDS + 10))
    until owns_listener; do
        if ! kill -0 "${integrator_pid}" 2>/dev/null || ((SECONDS >= deadline)); then
            fail "Cannot acquire private loopback port"
        fi
        sleep 0.05
    done
    request_json GET /config
    assert_status 200 "Private startup"
}

cleanup() {
    stop_integrator
    rm -rf -- "${tmp_dir}"
}

record_metric() {
    local scenario="${1:?scenario required}"
    local metric="${2:?metric name required}"
    local value="${3:?value required}"
    local unit="${4:-}"

    mkdir -p "$(dirname "${METRICS_FILE}")"

    # Prefer numeric JSON for the value, but fall back to a JSON string if it
    # isn't valid JSON (e.g. a computed "n/a") so a single degenerate metric
    # can never abort the whole scenario run.
    if jq -n --argjson value "${value}" '$value' >/dev/null 2>&1; then
        value_arg=(--argjson value "${value}")
    else
        value_arg=(--arg value "${value}")
    fi

    jq -nc \
        --arg scenario "${scenario}" \
        --arg metric "${metric}" \
        "${value_arg[@]}" \
        --arg unit "${unit}" \
        --arg ts "$(date -u +%Y-%m-%dT%H:%M:%SZ)" \
        '{scenario: $scenario, metric: $metric, value: $value, unit: $unit, ts: $ts}' \
        >>"${METRICS_FILE}"
}

unique_draft_id() {
    local prefix="${1:-draft}"
    printf '%s_%s_%04d\n' "${prefix}" "$(date +%s)" "$((RANDOM % 10000))"
}

get_active_revision() {
    request_json GET "/config"
    assert_status 200 "GET /config"
    jq -r '.meta.revision // 0' "${HTTP_BODY_FILE}"
}

get_active_config_to_file() {
    local out_file="${1:?output file required}"
    request_json GET "/config"
    assert_status 200 "GET /config"
    cp "${HTTP_BODY_FILE}" "${out_file}"
}

create_draft() {
    local draft_id="${1:?draft id required}"
    local payload
    payload="$(jq -nc --arg draft_id "${draft_id}" '{draft_id: $draft_id}')"

    request_json POST "/drafts/create" "${payload}"
}

get_draft() {
    local draft_id="${1:?draft id required}"
    local payload
    payload="$(jq -nc --arg draft_id "${draft_id}" '{draft_id: $draft_id}')"

    request_json POST "/drafts/get" "${payload}"
}

validate_draft() {
    local draft_id="${1:?draft id required}"
    local payload
    payload="$(jq -nc --arg draft_id "${draft_id}" '{draft_id: $draft_id}')"

    request_json POST "/drafts/validate" "${payload}"
}

replace_draft_from_file() {
    local draft_id="${1:?draft id required}"
    local expected_draft_revision="${2:?expected draft revision required}"
    local mapping_file="${3:?mapping file required}"

    if [[ ! -f "${mapping_file}" ]]; then
        fail "Mapping file not found: ${mapping_file}"
    fi

    local payload
    payload="$(jq -nc \
        --arg draft_id "${draft_id}" \
        --argjson expected_draft_revision "${expected_draft_revision}" \
        --slurpfile mapping "${mapping_file}" \
        '{draft_id: $draft_id, expected_draft_revision: $expected_draft_revision, mapping: $mapping[0]}')"

    request_json POST "/drafts/replace" "${payload}"
}

deploy_draft() {
    local draft_id="${1:?draft id required}"
    local expected_revision="${2:-$(get_active_revision)}"
    local payload

    get_draft "${draft_id}"
    assert_status 200 "Read draft revision"
    payload="$(jq -c --argjson expected "${expected_revision}" \
        '{draft_id: .id, expected_revision: $expected, expected_draft_revision: .draft_revision}' "${HTTP_BODY_FILE}")"

    request_json POST "/drafts/deploy" "${payload}"
}

delete_draft() {
    local draft_id="${1:?draft id required}"
    local payload
    payload="$(jq -nc --arg draft_id "${draft_id}" '{draft_id: $draft_id}')"

    request_json POST "/drafts/delete" "${payload}"
}

require_tools
executable="$(realpath "$(command -v "${MQTTINTEGRATOR:-mqttintegrator}")")"
tmp_dir="$(mktemp -d)"
trap cleanup EXIT
export TMPDIR="${tmp_dir}" HOME="${tmp_dir}" XDG_CONFIG_HOME="${tmp_dir}" XDG_STATE_HOME="${tmp_dir}"
ADMIN_STORAGE_ROOT="${tmp_dir}/mqttsuite/admin/integrator"
MAPPING_FILE="${tmp_dir}/lab.json"
METRICS_FILE="${LOGS_DIR:-${tmp_dir}}/metrics.jsonl"
cp "${SCRIPT_DIR}/../../mqttintegrator/docs/examples/workshop.json" "${MAPPING_FILE}"
cd "${tmp_dir}"
port="$(python3 -IB -c 'import socket; s=socket.socket(); s.bind(("127.0.0.1",0)); print(s.getsockname()[1])')"
BASE_URL="http://127.0.0.1:${port}"
integrator_pid=""
start_integrator
