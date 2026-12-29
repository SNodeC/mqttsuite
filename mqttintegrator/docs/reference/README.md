<!-- snodec:begin page-header -->
<a id="banner"></a><a id="page-overview"></a>
<p><picture><source media="(max-width: 640px)" srcset="../../../docs/media/nav/banner-mqttintegrator-compact.svg"><img src="../../../docs/media/nav/banner-mqttintegrator.svg" alt="MQTTSuite — MQTTIntegrator" width="100%"></picture></p>
<p><a href="../README.md#banner" title="Up to Guides"><picture><source media="(prefers-color-scheme: dark)" srcset="../../../docs/media/nav/up-guides-dark.svg"><img src="../../../docs/media/nav/up-guides-light.svg" alt="Up to Guides" title="Up to Guides" width="160" height="28"></picture></a><a href="https://github.com/VolkerChristian#banner" title="Volker Christian account"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../../docs/media/nav/account-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../../docs/media/nav/account-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../../docs/media/nav/account-dark.svg"><img align="right" src="../../../docs/media/nav/account-light.svg" alt="Volker Christian account" title="Volker Christian account"></picture></a><a href="https://github.com/SNodeC#banner" title="SNode.C organization"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../../docs/media/nav/organization-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../../docs/media/nav/organization-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../../docs/media/nav/organization-dark.svg"><img align="right" src="../../../docs/media/nav/organization-light.svg" alt="SNode.C organization" title="SNode.C organization"></picture></a><a href="../../../README.md#banner" title="MQTTSuite repository"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../../docs/media/nav/repository-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../../docs/media/nav/repository-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../../docs/media/nav/repository-dark.svg"><img align="right" src="../../../docs/media/nav/repository-light.svg" alt="MQTTSuite repository" title="MQTTSuite repository"></picture></a><br clear="all"></p>
<!-- snodec:end page-header -->

# MQTTIntegrator reference

[Mapping fields and complete examples](mapping.md#banner) · [JSON schema](../../../lib/mapping-schema.json) · [Editor](../../ui/README.md#banner)

## Management API

HTTP defaults to 8085 and HTTPS to 8086 on IPv4 loopback. Both can reveal full connection settings. Keep the service and its temporary directory private. Routes start at the listener root. All use Basic authentication with built-in `admin` / `admin`. Send JSON objects with `Content-Type: application/json`. The [operator exercise](../operator-guide.md) uses curl with `--json`.

| Method and path | Request or result |
| --- | --- |
| GET `/schema`, `/config` | Schema or active document. Active response supplies `ETag` and `X-Mapping-Revision` |
| POST `/config/validate` | Full candidate, 422 on invalid mapping |
| POST `/drafts/create` | Optional `draft_id`, creates from active, 409 if taken |
| GET `/drafts/list` | Available drafts |
| POST `/drafts/get` | `draft_id` selects one draft |
| PATCH `/drafts/patch` | `draft_id`, `expected_draft_revision` and JSON Patch array `patch` |
| POST `/drafts/replace` | Use `mapping` for the full replacement and supply the draft ID and revision |
| POST `/drafts/validate` | Return `valid`, `base_revision` and `draft_revision` for the named draft |
| POST `/drafts/deploy` | Supply `draft_id`, `expected_draft_revision` and active `expected_revision` or its `If-Match` header |
| POST `/drafts/delete` | Discard the selected draft |
| GET `/config/history` | Snapshot ID, date and comment |
| POST `/config/rollback` | `snapshot_id` and optional active revision |

Reserve a fresh name per change. Compare the candidate and active documents. Keep the revision from the edit and compare it with `/drafts/validate`. Deploy only the pair you actually reviewed. Missing preconditions return 428, a stale draft, mismatched base or changed active revision returns 412 and a missing draft returns 404. Fetch current state before reconciling edits. Recreate a stale-base draft from the new live version. Avoid reusing a deleted draft name.

`/config` also accepts POST and PATCH for default-draft writes. For that workflow check `GET /config/validateDraft` and pass both revisions to `POST /config/deploy`. Every deploy caller must supply both checks. Prefer named drafts for independent work. The editor creates its own named draft. Use the API for history and rollback.

| What you see | What it proves | Next check |
| --- | --- | --- |
| 201 or 200 on draft creation, editing or validation | A draft exists, changed or passed validation | Read it back and compare the entire candidate. Live routing is unchanged. |
| 200 and `persist-ack` on deploy or rollback | The replacement file was saved and active rules switched | Compare the file with `GET /config`, restart from it and send a fresh sample. |
| 200 and `deploy-ack` | Rules switched in memory without a selected file | Save a verified copy privately before stopping. Select it explicitly on the next launch. |
| `reload_mode: hot` | Existing clients receive local subscription changes | Check requested `subscribed` and `unsubscribed` counts. A destination-only edit can have zero for both. |
| `reload_mode: reconnect` | Connection settings changed | Wait for each new connection and check the grants. `instances` counts local clients. |
| 422 or 500 | Candidate rejection, plugin error or persistence failure is possible | Preserve the draft, compare live rules, file and history, correct the cause and repeat validation. |
| Fresh marker at the intended destination | One complete route worked | Exercise removed filters, delayed work and the reverse or recovery route independently. |

A selected file must be a writable regular file in a private writable directory. Replacement uses a private temporary file and rename. Readers see a complete document. A process interruption can leave temporary files or a draft. Inspect the revision before cleanup. [Operator chapters 3 and 4](../operator-guide.md#3-deploy-and-measure) give the MQTT and cold-restart checks.
