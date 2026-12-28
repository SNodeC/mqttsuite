<!-- snodec:begin page-header -->
<a id="banner"></a><a id="page-overview"></a>
<p><picture><source media="(max-width: 640px)" srcset="../docs/media/nav/banner-mqttintegrator-compact.svg"><img src="../docs/media/nav/banner-mqttintegrator.svg" alt="MQTTSuite — MQTTIntegrator" width="100%"></picture></p>
<p><a href="../README.md#banner" title="Up to MQTTSuite"><picture><source media="(prefers-color-scheme: dark)" srcset="../docs/media/nav/up-mqttsuite-dark.svg"><img src="../docs/media/nav/up-mqttsuite-light.svg" alt="Up to MQTTSuite" title="Up to MQTTSuite" width="160" height="28"></picture></a><a href="https://github.com/VolkerChristian#banner" title="Volker Christian account"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../docs/media/nav/account-icon-dark.svg"><source media="(max-width: 640px)" srcset="../docs/media/nav/account-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../docs/media/nav/account-dark.svg"><img align="right" src="../docs/media/nav/account-light.svg" alt="Volker Christian account" title="Volker Christian account"></picture></a><a href="https://github.com/SNodeC#banner" title="SNode.C organization"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../docs/media/nav/organization-icon-dark.svg"><source media="(max-width: 640px)" srcset="../docs/media/nav/organization-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../docs/media/nav/organization-dark.svg"><img align="right" src="../docs/media/nav/organization-light.svg" alt="SNode.C organization" title="SNode.C organization"></picture></a><a href="../README.md#banner" title="MQTTSuite repository"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../docs/media/nav/repository-icon-dark.svg"><source media="(max-width: 640px)" srcset="../docs/media/nav/repository-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../docs/media/nav/repository-dark.svg"><img align="right" src="../docs/media/nav/repository-light.svg" alt="MQTTSuite repository" title="MQTTSuite repository"></picture></a><br clear="all"></p>
<!-- snodec:end page-header -->

# MQTTIntegrator

<!-- snodec:begin menu -->
<p>
  <a href="#quickstart" title="Start"><img src="../docs/media/menu/start.svg" alt="Start" width="160" height="28"></a>
  <a href="#installation" title="Install"><img src="../docs/media/menu/install.svg" alt="Install" width="160" height="28"></a>
  <a href="../docs/guides/build-from-source.md#banner" title="Build"><img src="../docs/media/menu/build.svg" alt="Build" width="160" height="28"></a>
  <a href="docs/user-guide.md" title="Use"><img src="../docs/media/menu/use.svg" alt="Use" width="160" height="28"></a>
  <a href="#configuration" title="Configure"><img src="../docs/media/menu/configure.svg" alt="Configure" width="160" height="28"></a>
  <a href="#architecture" title="Architecture"><img src="../docs/media/menu/architecture.svg" alt="Architecture" width="160" height="28"></a>
</p>

<!-- snodec:end menu -->

[Signed packages](../docs/guides/packages.md#banner) · [Build from source](../docs/guides/build-from-source.md#banner) · [All MQTTIntegrator guides](docs/README.md#banner)

## Introduction

MQTTIntegrator subscribes to MQTT topics, selects mapping rules and publishes derived messages. Use it when the sender’s topic or payload differs from the contract a consumer needs.

## Motivation

A new roof sensor calls humidity `rh`. Changing every display, query and agent would make each one depend on that device. Normalize at the boundary and keep the application contract stable.

## Practical example

The [roof mapping](docs/examples/greenhouse.json) turns one `vendor/roof` report into one `greenhouse/measurements` document with five named numbers. The [button example](docs/examples/mapping.json) uses a lookup instead of a JSON template.

## Architecture

![Mapping a publication](docs/figures/system-guide.svg)

A client receives publications from a broker. The shared mapper selects a topic level and renders zero or more outputs. The client publishes those outputs on its connection. Management uses separate HTTP listeners.

## Communication possibilities

Choose an IP or Unix connection, native MQTT or WebSocket, with TLS where built. A standalone service works with an existing broker. MQTTBroker can also load a mapping directly.

## Capabilities and limitations

Use exact matches, text templates or parsed JSON. Schema validation checks the configuration structure. Only a representative message tests the expression and resulting type. Keep output names outside the input filters.

## Installation

Select `mqttsuite-integrator` with `mqttsuite-broker` and `mqttsuite-cli` or build from source. Check `mqttintegrator integrator --help`. Use the repository root in four shells.

## Quickstart

Terminal 1 owns the isolated broker.

```bash
mqttbroker --config-file mqttbroker/docs/examples/private.conf
```

Terminal 2 loads the mapping and disables administration.

```bash
mqttintegrator \
    --config-file /dev/null \
    integrator \
        --mqtt-mapping-file mqttintegrator/docs/examples/greenhouse.json \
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

Terminal 3 observes the result. Wait for the grant and the integrator’s subscription.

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
            --topic 'greenhouse/#'
```

Terminal 4 simulates the roof sensor.

```bash
reading='{
    "east": 820,
    "rh": 82,
    "soil": 24,
    "t": 34.8,
    "west": 180
}'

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
            --topic vendor/roof \
            --message "$reading"
```

Expect `temperature` 34.8 and `humidity` 82 in the output, along with soil 24 and east and west 820 and 180. Close clients before the broker.

## Operating modes

Use file-based rules for a fixed installation. For managed changes use the [mapping editor](ui/README.md#banner) to create and validate a draft, deploy it, then test on MQTT.

## Configuration

The `integrator` section selects a mapping file, web directory and optional session store. MQTT connection identity belongs in the JSON `connection` object. Choose broker addresses in named instances. See [field definitions](docs/reference/mapping.md#banner).

## Integration with other applications

[MQTTStore](../mqttstore/README.md#banner) can project normalized values. [MQTTMCP](../mqttmcp/README.md#banner) can interpret the resulting document. Enable one instance of a particular transformation along that path.

## Operation and maintenance

Keep the live file and draft storage writable by the service account. Back up the active configuration. After deployment inspect revision, persistence and subscriptions, then test the real output.

## Security

The management router uses fixed HTTP Basic credentials `admin` and `admin`. Restrict its reach and protect remote administration independently. A plugin path selects executable code. Allow only trusted local libraries.

## Troubleshooting

When input arrives without output, check the selected branch, literal spelling, JSON parsing, template variables, suppression strings and delay. A valid input subscription does not imply a matching transformation.

## Detailed documentation and downloads

[Documentation index](docs/README.md#banner) · [Shared deployment and security](../docs/guides/deployment.md#banner)

| Guide | Download |
| --- | --- |
| [Quickstart](docs/quickstart.md) | [PDF](docs/quickstart.pdf) |
| [User’s Guide](docs/user-guide.md) | [PDF](docs/user-guide.pdf) |
| [Operator’s Guide](docs/operator-guide.md) | [PDF](docs/operator-guide.pdf) |
| [System Guide](docs/system-guide.md) | [PDF](docs/system-guide.pdf) |

<!-- snodec:begin footer -->
Copyright © Volker Christian and contributors. MQTTSuite is dual-licensed under **[MIT](../LICENSE-MIT) OR [GPL-3.0-or-later](../LICENSE-GPL-3.0-or-later)**. SNode.C and bundled dependencies retain their own licensing terms.

Maintainer: [Volker Christian](https://github.com/VolkerChristian#banner). [Organization](https://github.com/SNodeC#banner) · [Contributing](../README.md#contributing) · [Security](https://github.com/SNodeC/.github/blob/main/SECURITY.md)
<!-- snodec:end footer -->
