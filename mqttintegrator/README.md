<!-- snodec:begin page-header -->
<a id="banner"></a><a id="page-overview"></a>
<p><picture><source media="(max-width: 640px)" srcset="../docs/media/nav/banner-mqttintegrator-compact.svg"><img src="../docs/media/nav/banner-mqttintegrator.svg" alt="MQTTSuite — MQTTIntegrator" width="100%"></picture></p>
<p><a href="../README.md#banner" title="Up to MQTTSuite"><picture><source media="(prefers-color-scheme: dark)" srcset="../docs/media/nav/up-mqttsuite-dark.svg"><img src="../docs/media/nav/up-mqttsuite-light.svg" alt="Up to MQTTSuite" title="Up to MQTTSuite" width="160" height="28"></picture></a><a href="https://github.com/VolkerChristian#banner" title="Volker Christian account"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../docs/media/nav/account-icon-dark.svg"><source media="(max-width: 640px)" srcset="../docs/media/nav/account-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../docs/media/nav/account-dark.svg"><img align="right" src="../docs/media/nav/account-light.svg" alt="Volker Christian account" title="Volker Christian account"></picture></a><a href="https://github.com/SNodeC#banner" title="SNode.C organization"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../docs/media/nav/organization-icon-dark.svg"><source media="(max-width: 640px)" srcset="../docs/media/nav/organization-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../docs/media/nav/organization-dark.svg"><img align="right" src="../docs/media/nav/organization-light.svg" alt="SNode.C organization" title="SNode.C organization"></picture></a><a href="../README.md#banner" title="MQTTSuite repository"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../docs/media/nav/repository-icon-dark.svg"><source media="(max-width: 640px)" srcset="../docs/media/nav/repository-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../docs/media/nav/repository-dark.svg"><img align="right" src="../docs/media/nav/repository-light.svg" alt="MQTTSuite repository" title="MQTTSuite repository"></picture></a><br clear="all"></p>
<!-- snodec:end page-header -->

# MQTTIntegrator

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

