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

MQTTIntegrator lets MQTT applications exchange data even when they use different names or message formats. You give it rules for translating the messages. It connects to a broker, subscribes to the topics those rules select and publishes the results over the same connection.

## Motivation

When a manufacturer changes the format of a sensor report, you can adapt the translation in one place. A display, an archive and an agent can all keep reading the names they already understand.

## Practical example

In [the machine report](docs/examples/machine.json) the vendor calls the load `ld`. Open [the mapping](docs/examples/workshop.json) alongside it and follow the expression `message.ld`. It takes the value from that field and puts it under `load`. In the [Quickstart](docs/quickstart.md) you can watch the number 82 travel from `vendor/machine` to `workshop/measurements`.

A device that sends just a few distinct messages may need only a [lookup table](docs/examples/mapping.json). In the [button exercise](docs/user-guide.md#1-make-a-lookup-visible) the switch sends `pressed` or `released` and the lamp receives `on` or `off`.

## Architecture

![Mapping a publication](docs/figures/system-guide.svg)

The broker delivers the original publication to MQTTIntegrator as it would to any other client. The shared mapper follows the levels in the topic name to find the rule. That rule may produce several messages or none at all. The client sends any results back to the broker, while separate HTTP listeners handle management requests.

## Communication possibilities

You can connect the service to an existing broker over native MQTT or WebSocket. The build determines which IP and Unix sockets and TLS options are available. If you already run MQTTBroker, you can also load the same rules directly there.

## Capabilities and limitations

A rule can look up an exact message, render text or parse JSON. The schema checks the structure of the configuration, so you still need representative messages to test the expressions and the types they produce. Keep destinations outside the input filters so a rule cannot feed its own output back into itself.

## Installation

Install `mqttsuite-integrator`, `mqttsuite-broker` and `mqttsuite-cli` or build them from source. Check the available options with `mqttintegrator integrator --help`. You will need jq and four shells to follow both sides of the translation.

For installed binaries, open the [MQTTSuite repository](https://github.com/SNodeC/mqttsuite) at the matching tag or revision and choose **Code → Download ZIP**. Extract the archive and start each terminal in the folder containing `mqttbroker` and `mqttintegrator`. If you built from source, use that checkout.

## Quickstart

The translator and both test clients will use the same local broker. On a private host with port 18883 free, start it on loopback in terminal 1 and leave it running.

```bash
mqttbroker --config-file mqttbroker/docs/examples/private.conf
```

In terminal 2 start MQTTIntegrator with the workshop rules. You can leave both administration listeners disabled because you will read the rules from a file.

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

The extra logging lets you check that the broker granted the subscription to `vendor/machine`. Look for `Return codes: 0x01`, which means quality of service (QoS) 1. MQTTCLI shows the same grant as `r: 1`. A grant of 0 limits delivery to level 0. Stop if the reply is missing or the broker refuses the subscription with `0x80` or `r: 128`.

In terminal 3 subscribe to `workshop/#` so you can see what comes out of the translator. Wait for this reader’s grant as well as the translator’s before sending anything.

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

Now use terminal 4 to play the machine. Send the five numbers together so the translator receives one complete report.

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

On `workshop/measurements` you should see 34.8 °C, 82% load, 24% coolant and power readings of 820 W for the spindle and 180 W for the pump. To compare the result without using jq, publish the same object literally.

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

Try the same message on `vendor/other`. The display should stay quiet because the topic matches no rule. Restore `vendor/machine` and replace `"$reading"` with `bad-probe`. This time the topic matches but the rule cannot parse the text as JSON.

Send the original command once more. A fresh report confirms that the translator and display still work after both tests. Stop the publisher, reader and translator before the broker.

## Operating modes

For a fixed installation you can edit the file before startup. To change a running service, open the [mapping editor](ui/README.md#banner). **Save changes** updates your browser copy. Use **Upload to server** to compare that copy with the rules you loaded and review each field. **Deploy reviewed changes** validates a fresh named draft and checks both the draft and active revisions before switching rules.

If a subscription mixes rule types, the editor shows one kind and preserves the others. It refuses to import a document if doing so would lose extensions. Use the API for those documents and for history and rollback. The [API exercise](docs/operator-guide.md#2-inspect-without-changing-traffic) shows how to review a named draft independently.

## Configuration

Under `integrator` you choose the web directory, optional session store and mapping. To load a file, specify `--mqtt-mapping-file`. Relative paths start at the working directory. If the selected file is missing or malformed, startup fails.

Without that option the built-in `value` rule runs and deployments stay in memory, even if a local `mapping.json` exists. Set the client identity in the JSON `connection` object and the addresses in named instances as described in the [field definitions](docs/reference/mapping.md#banner).

## Integration with other applications

Once you publish the normalised report, [MQTTStore](../mqttstore/README.md#banner) can copy the values into columns and [MQTTMCP](../mqttmcp/README.md#banner) can interpret the document. Enable each translation only once along the route.

## Operation and maintenance

Give the service account write access to the live file and draft storage so it can persist changes. Back up the active configuration before deployment. Afterwards check the revision, persistence and subscriptions, then verify the result at a reader.

## Security

Both HTTP and HTTPS administration listeners bind to IPv4 loopback by default. Local users can still reach sensitive settings because the router uses fixed HTTP Basic credentials, `admin` for both username and password. Restrict access and protect remote administration separately. A plugin path selects executable code, so allow only trusted local libraries.

## Troubleshooting

If the display stays blank, use another MQTTCLI process to listen on `vendor/machine`. Follow the input through the matching branch, checking spelling, case and the parsing and template diagnostics. A rule can delay delivery or deliberately suppress a result. The [threshold exercise](docs/user-guide.md#5-exercise-a-threshold) shows why one output can stay quiet even for valid input.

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
