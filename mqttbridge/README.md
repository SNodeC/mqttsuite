<!-- snodec:begin page-header -->
<a id="banner"></a><a id="page-overview"></a>
<p><picture><source media="(max-width: 640px)" srcset="../docs/media/nav/banner-mqttbridge-compact.svg"><img src="../docs/media/nav/banner-mqttbridge.svg" alt="MQTTSuite — MQTTBridge" width="100%"></picture></p>
<p><a href="../README.md#banner" title="Up to MQTTSuite"><picture><source media="(prefers-color-scheme: dark)" srcset="../docs/media/nav/up-mqttsuite-dark.svg"><img src="../docs/media/nav/up-mqttsuite-light.svg" alt="Up to MQTTSuite" title="Up to MQTTSuite" width="160" height="28"></picture></a><a href="https://github.com/VolkerChristian#banner" title="Volker Christian account"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../docs/media/nav/account-icon-dark.svg"><source media="(max-width: 640px)" srcset="../docs/media/nav/account-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../docs/media/nav/account-dark.svg"><img align="right" src="../docs/media/nav/account-light.svg" alt="Volker Christian account" title="Volker Christian account"></picture></a><a href="https://github.com/SNodeC#banner" title="SNode.C organization"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../docs/media/nav/organization-icon-dark.svg"><source media="(max-width: 640px)" srcset="../docs/media/nav/organization-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../docs/media/nav/organization-dark.svg"><img align="right" src="../docs/media/nav/organization-light.svg" alt="SNode.C organization" title="SNode.C organization"></picture></a><a href="../README.md#banner" title="MQTTSuite repository"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../docs/media/nav/repository-icon-dark.svg"><source media="(max-width: 640px)" srcset="../docs/media/nav/repository-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../docs/media/nav/repository-dark.svg"><img align="right" src="../docs/media/nav/repository-light.svg" alt="MQTTSuite repository" title="MQTTSuite repository"></picture></a><br clear="all"></p>
<!-- snodec:end page-header -->

# MQTTBridge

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

[Signed packages](../docs/guides/packages.md#banner) · [Build from source](../docs/guides/build-from-source.md#banner) · [All MQTTBridge guides](docs/README.md#banner)

## Introduction

MQTTBridge lets independent MQTT installations exchange selected messages. It connects to each broker as a client. When a message matches one of its subscriptions, the bridge can publish it to the other connected brokers under a name that tells readers where it came from.

## Motivation

Mara’s greenhouse has its own broker. The roof sensors and local display need to keep working when the office link goes down. The office wants a copy of each measurement and a way to send back a shift report. Neither side needs every message from the other site.

## Practical example

Start with the [two-broker Quickstart](docs/quickstart.md). Two terminals on your computer will stand in for the two sites. Send a measurement to the greenhouse on port 18883 and watch it arrive at the office on 18884. Then send `checked` from the office and see which topic Mara must follow to read it.

Open [greenhouse.json](docs/examples/greenhouse.json) beside the terminals. The site connection listens for measurements, while the office connection listens for reports. Each forwarded topic starts with `relay/`, so neither of these subscriptions picks up the bridge’s own output.

## Architecture

![Bridge delivery](docs/figures/system-guide.svg)

One process owns a topology and several MQTT clients. Each client owns a connection to one broker. Each logical bridge keeps track of its connected members.

## Communication possibilities

Configure IPv4, IPv6 or Unix transport per broker. Select stream or WebSocket and plain or TLS communication. The administration server uses separate listeners. Its TLS settings do not encrypt broker connections.

## Capabilities and limitations

The bridge preserves payloads and forwards the received QoS and retain flag. Prefixes change topic names. A disconnected destination can miss a message. The bridge does not synchronize two entire broker databases.

## Installation

Use `mqttsuite-bridge` with `mqttsuite-broker` and `mqttsuite-cli` or build from source. Inspect `mqttbridge bridge --help`. Use the repository root in five terminals.

## Quickstart

**Terminal 1.** Start the greenhouse broker on port 18883. Leave it open while you start the office broker.

```bash
mqttbroker --config-file mqttbroker/docs/examples/private.conf
```

**Terminal 2.** Start the office broker on port 18884. Both processes must stay running.

```bash
mqttbroker --config-file mqttbroker/docs/examples/central.conf
```

Start the bridge in terminal 3. Wait for both MQTT connections.

```bash
mqttbridge \
    --config-file "" \
    bridge \
        --definition mqttbridge/docs/examples/greenhouse.json \
    admin-legacy \
        --disabled=true \
    admin-tls \
        --disabled=true
```

**Terminal 4.** Listen on the office broker. Wait for the subscription acknowledgement (SUBACK) before sending the measurement from the greenhouse. Check the port and the three parts of the prefix in this filter.

```bash
mqttcli \
    --config-file "" \
    in-mqtt \
        --disabled=false \
        remote \
            --host 127.0.0.1 \
            --port 18884 \
        session \
            --qos 1 \
        sub \
            --topic 'relay/site/office/#'
```

Send the sample from terminal 5 to the site.

```bash
reading=$(jq -c . mqttcli/docs/examples/morning.json)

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
            --topic greenhouse/measurements \
            --message "$reading"
```

Check the office subscriber on port 18884. The five values should arrive intact on this topic.

```text
relay/site/office/greenhouse/measurements
```

Stop the clients before the brokers.

## Operating modes

Use a fixed definition with administration disabled, or expose the [topology editor](ui/README.md#banner) on a protected interface and manage active connections.

## Configuration

`bridge --definition` selects a JSON file. For each member set a unique instance name and client ID, network endpoint, MQTT policy, prefix and ingress filters. See [the field reference](docs/reference/topology.md#banner).

## Integration with other applications

Read the central namespace with [MQTTCLI](../mqttcli/README.md#banner). Adjust [MQTTStore projections](../mqttstore/README.md#banner) to the rewritten topic. Keep agent output grants local unless deliberate routing requires otherwise.

## Operation and maintenance

Back up the active definition and any per-connection session files. Monitor connection events and send a fresh test on each route after a restart. Count gaps separately from reconnect successes.

## Security

The topology API has no built-in authentication. Disable both admin listeners when unused. Protect credentials in the definition, private keys, backups and debug logs.

## Troubleshooting

**The office sees no reading.** Check that the site filter matches the original topic. Confirm that both connections were up when you sent the sample. Then build the destination name from the bridge, origin and destination prefixes and compare it with the office reader’s filter.

**The topic grows longer with each delivery.** Stop the bridge and trace the return route. If a subscription accepts a forwarded topic, each trip can add another prefix. Include any other bridges in that check before you reconnect.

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
