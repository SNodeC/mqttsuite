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

MQTTBridge lets applications exchange messages across independent MQTT brokers. You group the brokers that should exchange data and tell the bridge which topics to follow on each one. It connects as a client and forwards matching messages to the other connected members of the group.

## Motivation

A workshop display needs the latest measurements even when the link to the office fails. Keeping the display and the machine on the same local broker lets them carry on working. The bridge can then take copies to the office and bring shift reports back while everything else stays local.

## Practical example

In the [two-broker Quickstart](docs/quickstart.md) you run the brokers and the bridge in three terminals. With two more you can send a measurement to port 18883, watch it arrive on 18884 and send `checked` back the other way.

Open [workshop.json](docs/examples/workshop.json) to see why the return trip works. The bridge subscribes to measurements at the site and reports at the office. It puts `relay/` at the front of every name it forwards, so neither subscription picks up the result.

## Architecture

![Bridge delivery](docs/figures/system-guide.svg)

One process manages the arrangement of brokers in groups, called the topology. Each client handles one connection, so the group can track which members are available to receive a message.

## Communication possibilities

For each broker choose IPv4 (`in`), IPv6 (`in6`) or Unix (`un`). For Unix, supply the socket name in `un.path`. The schema excludes Bluetooth. Choose a stream or WebSocket client with or without TLS from those built into your installation. To encrypt broker traffic, enable TLS on that connection. The web listeners have their own TLS settings for administration.

## Capabilities and limitations

The bridge changes the topic name but forwards the message data, or payload, with the delivery level and retain flag it received. Because it forwards individual messages without synchronising broker databases, a destination can miss traffic while disconnected.

## Installation

Install `mqttsuite-bridge`, `mqttsuite-broker` and `mqttsuite-cli` or build them from source. Check your options with `mqttbridge bridge --help`. You will need jq to read the sample file and five terminals on a private host with both loopback ports free.

For installed binaries, choose the matching revision or tag in the [MQTTSuite repository](https://github.com/SNodeC/mqttsuite) and select **Code → Download ZIP**. Extract it and open each terminal in the folder containing `mqttbroker` and `mqttbridge`. If you built from source, use your checkout.

## Quickstart

Start the workshop broker in terminal 1 so the machine has somewhere to publish on port 18883.

```bash
mqttbroker --config-file mqttbroker/docs/examples/private.conf
```

The office needs its own broker. Start it on 18884 in terminal 2 and leave both running.

```bash
mqttbroker --config-file mqttbroker/docs/examples/central.conf
```

In terminal 3 start the bridge with a private copy of its definition. Startup only reads the file, but later changes through the administration interface can replace it.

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

The bridge needs a subscription at each end. In terminal 3 look for the broker’s acknowledgement (SUBACK) for both `workshop+site` and `workshop+office`. The extra logging shows `Return codes: 0x01` for a grant of quality of service (QoS) 1. MQTTCLI displays that as `r: 1`. A grant of 0 limits delivery to level 0. Stop if you see `0x80` or `r: 128` because the broker refused the subscription.

To see everything that reaches the office from the workshop, listen in terminal 4 for the bridge, origin and destination prefixes in that order.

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

Once the office broker grants the subscription, use terminal 5 to publish the machine’s reading at the site.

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

Look for all five numbers in terminal 4 under the new name.

```text
relay/site/office/workshop/measurements
```

To follow the reply, stop the office reader and use terminal 4 to listen at the site instead.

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

Once the site grants the subscription, send the reply from the office in terminal 5.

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

You should see `checked` on `relay/office/site/reports/shift`. The last test in the [Quickstart](docs/quickstart.md#3-return-a-shift-report) uses the same topic to show why a report stays local if you send it from the site.

In terminal 4 restart the office reader. Wait for its grant and send the measurement again. When it arrives, leave the reader connected and use terminal 5 to publish a shift report at the **site**.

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

The office should see nothing on `relay/site/office/reports/shift` because the bridge takes only measurements from the site. To rule out a lost connection, set `reading=$(jq -c '.load = 81' mqttcli/docs/examples/reading.json)` in terminal 5. Repeat just the measurement’s `mqttcli` command so you keep the new value. When load 81 arrives, you have seen a measurement on each side of the missing report.

Use Ctrl+C to stop the reader, bridge and both brokers. If you see repeated prefixes, disconnect the bridge first because a filter may be accepting the bridge’s own output.

## Operating modes

You can leave administration disabled while the definition stays fixed. If you need to change routes during operation, make the [topology editor](ui/README.md#banner) available on a protected interface.

## Configuration

Use `bridge --definition` to select the JSON file. For each member, give the connection an instance name and a distinct client ID, then set its endpoint, MQTT policy, prefix and input filters as described in [the field reference](docs/reference/topology.md#banner).

## Integration with other applications

Use [MQTTCLI](../mqttcli/README.md#banner) to check the topic names that arrive at the central broker so you can point [MQTTStore projections](../mqttstore/README.md#banner) at the right ones. Give agents permission to publish only locally unless a route explicitly requires more.

## Operation and maintenance

Back up the active definition and each connection’s session files. Monitor connection events and send a fresh message along each route after a restart. Count gaps separately because a successful reconnect says nothing about missed traffic.

## Security

The topology API binds to IPv4 loopback by default. It exposes every setting, including credentials, without built-in authentication, so even a local user could change every route. Isolate the host and secure the API before opening access. Disable both administration listeners when unused and protect the definition, credentials, keys, backups and debug logs.

## Troubleshooting

If a measurement is missing, check that the original topic matched the site filter and both connections were up when the machine sent it. Put the bridge, origin and destination prefixes in front of that topic and compare the result with the office reader’s filter.

If a name gets longer on every delivery, stop the bridge. Trace the return path through all the bridges to find the filter that accepts an imported message and sends it round again with another prefix.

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
