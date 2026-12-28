<!-- snodec:begin page-header -->
<a id="banner"></a><a id="page-overview"></a>
<p><picture><source media="(max-width: 640px)" srcset="../../../docs/media/nav/banner-mqttintegrator-compact.svg"><img src="../../../docs/media/nav/banner-mqttintegrator.svg" alt="MQTTSuite — MQTTIntegrator" width="100%"></picture></p>
<p><a href="../README.md#banner" title="Up to Guides"><picture><source media="(prefers-color-scheme: dark)" srcset="../../../docs/media/nav/up-guides-dark.svg"><img src="../../../docs/media/nav/up-guides-light.svg" alt="Up to Guides" title="Up to Guides" width="160" height="28"></picture></a><a href="https://github.com/VolkerChristian#banner" title="Volker Christian account"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../../docs/media/nav/account-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../../docs/media/nav/account-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../../docs/media/nav/account-dark.svg"><img align="right" src="../../../docs/media/nav/account-light.svg" alt="Volker Christian account" title="Volker Christian account"></picture></a><a href="https://github.com/SNodeC#banner" title="SNode.C organization"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../../docs/media/nav/organization-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../../docs/media/nav/organization-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../../docs/media/nav/organization-dark.svg"><img align="right" src="../../../docs/media/nav/organization-light.svg" alt="SNode.C organization" title="SNode.C organization"></picture></a><a href="../../../README.md#banner" title="MQTTSuite repository"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../../docs/media/nav/repository-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../../docs/media/nav/repository-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../../docs/media/nav/repository-dark.svg"><img align="right" src="../../../docs/media/nav/repository-light.svg" alt="MQTTSuite repository" title="MQTTSuite repository"></picture></a><br clear="all"></p>
<!-- snodec:end page-header -->

# MQTTIntegrator reference

[Mapping fields and complete examples](mapping.md#banner) · [JSON schema](../../../lib/mapping-schema.json) · [Editor](../../ui/README.md#banner)

## Management API

HTTP defaults to 8085 and HTTPS to 8086. Routes start at the listener root. All use Basic authentication with built-in `admin` / `admin`. Send JSON objects with `Content-Type: application/json`. The [operator exercise](../operator-guide.md) uses curl with `--json`.

| Method and path | Request or result |
| --- | --- |
| GET `/schema`, `/config` | Schema or active document. Active response supplies `ETag` and `X-Mapping-Revision` |
| POST `/config/validate` | Full candidate, 422 on invalid mapping |
| POST `/drafts/create` | Optional `draft_id`, creates from active, 409 if taken |
| GET `/drafts/list` | Available drafts |
| POST `/drafts/get` | `draft_id` selects one draft |
| PATCH `/drafts/patch` | `draft_id`, `expected_draft_revision` and JSON Patch array `patch` |
| POST `/drafts/replace` | Use `mapping` for the full replacement and supply the draft ID and revision |
| POST `/drafts/validate` | Validate the named draft |
| POST `/drafts/deploy` | Apply the named draft, optionally checking active `expected_revision` |
| POST `/drafts/delete` | Discard the selected draft |
| GET `/config/history` | Snapshot ID, date and comment |
| POST `/config/rollback` | `snapshot_id` and optional active revision |

Missing edit revision returns 428. Stale edits can return 412. Read the latest state before deciding how to proceed. A missing draft can return 404. `/config` also accepts POST and PATCH for default-draft writes, with `GET /config/validateDraft` and `POST /config/deploy` for that workflow. Prefer named drafts for independent editors.
