<!-- snodec:begin page-header -->
<a id="banner"></a><a id="page-overview"></a>
<p><picture><source media="(max-width: 640px)" srcset="../../../docs/media/nav/banner-mqttbridge-compact.svg"><img src="../../../docs/media/nav/banner-mqttbridge.svg" alt="MQTTSuite — MQTTBridge" width="100%"></picture></p>
<p><a href="../README.md#banner" title="Up to Bridge docs"><picture><source media="(prefers-color-scheme: dark)" srcset="../../../docs/media/nav/up-mqttbridge-docs-dark.svg"><img src="../../../docs/media/nav/up-mqttbridge-docs-light.svg" alt="Up to Bridge docs" title="Up to Bridge docs" width="160" height="28"></picture></a><a href="https://github.com/VolkerChristian#banner" title="Volker Christian account"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../../docs/media/nav/account-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../../docs/media/nav/account-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../../docs/media/nav/account-dark.svg"><img align="right" src="../../../docs/media/nav/account-light.svg" alt="Volker Christian account" title="Volker Christian account"></picture></a><a href="https://github.com/SNodeC#banner" title="SNode.C organization"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../../docs/media/nav/organization-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../../docs/media/nav/organization-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../../docs/media/nav/organization-dark.svg"><img align="right" src="../../../docs/media/nav/organization-light.svg" alt="SNode.C organization" title="SNode.C organization"></picture></a><a href="../../../README.md#banner" title="MQTTSuite repository"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../../docs/media/nav/repository-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../../docs/media/nav/repository-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../../docs/media/nav/repository-dark.svg"><img align="right" src="../../../docs/media/nav/repository-light.svg" alt="MQTTSuite repository" title="MQTTSuite repository"></picture></a><br clear="all"></p>
<!-- snodec:end page-header -->

# Connect two brokers

<picture><source media="(max-width: 640px)" srcset="../figures/bridge-topics-mobile.svg"><img src="../figures/bridge-topics.svg" alt="Topic prefixes in both directions between brokers A and B" width="100%"></picture>

MQTTBridge connects as a client to every broker in a logical bridge. Messages received from one connection are forwarded to the other connected brokers, not directly back to their origin. Subscription filters decide which messages enter the bridge; prefixes decide their destination topics.

## Start with the working topology

Start with the [two-broker walkthrough](../user-guide.md) for configuration, commands and expected messages.

In the reverse direction, `commands/light` published on broker B becomes `relay/b/a/commands/light` on A. Preserve the rule **bridge prefix + origin prefix + destination prefix + original topic** when designing both directions.

## Topology and delivery fields

These fields are defined by [the bridge schema](../../lib/bridge-schema.json) and composed in `BridgeStore.cpp`. Per-bridge MQTT clients are separate from the bridge administration listeners.

| Scope / field | Meaning |
| --- | --- |
| `bridge.name`, `bridge.prefix` | Unique nonempty name across all groups and a literal prefix for one logical bridge |
| `broker.network.instance_name` | Unique nonempty label within its group. The effective instance is `bridge-name+instance_name` |
| `broker.network.protocol` | `in` or `in6` with matching `host` and `port`, or `un` with `path` |
| `broker.network.encryption` / `transport` | `legacy` or `tls`; `stream` or `websocket`, subject to built components |
| `broker.topics[].topic`, `qos` | Input subscription filter and requested subscription QoS (0–2) |
| `broker.prefix` | Origin/destination topic prefix, combined with the bridge prefix |
| `broker.mqtt.client_id`, `clean_session` | Identity and MQTT session policy; use a stable unique ID when deliberately retaining a broker-side session |
| `broker.session_store` | Local session-store path; keep it distinct per connection and writable by the bridge service account |
| `broker.mqtt.keep_alive` | MQTT keepalive from 0 to 65535 seconds, default 60 |
| `broker.mqtt.username`, `password` | Credentials sent to the remote broker; that broker owns authentication |
| `broker.mqtt.will_*` | Broker-side last-will topic, payload, QoS and retain policy |
| `broker.mqtt.loop_prevention` | Requests the non-standard CONNECT bridge bit (e.g. Mosquitto); requires broker support and does not make arbitrary topologies safe |

Check every group including disabled entries. Both names exclude whitespace and `+ = : { } ,` because names must work as command-line identifiers. The server reports both conflicting positions on a duplicate and refuses to replace the topology.

