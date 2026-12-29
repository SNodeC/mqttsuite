#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=./_common.sh
source "${SCRIPT_DIR}/_common.sh"


log "Scenario 10: Active-config persistence and normal restart recovery"

if [[ ! -f "${MAPPING_FILE}" ]]; then
    fail "Mapping file not found: ${MAPPING_FILE}"
fi

# --- Part A: a real deploy replaces the mapping file ----
active_revision_before="$(get_active_revision)"
draft_id="$(unique_draft_id "s10crash")"

log "Creating draft ${draft_id} from active revision ${active_revision_before}"
create_draft "${draft_id}"
assert_status 201 "POST /drafts/create"
draft_revision="$(json_must_get '.draft_revision')"

get_draft "${draft_id}"
assert_status 200 "POST /drafts/get"

mapping_file="${tmp_dir}/mapping.json"
updated_mapping_file="${tmp_dir}/mapping.updated.json"
jq '.mapping' "${HTTP_BODY_FILE}" >"${mapping_file}"
marker_a="scenario10-${draft_id}-$(date -u +%Y%m%dT%H%M%SZ)"
jq --arg marker "${marker_a}" '.meta.comment = $marker' "${mapping_file}" >"${updated_mapping_file}"

replace_draft_from_file "${draft_id}" "${draft_revision}" "${updated_mapping_file}"
assert_status 200 "POST /drafts/replace"

deploy_draft "${draft_id}" "${active_revision_before}"
assert_status 200 "POST /drafts/deploy"

deploy_status="$(json_must_get '.status')"
deployed_revision_a="$(json_must_get '.revision')"
if [[ "${deploy_status}" != "persist-ack" ]]; then
    fail "Expected deploy status=persist-ack (mappingPersisted=true), got '${deploy_status}'"
fi

log "Deploy A acknowledged: status=${deploy_status}, revision=${deployed_revision_a}"

# Round-trip check: confirm the direct write in persistMapping() actually put
# the new content on disk, not just in memory. Prior scenarios never opened
# the mapping file directly, so this is new coverage.
on_disk_comment_a="$(jq -r '.meta.comment // ""' "${MAPPING_FILE}")"
on_disk_revision_a="$(jq -r '.meta.revision // 0' "${MAPPING_FILE}")"
if [[ "${on_disk_comment_a}" != "${marker_a}" ]]; then
    fail "On-disk mapping file comment '${on_disk_comment_a}' does not match deployed marker '${marker_a}'"
fi
if [[ "${on_disk_revision_a}" -ne "${deployed_revision_a}" ]]; then
    fail "On-disk mapping file revision ${on_disk_revision_a} does not match deployed revision ${deployed_revision_a}"
fi

log "On-disk mapping file confirmed to match deployed revision ${deployed_revision_a}"

# --- Part B: persist a second deployment -----------------------------------
draft_id_b="$(unique_draft_id "s10crash2")"
create_draft "${draft_id_b}"
assert_status 201 "POST /drafts/create (second draft)"
draft_revision_b="$(json_must_get '.draft_revision')"

get_draft "${draft_id_b}"
assert_status 200 "POST /drafts/get (second draft)"

mapping_file_b="${tmp_dir}/mapping.b.json"
updated_mapping_file_b="${tmp_dir}/mapping.b.updated.json"
jq '.mapping' "${HTTP_BODY_FILE}" >"${mapping_file_b}"
marker_b="scenario10-${draft_id_b}-$(date -u +%Y%m%dT%H%M%SZ)"
jq --arg marker "${marker_b}" '.meta.comment = $marker' "${mapping_file_b}" >"${updated_mapping_file_b}"

replace_draft_from_file "${draft_id_b}" "${draft_revision_b}" "${updated_mapping_file_b}"
assert_status 200 "POST /drafts/replace (second draft)"

deploy_draft "${draft_id_b}" "${deployed_revision_a}"
assert_status 200 "POST /drafts/deploy (second draft, orphan tmp still present)"

deployed_revision_b="$(json_must_get '.revision')"
deploy_status_b="$(json_must_get '.status')"
if [[ "${deploy_status_b}" != "persist-ack" ]]; then
    fail "Expected second deploy status=persist-ack, got '${deploy_status_b}'"
fi

on_disk_comment_b="$(jq -r '.meta.comment // ""' "${MAPPING_FILE}")"
if [[ "${on_disk_comment_b}" != "${marker_b}" ]]; then
    fail "On-disk mapping file comment '${on_disk_comment_b}' does not reflect the second deploy '${marker_b}'"
fi

log "Second deploy persisted; revision now ${deployed_revision_b}"

record_metric "scenario10_recovery" "active_config_persistence_verified" "1" "bool"

# --- Part C: restart recovery (NFR-04) --------------------------------------
stop_integrator
start_integrator

request_json GET "/config"
assert_status 200 "GET /config after restart"
recovered_comment="$(json_must_get '.meta.comment')"
recovered_revision="$(json_must_get '.meta.revision')"

if [[ "${recovered_comment}" != "${marker_b}" ]]; then
    fail "After restart, expected active config marker '${marker_b}', got '${recovered_comment}'"
fi
if [[ "${recovered_revision}" -ne "${deployed_revision_b}" ]]; then
    fail "After restart, expected active revision ${deployed_revision_b}, got ${recovered_revision}"
fi

record_metric "scenario10_recovery" "nfr04_restart_recovery_verified" "1" "bool"

printf '\nScenario 10 PASS\n'
printf 'Two deployments were saved to the active mapping file.\n'
printf 'After a real process restart, the active config recovered to revision %s (marker: %s).\n' \
    "${deployed_revision_b}" "${marker_b}"
