<!-- snodec:begin page-header -->
<a id="banner"></a><a id="page-overview"></a>
<p><picture><source media="(max-width: 640px)" srcset="../../../docs/media/nav/banner-mqttbroker-compact.svg"><img src="../../../docs/media/nav/banner-mqttbroker.svg" alt="MQTTSuite — MQTTBroker" width="100%"></picture></p>
<p><a href="../README.md#banner" title="Up to Guides"><picture><source media="(prefers-color-scheme: dark)" srcset="../../../docs/media/nav/up-guides-dark.svg"><img src="../../../docs/media/nav/up-guides-light.svg" alt="Up to Guides" title="Up to Guides" width="160" height="28"></picture></a><a href="https://github.com/VolkerChristian#banner" title="Volker Christian account"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../../docs/media/nav/account-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../../docs/media/nav/account-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../../docs/media/nav/account-dark.svg"><img align="right" src="../../../docs/media/nav/account-light.svg" alt="Volker Christian account" title="Volker Christian account"></picture></a><a href="https://github.com/SNodeC#banner" title="SNode.C organization"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../../docs/media/nav/organization-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../../docs/media/nav/organization-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../../docs/media/nav/organization-dark.svg"><img align="right" src="../../../docs/media/nav/organization-light.svg" alt="SNode.C organization" title="SNode.C organization"></picture></a><a href="../../../README.md#banner" title="MQTTSuite repository"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../../docs/media/nav/repository-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../../docs/media/nav/repository-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../../docs/media/nav/repository-dark.svg"><img align="right" src="../../../docs/media/nav/repository-light.svg" alt="MQTTSuite repository" title="MQTTSuite repository"></picture></a><br clear="all"></p>
<!-- snodec:end page-header -->

# MQTTBroker reference

## Listener matrix

Use `mqttbroker --config-file /dev/null --command-line=complete` on the target. For every compiled family `in`, `in6` or `un`, the following suffixes describe listener and client names. Use `local --host` and `--port` for IP listeners. Inspect `un-mqtt local --help` for socket naming. The full build enables listeners by default.

| Wire | Broker suffix | MQTTCLI suffix | Broker IP port |
| --- | --- | --- | --- |
| MQTT | `-mqtt` | `-mqtt` | 1883 |
| MQTT over TLS | `-mqtts` | `-mqtts` | 8883 |
| HTTP upgrade | `-http` | `-wsmqtt` | 8080 |
| HTTPS upgrade | `-https` | `-wsmqtts` | 8088 |

Set client ports explicitly. `broker --mqtt-session-store` selects the restart snapshot, `--mqtt-mapping-file` selects [mapping rules](../../../mqttintegrator/docs/reference/mapping.md#banner) and `--html-root` selects installed web assets. Use [private](../examples/private.conf), [central](../examples/central.conf) or [dashboard](../examples/dashboard.conf) settings. Only the last profile opens HTTP.

## Dashboard event contract

Send the header `Accept: text/event-stream`. The dashboard reads server-sent events from `/api/mqtt/events` (also available at `/sse`). Both the initial snapshot and live `retained-message-set` events include the original payload length in bytes as `size`. The broker sends valid UTF-8 in full in `message`, even beyond 65,535 bytes, with embedded zero bytes escaped in JSON. An empty retained publication produces `retained-message-deleted`. Non-retained publications do not update this display.

For invalid UTF-8 the event contains `"message": "[binary payload]"` and `"messageBinary": true`. The inspector uses this flag to show `BINARY` and the original byte count. It hides the placeholder and omits the copy action. A literal UTF-8 message containing `[binary payload]` remains visible and copyable as `TEXT`, even at the same byte count. Subscribe to the MQTT topic to read the original bytes.

Client events use the same rule for `willMessage` and `willMessageBinary`. The `password` field contains `********` when `passwordFlag` is set and an empty string otherwise. These display values also apply to event logs. Subscribers and the session store receive the original message bytes.
