<!-- snodec:begin page-header -->
<a id="banner"></a><a id="page-overview"></a>
<p><picture><source media="(max-width: 640px)" srcset="../docs/media/nav/banner-mqttbroker-compact.svg"><img src="../docs/media/nav/banner-mqttbroker.svg" alt="MQTTSuite — MQTTBroker" width="100%"></picture></p>
<p><a href="../README.md#banner" title="Up to MQTTSuite"><picture><source media="(prefers-color-scheme: dark)" srcset="../docs/media/nav/up-mqttsuite-dark.svg"><img src="../docs/media/nav/up-mqttsuite-light.svg" alt="Up to MQTTSuite" title="Up to MQTTSuite" width="160" height="28"></picture></a><a href="https://github.com/VolkerChristian#banner" title="Volker Christian account"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../docs/media/nav/account-icon-dark.svg"><source media="(max-width: 640px)" srcset="../docs/media/nav/account-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../docs/media/nav/account-dark.svg"><img align="right" src="../docs/media/nav/account-light.svg" alt="Volker Christian account" title="Volker Christian account"></picture></a><a href="https://github.com/SNodeC#banner" title="SNode.C organization"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../docs/media/nav/organization-icon-dark.svg"><source media="(max-width: 640px)" srcset="../docs/media/nav/organization-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../docs/media/nav/organization-dark.svg"><img align="right" src="../docs/media/nav/organization-light.svg" alt="SNode.C organization" title="SNode.C organization"></picture></a><a href="../README.md#banner" title="MQTTSuite repository"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../docs/media/nav/repository-icon-dark.svg"><source media="(max-width: 640px)" srcset="../docs/media/nav/repository-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../docs/media/nav/repository-dark.svg"><img align="right" src="../docs/media/nav/repository-light.svg" alt="MQTTSuite repository" title="MQTTSuite repository"></picture></a><br clear="all"></p>
<!-- snodec:end page-header -->

# MQTTBroker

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

[Signed packages](../docs/guides/packages.md#banner) · [Build from source](../docs/guides/build-from-source.md#banner) · [All MQTTBroker guides](docs/README.md#banner)

## Introduction

MQTTBroker distributes MQTT 3.1.1 messages among clients. Each publisher names a topic. Each subscriber chooses the names it wants to hear. The two sides can change independently.

## Motivation

Mara needs to show a measurement to a local display, store it and send it for interpretation. Three direct sensor connections would put three delivery policies in the sensor. One broker lets each reader choose a filter and session instead.

## Practical example

Publish the last known vent target as retained state. Connect a second display later and check what it learns. Keep one-shot watering requests out of retained state. A late display must never start another dose.

## Architecture

![A publication reaches its readers](docs/figures/system-guide.svg)

Native listeners and HTTP upgrades feed the same broker. It keeps client sessions, a subscription tree and a retained tree. Dashboard events report selected changes. Optional mappings can publish derived results.

## Communication possibilities

Use IPv4, IPv6 or Unix streams, with TLS where built. For browser clients use WebSocket or WSS with subprotocol `mqtt`. The HTTP listeners also expose client inspection. The [listener reference](docs/reference/README.md#banner) pairs server and client instances.

## Capabilities and limitations

QoS acknowledgements cover protocol exchanges. They cannot establish that an actuator moved or a database committed. A retained topic holds one snapshot. Session storage requires a writable file and a graceful shutdown.

## Installation

Install `mqttsuite-broker` and `mqttsuite-cli` from the signed feed or build both programs from source. Use the full listener build for the supplied configurations. Compare `mqttbroker --config-file /dev/null --command-line=complete` with them first.

## Quickstart

From the repository root in terminal 1, reserve 18883 on loopback and start with the supplied [private configuration](docs/examples/private.conf). It disables the other eleven listeners of a full build.

```bash
mqttbroker --config-file mqttbroker/docs/examples/private.conf
```

In terminal 2 send one retained target. This isolated demonstration has no equipment connected.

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
            --topic greenhouse/vent/roof/set \
            --message 80 \
            --retain=true
```

In terminal 3 subscribe after publication.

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
            --topic greenhouse/vent/roof/set
```

Expect a subscription grant and `80` with the retained flag. Stop the subscriber and broker with Ctrl+C. For a live-only measurement start the subscriber first.

## Operating modes

Run as a foreground broker for a local exercise, add [the dashboard](docs/examples/dashboard.conf) for inspection or use a supervisor and session file for a persistent site. The mapping engine can run inside the broker or in [MQTTIntegrator](../mqttintegrator/README.md#banner).

## Configuration

`broker` holds shared settings. Each named listener has a local address and socket policy. An unqualified launch can expose multiple interfaces. Review the [configuration](../docs/guides/deployment.md#configuration) before changing any binding. Follow the [TLS exercise](../docs/guides/deployment.md#configure-tls) to issue a broker certificate and test a private listener.

## Integration with other applications

[MQTTBridge](../mqttbridge/README.md#banner) connects brokers as a client. [MQTTStore](../mqttstore/README.md#banner) and [MQTTMCP](../mqttmcp/README.md#banner) subscribe independently. Give each a distinct ID and keep commands separate from measurements.

## Operation and maintenance

Check listener logs, grants and a live sample. For recovery stop writers, stop the broker normally and copy the session file before starting again. Protect it like the messages it contains.

## Security

CONNECT credentials are recorded without a built-in password check or topic ACL. Restrict network reachability. Protect the dashboard and SSE independently. Use [mutual TLS](../docs/guides/deployment.md#check-mutual-tls-with-two-certificate-authorities) to require a certificate from each connecting client. Topic permissions remain separate.

## Troubleshooting

For a missing snapshot check the exact topic, publishing retain flag, later clears and session-file restore. For repeated disconnects check client IDs. For address conflicts change the listener and every client together. See [the recovery exercise](docs/operator-guide.md).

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
