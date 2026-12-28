<!-- snodec:begin page-header -->
<a id="banner"></a><a id="page-overview"></a>
<p><picture><source media="(max-width: 640px)" srcset="../../../docs/media/nav/banner-mqttintegrator-compact.svg"><img src="../../../docs/media/nav/banner-mqttintegrator.svg" alt="MQTTSuite — MQTTIntegrator" width="100%"></picture></p>
<p><a href="../README.md#banner" title="Up to Guides"><picture><source media="(prefers-color-scheme: dark)" srcset="../../../docs/media/nav/up-guides-dark.svg"><img src="../../../docs/media/nav/up-guides-light.svg" alt="Up to Guides" title="Up to Guides" width="160" height="28"></picture></a><a href="https://github.com/VolkerChristian#banner" title="Volker Christian account"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../../docs/media/nav/account-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../../docs/media/nav/account-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../../docs/media/nav/account-dark.svg"><img align="right" src="../../../docs/media/nav/account-light.svg" alt="Volker Christian account" title="Volker Christian account"></picture></a><a href="https://github.com/SNodeC#banner" title="SNode.C organization"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../../docs/media/nav/organization-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../../docs/media/nav/organization-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../../docs/media/nav/organization-dark.svg"><img align="right" src="../../../docs/media/nav/organization-light.svg" alt="SNode.C organization" title="SNode.C organization"></picture></a><a href="../../../README.md#banner" title="MQTTSuite repository"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../../docs/media/nav/repository-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../../docs/media/nav/repository-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../../docs/media/nav/repository-dark.svg"><img align="right" src="../../../docs/media/nav/repository-light.svg" alt="MQTTSuite repository" title="MQTTSuite repository"></picture></a><br clear="all"></p>
<!-- snodec:end page-header -->

# Mapping fields and examples

[Mapping editor](../../ui/README.md#banner) · [Management API](README.md#management-api)

## Mapping field reference

MQTTIntegrator ships a web interface for editing, validating, deploying and rolling back mappings, served at `/ui/index.html` on the admin router and protected by HTTP Basic authentication; see its [sources and build instructions](../../ui/README.md#banner).

The [mapping schema](../../../lib/mapping-schema.json) defines the available fields.

| Field | Meaning |
| --- | --- |
| `mapping.topic_level` | One topic-level node or an array; `name` matches a literal or MQTT wildcard, with nested `topic_level` or a terminal `subscription` |
| `subscription.qos` | Requested input-subscription QoS (default 0), separate from output QoS |
| `subscription.static` | One static mapping or array; `message_mapping` matches an input message and supplies `mapped_message` |
| `subscription.value` / `json` | One template mapping or array; `mapping_template` renders the output payload from value/JSON context |
| `mapped_topic` | Required destination topic/template |
| `qos`, `retain` | Output publish policy; defaults 0 and false, not implicit copies of input values |
| `delay` | `-1` emits immediately; non-negative values use the delayed-publish path in seconds |
| `suppressions` | Exact rendered-payload strings to skip for template mappings; an empty retained output is still emitted so retained state can be cleared |
| `mapping.plugins` | Plugin-library paths loaded for registered template callbacks; use trusted local libraries only |

Arrays let one input produce multiple outputs. If template rendering fails, the error is logged and that output is not published.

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
    --config-file /dev/null \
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
    --config-file /dev/null \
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
    --config-file /dev/null \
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

Expect T=21.5;H=48 on normalized/room1/summary.
