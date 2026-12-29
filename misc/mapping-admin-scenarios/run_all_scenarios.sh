#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/../.." && pwd)"
export REPO_ROOT

umask 077
LOGS_DIR="$(mktemp -d)"
export LOGS_DIR

log() {
    printf '[%s] %s\n' "$(date -u +%H:%M:%S)" "$*"
}

fail() {
    printf 'ERROR: %s\n' "$*" >&2
    exit 1
}

ensure_jq() {
    if command -v jq >/dev/null 2>&1; then
        return
    fi

    if [[ -x "${REPO_ROOT}/.tools/jq" ]]; then
        export PATH="${REPO_ROOT}/.tools:${PATH}"
        return
    fi

    fail "jq is required. Install jq or place an executable at ${REPO_ROOT}/.tools/jq"
}

run_script() {
    local script_path="${1:?script required}"
    local name
    local log_file

    name="$(basename "${script_path}" .sh)"
    log_file="${LOGS_DIR}/${name}.log"

    printf '===== RUN %s =====\n' "${script_path}"

    if bash "${script_path}" >"${log_file}" 2>&1; then
        printf 'result=PASS log=%s\n' "${log_file}"
        printf '%s\n' "${name}:PASS" >>"${LOGS_DIR}/summary.txt"
    else
        printf 'result=FAIL log=%s\n' "${log_file}"
        printf '%s\n' "${name}:FAIL" >>"${LOGS_DIR}/summary.txt"
        printf -- '--- log tail (%s) ---\n' "${name}"
        tail -n 60 "${log_file}" || true
        return 1
    fi
}

print_metrics_table() {
    local metrics_file="${LOGS_DIR}/metrics.jsonl"
    local summary_file="${LOGS_DIR}/metrics_summary.txt"

    if [[ ! -s "${metrics_file}" ]]; then
        log "No metrics recorded at ${metrics_file}"
        return
    fi

    {
        printf 'Metrics summary (raw records in %s)\n' "${metrics_file}"
        printf '%-28s %-32s %14s %10s\n' "scenario" "metric" "value" "unit"
        printf -- '-%.0s' {1..90}
        printf '\n'
        jq -r '[.scenario, .metric, (.value|tostring), .unit] | @tsv' "${metrics_file}" \
            | awk -F'\t' '{printf "%-28s %-32s %14s %10s\n", $1, $2, $3, $4}'
    } | tee "${summary_file}"
}

print_summary() {
    local pass_count
    local fail_count

    pass_count="$(grep -c ':PASS$' "${LOGS_DIR}/summary.txt" || true)"
    fail_count="$(grep -c ':FAIL$' "${LOGS_DIR}/summary.txt" || true)"

    printf '\nSummary\n'
    cat "${LOGS_DIR}/summary.txt"
    printf '\nTotal: %s pass, %s fail\n' "${pass_count}" "${fail_count}"

    if [[ "${fail_count}" -ne 0 ]]; then
        return 1
    fi

    return 0
}

main() {
    local scripts=()

    mkdir -p "${LOGS_DIR}"
    : >"${LOGS_DIR}/summary.txt"
    : >"${LOGS_DIR}/metrics.jsonl"

    ensure_jq

    scripts=(
        "${SCRIPT_DIR}/scenario1_happy_path.sh"
        "${SCRIPT_DIR}/scenario2_occ_layer1_draft_conflict.sh"
        "${SCRIPT_DIR}/scenario3_occ_layer2_stale_deploy.sh"
        "${SCRIPT_DIR}/scenario4_invalid_configuration_rejection.sh"
        "${SCRIPT_DIR}/scenario5_draft_persistence.sh"
        "${SCRIPT_DIR}/scenario6_fr02_json_patch.sh"
        "${SCRIPT_DIR}/scenario7_fr05_history_observability.sh"
        "${SCRIPT_DIR}/scenario8_memory_usage_profile.sh"
        "${SCRIPT_DIR}/scenario9_hot_reload_vs_restart_latency.sh"
        "${SCRIPT_DIR}/scenario10_active_config_crash_recovery.sh"
    )

    local failed=0
    local s=""
    for s in "${scripts[@]}"; do
        if ! run_script "${s}"; then
            failed=1
        fi
    done

    if ! print_summary; then
        failed=1
    fi

    print_metrics_table

    if [[ "${failed}" -ne 0 ]]; then
        exit 1
    fi

    log "All scenarios passed. Logs in ${LOGS_DIR}"
}

main "$@"
