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

MQTTCLI is a command-line client for MQTT 3.1.1. It can publish a message, subscribe to a stream of messages or perform both actions on one connection.

## Motivation

When a sensor reports success and a display stays blank, use another connection to isolate the fault. Listen for the same topic, the name the sensor publishes under. Then send a known value yourself and check the display.

## Practical example

Open [the workshop report](docs/examples/reading.json). A machine sends spindle and pump power together with temperature, load and coolant level. A reader can compare both power readings from one sample. In the [Quickstart](docs/quickstart.md) you change only the coolant level and compare two deliveries to see whether the other four values survived.

## Architecture

An enabled instance opens a connection over the selected transport. Its session settings identify the client and can register a Will, a message for unexpected disconnection. After the broker accepts the connection with CONNACK, the client can request subscriptions or publish. A publisher can wait for acknowledgement through PUBACK or PUBCOMP. A subscriber keeps listening.

![Read the command in layers](docs/figures/user-guide.svg)

## Communication possibilities

Use native MQTT or MQTT over WebSocket, with TLS where required. Available builds can include IPv4, IPv6 and Unix sockets. Set the destination port explicitly. Direct TLS defaults to 1883 for MQTTCLI and 8883 for MQTTBroker. Trust the issuer with `--ca-cert` and use `--sni` to [request a virtual host independently of the connection address](../docs/guides/deployment.md#choose-the-server-name-independently). The requested name does not enforce a certificate name match. Verify peer identity separately.

## Capabilities and limitations

MQTTCLI displays message data, called the payload, in a log that can reformat JSON and wrap text. Shell arguments cannot contain embedded zero bytes. For byte-exact capture use a binary-aware consumer such as [MQTTStore](../mqttstore/README.md#banner).

## Installation

Install `mqttsuite-cli` and `mqttsuite-broker` or build the suite. Check `mqttcli in-mqtt --help=expanded`. The exercise requires Bash, jq, GNU timeout and the repository examples.

For a package installation, select the matching source tag or commit on [MQTTSuite on GitHub](https://github.com/SNodeC/mqttsuite) and choose **Code → Download ZIP**. Extract the entire archive to keep the offline links between guides, examples and PDFs intact. If you compiled the programs, use that checkout. Start each terminal in the directory containing `mqttbroker/` and `mqttcli/`.

## Quickstart

Use three terminals on a private host. With `ss -ltn` check that 18883 is free, then start the loopback broker in terminal 1.

```bash
mqttbroker --config-file mqttbroker/docs/examples/private.conf
```

After `listener started` for `in-mqtt`, start the display in terminal 2. An empty filename ignores personal configuration. The `remote` section selects the broker and `workshop/#` selects the entire workshop branch. The client requests quality of service (QoS) 1 for acknowledged delivery.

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
            --topic 'workshop/#'
```

Wait for `r: 1`. A grant of 0 limits delivery to level 0. A reply of 128 means refusal. A late subscriber can miss a live reading.

Use terminal 3 to put the [sample](docs/examples/reading.json) in one shell variable and pass the whole object to `pub`.

```bash
reading=$(jq -c . mqttcli/docs/examples/reading.json)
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
            --client-id workshop-sensor \
            --qos 1 \
        pub \
            --topic workshop/measurements \
            --message "$reading"
```

`PUBACK received` confirms acceptance at the broker. Check terminal 2 for `workshop/measurements` with 34.8 °C, 82% load, 24% coolant, 820 W at the spindle and 180 W at the pump.

Change just one field in the variable.

```bash
reading=$(jq -c '.coolant_level = 38' mqttcli/docs/examples/reading.json)
```

Repeat only the `mqttcli` command. Confirm coolant is now 38% and all four other readings agree.

The checked publisher accepts one complete report per file. With the broker and reader still running, give it two together. Use Bash, jq and GNU timeout and run these lines in an interactive shell.

```bash
umask 077
mkdir -p ../mqtt-work
sample_dir=$(mktemp -d "$PWD/../mqtt-work/sample.XXXXXXXX")
cat mqttcli/docs/examples/reading.json mqttcli/docs/examples/reading.json > "$sample_dir/two.json"
bash mqttcli/docs/examples/publish-reading.sh "$sample_dir/two.json"
echo "$?"
```

Expect `Invalid workshop measurement` and status 65. The script stops before opening a connection, so the reader receives neither report.

Stop the display and then the broker with Ctrl+C.

## Operating modes

Use `pub` for one publication, `sub` for continuous reception or both to share an identity. Verify delivery through an independent client. For one attempt use `socket --retry=false --reconnect=false`. The first flag prevents an initial retry and the second prevents reconnection after a connection closes.

## Configuration

Enable `in-mqtt` with `--disabled=false`, set host and port under `remote` and choose `session` defaults before the actions. Quote filters such as `'workshop/#'`. A final `##1` requests QoS 1 for one topic. See [settings](docs/reference/README.md#banner).

## Integration with other applications

Listen before starting [transformations](../mqttintegrator/README.md#banner), check the destination broker of a [relay](../mqttbridge/README.md#banner) or compare [agent requests](../mqttmcp/README.md#banner) with the input that triggered them.

## Operation and maintenance

Bound automated probes in time. Record the grant, topic, payload and receiver time. A successful exit cannot establish receipt by a specific subscriber.

## Security

Keep passwords out of process arguments. Protect configuration files and logs. A broad subscription can disclose unrelated data. Disable framework Trace for real identities. Use read-only broker permissions where available. MQTTBroker has no built-in username check or per-topic access control. For [mutual TLS](../docs/guides/deployment.md#check-mutual-tls-with-two-certificate-authorities) set `--cert` and `--cert-key` for the client and `--ca-cert` for the broker’s issuer.

## Troubleshooting

If a reading is missing, compare transports and ports and check whether the grant preceded publication. Clients sharing an ID can disconnect one another. Repeated reports can indicate publisher reconnects. For failures before MQTT begins over TLS, [check the certificate chain and server name](../docs/guides/deployment.md#check-the-live-server-and-failure-cases).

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
