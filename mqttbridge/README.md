<!-- snodec:begin page-header -->
<a id="banner"></a><a id="page-overview"></a>
<p><picture><source media="(max-width: 640px)" srcset="../docs/media/nav/banner-mqttbridge-compact.svg"><img src="../docs/media/nav/banner-mqttbridge.svg" alt="MQTTSuite — MQTTBridge" width="340"></picture></p>
<p><a href="../README.md#banner" title="Up to MQTTSuite"><picture><source media="(prefers-color-scheme: dark)" srcset="../docs/media/nav/up-mqttsuite-dark.svg"><img src="../docs/media/nav/up-mqttsuite-light.svg" alt="Up to MQTTSuite" title="Up to MQTTSuite" width="160" height="28"></picture></a><br clear="all"></p>
<!-- snodec:end page-header -->

# MQTTBridge

<!-- snodec:begin menu -->

**[Quickstart](docs/quickstart.md)** · [Install](#installation) · [User’s Guide](docs/user-guide.md) · [Operate](docs/operator-guide.md) · [Architecture](#architecture)

<!-- snodec:end menu -->

[Signed packages](../docs/guides/packages.md#banner) · [Build from source](../docs/guides/build-from-source.md#banner) · [All MQTTBridge guides](docs/README.md#banner)

## Introduction

MQTTBridge lets independent MQTT installations exchange selected messages. It connects to each broker as a client. When a message matches one of its subscriptions, the bridge can publish it to the other connected brokers under a name that tells readers where it came from.

## Motivation

Mara’s greenhouse has its own broker. The roof sensors and local display need to keep working when the office link goes down. The office wants a copy of each measurement and a way to send back a shift report. Neither side needs every message from the other site.

## Practical example

Start with the [two-broker Quickstart](docs/quickstart.md). Two of the five terminals run brokers, one at each site. A third runs the bridge. You will use the last two to listen and publish. Send a measurement to the greenhouse on port 18883 and watch it arrive at the office on 18884. Then send `checked` from the office and see which topic Mara must follow to read it.

Open [greenhouse.json](docs/examples/greenhouse.json) beside the terminals. The site connection listens for measurements, while the office connection listens for reports. Each forwarded topic starts with `relay/`, so neither of these subscriptions picks up the bridge’s own output.

## Architecture

One process owns a topology and several MQTT clients. Each client owns a connection to one broker. Each logical bridge keeps track of its connected members.

## Communication possibilities

Configure IPv4, IPv6 or Unix transport per broker. Select stream or WebSocket and plain or TLS communication. For a Unix socket supply `un.path` with the concrete socket name. Only clients included in your build can start. The schema accepts `in`, `in6` and `un`. Bluetooth choices are unavailable. The administration server uses separate listeners. Its TLS settings do not encrypt broker connections.

## Capabilities and limitations

The bridge preserves payloads and forwards the received QoS and retain flag. Prefixes change topic names. A disconnected destination can miss a message. The bridge does not synchronize two entire broker databases.

## Installation

Use `mqttsuite-bridge` with `mqttsuite-broker` and `mqttsuite-cli` or build from source. Inspect `mqttbridge bridge --help`. Install jq for reading the sensor file. Open five terminals at the top of the repository. Use a private test machine with both loopback ports free.

If you installed binaries, open the [MQTTSuite repository](https://github.com/SNodeC/mqttsuite), select the tag or revision matching your installation and choose **Code → Download ZIP**. Extract it and open the folder containing both `mqttbroker` and `mqttbridge`. Run the commands from that folder.

## Quickstart

**Did the message cross the right way?** Start at the repository root. Use MQTTBridge, MQTTBroker, MQTTCLI and jq. Inspect the two destinations in the [lab definition](docs/examples/greenhouse.json) with `jq . mqttbridge/docs/examples/greenhouse.json`.

Follow the [terminal plan](docs/quickstart.md#1-start-two-brokers) to start the site and office brokers on 18883 and 18884. A measurement should arrive under `relay/site/office/`. Reverse the test with a report, then check a topic that must stay on site. The [Quickstart PDF](docs/quickstart.pdf) contains the same steps for use beside the terminals.

## Operating modes

Use a fixed definition with administration disabled, or expose the [topology editor](ui/README.md#banner) on a protected interface and manage active connections.

## Configuration

`bridge --definition` selects a JSON file. For each member set a unique instance name and client ID, network endpoint, MQTT policy, prefix and ingress filters. See [the field reference](docs/reference/topology.md#banner).

## Integration with other applications

Read the central namespace with [MQTTCLI](../mqttcli/README.md#banner). Adjust [MQTTStore projections](../mqttstore/README.md#banner) to the rewritten topic. Keep agent output grants local unless deliberate routing requires otherwise.

## Operation and maintenance

Back up the active definition and any per-connection session files. Monitor connection events and send a fresh test on each route after a restart. Count gaps separately from reconnect successes.

## Security

The topology API returns the complete definition, including credentials. It listens on IPv4 loopback by default and has no built-in authentication. Anyone with local access could change every route. Use an isolated host and protect the API before opening access. Disable both admin listeners when unused. Protect credentials in the definition, private keys, backups and debug logs.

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
