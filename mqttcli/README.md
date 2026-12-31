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

A sensor’s log says it sent a report. The display is still blank. You can use MQTTCLI to stand in for either participant. Listen on the same topic as the display to see what the broker delivers. Then send a known reading yourself to see how the display handles it.

## Practical example

In Mara’s greenhouse the two beds share the same warm air, but only the east bed is in full sun. How could a reader tell which bed needs shade? Open [the morning report](docs/examples/morning.json) and compare `solar_east` with `solar_west`. The sensor sends both numbers with the temperature, humidity and soil moisture so the reader knows they were measured together.

In the [Quickstart](docs/quickstart.md) you will send that file from one terminal and read it in another. Change only the soil measurement. The unchanged light readings help you check that the rest of the report survived.

## Architecture

Each enabled instance opens a connection. Choose a transport and tell it where the broker listens. Session settings identify the client and can leave a message for an unexpected departure, called a Will. Once the broker accepts the connection (CONNACK), the client can publish or subscribe. A publisher can wait for an acknowledgement (PUBACK or PUBCOMP). A reader stays connected for new messages.

![Read the command in layers](docs/figures/user-guide.svg)

## Communication possibilities

Choose native MQTT or MQTT over WebSocket with the matching TLS variant. IPv4, IPv6 and Unix sockets depend on the build. Set the peer port explicitly. Direct TLS starts at 1883 for MQTTCLI and 8883 for MQTTBroker. For TLS, use `--ca-cert` to trust the issuer and `--sni` to [request a virtual host independently of the connection address](../docs/guides/deployment.md#choose-the-server-name-independently). SNI requests a name without checking whether the certificate matches it. Verify the intended peer identity separately.

## Capabilities and limitations

A subscription is a running log view. JSON can be pretty-printed and text wrapped. Shell arguments cannot carry embedded zero bytes. For byte-exact capture use a binary-aware consumer such as [MQTTStore](../mqttstore/README.md#banner).

## Installation

Install `mqttsuite-cli` with `mqttsuite-broker` or build the suite. Check `mqttcli in-mqtt --help=expanded`. Use Bash, jq and the repository examples for the following exercise.

For a package installation, open [MQTTSuite on GitHub](https://github.com/SNodeC/mqttsuite), select the tag or commit that matches the package source, then choose **Code → Download ZIP**. Extract the whole tree so relative links between books, examples and PDFs work offline. For a source build, use the checkout you built. In each terminal start in the directory containing `mqttbroker/` and `mqttcli/`.

## Quickstart

Start in the repository root in each terminal. In terminal 1 confirm port 18883 is free with `ss -ltn`. On a private host run this broker on loopback and look for `listener started` for `in-mqtt`.

```bash
mqttbroker --config-file mqttbroker/docs/examples/private.conf
```

**Terminal 2.** Start this reader. The empty configuration filename keeps personal settings out of the exercise. The `remote` section names the broker. The subscription filter `greenhouse/#` covers the whole subtree. The reader requests quality of service (QoS) 1 for acknowledged delivery. Wait for `r: 1` or a lower grant of 0. A reply of 128 is a refusal. The publisher sends a live measurement, so a reader that joins afterwards may miss it.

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
            --topic 'greenhouse/#'
```

In terminal 3 load the [morning sample](docs/examples/morning.json) into the shell variable `reading`. Send it with the `pub` action and look for `PUBACK received`. That response comes from the broker.

```bash
reading=$(jq -c . mqttcli/docs/examples/morning.json)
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
            --retry=false \
            --reconnect=false \
        session \
            --client-id greenhouse-sensor \
            --qos 1 \
        pub \
            --topic greenhouse/measurements \
            --message "$reading"
```

Check `greenhouse/measurements` in terminal 2. Expect 34.8 °C, 82% humidity, 24% soil moisture and east and west light readings of 820 and 180 W/m². Stop the subscriber and broker with Ctrl+C.

## Operating modes

Use `pub` for one publication, `sub` for a continuing subscription or both when one identity needs both roles. Use distinct clients to prove independent delivery. Set `socket --retry=false --reconnect=false` for a single attempt. The first flag controls initial retry. The second avoids a new connection after an established one closes.

## Configuration

Enable `in-mqtt` with `--disabled=false`, set `remote` host and port, then select `session` defaults and operations. Quote filters such as `'greenhouse/#'`. A trailing `##1` requests QoS 1 for that topic. See [settings](docs/reference/README.md#banner).

## Integration with other applications

Subscribe before starting [transformations](../mqttintegrator/README.md#banner), observe the destination broker for a [relay](../mqttbridge/README.md#banner) or compare [agent requests](../mqttmcp/README.md#banner) with their input.

## Operation and maintenance

Keep automated probes bounded. Record the actual grant, topic, payload and receiver time. A successful process exit does not prove a specific subscriber saw a message.

## Security

Keep passwords out of command arguments and protect configuration files. MQTTCLI displays the payload by design. Restrict its logs and keep framework Trace off for real identities. A subscriber with a broad filter can expose unexpected data. Use a read-only broker policy where available. MQTTBroker itself has no built-in username check or per-topic access control. For [mutual TLS](../docs/guides/deployment.md#check-mutual-tls-with-two-certificate-authorities), supply your client certificate and key with `--cert` and `--cert-key`. Use `--ca-cert` for the broker’s issuer.

## Troubleshooting

**Nothing arrived.** Compare the selected transport and port in the two terminals. Check whether the broker accepted the reader’s subscription before you sent the sample. Two clients using the same ID can disconnect each other.

**The same report keeps appearing.** Look for reconnects in the publisher’s log. If a TLS connection fails before MQTT begins, [check the certificate chain and server name](../docs/guides/deployment.md#check-the-live-server-and-failure-cases) first.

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
