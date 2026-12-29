<!-- snodec:begin page-header -->
<a id="banner"></a><a id="page-overview"></a>
<p><picture><source media="(max-width: 640px)" srcset="../../../docs/media/nav/banner-mqttcli-compact.svg"><img src="../../../docs/media/nav/banner-mqttcli.svg" alt="MQTTSuite — MQTTCLI" width="100%"></picture></p>
<p><a href="../README.md#banner" title="Up to Guides"><picture><source media="(prefers-color-scheme: dark)" srcset="../../../docs/media/nav/up-guides-dark.svg"><img src="../../../docs/media/nav/up-guides-light.svg" alt="Up to Guides" title="Up to Guides" width="160" height="28"></picture></a><a href="https://github.com/VolkerChristian#banner" title="Volker Christian account"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../../docs/media/nav/account-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../../docs/media/nav/account-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../../docs/media/nav/account-dark.svg"><img align="right" src="../../../docs/media/nav/account-light.svg" alt="Volker Christian account" title="Volker Christian account"></picture></a><a href="https://github.com/SNodeC#banner" title="SNode.C organization"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../../docs/media/nav/organization-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../../docs/media/nav/organization-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../../docs/media/nav/organization-dark.svg"><img align="right" src="../../../docs/media/nav/organization-light.svg" alt="SNode.C organization" title="SNode.C organization"></picture></a><a href="../../../README.md#banner" title="MQTTSuite repository"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../../docs/media/nav/repository-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../../docs/media/nav/repository-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../../docs/media/nav/repository-dark.svg"><img align="right" src="../../../docs/media/nav/repository-light.svg" alt="MQTTSuite repository" title="MQTTSuite repository"></picture></a><br clear="all"></p>
<!-- snodec:end page-header -->

# MQTTCLI reference

## Connection and action fields

Inspect `mqttcli --config-file "" --command-line=complete` and `mqttcli in-mqtt --help=expanded`. Use [the listener matrix](../../../mqttbroker/docs/reference/README.md#listener-matrix) for transport names. The [morning file](../examples/morning.json) contains the five simulated fields.

### Choose the peer

The application starts each instance disabled. Use `--disabled=false` and supply at least one action per enabled instance. Select `in-` for IPv4, `in6-` for IPv6 and `un-` for Unix sockets. These defaults apply to the compiled IP families.

| Transport | Client suffix | Client port | Broker port |
| --- | --- | --- | --- |
| Native MQTT | `mqtt` | 1883 | 1883 |
| Direct TLS | `mqtts` | 1883 | 8883 |
| WebSocket | `wsmqtt` | 8080 | 8080 |
| Secure WebSocket | `wsmqtts` | 8088 | 8088 |

Use `remote --host` and `--port` for IP. Supply `remote --sun-path` for Unix. For WebSocket, `http --target` defaults to `/ws` and the client requests the `mqtt` subprotocol. Check the broker’s accepted upgrade routes before changing the target.

In `tls`, `--ca-cert` supplies trust anchors. `--cert` and `--cert-key` supply a client identity for mutual TLS. `--sni` requests a server name. It does not enforce a peer hostname match. See the [certificate exercise](../../../docs/guides/deployment.md#configure-tls) for independent negative and positive checks.

### Choose the connection lifetime

MQTTCLI enables `socket --retry` for initial failures and `--reconnect` for subsequent connections. It sets `--retry-base` to 1. Framework defaults include a ten-second `--connect-timeout` per connection attempt and `--retry-tries 0`, meaning unlimited attempts for retryable failures. For a single job disable both switches and [bound the whole process](../operator-guide.md#2-bound-a-scheduled-probe).

| `session` option | Default and constraint |
| --- | --- |
| `--client-id` | Empty by default. Choose a unique, stable ID to resume a session. |
| `--retain-session` | False starts a clean session, even when printed as `--retain-session=false` by active inspection. True requests the broker’s saved state and requires a nonempty `--client-id`. MQTTCLI has no local protocol file. |
| `--keep-alive` | 60 seconds. A value of 0 disables the MQTT keepalive interval. |
| `--qos` | Default 0. Choose 0, 1 or 2 for both actions unless a topic overrides it. |
| `--username` and `--password` | Empty by default. A nonempty password requires a username. Supply secrets only in a private file. |
| `--will-topic` and `--will-message` | Empty by default. A nonempty message requires a topic. |
| `--will-qos` and `--will-retain` | Level 0 and false by default. Select level 0, 1 or 2 and a concrete Will topic before requesting retention. |

### Choose the actions

`pub` requires one `--topic` without wildcards and one `--message`. `--retain` defaults to false. An empty retained payload clears the saved value. `sub --topic` accepts one or more filters. For both actions use exactly `##0`, `##1` or `##2` at the end of an argument to override the session default. A final `#` wildcard followed by `##1` gives three adjacent hashes.

With the [private broker](../../../mqttbroker/docs/quickstart.md#1-start-in-isolation) running, try two filters in one request.

```bash
mqttcli \
    --config-file "" \
    in-mqtt \
        --disabled=false \
        remote \
            --host 127.0.0.1 \
            --port 18883 \
        sub \
            --topic 'greenhouse/###1' 'factory/+##0'
```

Look for `r: 1` and `r: 0` in that order. A broker can grant a lower level or refuse a filter with 128. A granted filter keeps the reader active. Stop it with Ctrl+C. A malformed override, invalid filter or rejected publication leaves the request unsuccessful. MQTTCLI only waits for real pending exchanges and granted subscriptions.

Inspect a sanitized profile with `--command-line=standard` before the instance. Use `--command-line=required` for mandatory fields and `--command-line=active` for effective defaults. Preserve the nonpersistent `--config-file ""` when running the printed command. A reconstruction does not prove a successful connection.

A normally ending process returns 1 if enabled instances have unfinished or refused work. Framework errors and signals can yield other nonzero values. A successful publisher at level 0 reports local submission. At levels 1 and 2 look for `PUBACK received` or `PUBCOMP received`. Check an independent subscriber for the actual value at every level.
