<a id="banner"></a>
<!-- snodec:begin header -->
<a name="project-overview"></a>

<p>
<picture>
  <source media="(max-width: 600px)" srcset="docs/media/hero-mobile.svg">
  <img src="docs/media/hero.svg" alt="MQTTSuite — Make messages useful. Connect. Translate. Bridge. Store. Broker · Integrator · Bridge · CLI · Store · MCP. MQTT 3.1.1 · Built on SNode.C." width="100%">
</picture>
</p>

<!-- snodec:begin organization -->
<p><a href="https://github.com/VolkerChristian#banner" title="Volker Christian account"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="docs/media/nav/account-icon-dark.svg"><source media="(max-width: 640px)" srcset="docs/media/nav/account-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="docs/media/nav/account-dark.svg"><img align="right" src="docs/media/nav/account-light.svg" alt="Volker Christian account" title="Volker Christian account"></picture></a><a href="https://github.com/SNodeC#banner" title="SNode.C organization"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="docs/media/nav/organization-icon-dark.svg"><source media="(max-width: 640px)" srcset="docs/media/nav/organization-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="docs/media/nav/organization-dark.svg"><img align="right" src="docs/media/nav/organization-light.svg" alt="SNode.C organization" title="SNode.C organization"></picture></a><a href="#banner" title="MQTTSuite repository"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="docs/media/nav/repository-icon-dark.svg"><source media="(max-width: 640px)" srcset="docs/media/nav/repository-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="docs/media/nav/repository-dark.svg"><img align="right" src="docs/media/nav/repository-light.svg" alt="MQTTSuite repository" title="MQTTSuite repository"></picture></a><br clear="all"></p>
<!-- snodec:end organization -->

# MQTTSuite

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/media/snodec-chip-dark.svg">
  <img src="docs/media/snodec-chip-light.svg" alt="Suites · Product" width="240" height="32">
</picture>
<!-- snodec:end header -->

