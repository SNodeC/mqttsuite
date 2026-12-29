<!-- snodec:begin page-header -->
<a id="banner"></a><a id="page-overview"></a>
<p><picture><source media="(max-width: 640px)" srcset="../../docs/media/nav/banner-mqttcli-compact.svg"><img src="../../docs/media/nav/banner-mqttcli.svg" alt="MQTTSuite — MQTTCLI" width="100%"></picture></p>
<p><a href="../README.md#banner" title="Up to MQTTCLI"><picture><source media="(prefers-color-scheme: dark)" srcset="../../docs/media/nav/up-mqttcli-dark.svg"><img src="../../docs/media/nav/up-mqttcli-light.svg" alt="Up to MQTTCLI" title="Up to MQTTCLI" width="160" height="28"></picture></a><a href="https://github.com/VolkerChristian#banner" title="Volker Christian account"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../docs/media/nav/account-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../docs/media/nav/account-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../docs/media/nav/account-dark.svg"><img align="right" src="../../docs/media/nav/account-light.svg" alt="Volker Christian account" title="Volker Christian account"></picture></a><a href="https://github.com/SNodeC#banner" title="SNode.C organization"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../docs/media/nav/organization-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../docs/media/nav/organization-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../docs/media/nav/organization-dark.svg"><img align="right" src="../../docs/media/nav/organization-light.svg" alt="SNode.C organization" title="SNode.C organization"></picture></a><a href="../../README.md#banner" title="MQTTSuite repository"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../docs/media/nav/repository-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../docs/media/nav/repository-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../docs/media/nav/repository-dark.svg"><img align="right" src="../../docs/media/nav/repository-light.svg" alt="MQTTSuite repository" title="MQTTSuite repository"></picture></a><br clear="all"></p>
<!-- snodec:end page-header -->

# MQTTCLI documentation

[Application and installation](../README.md#banner) · [Examples](examples/) · [Settings and interfaces](reference/README.md#banner) · [Rebuild the editions](../../docs/guides/development.md#rebuild-the-reading-editions)

Begin with the Quickstart to put a private broker, a display and a simulated sensor on one computer. Then try the pressure gauge in the User’s Guide to design a filter of your own.

For a package installation, open [MQTTSuite on GitHub](https://github.com/SNodeC/mqttsuite), select the tag or commit that matches the package source, then choose **Code → Download ZIP**. Extract the whole tree so relative links between books, examples and PDFs work offline. For a source build, use the checkout you built. In each terminal start in the directory containing `mqttbroker/` and `mqttcli/`.

| Guide | Task | Edition |
| --- | --- | --- |
| [Quickstart](quickstart.md) | Simulate a greenhouse sensor | [PDF](quickstart.pdf) |
| [User’s Guide](user-guide.md) | Publish, subscribe and automate | [PDF](user-guide.pdf) |
| [Operator’s Guide](operator-guide.md) | Diagnose connections and run safe probes | [PDF](operator-guide.pdf) |
| [System Guide](system-guide.md) | Follow a client from configuration to disconnect | [PDF](system-guide.pdf) |

## Figures

- [A controlled exchange](figures/quickstart.svg)
- [Read the command in layers](figures/user-guide.svg)
- [Where does the trace stop?](figures/operator-guide.svg)
- [One connection lifecycle](figures/system-guide.svg)
- [Two acknowledgements for two deliveries](figures/acknowledgements.svg)
- [Upgrade before MQTT starts](figures/upgrade.svg)
