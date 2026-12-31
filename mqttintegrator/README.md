<!-- snodec:begin page-header -->
<a id="banner"></a><a id="page-overview"></a>
<p><picture><source media="(max-width: 640px)" srcset="../docs/media/nav/banner-mqttintegrator-compact.svg"><img src="../docs/media/nav/banner-mqttintegrator.svg" alt="MQTTSuite — MQTTIntegrator" width="340"></picture></p>
<p><a href="../README.md#banner" title="Up to MQTTSuite"><picture><source media="(prefers-color-scheme: dark)" srcset="../docs/media/nav/up-mqttsuite-dark.svg"><img src="../docs/media/nav/up-mqttsuite-light.svg" alt="Up to MQTTSuite" title="Up to MQTTSuite" width="160" height="28"></picture></a><br clear="all"></p>
<!-- snodec:end page-header -->

# MQTTIntegrator

<!-- snodec:begin menu -->

**[Quickstart](docs/quickstart.md)** · [Install](#installation) · [User’s Guide](docs/user-guide.md) · [Operate](docs/operator-guide.md) · [Architecture](#architecture)

<!-- snodec:end menu -->

[Signed packages](../docs/guides/packages.md#banner) · [Build from source](../docs/guides/build-from-source.md#banner) · [All MQTTIntegrator guides](docs/README.md#banner)

## Introduction

MQTTIntegrator translates messages between MQTT applications. It listens for a report on one topic, applies a rule you supply and publishes the result where the receiving application expects it.

## Motivation

Mara’s replacement roof sensor calls relative humidity `rh`. The greenhouse display, reporting database and agent all look for `humidity`. She could change each reader every time she replaces a sensor. With one mapping in MQTTIntegrator she can keep the names those readers already understand.

## Practical example

Open [the sensor report](docs/examples/roof.json) beside [the roof mapping](docs/examples/greenhouse.json). Find `rh` in the report and `message.rh` in the template. The [Quickstart](docs/quickstart.md) lets you follow the number `82` from `vendor/roof` to the `humidity` field on `greenhouse/measurements`.

Sometimes there are only two possible messages. In the [button exercise](docs/user-guide.md#1-make-a-lookup-visible), a switch sends `pressed` or `released` and a lamp expects `on` or `off`. Open the [lookup table](docs/examples/mapping.json) to see how to write that simpler rule.

## Architecture

A client receives publications from a broker. The shared mapper selects a topic level and renders zero or more outputs. The client publishes those outputs on its connection. Management uses separate HTTP listeners.

## Communication possibilities

Choose an IP or Unix connection, native MQTT or WebSocket, with TLS where built. A standalone service works with an existing broker. MQTTBroker can also load a mapping directly.

## Capabilities and limitations

Use exact matches, text templates or parsed JSON. Schema validation checks the configuration structure. Only a representative message tests the expression and resulting type. Keep output names outside the input filters.

## Installation

Select `mqttsuite-integrator` with `mqttsuite-broker` and `mqttsuite-cli` or build from source. Check `mqttintegrator integrator --help`. Use the repository root in four shells.

If you installed binaries, open the [MQTTSuite repository](https://github.com/SNodeC/mqttsuite), select the tag or revision matching your installation and choose **Code → Download ZIP**. Extract it and open the folder containing both `mqttbroker` and `mqttintegrator`. Run the commands from that folder.

## Quickstart

**Where did the new topic come from?** Start at the repository root. Install MQTTIntegrator, MQTTBroker, MQTTCLI and jq. Inspect the incoming report with `jq . mqttintegrator/docs/examples/roof.json`.

Follow the [input and mapping exercise](docs/quickstart.md#1-inspect-the-input). Listen for `greenhouse/measurements` before sending to `vendor/roof`. Watch the raw and mapped topics separately while testing a wrong topic and a malformed sample. The [Quickstart PDF](docs/quickstart.pdf) contains the same steps for use beside the terminals.

## Operating modes

For a fixed installation, edit the mapping file before you start the service. To try a change while it runs, open the [mapping editor](ui/README.md#banner). **Save changes** keeps your edit in the browser. **Upload to server** opens a comparison with the rules you loaded. Review every field. **Deploy reviewed changes** validates a new named draft and checks the draft and active revisions before switching. A combined subscription shows one rule kind and preserves the others. If the editor cannot represent an extension safely it refuses to load the document. Use the API for those files and for history and rollback. If you want another person to review a named draft before deployment, follow [the API exercise](docs/operator-guide.md#2-inspect-without-changing-traffic).

## Configuration

The `integrator` section selects a mapping file, web directory and optional session store. Launch from the repository root for these relative names. Only an explicit `--mqtt-mapping-file` selects a file. A missing or malformed selection prevents startup. Without one the built-in `value` example is active and deployments stay in memory. An unrelated `mapping.json` in the working directory is ignored. MQTT connection identity belongs in the JSON `connection` object. Choose broker addresses in named instances. See [field definitions](docs/reference/mapping.md#banner).

## Integration with other applications

[MQTTStore](../mqttstore/README.md#banner) can project normalized values. [MQTTMCP](../mqttmcp/README.md#banner) can interpret the resulting document. Enable one instance of a particular transformation along that path.

## Operation and maintenance

Keep the live file and draft storage writable by the service account. Back up the active configuration. After deployment inspect revision, persistence and subscriptions, then test the real output.

## Security

The HTTP and HTTPS management listeners default to IPv4 loopback. A local user who can reach them may still be able to read complete settings. The management router uses fixed HTTP Basic credentials `admin` and `admin`. Restrict its reach and protect remote administration independently. A plugin path selects executable code. Allow only trusted local libraries.

## Troubleshooting

If the reader sees nothing, first listen on `vendor/roof` with a separate MQTTCLI client. Once you can see the input, follow the matching branch of the mapping. Check the spelling and case of each field and look for parsing or template errors in the translator’s log. If the rule ran, check whether it deliberately suppresses that result or schedules it for later. The [threshold exercise](docs/user-guide.md#5-exercise-a-threshold) shows how a valid input can produce silence on one output.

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