<!-- snodec:begin status -->
[![Release](https://img.shields.io/github/v/release/SNodeC/mqttsuite?style=flat)](https://github.com/SNodeC/mqttsuite/releases) [![Packages](https://img.shields.io/badge/Packages-signed-334155?style=flat)](https://github.com/SNodeC/Packages#banner) [![License: MIT or GPL 3.0 or later](https://img.shields.io/badge/License-MIT%20OR%20GPL--3.0--or--later-334155?style=flat)](LICENSE)
<!-- snodec:end status -->

**From a device message to an integrated system.**

MQTTSuite is a collection of six C++ applications for **MQTT 3.1.1**, built on [SNode.C](https://github.com/SNodeC/snode.c#banner). A sensor publishes a message under a topic name. A broker delivers it to clients that subscribe to matching topics. The sensor needs no knowledge of the dashboard, database or automation that will use the reading.

Start with a broker and a command-line client. Add a translator when devices disagree about formats, a bridge when two sites need to exchange data, or a database writer when the last value is no longer enough. The **Model Context Protocol (MCP)** lets a conversation use tools. Ask a question about a reading, or authorise an agent to start reasoning when a new message arrives.

<!-- snodec:begin menu -->
<p>
  <a href="#quick-start" title="Start"><img src="docs/media/menu/start.svg" alt="Start" width="160" height="28"></a>
  <a href="#install" title="Install"><img src="docs/media/menu/install.svg" alt="Install" width="160" height="28"></a>
  <a href="docs/guides/build-from-source.md#banner" title="Build"><img src="docs/media/menu/build.svg" alt="Build" width="160" height="28"></a>
  <a href="#first-success" title="Use"><img src="docs/media/menu/use.svg" alt="Use" width="160" height="28"></a>
  <a href="#configuration" title="Configure"><img src="docs/media/menu/configure.svg" alt="Configure" width="160" height="28"></a>
  <a href="#architecture" title="Architecture"><img src="docs/media/menu/architecture.svg" alt="Architecture" width="160" height="28"></a>
  <a href="https://snodec.github.io/mqttsuite-doc/html/namespacemqtt.html" title="API"><img src="docs/media/menu/api.svg" alt="API" width="160" height="28"></a>
  <a href="#contributing" title="Contribute"><img src="docs/media/menu/contribute.svg" alt="Contribute" width="160" height="28"></a>
</p>

<!-- snodec:end menu -->

## Quick start

**[Install signed packages](docs/guides/packages.md#banner) · [Build from source](docs/guides/build-from-source.md#banner) · [Open the guide collection](docs/README.md#banner)**

Run the [first exchange](#first-success) with two programs. In the [six-application example](docs/guides/greenhouse.md#banner), follow a workshop report through MQTTBroker, inspect it with MQTTCLI, translate it with MQTTIntegrator, forward it with MQTTBridge, record it with MQTTStore and read it with MQTTMCP without a model.

## Choose an application

| I want to… | Start here | What the application owns |
| --- | --- | --- |
| Connect devices and distribute readings | [MQTTBroker](mqttbroker/README.md#banner) | Listeners, sessions, subscriptions, retained messages and a live dashboard |
| Send a test reading, watch a topic or automate a check | [MQTTCLI](mqttcli/README.md#banner) | A shell publisher and subscriber |
| Standardise incompatible device messages | [MQTTIntegrator](mqttintegrator/README.md#banner) | Topic and payload mapping, JSON templates, lookups and a mapping editor |
| Link independent sites | [MQTTBridge](mqttbridge/README.md#banner) | Broker connections, selected directions, topic prefixes and a topology editor |
| Keep measurements and analyse them with SQL | [MQTTStore](mqttstore/README.md#banner) | Raw MariaDB records and typed projections |
| Ask about a reading or respond to a new one | [MQTTMCP](mqttmcp/README.md#banner) | MCP tools, latest-value resources and optional MQTT-triggered inference |

**MQTTMCP** is an MCP server and an AI agent for MQTT in one program. In the [AI-Driven MQTT Greenhouse](mqttmcp/examples/greenhouse/README.md), an agent reads the sensors and requests water, shade and light. Five text files tell it how.

## Install

This checkout declares [2.0.0](VERSION). GitHub’s latest Release and each distribution feed advance separately. [Identify your package](docs/guides/packages.md#match-an-installed-package) before copying commands.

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

You need `mqttbroker` and `mqttcli` on your PATH. Open three terminals in the repository root. For a package-only installation download [private.conf](mqttbroker/docs/examples/private.conf) and substitute its path below. The profile binds the IPv4 listener to `127.0.0.1:18883` and disables the other listeners.

**Terminal 1** starts the broker. Leave it in the foreground. Stop on a bind error.

```bash
mqttbroker --config-file mqttbroker/docs/examples/private.conf
```

**Terminal 2** checks the listener before subscribing. Run `ss -ltn sport = :18883` and look for `127.0.0.1:18883`. If the address is missing, check the broker’s startup messages in terminal 1.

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

Terminal 2 should report `demo/hello` and `Hello from MQTTSuite!`. That receipt verifies the route. If it stays quiet, compare the broker address, port and case of the topic in both terminals. Check the [diagnostic steps](docs/guides/deployment.md#troubleshoot-the-first-connection). Stop the subscriber and then the broker with Ctrl+C.

## Architecture

<picture>
  <source media="(max-width: 600px)" srcset="docs/media/message-flow-mobile.svg">
  <img src="docs/media/message-flow.svg" alt="The site broker exchanges messages with MQTTCLI, MQTTIntegrator, MQTTBridge and MQTTMCP. MQTTStore receives deliveries and writes them to MariaDB. The bridge exchanges selected topics with the office." width="100%">
</picture>

MQTTBroker routes messages by topic. Each of the other programs connects as a client and can run on a separate host. In the [workshop walkthrough](docs/guides/greenhouse.md#banner), MQTTCLI simulates a machine on `vendor/machine`. MQTTIntegrator reads `t` and publishes the temperature along with four other values on `workshop/measurements`. The broker routes this second message independently. MQTTStore records it locally and MQTTBridge sends it to the office as `relay/site/office/workshop/measurements`.

An application can use the Model Context Protocol (MCP) to read the report from MQTTMCP without a model. MQTTMCP can also expose the latest sample as a resource. With the optional agent, an observation commission specifies which messages may start a turn in a conversation shared with the operator through CodexUI. A tool call could then request a change of operating mode. Keep equipment disconnected during the exercise.

## Configuration

Choose an executable for the job, an instance for the transport and a section for the setting. For example, `in-mqtt remote` selects the IPv4 MQTT peer on a client. The applications share SNode.C command-line inspection, configuration files and logging. Use [configuration and deployment](docs/guides/deployment.md#banner) to inspect active options, identify persistent settings and plan supervision.

The native builds support IPv4, IPv6 and Unix sockets, with stream and WebSocket options and TLS where enabled. Check the actual binary before choosing a listener. Keep administration interfaces private and treat MQTT authentication, authorisation and TLS trust as separate decisions.

## Documentation

- [Documentation index](docs/README.md#banner) links each Quickstart, User’s Guide, Operator’s Guide and System Guide with its PDF edition.
- [The interactive MQTTMCP scenario creator](mqttmcp/docs/bootstrap/README.md) prepares deployment scripts and instructions for a selected topology.
- [MQTT and AI Agent Integration](mqttmcp/docs/comparative-study/README.md) compares approaches across systems.
- [Development and API documentation](docs/guides/development.md#banner) covers local builds, tests, interface documentation and guide generation.

## Platforms and packages

The [package target matrix](docs/guides/packages.md#banner) covers Debian, Ubuntu, Raspberry Pi OS, Fedora, Rocky Linux and OpenWrt. For embedded installations use the [OpenWrt SDK procedure](docs/guides/build-from-source.md#openwrt-cross-compilation) and [package definitions](docs/openwrt-packaging.md#banner). Select only the processes a device needs.

## Contributing

Start with the [development guide](docs/guides/development.md#banner) and [engineering instructions](AGENTS.md). When [reporting an issue](https://github.com/SNodeC/mqttsuite/issues), include the build, transport, smallest safe configuration, a sample message and what the receiver actually saw. Remove credentials, tokens and private payloads.

<!-- snodec:begin ecosystem -->
## Ecosystem

Built on [SNode.C](https://github.com/SNodeC/snode.c#banner) · [Signed packages](https://github.com/SNodeC/Packages#banner)
<!-- snodec:end ecosystem -->

<!-- snodec:begin footer -->
Copyright © Volker Christian and contributors. MQTTSuite is dual-licensed under **[MIT](LICENSE-MIT) OR [GPL-3.0-or-later](LICENSE-GPL-3.0-or-later)**. SNode.C and bundled dependencies retain their own licensing terms.

Maintainer: [Volker Christian](https://github.com/VolkerChristian#banner). [Organization](https://github.com/SNodeC#banner) · [Contributing](#contributing) · [Security](https://github.com/SNodeC/.github/blob/main/SECURITY.md)
<!-- snodec:end footer -->