The network object selects exactly one address. Set `un.path` to the full socket name in the service’s private work directory for native MQTT and for WebSocket alike. The schema limit is 107 characters. Keep the encoded path within the platform’s socket length as well. Choose `stream` or `websocket` and independently `legacy` or `tls`. An installed client must support all three choices. `CONFIG_MQTTSUITE_BRIDGE_TCP_IPV4`, `TCP_IPV6` and `UNIX` select the families. Use the same variable prefix for `TLS_IPV4`, `TLS_IPV6` and `UNIX_TLS`. WebSocket additionally requires `WS`, and its encrypted variant requires `WSS`. Bluetooth RFCOMM and L2CAP are unavailable.

Each hop can lower QoS. For the workshop route A grants 0, so a QoS 1 publication reaches B at 0 even if a reader there requests 1. The bridge also forwards the retain flag **as delivered**. A live subscription can receive a cleared retain flag even when the publisher asked the broker to store the reading. MQTTBroker preserves the original retain flag for a bridge client that sets `loop_prevention`. Follow [Give a late reader a value](../user-guide.md#4-give-a-late-reader-a-value) to test the live delivery, saved copy and removal. To test stored state, start a new subscriber after the publication. Look for an immediate retained value without sending a second reading. Repeat at the destination before assuming both brokers saved it.

A clean session starts with the current filters. A persistent session can resume old filters and queued work. The client requests its current filters on either connection and checks each delivery against them. A removed filter may still exist at the broker. Inventory pending work and remove obsolete subscriptions there or retire the session in a maintenance window. Local `session_store` files hold client state separately. The [Operator’s Guide](../operator-guide.md#3-recover-after-a-link-failure) gives a two-marker check.

## Encrypted remote-broker connection

Use the [workshop topology](../examples/bridge.json) and a private copy. Broker A listens on the clear loopback port 18883. For B use the loopback [TLS listener](../../../docs/guides/deployment.md#configure-tls) on 18884 instead of the central profile. Its certificate must cover `localhost`. In the directory with `ca.pem`, copy the example to `bridge.json`. Change only the encryption of the second connection.

```bash
jq -S --indent 4 '.bridges[0].brokers[1].network.encryption = "tls"' \
    bridge.json > office.json
```

Verify the presented certificate for `localhost` using the OpenSSL identity check in the linked TLS exercise. `--sni` supplies a requested server name. It does not enforce a hostname match.

The connection is named `demo+demo-b` because the logical bridge name is `demo` and the configured instance name is `demo-b`. The definition chooses transport and address. The dynamically created instance supplies client trust. Start the bridge with both administration listeners disabled.

```bash
mqttbridge \
    --config-file "" \
    bridge \
        --definition office.json \
    admin-legacy \
        --disabled=true \
    admin-tls \
        --disabled=true \
    demo+demo-b \
        tls \
            --ca-cert ca.pem \
            --sni localhost
```

In a second terminal in the same private directory start the office observer. Wait for its subscription grant.

```bash
mqttcli \
    --config-file "" \
    in-mqtts \
        --disabled=false \
        remote \
            --host 127.0.0.1 \
            --port 18884 \
        tls \
            --ca-cert ca.pem \
            --sni localhost \
        sub \
            --topic 'relay/a/b/#'
```

Publish the workshop temperature at A as in the [User’s Guide](../user-guide.md). Expect `relay/a/b/telemetry/temperature` at B. Check B’s TLS handshake and the bridge client’s connection before investigating filters. Use the actual remote hostname, certificate identity, trusted CA and an appropriate network boundary on a distributed installation. Configure client certificates if required by the server.

## Administration

MQTTBridge ships a web interface for editing its configuration; its [sources and build instructions](../../ui/README.md#banner) live in `mqttbridge/ui/`.

`admin-legacy` (8081) and `admin-tls` (8082) expose the mutable configuration API, under `/api/bridge/config`, without built-in authentication. Disable both when not used; otherwise isolate/authenticate them outside the application. Do not expose administration merely to establish encrypted MQTT connections. See [deployment](../../../docs/guides/deployment.md#banner).

## Extend the topology

When adding brokers, keep output topics outside the input subscriptions to prevent feedback, as the sample does with `relay/…`.

For remote brokers, configure TLS and broker access credentials. Choose subscriptions, QoS and persistent-session settings for the messages you need to forward.

Stop all demonstration processes with Ctrl+C.

See [deployment](../../../docs/guides/deployment.md#banner) or [the bridge JSON schema](../../lib/bridge-schema.json).
