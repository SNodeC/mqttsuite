<a id="banner"></a>
<!-- snodec:begin header -->
<a name="project-overview"></a>

# MQTTSuite
<!-- snodec:end header -->

<!-- snodec:begin menu -->

**[Send a first message](#first-success)** · [Install](#install) · [Guides](docs/README.md#banner) · [Configure](#configuration) · [Architecture](#architecture) · [Contribute](#contributing)

<!-- snodec:end menu -->

<!-- snodec:begin status -->
[![Latest GitHub release](https://img.shields.io/github/v/release/SNodeC/mqttsuite?label=latest%20release&style=flat)](https://github.com/SNodeC/mqttsuite/releases) [![Packages](https://img.shields.io/badge/Packages-signed-334155?style=flat)](https://github.com/SNodeC/Packages#banner) [![License: MIT or GPL 3.0 or later](https://img.shields.io/badge/License-MIT%20OR%20GPL--3.0--or--later-334155?style=flat)](LICENSE)
<!-- snodec:end status -->

**Two programs are enough for a first exchange.** This source tree declares [2.0.0](VERSION). The release badge tracks the latest GitHub release. Check [package and example compatibility](#install) before installing.

MQTTSuite brings six C++ applications for **MQTT 3.1.1** together on [SNode.C](https://github.com/SNodeC/snode.c#banner). A sensor publishes under a topic name. The broker delivers the reading to subscribers, so the sensor can serve a new display without changing its code.

Add a translator for different formats, a bridge between sites or a database writer for history. The **Model Context Protocol (MCP)** lets a conversation use tools to read or respond to messages.

## Quick start

**[Install signed packages](docs/guides/packages.md#banner) · [Build from source](docs/guides/build-from-source.md#banner) · [Open the guide collection](docs/README.md#banner)**

Run the [first exchange](#first-success) with two programs. In [Mara’s greenhouse](docs/guides/greenhouse.md#banner), follow a sensor report through MQTTBroker, inspect it with MQTTCLI, translate it with MQTTIntegrator, forward it with MQTTBridge, record it with MQTTStore and interpret it with MQTTMCP.

In the [AI-Driven MQTT Greenhouse](mqttmcp/examples/greenhouse/README.md), the browser publishes sensor readings and subscribes to actuator commands over MQTT. Physical sensors and controllers can use the same topics alongside the console or take its place. [Five text files](mqttmcp/examples/greenhouse/README.md#provision-the-greenhouse-agent-with-text) give the agent its greenhouse instructions. Codex is the agent harness. It uses OpenAI by default and supports [other providers and local models such as Qwen](mqttmcp/README.md#ai-driven-mqtt-greenhouse).

## Choose an application

| I want to… | Start here | What the application owns |
| --- | --- | --- |
| Connect devices and distribute readings | [MQTTBroker](mqttbroker/README.md#banner) | Listeners, sessions, subscriptions, retained messages and a live dashboard |
| Send a test reading, watch a topic or automate a check | [MQTTCLI](mqttcli/README.md#banner) | A shell publisher and subscriber |
| Standardise incompatible device messages | [MQTTIntegrator](mqttintegrator/README.md#banner) | Topic and payload mapping, JSON templates, lookups and a mapping editor |
| Link independent sites | [MQTTBridge](mqttbridge/README.md#banner) | Broker connections, selected directions, topic prefixes and a topology editor |
| Keep measurements and analyse them with SQL | [MQTTStore](mqttstore/README.md#banner) | Raw MariaDB records and typed projections |
| Ask about a reading or respond to a new one | [MQTTMCP](mqttmcp/README.md#banner) | MCP tools, latest-value resources and optional MQTT-triggered inference |

## Install

This checkout declares [2.0.0](VERSION). GitHub’s latest Release and each distribution feed advance separately. [Identify your package](docs/guides/packages.md#match-an-installed-package) before copying commands. For example, a 1.5.0 package belongs with the [v1.5.0 instructions](https://github.com/SNodeC/mqttsuite/tree/v1.5.0). For these exact examples, build this revision with its matching dependencies.

| Goal | Packages or source build | Dependencies and evidence |
| --- | --- | --- |
| First exchange | `mqttsuite-broker` and `mqttsuite-cli` | SNode.C 7.x for this tree. Compare the available listeners with the matching [profile](mqttbroker/docs/examples/private.conf). |
| Translate, bridge or record | Add the [corresponding package](docs/guides/packages.md#choose-a-feed) | Use the examples under that application’s `docs/`. MQTTStore also needs MariaDB. |
| Ordinary MCP tools | `mqttsuite-mcp` or a tools-only build | Inspect `mqttmcp mcp --help`. No provider is needed for an ordinary tool call. |
| Agent examples | Agent-enabled MQTTMCP and matching [source examples](mqttmcp/examples/greenhouse/README.md) | This tree uses AISuite 4.x. Check for `--agent-config` and `--agent-token-file` before setup. |

If your package differs, open its source tag or exact packaging commit and use that edition’s guides. To reproduce this checkout, [build these sources](#source).

### Signed packages

Select the [matching distribution, signing key and repository](docs/guides/packages.md#banner). Install `mqttsuite-broker` and `mqttsuite-cli` for this exercise. After registering a matching APT feed, for example, run the following.

```bash
sudo apt-get update
sudo apt-get install mqttsuite-broker mqttsuite-cli
```

Check the installed service state before starting an extra broker. Use only a free loopback port and a separate test environment. The [package guide](docs/guides/packages.md#banner) also covers DNF, opkg and apk, dependency checks, upgrades and removal.

### Source

Use the [complete Linux build](docs/guides/build-from-source.md#native-linux-build) for this checkout. Install SNode.C 7 into a private prefix, point CMake at that prefix and build MQTTSuite. The independent build includes the MQTTMCP tool server. For autonomous operation build AISuite 4 first and select `-DMQTTMCP_AGENT=ON`. The guide includes CodexUI for sharing an agent conversation.

## First success

**MQTT in a minute.** A publisher sends a payload such as `24` under a case-sensitive topic such as `garden/soil`. The broker routes it to subscribers whose filters match. The filter `garden/+` matches one level below `garden`. The filter `garden/#` matches the whole branch. Use a concrete topic to publish. A new subscriber normally sees future traffic. A retained value can also reach it immediately. This first exchange uses a live reader and no retained value.

You need `mqttbroker` and `mqttcli` on your PATH. Open three terminals in the repository root. For a package-only installation download [private.conf](mqttbroker/docs/examples/private.conf) and substitute its path below. The profile binds the IPv4 listener to `127.0.0.1:18883` and disables the other listeners.

**Before starting**, compare `mqttbroker --help` with the full profile. If your build omits transports, work on a private copy. Remove only sections for absent instances. Keep `in-mqtt` on loopback and disable every other available listener. If `in-mqtt` is missing, choose a build with IPv4 MQTT. See the [expanded profile](mqttbroker/docs/quickstart.md#5-expanded-profile).

**Terminal 1** starts the broker. Substitute the copy’s path if needed. Leave it in the foreground. Stop on a bind error or an unexpected listener.

```bash
mqttbroker --config-file mqttbroker/docs/examples/private.conf
```

**Terminal 2** checks the listener before subscribing. Run `ss -ltn sport = :18883` and look for `127.0.0.1:18883`. Compare `ss -ltnp` and `ss -lxnp` with the startup log. Stop if this broker opened any other listener or bound a wildcard address.

A listening socket alone cannot tell us whether the broker will accept a subscription. In terminal 2 subscribe to one topic. Keep the two quotes after `--config-file`. The empty filename prevents saved client settings from changing the example. Wait for the subscription acknowledgement before publishing. The topic is a routing name, and a live subscriber can miss a message sent before it subscribes.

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
            --topic demo/hello
```

Look in terminal 2 for `r: 1`. This is the broker’s subscription grant. **Quality of Service (QoS)** controls MQTT delivery on each hop. Level 1 uses an acknowledgement and can deliver a duplicate. The grant caps this subscription. A lower grant (`r: 0`) permits delivery without an acknowledgement. `r: 128` means refusal. If you see that value or no grant, check the filter and broker policy before continuing. A grant tells us the reader is ready. We still need a separate publisher to test the route.

**Terminal 3** sends a message and exits.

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
            --topic demo/hello \
            --message 'Hello from MQTTSuite!'
```

Here are excerpts from a local run. Timestamps, connection IDs and spacing vary. The two terminals can print in either order after the send.

```text
Reader      r: 1
Publisher   PUBACK received
Reader      MQTT Publish ┬ demo/hello │ QoS: 1 │ Retain: false
                         └ Hello from MQTTSuite!
```

The last line verifies delivery to this reader. If the reader stays quiet, compare the broker address, port and case of the topic in both terminals. Check the [diagnostic steps](docs/guides/deployment.md#troubleshoot-the-first-connection). Stop the subscriber and then the broker with Ctrl+C.

## Architecture

<picture>
  <source media="(max-width: 600px)" srcset="docs/media/message-flow-mobile.svg">
  <img src="docs/media/message-flow.svg" alt="The site broker exchanges messages with MQTTCLI, MQTTIntegrator, MQTTBridge and MQTTMCP. MQTTStore receives deliveries and writes them to MariaDB. The bridge exchanges selected topics with the office." width="100%">
</picture>

Mara’s roof sensor calls the temperature `t`. MQTTCLI simulates that device on `vendor/roof`. MQTTIntegrator reads the sample and republishes it with the key `temperature` under `greenhouse/measurements`. The broker routes each publication independently. MQTTBridge sends the measurement to the office and MQTTStore records it locally.

MQTTMCP can expose the latest sample to an MCP client. With an agent and an observation commission (a rule selecting which messages the agent may receive), the same sample can start a turn in a conversation shared with Mara through CodexUI. A tool call can request different shade settings for the two beds. The [working simulation](docs/guides/greenhouse.md#banner) keeps those requests away from real equipment.

### Did the shade move?

```text
One possible timeline                         Evidence
Agent calls mqtt_publish for 80% closure  →   A request was made
Broker returns PUBACK to MQTTMCP          →   The broker accepted it
Agent sees an acknowledged tool result   →   The call completed
Controller logs the command later        →   That subscriber received it
Position sensor stays silent             →   Actual closure is unknown
```

Delivery and the acknowledgement travel independently. The controller log can appear before the tool result. Which observation would settle the question? Look for a fresh position report from the same shade, tied to this action. Never repeat an uncertain command just to collect evidence.

## Configuration

Choose an executable for the job, an instance for the transport and a section for the setting. For example, `in-mqtt remote` selects the IPv4 MQTT peer on a client. The applications share SNode.C command-line inspection, configuration files and logging. Use [configuration and deployment](docs/guides/deployment.md#banner) to inspect active options, identify persistent settings and plan supervision.

The native builds support IPv4, IPv6 and Unix sockets, with stream and WebSocket options and TLS where enabled. Check the actual binary before choosing a listener. Keep administration interfaces private and treat MQTT authentication, authorisation and TLS trust as separate decisions.

## Documentation

- [Documentation index](docs/README.md#banner) links each Quickstart, User’s Guide, Operator’s Guide and System Guide with its PDF edition.
- [The interactive MQTTMCP scenario creator](mqttmcp/docs/bootstrap/README.md) prepares deployment scripts and instructions for a selected topology.
- [MQTT and AI Agent Integration](mqttmcp/docs/comparative-study/README.md) compares approaches across systems.
- [Development](docs/guides/development.md#banner) and the [API reference](https://snodec.github.io/mqttsuite-doc/html/namespacemqtt.html) covers local builds, tests, interface documentation and guide generation.

## Platforms and packages

The [package target matrix](docs/guides/packages.md#banner) covers Debian, Ubuntu, Raspberry Pi OS, Fedora, Rocky Linux and OpenWrt. For embedded installations use the [OpenWrt SDK procedure](docs/guides/build-from-source.md#openwrt-cross-compilation) and [package definitions](docs/openwrt-packaging.md#banner). Select only the processes a device needs.

## Contributing

Start with the [development guide](docs/guides/development.md#banner) and [engineering instructions](AGENTS.md). When [reporting an issue](https://github.com/SNodeC/mqttsuite/issues), include the build, transport, smallest safe configuration, a sample message and what the receiver actually saw. Remove credentials, tokens and private payloads.

<!-- snodec:begin ecosystem -->
## Ecosystem

Built on [SNode.C](https://github.com/SNodeC/snode.c#banner) · [Signed packages](https://github.com/SNodeC/Packages#banner)
<!-- snodec:end ecosystem -->

<!-- snodec:begin organization -->
<p><a href="https://github.com/VolkerChristian#banner" title="Volker Christian account"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="docs/media/nav/account-icon-dark.svg"><source media="(max-width: 640px)" srcset="docs/media/nav/account-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="docs/media/nav/account-dark.svg"><img align="right" src="docs/media/nav/account-light.svg" alt="Volker Christian account" title="Volker Christian account"></picture></a><a href="https://github.com/SNodeC#banner" title="SNode.C organization"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="docs/media/nav/organization-icon-dark.svg"><source media="(max-width: 640px)" srcset="docs/media/nav/organization-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="docs/media/nav/organization-dark.svg"><img align="right" src="docs/media/nav/organization-light.svg" alt="SNode.C organization" title="SNode.C organization"></picture></a><a href="#banner" title="MQTTSuite repository"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="docs/media/nav/repository-icon-dark.svg"><source media="(max-width: 640px)" srcset="docs/media/nav/repository-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="docs/media/nav/repository-dark.svg"><img align="right" src="docs/media/nav/repository-light.svg" alt="MQTTSuite repository" title="MQTTSuite repository"></picture></a><br clear="all"></p>
<!-- snodec:end organization -->

<!-- snodec:begin footer -->
Copyright © Volker Christian and contributors. MQTTSuite is dual-licensed under **[MIT](LICENSE-MIT) OR [GPL-3.0-or-later](LICENSE-GPL-3.0-or-later)**. SNode.C and bundled dependencies retain their own licensing terms.

Maintainer: [Volker Christian](https://github.com/VolkerChristian#banner). [Organization](https://github.com/SNodeC#banner) · [Contributing](#contributing) · [Security](https://github.com/SNodeC/.github/blob/main/SECURITY.md)
<!-- snodec:end footer -->
