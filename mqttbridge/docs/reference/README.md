<!-- snodec:begin page-header -->
<a id="banner"></a><a id="page-overview"></a>
<p><picture><source media="(max-width: 640px)" srcset="../../../docs/media/nav/banner-mqttbridge-compact.svg"><img src="../../../docs/media/nav/banner-mqttbridge.svg" alt="MQTTSuite — MQTTBridge" width="100%"></picture></p>
<p><a href="../README.md#banner" title="Up to Guides"><picture><source media="(prefers-color-scheme: dark)" srcset="../../../docs/media/nav/up-guides-dark.svg"><img src="../../../docs/media/nav/up-guides-light.svg" alt="Up to Guides" title="Up to Guides" width="160" height="28"></picture></a><a href="https://github.com/VolkerChristian#banner" title="Volker Christian account"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../../docs/media/nav/account-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../../docs/media/nav/account-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../../docs/media/nav/account-dark.svg"><img align="right" src="../../../docs/media/nav/account-light.svg" alt="Volker Christian account" title="Volker Christian account"></picture></a><a href="https://github.com/SNodeC#banner" title="SNode.C organization"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../../docs/media/nav/organization-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../../docs/media/nav/organization-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../../docs/media/nav/organization-dark.svg"><img align="right" src="../../../docs/media/nav/organization-light.svg" alt="SNode.C organization" title="SNode.C organization"></picture></a><a href="../../../README.md#banner" title="MQTTSuite repository"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../../docs/media/nav/repository-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../../docs/media/nav/repository-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../../docs/media/nav/repository-dark.svg"><img align="right" src="../../../docs/media/nav/repository-light.svg" alt="MQTTSuite repository" title="MQTTSuite repository"></picture></a><br clear="all"></p>
<!-- snodec:end page-header -->

# MQTTBridge reference

[Connection and session fields](topology.md#banner) · [Bridge schema](../../lib/bridge-schema.json) · [Editor](../../ui/README.md#banner)

## Management API

The administration listener serves `/config` as the browser editor. `GET /api/bridge/config` reads the topology; `PATCH /api/bridge/config` applies a JSON Patch, persists the definition and may reconnect bridges. `/api/bridge/sse` streams updates. This is a different API from the integrator's draft/deploy workflow; it has no built-in authentication and no corresponding draft/history/rollback routes. Back up the definition before editing, handle 409 while restarting, and verify connections/topic paths after the change. Disabling `admin-legacy` and `admin-tls` does not prevent encrypted broker connections.

Use `Accept: text/event-stream` for the event stream. Send a JSON Patch array with `Content-Type: application/json`. An absent JSON attribute can yield 400. A failed patch can return 404. Conflict during restart returns 409. Inspect both definition and membership after success. See the [complete exercise](../operator-guide.md).

## Inspect a configured topology

Run `mqttbridge --config-file "" --command-line=complete bridge --definition mqttbridge/docs/examples/greenhouse.json` at the repository root. Inspect `garden+site` and `garden+office`. Always supply the definition for dynamic instance inspection. The management ports default to 8081 and 8082. Keep the definition and session files in private writable storage.
