<!-- snodec:begin page-header -->
<a id="banner"></a><a id="page-overview"></a>
<p><picture><source media="(max-width: 640px)" srcset="../../../docs/media/nav/banner-mqttintegrator-compact.svg"><img src="../../../docs/media/nav/banner-mqttintegrator.svg" alt="MQTTSuite — MQTTIntegrator" width="100%"></picture></p>
<p><a href="../README.md#banner" title="Up to Guides"><picture><source media="(prefers-color-scheme: dark)" srcset="../../../docs/media/nav/up-guides-dark.svg"><img src="../../../docs/media/nav/up-guides-light.svg" alt="Up to Guides" title="Up to Guides" width="160" height="28"></picture></a><a href="https://github.com/VolkerChristian#banner" title="Volker Christian account"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../../docs/media/nav/account-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../../docs/media/nav/account-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../../docs/media/nav/account-dark.svg"><img align="right" src="../../../docs/media/nav/account-light.svg" alt="Volker Christian account" title="Volker Christian account"></picture></a><a href="https://github.com/SNodeC#banner" title="SNode.C organization"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../../docs/media/nav/organization-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../../docs/media/nav/organization-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../../docs/media/nav/organization-dark.svg"><img align="right" src="../../../docs/media/nav/organization-light.svg" alt="SNode.C organization" title="SNode.C organization"></picture></a><a href="../../../README.md#banner" title="MQTTSuite repository"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../../docs/media/nav/repository-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../../docs/media/nav/repository-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../../docs/media/nav/repository-dark.svg"><img align="right" src="../../../docs/media/nav/repository-light.svg" alt="MQTTSuite repository" title="MQTTSuite repository"></picture></a><br clear="all"></p>
<!-- snodec:end page-header -->

# Mapping fields and examples

[Mapping editor](../../ui/README.md#banner) · [Management API](README.md#management-api)

## Mapping field reference

Use the [browser editor](../../ui/README.md#banner) at `/ui/index.html` to edit one visible rule kind, inspect the whole diff and deploy a validated draft. A subscription may combine static, value and JSON rules. The editor keeps the additional kinds when editing the visible one. Unsupported fields stop import. Use the [management API](README.md#management-api) to edit the other kinds directly, retrieve history or restore a snapshot.

The [mapping schema](../../../lib/mapping-schema.json) defines the available fields.

| Field | Meaning |
| --- | --- |
| `connection` | Optional. Defaults to empty client ID, `keep_alive` 60 seconds, `clean_session` true, no username or password, empty Will topic and message, Will QoS 0 and retain false. Keepalive ranges from 0 to 65535. |
| `meta` | Optional metadata. `revision` defaults to 0. Deployment records the revision, time, deployment ID and source draft. Rollback records `rolled_back_from`. |
| `discover_prefix` | Optional label, empty by default. The editor uses it as a title. It adds nothing to the output topic. |
| `mapping.topic_level` | One topic-level node or an array; `name` matches a literal or MQTT wildcard, with nested `topic_level` or a terminal `subscription` |
| `subscription.qos` | Requested input-subscription QoS (default 0), separate from output QoS |
| `subscription.static` | One static mapping or array; `message_mapping` matches an input message and supplies `mapped_message` |
| `subscription.value` / `json` | One template mapping or array; `mapping_template` renders the output payload from value/JSON context |
| `mapped_topic` | Literal destination on a static rule. Templates render this first, then expose the result as `mapped_topic` to the payload |
| `qos`, `retain` | Output publish policy; defaults 0 and false, not implicit copies of input values |
| `delay` | `-1` emits immediately; non-negative values use the delayed-publish path in seconds |
| `suppressions` | Exact rendered-payload strings to skip for template mappings; an empty retained output is still emitted so retained state can be cleared |
| `mapping.plugins` | Plugin-library paths loaded for registered template callbacks; use trusted local libraries only |

The credential fields and callbacks are sensitive. Enable a plugin only after checking its source and local ownership. A failed plugin load keeps the previous mapper and the recoverable draft. See [recovery](../operator-guide.md#4-recover-a-known-state).

A resumed connection requests current filters again. Retire obsolete subscriptions at the broker after reconciling queued work. A hot edit can change the set in place. Already rendered delayed work keeps its original topic until the client drains or is destroyed. Arrays let one input produce multiple outputs. If template rendering fails, the error is logged and that output is not published.

## Button lookup

Follow the [user exercise](../user-guide.md) with [mapping.json](../examples/mapping.json). Publish pressed to devices/button for on, released for off. For broker-side mapping stop the standalone mapper and use the following broker command in place of its plain listener.

```bash
mqttbroker \
    --config-file mqttbroker/docs/examples/private.conf \
    broker \
        --mqtt-mapping-file mqttintegrator/docs/examples/mapping.json
```

## Room summary

Use the [summary definition](../examples/summary.json) and a private broker. Start these commands from the repository root in separate terminals in order. Wait for the subscription before publishing.

```bash
mqttintegrator \
    --config-file "" \
    integrator \
        --mqtt-mapping-file mqttintegrator/docs/examples/summary.json \
    in-http \
        --disabled=true \
    in-https \
        --disabled=true \
    in-mqtt \
        --disabled=false \
        remote \
            --host 127.0.0.1 \
            --port 18883
```

```bash
mqttcli \
    --config-file "" \
    in-mqtt \
        --disabled=false \
        remote \
            --host 127.0.0.1 \
            --port 18883 \
        session \
            --qos 1 \
        sub \
            --topic normalized/room1/summary
```

```bash
mqttcli \
    --config-file "" \
    in-mqtt \
        --disabled=false \
        remote \
            --host 127.0.0.1 \
            --port 18883 \
        socket \
            --reconnect=false \
        session \
            --qos 1 \
        pub \
            --topic sensors/room1 \
            --message '{"humidity":48,"temperature":21.5}'
```

Expect `T=21.5;H=48` on `normalized/room1/summary`.

## Rehearse the changes in isolation

To exercise the same API as the editor, use [the administration scenarios](../../../misc/mapping-admin-scenarios/run_all_scenarios.sh) on a private Linux host. Install Bash, Python 3, jq and curl. Ensure `command -v mqttintegrator` identifies your test build with its matching UI files. Start in the repository root with a private temporary directory.

```bash
umask 077
mkdir -p ../mqtt-work
TMPDIR=$(mktemp -d "$PWD/../mqtt-work/admin.XXXXXXXX") \
    bash misc/mapping-admin-scenarios/run_all_scenarios.sh
```

Each scenario starts its own service with a fresh copy of the greenhouse mapping. A listener ownership check precedes each request. Keep endpoint, mapping and process overrides unset. The harness refuses an external address. Wait for ten successful results. On failure inspect the named log and the status code before retrying. Keep the logs private.

To simulate a consumer of the mapped messages, open [the button guide](../../APIs/SofaBatton/MQTTCommands) and its optional [local event blueprint](../../APIs/SofaBatton/blueprint). Keep home automation disconnected from real equipment.
