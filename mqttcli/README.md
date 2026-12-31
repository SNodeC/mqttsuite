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

MQTTCLI lets you send and receive MQTT 3.1.1 messages from a terminal. You can publish one message, subscribe to a stream of messages or do both over the same connection.

## Motivation

Suppose a sensor reports success but the display stays blank. With MQTTCLI you can listen independently on the topic, the name under which the sensor publishes its readings. Once you know what arrives there, send a value of your own to see how the display responds.

## Practical example

In [the workshop report](docs/examples/reading.json) a machine sends spindle and pump power together with temperature, load and coolant level. Having both power readings in the same report lets you compare them for a single sample. In the [Quickstart](docs/quickstart.md) you change just the coolant level and compare two deliveries to check that the other four values came through unchanged.

## Architecture

Each instance you enable opens a connection over the transport you selected. The session settings identify the client and let it register a Will, a message the broker publishes if the connection ends unexpectedly.

Once the broker accepts the connection with CONNACK, MQTTCLI can subscribe or publish. A publisher can wait for the broker to acknowledge the exchange with PUBACK or PUBCOMP, while a subscriber stays connected for further messages.

![Read the command in layers](docs/figures/user-guide.svg)

## Communication possibilities

Depending on the build, you can use IPv4, IPv6 or Unix sockets for native MQTT or MQTT over WebSocket, with TLS where needed. Specify the destination port because the direct TLS defaults differ. MQTTCLI uses 1883 and MQTTBroker uses 8883.

Use `--ca-cert` to trust the issuer and `--sni` to [request a virtual host independently of the connection address](../docs/guides/deployment.md#choose-the-server-name-independently). Sending that name does not check it against the certificate, so verify the peer’s identity separately.

## Capabilities and limitations

The log is meant for reading. MQTTCLI may reformat JSON or wrap the message data, called the payload, across lines. Shell arguments also cannot carry embedded zero bytes. If you need the exact bytes, use a binary-aware consumer such as [MQTTStore](../mqttstore/README.md#banner).

## Installation

Install `mqttsuite-cli` and `mqttsuite-broker` or build the suite. Check the client options with `mqttcli in-mqtt --help=expanded`. You will also need the repository examples, Bash, jq and GNU timeout to prepare and check the messages.

If you installed packages, choose the matching source tag or commit on [MQTTSuite on GitHub](https://github.com/SNodeC/mqttsuite) and select **Code → Download ZIP**. Extract the whole archive so the guides, examples and PDFs still link to each other offline. If you built from source, use your checkout. Open each terminal in the directory containing `mqttbroker/` and `mqttcli/`.

## Quickstart

Use three terminals on a private host so you can watch the broker and the receiver while you send. Check with `ss -ltn` that port 18883 is free, then start the broker on loopback in terminal 1.

```bash
mqttbroker --config-file mqttbroker/docs/examples/private.conf
```

When `in-mqtt` reports `listener started`, start the workshop display in terminal 2. Passing an empty filename keeps personal settings out of the exercise. Under `remote` you tell MQTTCLI where to find the broker. The filter `workshop/#` selects every topic in the workshop branch, and quality of service (QoS) 1 requests acknowledged delivery.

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

Wait for `r: 1` before sending because a late subscriber can miss a live reading. A grant of 0 limits delivery to level 0 and a reply of 128 means the broker refused the subscription.

In terminal 3 put the [sample](docs/examples/reading.json) into a shell variable so you can give `pub` the entire object as one argument.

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

When terminal 3 shows `PUBACK received`, the broker has accepted the message. Now check what reached the display in terminal 2. On `workshop/measurements` you should see 34.8 °C, 82% load, 24% coolant, 820 W at the spindle and 180 W at the pump.

To see the effect of one change, load a new value for the coolant level into the variable.

```bash
reading=$(jq -c '.coolant_level = 38' mqttcli/docs/examples/reading.json)
```

Repeat just the `mqttcli` command so you send the changed report. The display should show 38% coolant and the same four other readings.

For an automated job you can use the checked publisher, which accepts one complete report per file. Keep the broker and reader running while you try a file containing two reports. Run the following in an interactive Bash shell with jq and GNU timeout available.

```bash
umask 077
mkdir -p ../mqtt-work
sample_dir=$(mktemp -d "$PWD/../mqtt-work/sample.XXXXXXXX")
cat mqttcli/docs/examples/reading.json mqttcli/docs/examples/reading.json > "$sample_dir/two.json"
bash mqttcli/docs/examples/publish-reading.sh "$sample_dir/two.json"
echo "$?"
```

You should see `Invalid workshop measurement` and exit status 65. Neither report reaches the reader because the script rejects the file before connecting.

Once you have checked the display, press Ctrl+C there and then in the broker terminal.

## Operating modes

Use `pub` to send once or `sub` to keep listening. Combining them shares a client identity, so use an independent reader to verify delivery. For a single attempt specify `socket --retry=false --reconnect=false`. The first flag prevents another attempt if the initial connection fails and the second prevents a new connection after one closes.

## Configuration

Enable `in-mqtt` with `--disabled=false` and give `remote` the host and port. Set the defaults under `session` before choosing your actions. Quote filters such as `'workshop/#'` to protect them from the shell. To request QoS 1 for a single topic, append `##1` as shown in the [settings](docs/reference/README.md#banner).

## Integration with other applications

If you are checking [transformations](../mqttintegrator/README.md#banner), start listening before the first input arrives. For a [relay](../mqttbridge/README.md#banner), listen at the destination broker. To check [agent requests](../mqttmcp/README.md#banner), compare each one with the input that prompted it.

## Operation and maintenance

Give automated checks a time limit and record the subscriber’s grant, topic, payload and receipt time. You need that evidence because the publisher can exit successfully without a particular subscriber receiving the message.

## Security

Keep passwords out of process arguments, restrict access to configuration and logs, and disable framework Trace when using real identities. Subscribe narrowly to avoid exposing unrelated data and use read-only permissions where the broker supports them. MQTTBroker has no built-in username check or per-topic access control. For [mutual TLS](../docs/guides/deployment.md#check-mutual-tls-with-two-certificate-authorities) supply the client’s `--cert` and `--cert-key` and trust the broker’s issuer with `--ca-cert`.

## Troubleshooting

If a reading is missing, compare the transports and ports and check that the broker granted the subscription before publication. Clients sharing an ID can disconnect each other, and a reconnecting publisher can send a report again. If TLS fails before MQTT begins, [check the certificate chain and server name](../docs/guides/deployment.md#check-the-live-server-and-failure-cases).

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
