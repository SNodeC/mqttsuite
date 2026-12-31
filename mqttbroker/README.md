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

MQTTBroker distributes MQTT 3.1.1 messages between clients. A publisher supplies the data and a name called a topic. Each subscriber chooses the names to receive through a filter.

## Motivation

A sensor can supply a second display, a historical archive and an agent without changing its configuration. Each reader connects independently and chooses when to listen.

## Practical example

The [Quickstart](docs/quickstart.md) uses a workshop display that starts after the machine has reported its temperature and mode. The display waits for the next temperature. It can recover the mode immediately because the publisher asked the broker to **retain** the latest value on that topic. This tells the operator what was reported. Verifying motion requires feedback from the machine. Never retain a one-time command such as `start`. Replaying it could repeat the operation.

## Architecture

A listener accepts clients on a local address. Every listener uses the same subscriptions and retained values. For example, a reading on `workshop/temperature` reaches matching subscribers even when they use another listener. A client’s session holds subscriptions and unfinished exchanges. The [System Guide](docs/system-guide.md) traces a delivery.

![From socket to subscriber](docs/figures/system-guide.svg)

## Communication possibilities

Clients can use IPv4, IPv6 or Unix streams and TLS where built. Browsers can use WebSocket or its encrypted form WSS with subprotocol `mqtt`. The [listener reference](docs/reference/README.md#banner) pairs the endpoints. HTTP and HTTPS also expose **administration interfaces** that let callers disconnect clients, change subscriptions and clear saved messages. Keep them private. IP bindings for these web listeners default to loopback.

## Capabilities and limitations

Quality of service (QoS) governs protocol exchanges. An acknowledgement cannot confirm physical movement or a database commit. Retention saves one value per topic. To preserve sessions across restarts, provide a writable file and allow an orderly shutdown.

## Installation

Use the signed `mqttsuite-broker` and `mqttsuite-cli` packages or compile both. The examples assume the full listener build. Check `mqttbroker --config-file "" --command-line=complete` against the profiles and `command -v mqttbroker mqttcli` against your installation.

For a package installation, select the matching source tag or commit on [MQTTSuite on GitHub](https://github.com/SNodeC/mqttsuite) and choose **Code → Download ZIP**. Extract the entire archive to keep the offline links between guides, examples and PDFs intact. If you compiled the programs, use that checkout. Start each terminal in the directory containing `mqttbroker/` and `mqttcli/`.

## Quickstart

Use three terminals on private Linux. Check `ss -ltn` for a free port 18883, then start the [private configuration](docs/examples/private.conf) in terminal 1. It disables the other eleven listeners.

```bash
mqttbroker --config-file mqttbroker/docs/examples/private.conf
```

After `listener started` for `in-mqtt`, confirm `127.0.0.1:18883` with `ss -ltn`. Stop on any other binding. The file selects the same listener as the following alternative command. Use only one.

```bash
mqttbroker \
    --config-file "" \
    in-mqtt \
        local \
            --host 127.0.0.1 \
            --port 18883 \
    in-mqtts \
        --disabled=true \
    in6-mqtt \
        --disabled=true \
    in6-mqtts \
        --disabled=true \
    un-mqtt \
        --disabled=true \
    un-mqtts \
        --disabled=true \
    in-http \
        --disabled=true \
    in-https \
        --disabled=true \
    in6-http \
        --disabled=true \
    in6-https \
        --disabled=true \
    un-http \
        --disabled=true \
    un-https \
        --disabled=true
```

In terminal 2 send a temperature while the display is off. The empty configuration filename suppresses personal settings. The IPv4 client chooses the destination under `remote` and disables retries and reconnects. Level 1 requests acknowledgement.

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
            --qos 1 \
        pub \
            --topic workshop/temperature \
            --message 34.8
```

After `PUBACK received` start the display in terminal 3. The final `#` includes the whole branch.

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

The grant `r: 1` arrives without the old reading. Repeat the publication and look for `34.8` with `Retain: false`. Stop only the display with Ctrl+C.

Use terminal 2 to leave the machine’s mode with the broker.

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
            --qos 1 \
        pub \
            --topic workshop/machine/mode \
            --message running \
            --retain=true
```

After `PUBACK received` subscribe in terminal 3 to the mode alone.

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
            --topic workshop/machine/mode
```

Expect `running` with `Retain: true`, possibly before the grant. Repeat the publication with `--message standby`. The display sees `standby` live with `Retain: false`. Restart it and the same value arrives with `Retain: true`.

Stop the display and clear the saved value from terminal 2 with an empty retained publication.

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
            --qos 1 \
        pub \
            --topic workshop/machine/mode \
            --message "" \
            --retain=true
```

Repeat the mode subscription. Expect a grant without a value. Publish `running` again to confirm live delivery, then stop the display and broker with Ctrl+C.

## Operating modes

Run in the foreground for local work, enable [the dashboard](docs/examples/dashboard.conf) for administration or supervise the broker with a session file. Mapping can run here or in [MQTTIntegrator](../mqttintegrator/README.md#banner). Scheduled output survives the sending connection, but the shutdown file excludes timers. Stop input and verify the last output before shutdown.

## Configuration

The `broker` section applies across listeners. Each instance has its own local address and socket policy. Starting without a profile can expose multiple interfaces. Review the [configuration](../docs/guides/deployment.md#configuration) before changing bindings. The [TLS exercise](../docs/guides/deployment.md#configure-tls) covers certificate issuance and a private listener.

## Integration with other applications

[MQTTBridge](../mqttbridge/README.md#banner) connects as a client to each broker. [MQTTStore](../mqttstore/README.md#banner) and [MQTTMCP](../mqttmcp/README.md#banner) subscribe independently. Assign distinct identifiers and separate measurements from commands.

## Operation and maintenance

Check listener logs, grants and a live sample. For recovery, stop writers, shut down normally and copy the closed session file before restarting. Protect that copy like the original traffic.

## Security

The broker records CONNECT credentials without a built-in password check or topic access list. Restrict connectivity and protect [both event streams and all management calls](docs/reference/README.md#dashboard-administration). Proxy only the approved upgrade route for WebSocket users. Restrict logs and backups that can expose payloads. [Mutual TLS](../docs/guides/deployment.md#check-mutual-tls-with-two-certificate-authorities) requires client certificates. Enforce topic permissions separately.

## Troubleshooting

If a new display stays blank, compare topic names, check the retain flag and look for a later empty retained publication. After a restart use the [recovery exercise](docs/operator-guide.md#3-rehearse-a-restart) to identify restored state.

Repeated reconnects can mean two clients keep taking over the same ID. Check identifiers and make sure all clients follow any port change.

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
