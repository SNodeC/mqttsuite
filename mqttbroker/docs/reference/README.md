<!-- snodec:begin page-header -->
<a id="banner"></a><a id="page-overview"></a>
<p><picture><source media="(max-width: 640px)" srcset="../../../docs/media/nav/banner-mqttbroker-compact.svg"><img src="../../../docs/media/nav/banner-mqttbroker.svg" alt="MQTTSuite — MQTTBroker" width="100%"></picture></p>
<p><a href="../README.md#banner" title="Up to Guides"><picture><source media="(prefers-color-scheme: dark)" srcset="../../../docs/media/nav/up-guides-dark.svg"><img src="../../../docs/media/nav/up-guides-light.svg" alt="Up to Guides" title="Up to Guides" width="160" height="28"></picture></a><a href="https://github.com/VolkerChristian#banner" title="Volker Christian account"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../../docs/media/nav/account-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../../docs/media/nav/account-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../../docs/media/nav/account-dark.svg"><img align="right" src="../../../docs/media/nav/account-light.svg" alt="Volker Christian account" title="Volker Christian account"></picture></a><a href="https://github.com/SNodeC#banner" title="SNode.C organization"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../../docs/media/nav/organization-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../../docs/media/nav/organization-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../../docs/media/nav/organization-dark.svg"><img align="right" src="../../../docs/media/nav/organization-light.svg" alt="SNode.C organization" title="SNode.C organization"></picture></a><a href="../../../README.md#banner" title="MQTTSuite repository"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../../docs/media/nav/repository-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../../docs/media/nav/repository-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../../docs/media/nav/repository-dark.svg"><img align="right" src="../../../docs/media/nav/repository-light.svg" alt="MQTTSuite repository" title="MQTTSuite repository"></picture></a><br clear="all"></p>
<!-- snodec:end page-header -->

# MQTTBroker reference

## Listener matrix

Use `mqttbroker --config-file "" --command-line=complete` on the target. For every compiled family `in`, `in6` or `un`, the following suffixes describe listener and client names. Use `local --host` and `--port` for IP listeners. Inspect `un-mqtt local --help` for socket naming. The full build enables listeners by default. IP web listeners bind to loopback, while native IP listeners bind to wildcard addresses. Choose private Unix socket paths explicitly and disable every unused listener.

| Wire | Broker suffix | MQTTCLI suffix | Broker IP port | CLI IP port |
| --- | --- | --- | --- | --- |
| MQTT | `-mqtt` | `-mqtt` | 1883 | 1883 |
| MQTT over TLS | `-mqtts` | `-mqtts` | 8883 | 1883 |
| HTTP upgrade | `-http` | `-wsmqtt` | 8080 | 8080 |
| HTTPS upgrade | `-https` | `-wsmqtts` | 8088 | 8088 |

For direct TLS the defaults differ. Set client ports explicitly. For Unix sockets match `local --sun-path` and `remote --sun-path` in a private directory. WebSocket requires the `mqtt` subprotocol. MQTTCLI requests `/ws` by default. The other upgrade paths are `/mqtt` and `/`. The broker build switches `CONFIG_MQTTSUITE_BROKER_WS` and `CONFIG_MQTTSUITE_BROKER_WSS` control upgrades over HTTP and HTTPS. Disabling WS also disables WSS. A disabled upgrade returns 404. The same listener can still serve the dashboard, events and administration routes. Disable the listener itself when unused.

`broker --mqtt-session-store` selects the restart snapshot, `--mqtt-mapping-file` selects [mapping rules](../../../mqttintegrator/docs/reference/mapping.md#banner) and `--html-root` selects installed web assets. Use [private](../examples/private.conf), [central](../examples/central.conf) or [dashboard](../examples/dashboard.conf) settings. Only the last profile opens HTTP.

With no session filename, restarts do not restore retained messages or sessions. An orderly shutdown writes nonempty `session_store`, `subscription_tree` and `retain_tree` sections. Startup consumes the image. See the [recovery rehearsal](../operator-guide.md#3-rehearse-a-restart) before opening a backup.

A named mapping file must be readable and valid on startup. Relative names start in the process working directory. Embedded rules handle incoming client publications and their mapped outputs. The [timer exercise](../system-guide.md#3-follow-derived-traffic) explains why disconnecting a source leaves scheduled outputs in memory. An orderly restart does not preserve scheduled timers.

## Dashboard administration

Keep HTTP and HTTPS private. `/` redirects ordinary browser requests to `/clients`, which serves the dashboard under `/clients/index.html`. The dashboard reads both client and retained data. Anyone who can reach the following POST routes can change broker state. Each accepts a JSON object with `Content-Type: application/json`. Success returns HTTP 200 and `success` set to true. A missing live client returns 404. Missing required fields, invalid topic syntax or an invalid grant request return 400.

| POST under `/api/mqtt/` | Required fields | Effect and independent check |
| --- | --- | --- |
| `disconnect` | `clientId` string | Close this connection. A client may reconnect and an ungraceful exit can trigger its Will. Watch the ID leave and return. |
| `subscribe` | `clientId`, `topic` filter, integer `qos` from 0 to 2 | Add a subscription. Check a matching publication at the client. A retained match can arrive immediately. |
| `unsubscribe` | `clientId`, `topic` filter | Remove that filter. Check the subscription list. Other matches can still deliver, and the client can subscribe again on reconnect. |
| `release` | `topic` name without wildcards | Send empty retained data. A connected reader can see the empty message. Verify removal with a fresh subscription. |

The API checks browser fetch metadata and rejects a foreign Origin host with 403. It grants no cross-origin read access. A direct tool can omit those headers. Enforce access outside the application. For an MQTT-only browser client, allow just the approved upgrade through the proxy. Rehearse a [denied release with unchanged state](../operator-guide.md#2-observe-delivery) and block direct access to the underlying port.

## Dashboard event contract

Send the header `Accept: text/event-stream`. The dashboard reads server-sent events from `/api/mqtt/events` (also available at `/sse`). Keep both paths inside the administrative boundary. A connection begins with `ui-initialize` and broker identity. Expect `client-connected` for each active client, `client-subscribed` for each saved subscription and `retained-message-set` for each saved value. A saved subscription can outlive a disconnected client. The stream then reports changes including `client-disconnected` and `client-unsubscribed`. Treat the 39-second keep-alive comment as a heartbeat. Rebuild the view after reconnect. The server ignores `Last-Event-ID` and sends another snapshot.

Both the initial snapshot and live `retained-message-set` events include the original payload length in bytes as `size`. The broker sends valid UTF-8 in full in `message`, even beyond 65,535 bytes, with embedded zero bytes escaped in JSON. An empty retained publication produces `retained-message-deleted`. Non-retained publications do not update this display.

For invalid UTF-8 the event contains `"message": "[binary payload]"` and `"messageBinary": true`. The inspector uses this flag to show `BINARY` and the original byte count. It hides the placeholder and omits the copy action. A literal UTF-8 message containing `[binary payload]` remains visible and copyable as `TEXT`, even at the same byte count. Subscribe to the MQTT topic to read the original bytes.

Client events use the same rule for `willMessage` and `willMessageBinary`. The `password` field contains `********` when `passwordFlag` is set and an empty string otherwise. An unexpected departure with a retained Will updates live and reopened streams. A graceful DISCONNECT cancels that Will. Dashboard masking leaves usernames and Will data visible and does not protect protocol traces. Subscribers and the session store receive the original message bytes.
