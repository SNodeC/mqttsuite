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

MQTTBroker delivers messages between clients that speak MQTT 3.1.1. When a client publishes a message, it gives the data a name called a topic. The broker compares that name with the filters supplied by subscribers to decide who should receive the message.

## Motivation

A sensor only needs to know how to reach the broker. Once it publishes there, you can add a second display, an archive or an agent without changing anything at the sensor. Each reader decides when to listen.

## Practical example

In the [Quickstart](docs/quickstart.md) you switch on a workshop display after a machine has reported its temperature and operating mode. The display has to wait for the next temperature, but it can show the mode immediately because the publisher asked the broker to **retain** the latest value on that topic.

The mode tells you what the machine reported. You still need feedback to confirm movement. Never retain a command such as `start` that should run only once, since a controller could act on it again when it reconnects.

## Architecture

A client connects to a listener at one of the broker’s local addresses. The broker keeps that client’s subscriptions and unfinished exchanges in a session. Since all listeners share subscriptions and retained values, a reading on `workshop/temperature` can reach a display connected through a different listener. The [System Guide](docs/system-guide.md) follows this delivery.

![From socket to subscriber](docs/figures/system-guide.svg)

## Communication possibilities

Depending on the build, clients can connect over IPv4, IPv6 or Unix streams and use TLS. Browsers use the `mqtt` subprotocol over WebSocket or its encrypted form, WSS. The [listener reference](docs/reference/README.md#banner) shows which endpoints go together.

Keep HTTP and HTTPS private because they also expose **administration interfaces**. A caller can disconnect clients, change their subscriptions and clear saved messages. The IP listeners for these services bind to loopback by default.

## Capabilities and limitations

Quality of service (QoS) determines how MQTT peers exchange a message. Even when a peer acknowledges receipt, you need separate evidence that a motor moved or a database committed a row. The broker retains one value per topic. To preserve sessions across a restart, give it a writable file and time to shut down normally.

## Installation

Install the signed `mqttsuite-broker` and `mqttsuite-cli` packages or compile both programs. Use `command -v mqttbroker mqttcli` to check which copies you will run. The profiles assume a full build, so compare their listener names with `mqttbroker --config-file "" --command-line=complete`.

If you installed packages, go to [MQTTSuite on GitHub](https://github.com/SNodeC/mqttsuite) at the matching tag or commit and choose **Code → Download ZIP**. Extract the whole archive so the guides, examples and PDFs can link to each other offline. For a source build use your checkout. Open each terminal in the directory containing `mqttbroker/` and `mqttcli/`.

## Quickstart

On a private Linux host open three terminals and use `ss -ltn` to check that port 18883 is free. Start the broker in terminal 1 with the [private configuration](docs/examples/private.conf) so only the workshop listener runs and the other eleven stay off.

```bash
mqttbroker --config-file mqttbroker/docs/examples/private.conf
```

When `in-mqtt` reports `listener started`, verify `127.0.0.1:18883` with `ss -ltn`. Stop if the address differs. You can skip the following alternative command if the broker is running. It shows how to select the same listener without the file.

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

In terminal 2 let MQTTCLI send a temperature while the display is off. The empty configuration filename keeps personal settings out of the test. Under `remote` you give the IPv4 client the broker’s address. With retries and reconnects disabled it tries once, and QoS 1 asks the broker to acknowledge the message.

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

Wait for `PUBACK received` before starting the display in terminal 3. The final `#` tells the broker to include the entire workshop branch.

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

You should see the grant `r: 1` but no earlier reading. Send the temperature again and the connected display should show `34.8` with `Retain: false`. Press Ctrl+C in terminal 3 to stop just the display.

This time ask the broker to remember the mode you publish from terminal 2 while the display is off.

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

Once you see `PUBACK received`, start the display in terminal 3 with a subscription to just the mode.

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

The saved `running` value carries `Retain: true` and can arrive before the grant. Publish again with `--message standby`. The display receives `standby` live with `Retain: false`. Restart the display and the broker sends the same value as a saved copy with `Retain: true`.

To remove the mode, stop the display and publish an empty retained message from terminal 2 on the same topic.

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

Subscribe to the mode again. This time only the grant should arrive. Send `running` once more to verify that the display still receives live messages, then stop the display and broker with Ctrl+C.

## Operating modes

You can run the broker in the foreground for local work, enable [the dashboard](docs/examples/dashboard.conf) for administration or run it under supervision with a session file. If you run mapping in the broker instead of [MQTTIntegrator](../mqttintegrator/README.md#banner), scheduled output can outlive the sender’s connection. The shutdown file excludes timers, so pause input and verify the last output before stopping the broker.

## Configuration

All listeners share the `broker` settings, but each instance has its own address and socket policy. Starting without a profile can expose several interfaces. Review the [configuration](../docs/guides/deployment.md#configuration) before changing addresses and use the [TLS exercise](../docs/guides/deployment.md#configure-tls) to issue certificates for a private listener.

## Integration with other applications

[MQTTBridge](../mqttbridge/README.md#banner) joins each broker as a client, while [MQTTStore](../mqttstore/README.md#banner) and [MQTTMCP](../mqttmcp/README.md#banner) subscribe independently. Give each client a distinct identifier and use separate topics for measurements and commands.

## Operation and maintenance

Check the listener logs and grants, then send a live sample to verify delivery. To prepare for recovery, stop publishers and let the broker close its session file during normal shutdown. Copy it before restarting and protect the copy as carefully as the traffic it contains.

## Security

MQTTBroker records CONNECT credentials but has no built-in password check or topic access list. Restrict who can connect and protect [both event streams and all management calls](docs/reference/README.md#dashboard-administration). For WebSocket users proxy only the approved upgrade route. Limit access to logs and backups because they can contain payloads. [Mutual TLS](../docs/guides/deployment.md#check-mutual-tls-with-two-certificate-authorities) requires a client certificate. You still need to enforce topic permissions separately.

## Troubleshooting

If a display starts blank, check the exact topic and whether the publisher requested retention. A later empty retained message may have cleared the value. After a restart the [recovery exercise](docs/operator-guide.md#3-rehearse-a-restart) shows what the broker restored.

If clients reconnect repeatedly, check whether two of them keep claiming the same ID. If you moved the listener, verify that every client uses the new port.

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
