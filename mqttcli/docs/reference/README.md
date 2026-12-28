<!-- snodec:begin page-header -->
<a id="banner"></a><a id="page-overview"></a>
<p><picture><source media="(max-width: 640px)" srcset="../../../docs/media/nav/banner-mqttcli-compact.svg"><img src="../../../docs/media/nav/banner-mqttcli.svg" alt="MQTTSuite — MQTTCLI" width="100%"></picture></p>
<p><a href="../README.md#banner" title="Up to Guides"><picture><source media="(prefers-color-scheme: dark)" srcset="../../../docs/media/nav/up-guides-dark.svg"><img src="../../../docs/media/nav/up-guides-light.svg" alt="Up to Guides" title="Up to Guides" width="160" height="28"></picture></a><a href="https://github.com/VolkerChristian#banner" title="Volker Christian account"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../../docs/media/nav/account-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../../docs/media/nav/account-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../../docs/media/nav/account-dark.svg"><img align="right" src="../../../docs/media/nav/account-light.svg" alt="Volker Christian account" title="Volker Christian account"></picture></a><a href="https://github.com/SNodeC#banner" title="SNode.C organization"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../../docs/media/nav/organization-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../../docs/media/nav/organization-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../../docs/media/nav/organization-dark.svg"><img align="right" src="../../../docs/media/nav/organization-light.svg" alt="SNode.C organization" title="SNode.C organization"></picture></a><a href="../../../README.md#banner" title="MQTTSuite repository"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../../docs/media/nav/repository-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../../docs/media/nav/repository-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../../docs/media/nav/repository-dark.svg"><img align="right" src="../../../docs/media/nav/repository-light.svg" alt="MQTTSuite repository" title="MQTTSuite repository"></picture></a><br clear="all"></p>
<!-- snodec:end page-header -->

# MQTTCLI reference

## Connection and action fields

Inspect `mqttcli --config-file /dev/null --command-line=complete` and `mqttcli in-mqtt --help=expanded`. Use [the listener matrix](../../../mqttbroker/docs/reference/README.md#listener-matrix) for transport names. The [morning file](../examples/morning.json) contains the five simulated fields.

| Section | Key choices |
| --- | --- |
| instance | `--disabled=false` enables a client. Select `in-mqtt` for IPv4 TCP |
| `remote` | `--host` and `--port` for IP, `--sun-path` for Unix |
| `socket` | `--retry` controls retry policy, `--reconnect` a subsequent connection, `--connect-timeout` bounds connection establishment |
| `http` | `--target /ws` selects the WebSocket upgrade request path |
| `tls` | `--ca-cert` and `--sni` select trust and requested server name |
| `session` | `--client-id`, `--keep-alive` (60 seconds), `--qos` (0), `--retain-session` (false), `--username` and `--password` |
| `session` Will | `--will-topic`, `--will-message`, `--will-qos` and `--will-retain` |
| `pub` | `--topic` and `--message` required, `--retain` defaults to false |
| `sub` | `--topic` accepts filters, optionally suffixed with `##0`, `##1` or `##2` |

Inspect a safe example with `--command-line=standard` at application scope and read diagnostics separately. A published topic cannot contain a wildcard. An MQTT packet identifier is scoped to an exchange. Treat the independent receipt as the delivery check.
