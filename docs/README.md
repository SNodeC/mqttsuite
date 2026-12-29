<!-- snodec:begin page-header -->
<a id="banner"></a><a id="page-overview"></a>
<p><picture><source media="(max-width: 640px)" srcset="media/nav/banner-documentation-compact.svg"><img src="media/nav/banner-documentation.svg" alt="MQTTSuite — Documentation" width="100%"></picture></p>
<p><a href="../README.md#banner" title="Up to MQTTSuite"><picture><source media="(prefers-color-scheme: dark)" srcset="media/nav/up-mqttsuite-dark.svg"><img src="media/nav/up-mqttsuite-light.svg" alt="Up to MQTTSuite" title="Up to MQTTSuite" width="160" height="28"></picture></a><a href="https://github.com/VolkerChristian#banner" title="Volker Christian account"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="media/nav/account-icon-dark.svg"><source media="(max-width: 640px)" srcset="media/nav/account-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="media/nav/account-dark.svg"><img align="right" src="media/nav/account-light.svg" alt="Volker Christian account" title="Volker Christian account"></picture></a><a href="https://github.com/SNodeC#banner" title="SNode.C organization"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="media/nav/organization-icon-dark.svg"><source media="(max-width: 640px)" srcset="media/nav/organization-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="media/nav/organization-dark.svg"><img align="right" src="media/nav/organization-light.svg" alt="SNode.C organization" title="SNode.C organization"></picture></a><a href="../README.md#banner" title="MQTTSuite repository"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="media/nav/repository-icon-dark.svg"><source media="(max-width: 640px)" srcset="media/nav/repository-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="media/nav/repository-dark.svg"><img align="right" src="media/nav/repository-light.svg" alt="MQTTSuite repository" title="MQTTSuite repository"></picture></a><br clear="all"></p>
<!-- snodec:end page-header -->

# MQTTSuite documentation

<!-- snodec:begin menu -->
<p>
  <a href="../README.md#quick-start" title="Start"><img src="media/menu/start.svg" alt="Start" width="160" height="28"></a>
  <a href="../README.md#install" title="Install"><img src="media/menu/install.svg" alt="Install" width="160" height="28"></a>
  <a href="guides/build-from-source.md#banner" title="Build"><img src="media/menu/build.svg" alt="Build" width="160" height="28"></a>
  <a href="../README.md#first-success" title="Use"><img src="media/menu/use.svg" alt="Use" width="160" height="28"></a>
  <a href="../README.md#configuration" title="Configure"><img src="media/menu/configure.svg" alt="Configure" width="160" height="28"></a>
  <a href="../README.md#architecture" title="Architecture"><img src="media/menu/architecture.svg" alt="Architecture" width="160" height="28"></a>
  <a href="https://snodec.github.io/mqttsuite-doc/html/namespacemqtt.html" title="API"><img src="media/menu/api.svg" alt="API" width="160" height="28"></a>
  <a href="../README.md#contributing" title="Contribute"><img src="media/menu/contribute.svg" alt="Contribute" width="160" height="28"></a>
</p>

<!-- snodec:end menu -->

Start with the [first exchange](../README.md#first-success) or follow [Mara’s greenhouse](guides/greenhouse.md#banner) across all six applications. Install [signed packages](guides/packages.md#banner) or [build from source](guides/build-from-source.md#banner).

## Sections

<!-- snodec:begin section-pages -->
- [Guides](guides/README.md#banner)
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

[Explore the greenhouse in the MQTTMCP scenario creator](../mqttmcp/README.md#open-the-greenhouse-in-the-scenario-creator). GitHub previews the source. Save the raw HTML and open it in a browser to compare arrangements offline. Extract the complete ZIP for the PDF and scripts, or download a single customised scenario from the creator.

## Shared tasks

- [Configuration, TLS, supervision and diagnosis](guides/deployment.md#banner)
- [OpenWrt cross-compilation](guides/build-from-source.md#openwrt-cross-compilation) and [packaging](openwrt-packaging.md#banner)
- [Development, API and reproducible guide builds](guides/development.md#banner)
- [Interactive deployment scenarios](../mqttmcp/README.md#introduction) and [comparative study](../mqttmcp/docs/comparative-study/README.md)