[Signed packages](../docs/guides/packages.md#banner) · [Build from source](../docs/guides/build-from-source.md#banner) · [All MQTTIntegrator guides](docs/README.md#banner)

## Introduction

MQTTIntegrator translates messages between MQTT applications. It connects to a broker, subscribes to the topics named by your rules and publishes the results back through that connection.

## Motivation

When a manufacturer changes its data format, a single translation can preserve the interface used by a display, an archive and an agent. Each reader can continue using the same names.

## Practical example

Compare [the machine report](docs/examples/machine.json) with [its mapping](docs/examples/workshop.json). The vendor calls the load `ld`. The expression `message.ld` selects its value. In the [Quickstart](docs/quickstart.md) you can follow the number 82 from `vendor/machine` to the `load` field on `workshop/measurements`.

For an input with few possible values, a [lookup table](docs/examples/mapping.json) may suffice. The [button exercise](docs/user-guide.md#1-make-a-lookup-visible) maps `pressed` and `released` to `on` and `off` for a lamp.

## Architecture

![Mapping a publication](docs/figures/system-guide.svg)

The broker routes the original publication to the client. A shared mapper follows topic levels to a rule and produces zero or more outputs. The client sends them back to the broker. Separate HTTP listeners serve management requests.

## Communication possibilities

The service works with an existing broker over native MQTT or WebSocket, using IP or Unix sockets and TLS where built. MQTTBroker can also load the same rules internally.

## Capabilities and limitations

Rules can match exact messages, render text or parse JSON. Schema validation checks the configuration structure. Verify expressions and output types with representative input. Keep destination topics outside the input filters to prevent feedback.

## Installation

Install `mqttsuite-integrator`, `mqttsuite-broker` and `mqttsuite-cli` or build from source. Inspect `mqttintegrator integrator --help`. Use four shells and jq.

For installed binaries select the matching tag or revision in the [MQTTSuite repository](https://github.com/SNodeC/mqttsuite) and choose **Code → Download ZIP**. Extract the archive and run each terminal from the folder containing `mqttbroker` and `mqttintegrator`. For a source build use that checkout.

## Quickstart

On a private host with port 18883 free, start the loopback broker in terminal 1. Leave it running.

```bash
mqttbroker --config-file mqttbroker/docs/examples/private.conf
```

In terminal 2 load the workshop rules with both administration listeners disabled.

```bash
mqttintegrator \
    --config-file "" \
    --log-component-level=iot.mqtt.client=5 \
    integrator \
        --mqtt-mapping-file mqttintegrator/docs/examples/workshop.json \
    in-http \
        --disabled=true \
    in-https \
        --disabled=true \
    in-mqtt \
        --disabled=false \
        remote \
            --host 127.0.0.1 \
            --port 18883
```

The extra logging shows the broker’s subscription reply. A grant of `Return codes: 0x01` for `vendor/machine` accepts quality of service (QoS) 1. MQTTCLI prints `r: 1`. A grant of 0 limits delivery to level 0. Stop on refusal (`0x80` or `r: 128`) or a missing grant.

Start a separate reader in terminal 3. Wait for its grant on `workshop/#` as well as the translator’s grant.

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

Use terminal 4 to send the vendor’s five numbers as a single report.

```bash
reading=$(jq -c . mqttintegrator/docs/examples/machine.json)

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
            --topic vendor/machine \
            --message "$reading"
```

Look for `workshop/measurements` carrying temperature 34.8 °C, load 82%, coolant level 24%, spindle power 820 W and pump power 180 W. To check the same input without jq, publish the literal object.

```bash
reading='{
    "sp": 820,
    "ld": 82,
    "cl": 24,
    "t": 34.8,
    "pp": 180
}'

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
            --topic vendor/machine \
            --message "$reading"
```

Repeat the publication on `vendor/other`. No rule matches that name. Restore `vendor/machine` and replace `"$reading"` with `bad-probe`. The rule cannot parse that text as JSON. Neither test should produce a workshop report. Send the original command again and check for a fresh result before concluding that either input was rejected. Stop the publisher, reader and translator before the broker.

## Operating modes

Edit the file before startup for fixed installations. For a running service, **Save changes** in the [mapping editor](ui/README.md#banner) updates the browser copy. **Upload to server** compares it with the rules you loaded. Review every field. **Deploy reviewed changes** validates a fresh named draft and checks draft and active revisions before switching.

The editor shows one kind of rule in a mixed subscription and preserves the others. It rejects imports that would lose extensions. Use the API for those documents, history and rollback. For independent review of a named draft see [the API exercise](docs/operator-guide.md#2-inspect-without-changing-traffic).

## Configuration

The `integrator` section selects a web directory, optional session store and mapping. Only `--mqtt-mapping-file` selects a file, with relative paths resolved from the working directory. Missing or malformed selections prevent startup. Otherwise, when no file is specified the built-in `value` rule runs and deployments remain in memory. An unrelated local `mapping.json` is ignored. Set identity in the JSON `connection` object and addresses in named instances. See [field definitions](docs/reference/mapping.md#banner).

## Integration with other applications

[MQTTStore](../mqttstore/README.md#banner) can project the normalised values into columns and [MQTTMCP](../mqttmcp/README.md#banner) can interpret the document. Enable each transformation only once along the route.

## Operation and maintenance

Allow the service account to write the live file and draft storage. Back up the active configuration. After deployment verify revision, persistence and subscriptions, then check a delivered result.

## Security

Both HTTP and HTTPS administration listeners default to IPv4 loopback. Local users can still reach sensitive settings. The router uses fixed HTTP Basic credentials `admin` and `admin`. Restrict access and protect remote administration independently. Plugin paths select executable code. Allow only trusted local libraries.

## Troubleshooting

If no result arrives, subscribe to `vendor/machine` with another MQTTCLI process. Trace the input through the matching branch, check spelling and case and inspect parsing and template diagnostics. A rule can also suppress the result deliberately or defer delivery. The [threshold exercise](docs/user-guide.md#5-exercise-a-threshold) shows how one output can stay quiet for a valid input.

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
