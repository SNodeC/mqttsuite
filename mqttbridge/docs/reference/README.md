<!-- snodec:begin page-header -->
<a id="banner"></a><a id="page-overview"></a>
<p><picture><source media="(max-width: 640px)" srcset="../../../docs/media/nav/banner-mqttbridge-compact.svg"><img src="../../../docs/media/nav/banner-mqttbridge.svg" alt="MQTTSuite — MQTTBridge" width="100%"></picture></p>
<p><a href="../README.md#banner" title="Up to Guides"><picture><source media="(prefers-color-scheme: dark)" srcset="../../../docs/media/nav/up-guides-dark.svg"><img src="../../../docs/media/nav/up-guides-light.svg" alt="Up to Guides" title="Up to Guides" width="160" height="28"></picture></a><a href="https://github.com/VolkerChristian#banner" title="Volker Christian account"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../../docs/media/nav/account-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../../docs/media/nav/account-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../../docs/media/nav/account-dark.svg"><img align="right" src="../../../docs/media/nav/account-light.svg" alt="Volker Christian account" title="Volker Christian account"></picture></a><a href="https://github.com/SNodeC#banner" title="SNode.C organization"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../../docs/media/nav/organization-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../../docs/media/nav/organization-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../../docs/media/nav/organization-dark.svg"><img align="right" src="../../../docs/media/nav/organization-light.svg" alt="SNode.C organization" title="SNode.C organization"></picture></a><a href="../../../README.md#banner" title="MQTTSuite repository"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../../docs/media/nav/repository-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../../docs/media/nav/repository-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../../docs/media/nav/repository-dark.svg"><img align="right" src="../../../docs/media/nav/repository-light.svg" alt="MQTTSuite repository" title="MQTTSuite repository"></picture></a><br clear="all"></p>
<!-- snodec:end page-header -->

# MQTTBridge reference

[Connection and session fields](topology.md#banner) · [Bridge schema](../../lib/bridge-schema.json) · [Editor](../../ui/README.md#banner)

## Management API

Open `/config/index.html` on a private administration listener. Both listeners default to IPv4 loopback. The editor and API have no built-in authentication. `GET /api/bridge/config` returns the complete active definition, including connection credentials. Restrict access even on a shared host. Disable both listeners outside maintenance windows. Broker TLS works independently.

Send an array of JSON Patch operations to `PATCH /api/bridge/config` with `Content-Type: application/json`. Include a `test` operation for the value you plan to change. Save the original first. This interface has no drafts, history or rollback service.

| Response | What to check next |
| --- | --- |
| 200, `persisted: true` and `activation: pending` | The replacement file was saved. All groups restart. Poll GET until the active prefix changes, then check subscriptions and both directions with fresh MQTTCLI messages. |
| 400 | Supply a JSON document and the correct content type. |
| 409 | Another restart is in progress. Wait for completion, read the active definition and review your change again. |
| 422 | The patch test, schema, build capability or uniqueness check failed. A duplicate error identifies both positions. Correct the candidate before saving. |
| 500 while replacing the file | The replacement failed. Check disk space, directory ownership and access to a regular writable file. Verify the old routes and the original file. |

Subscribe to `/api/bridge/sse` with `Accept: text/event-stream`. On reconnect the server replays events since the most recent start. A connected event precedes the subscription request. Use the [bounded checks in the Operator’s Guide](../operator-guide.md#2-apply-one-change) to distinguish restart, grants and actual delivery.

## Inspect a configured topology

From the repository root inspect the names `workshop+site` and `workshop+office`. Startup and inspection leave the input unchanged. The copy below can safely become a private working definition for later edits.

```bash
umask 077
mkdir -p ../mqtt-work
lab=$(mktemp -d ../mqtt-work/bridge.XXXXXXXX)
cp mqttbridge/docs/examples/workshop.json "$lab/lab.json"

mqttbridge --config-file "" --command-line=complete \
    bridge --definition "$lab/lab.json"
```

Management ports default to 8081 and 8082. Keep the definition, backups and session files private.
