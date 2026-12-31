<!-- snodec:begin page-header -->
<a id="banner"></a><a id="page-overview"></a>
<p><picture><source media="(max-width: 640px)" srcset="media/nav/banner-documentation-compact.svg"><img src="media/nav/banner-documentation.svg" alt="MQTTSuite — Documentation" width="340"></picture></p>
<p><a href="../README.md#banner" title="Up to MQTTSuite"><picture><source media="(prefers-color-scheme: dark)" srcset="media/nav/up-mqttsuite-dark.svg"><img src="media/nav/up-mqttsuite-light.svg" alt="Up to MQTTSuite" title="Up to MQTTSuite" width="160" height="28"></picture></a><br clear="all"></p>
<!-- snodec:end page-header -->

# MQTTSuite documentation

<!-- snodec:begin menu -->

**[Send a first message](../README.md#first-success)** · [Install](../README.md#install) · [Application handbooks](#application-handbooks) · [Configure](../README.md#configuration) · [Architecture](../README.md#architecture) · [API](https://snodec.github.io/mqttsuite-doc/html/namespacemqtt.html) · [Contribute](../README.md#contributing)

<!-- snodec:end menu -->

For the first exchange you need a broker and a command-line client. Install [signed packages](guides/packages.md#banner) or [build from source](guides/build-from-source.md#banner). Then follow [Mara’s greenhouse](guides/greenhouse.md#banner) across all six applications.

## Sections

<!-- snodec:begin section-pages -->
- [Install and deploy](guides/README.md#banner)
- [OpenWrt packaging internals](openwrt-packaging.md#banner)
<!-- snodec:end section-pages -->

## Application handbooks

Each collection includes Markdown, PDFs, original figures, examples and reference material. Use a Quickstart for a demonstration, the User’s Guide to change it, the Operator’s Guide to deploy and recover it and the System Guide to trace its implementation.

| Application | Hands-on exercise | Guides and downloads |
| --- | --- | --- |
| [MQTTBroker](../mqttbroker/README.md#banner) | [Route and retain a message](../mqttbroker/docs/quickstart.md) | [Collection](../mqttbroker/docs/README.md#banner) |
| [MQTTCLI](../mqttcli/README.md#banner) | [Simulate a sensor](../mqttcli/docs/quickstart.md) | [Collection](../mqttcli/docs/README.md#banner) |
| [MQTTIntegrator](../mqttintegrator/README.md#banner) | [Translate a roof reading](../mqttintegrator/docs/quickstart.md) | [Collection](../mqttintegrator/docs/README.md#banner) |
| [MQTTBridge](../mqttbridge/README.md#banner) | [Reach a remote office](../mqttbridge/docs/quickstart.md) | [Collection](../mqttbridge/docs/README.md#banner) |
| [MQTTStore](../mqttstore/README.md#banner) | [Query an archive](../mqttstore/docs/quickstart.md) | [Collection](../mqttstore/docs/README.md#banner) |
| [MQTTMCP](../mqttmcp/README.md#banner) | [Share an agent conversation](../mqttmcp/docs/quickstart.md) | [Collection](../mqttmcp/docs/README.md#banner) |

Explore the [AI-Driven MQTT Greenhouse](../mqttmcp/examples/greenhouse/README.md) or use the [Bootstrap creator](../mqttmcp/docs/bootstrap/README.md) to compare generic deployment arrangements.

## Shared tasks

- [Configuration, TLS, supervision and diagnosis](guides/deployment.md#banner)
- [OpenWrt cross-compilation](guides/build-from-source.md#openwrt-cross-compilation) and [packaging](openwrt-packaging.md#banner)
- [Development, API and reproducible guide builds](guides/development.md#banner)
- [Interactive deployment scenarios](../mqttmcp/README.md#introduction) and [comparative study](../mqttmcp/docs/comparative-study/README.md)
