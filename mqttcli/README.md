<!-- snodec:begin page-header -->
<a id="banner"></a><a id="page-overview"></a>
<p><picture><source media="(max-width: 640px)" srcset="../docs/media/nav/banner-mqttcli-compact.svg"><img src="../docs/media/nav/banner-mqttcli.svg" alt="MQTTSuite — MQTTCLI" width="100%"></picture></p>
<p><a href="../README.md#banner" title="Up to MQTTSuite"><picture><source media="(prefers-color-scheme: dark)" srcset="../docs/media/nav/up-mqttsuite-dark.svg"><img src="../docs/media/nav/up-mqttsuite-light.svg" alt="Up to MQTTSuite" title="Up to MQTTSuite" width="160" height="28"></picture></a><a href="https://github.com/VolkerChristian#banner" title="Volker Christian account"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../docs/media/nav/account-icon-dark.svg"><source media="(max-width: 640px)" srcset="../docs/media/nav/account-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../docs/media/nav/account-dark.svg"><img align="right" src="../docs/media/nav/account-light.svg" alt="Volker Christian account" title="Volker Christian account"></picture></a><a href="https://github.com/SNodeC#banner" title="SNode.C organization"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../docs/media/nav/organization-icon-dark.svg"><source media="(max-width: 640px)" srcset="../docs/media/nav/organization-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../docs/media/nav/organization-dark.svg"><img align="right" src="../docs/media/nav/organization-light.svg" alt="SNode.C organization" title="SNode.C organization"></picture></a><a href="../README.md#banner" title="MQTTSuite repository"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../docs/media/nav/repository-icon-dark.svg"><source media="(max-width: 640px)" srcset="../docs/media/nav/repository-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../docs/media/nav/repository-dark.svg"><img align="right" src="../docs/media/nav/repository-light.svg" alt="MQTTSuite repository" title="MQTTSuite repository"></picture></a><br clear="all"></p>
<!-- snodec:end page-header -->

# MQTTCLI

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

[Signed packages](../docs/guides/packages.md#banner) · [Build from source](../docs/guides/build-from-source.md#banner) · [All MQTTCLI guides](docs/README.md#banner)

## Introduction

MQTTCLI is a terminal client for MQTT 3.1.1. Send a payload from a shell, leave a subscription running or use both actions on one connection.

## Motivation

A sensor log proves what software intended to send. A subscriber on a separate connection shows what the broker actually delivered. Put one beside every integration test.

## Practical example

Simulate Mara’s roof sensor. Send five numbers in one document so the two light readings belong to the same observation. Watch for exactly one report on the measurement topic.

## Architecture

![A client connection](docs/figures/system-guide.svg)

An enabled instance owns the connection. The session negotiates identity, keepalive and Will. The publish and subscribe sections describe the work to do after acceptance.

## Communication possibilities

Choose native MQTT or MQTT over WebSocket with the matching TLS variant. IPv4, IPv6 and Unix sockets depend on the build. Select ports explicitly. For TLS, use `--ca-cert` to trust the issuer and `--sni` to [request a virtual host independently of the connection address](../docs/guides/deployment.md#choose-the-server-name-independently).

## Capabilities and limitations

A subscription is a running log view. JSON can be pretty-printed and text wrapped. Shell arguments cannot carry embedded zero bytes. For byte-exact capture use a binary-aware consumer such as [MQTTStore](../mqttstore/README.md#banner).

## Installation

Install `mqttsuite-cli` with `mqttsuite-broker` or build the suite. Check `mqttcli in-mqtt --help=expanded`. Use Bash, jq and the repository examples for the following exercise.

## Quickstart

Start in the repository root in each terminal. In terminal 1 run the private broker on loopback. Skip this step if this exercise’s broker is already running.

```bash
mqttbroker --config-file mqttbroker/docs/examples/private.conf
```

In terminal 2 run the observer and wait for `r: 1` or another successful grant.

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

In terminal 3 load the [morning sample](docs/examples/morning.json) and send it.

```bash
reading=$(jq -c . mqttcli/docs/examples/morning.json)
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
            --client-id greenhouse-sensor \
            --qos 1 \
        pub \
            --topic greenhouse/measurements \
            --message "$reading"
```

Check `greenhouse/measurements` in terminal 2. Expect 34.8 °C, 82% humidity, 24% soil moisture and light readings 820 and 180. Stop the subscriber and broker with Ctrl+C.

## Operating modes

Use `pub` for one publication, `sub` for a continuing subscription or both when one identity needs both roles. Use distinct clients to prove independent delivery. Set `socket --reconnect=false` for a one-shot command.

## Configuration

Enable `in-mqtt` with `--disabled=false`, set `remote` host and port, then select `session` defaults and operations. Quote filters such as `'greenhouse/#'`. A trailing `##1` requests QoS 1 for that topic. See [settings](docs/reference/README.md#banner).

## Integration with other applications

Subscribe before starting [transformations](../mqttintegrator/README.md#banner), observe the destination broker for a [relay](../mqttbridge/README.md#banner) or compare [agent requests](../mqttmcp/README.md#banner) with their input.

## Operation and maintenance

Keep automated probes bounded. Record the actual grant, topic, payload and receiver time. A successful process exit does not prove a specific subscriber saw a message.

## Security

Keep passwords out of command arguments and logs. A subscriber with a broad filter can expose unexpected data. Use a protected configuration and a read-only broker policy where available. For [mutual TLS](../docs/guides/deployment.md#check-mutual-tls-with-two-certificate-authorities), supply your client certificate and key with `--cert` and `--cert-key`. Use `--ca-cert` for the broker’s issuer.

## Troubleshooting

For silence, check the selected instance, port, session ID, grant and order. For repeated publications check reconnect behavior. For TLS errors inspect trust and server name before diagnosing MQTT.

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
