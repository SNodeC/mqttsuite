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

MQTTBridge connects independent MQTT brokers. It acts as a client of each broker, subscribes to selected topic names and forwards matching messages to the other connected members of a group.

## Motivation

A workshop can keep measurements and local displays on its own broker even when the office link fails. The office needs copies of the measurements and a route back for shift reports. Each side can keep its other traffic local.

## Practical example

The [two-broker Quickstart](docs/quickstart.md) runs both brokers and the bridge in three terminals. Use two more terminals to publish and listen. Send a sample to port 18883, check delivery on 18884 and then send `checked` in the opposite direction.

In [workshop.json](docs/examples/workshop.json) each connection’s subscriptions specify what to take from that broker. The site supplies measurements and the office supplies reports. Forwarded names begin with `relay/`, outside both sets of subscriptions.

## Architecture

![Bridge delivery](docs/figures/system-guide.svg)

One process manages the topology, the arrangement of brokers in logical groups. Each client owns one connection. Each group tracks its connected members.

## Communication possibilities

For each broker choose IPv4 (`in`), IPv6 (`in6`) or Unix (`un`), then stream or WebSocket, plain or TLS. Unix connections need the concrete socket name in `un.path`. The schema excludes Bluetooth. Only clients built into your installation can start. Separate web listeners handle administration. Their TLS settings cannot encrypt broker traffic.

## Capabilities and limitations

The bridge prefixes the name while passing on the message data, called the payload, and the received delivery level and retain flag. A disconnected destination can miss messages. Forwarding does not synchronise complete broker databases.

## Installation

Install `mqttsuite-bridge`, `mqttsuite-broker` and `mqttsuite-cli` or build from source. Check `mqttbridge bridge --help` and install jq for the sample file. Use five terminals on a private host with both loopback ports free.

For installed binaries select the matching tag or revision in the [MQTTSuite repository](https://github.com/SNodeC/mqttsuite) and choose **Code → Download ZIP**. Extract the archive and run each terminal from the folder containing `mqttbroker` and `mqttbridge`. For a source build use that checkout.

## Quickstart

Start the site broker on 18883 in terminal 1.

```bash
mqttbroker --config-file mqttbroker/docs/examples/private.conf
```

Start the office broker on 18884 in terminal 2. Keep both running.

```bash
mqttbroker --config-file mqttbroker/docs/examples/central.conf
```

In terminal 3 give the bridge a private copy. Startup only reads the file, but later administration can replace it.

```bash
umask 077
mkdir -p ../mqtt-work
lab=$(mktemp -d ../mqtt-work/bridge.XXXXXXXX)
cp mqttbridge/docs/examples/workshop.json "$lab/lab.json"

mqttbridge \
    --config-file "" \
    --log-component-level=iot.mqtt.client=5 \
    bridge \
        --definition "$lab/lab.json" \
    admin-legacy \
        --disabled=true \
    admin-tls \
        --disabled=true
```

For both `workshop+site` and `workshop+office` check the subscription acknowledgement (SUBACK) in terminal 3. The extra logging shows `Return codes: 0x01` for quality of service (QoS) 1. MQTTCLI reports `r: 1`. A grant of 0 limits delivery to level 0. Stop on `0x80` or `r: 128`, which indicate refusal.

In terminal 4 listen at the office for the bridge, origin and destination prefixes, in that order.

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

After the grant, send the site measurement from terminal 5.

```bash
reading=$(jq -c . mqttcli/docs/examples/reading.json)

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
            --topic workshop/measurements \
            --message "$reading"
```

Verify all five numbers on the office topic.

```text
relay/site/office/workshop/measurements
```

Stop the reader and reverse direction. Listen at the site in terminal 4.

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
            --topic 'relay/office/site/#'
```

After its grant send the office reply in terminal 5.

```bash
mqttcli \
    --config-file "" \
    in-mqtt \
        --disabled=false \
        remote \
            --host 127.0.0.1 \
            --port 18884 \
        socket \
            --reconnect=false \
        session \
            --qos 1 \
        pub \
            --topic reports/shift \
            --message checked
```

Check for `checked` on `relay/office/site/reports/shift`. Follow the [Quickstart](docs/quickstart.md#3-return-a-shift-report) to check that a report cannot travel the wrong way.

Return terminal 4 to the office reader above. Wait for its grant and send the measurement again. Once it arrives, keep this reader connected. In terminal 5 publish a shift report to the **site** broker.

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
            --topic reports/shift \
            --message site-only
```

There should be no `relay/site/office/reports/shift` because the site connection selects only measurements. To check that the reader still works, set `reading=$(jq -c '.load = 81' mqttcli/docs/examples/reading.json)` in terminal 5. Repeat only the measurement’s `mqttcli` command. Expect load 81 at the office. Two successful deliveries around the absent one distinguish a selective route from a broken connection.

Stop the subscriber, bridge and both brokers with Ctrl+C. If prefixes repeat, disconnect the bridge first and check for filters accepting their own output.

## Operating modes

Keep administration disabled for a fixed definition. For live changes expose the [topology editor](ui/README.md#banner) on a protected interface.

## Configuration

Select the JSON file with `bridge --definition`. Configure an instance name, distinct client ID, endpoint, MQTT policy, prefix and input filters per member. See [the field reference](docs/reference/topology.md#banner).

## Integration with other applications

Use [MQTTCLI](../mqttcli/README.md#banner) to inspect the central topics and point [MQTTStore projections](../mqttstore/README.md#banner) at their new names. Keep agent output grants local unless the route explicitly requires otherwise.

## Operation and maintenance

Back up the active definition and per-connection session files. Monitor connection events and send a fresh test on each route after restart. Measure gaps separately from reconnect successes.

## Security

The topology API defaults to IPv4 loopback, exposes all settings including credentials and has no built-in authentication. Anyone with local access could change every route. Isolate the host and secure the API before opening access. Disable both unused administration listeners. Protect definition credentials, keys, backups and debug logs.

## Troubleshooting

For missing traffic, compare the original topic with the site filter and confirm both connections were up at publication. Assemble the bridge, origin and destination prefixes and compare the resulting name with the office filter.

If names grow with each delivery, stop the bridge and trace the return path through every bridge. A filter may be accepting imported traffic and adding another prefix on each pass.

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
