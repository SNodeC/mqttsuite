<!-- snodec:begin page-header -->
<a id="banner"></a><a id="page-overview"></a>
<p><picture><source media="(max-width: 640px)" srcset="../../docs/media/nav/banner-mqttintegrator-compact.svg"><img src="../../docs/media/nav/banner-mqttintegrator.svg" alt="MQTTSuite — MQTTIntegrator" width="100%"></picture></p>
<p><a href="../README.md#banner" title="Up to MQTTIntegrator"><picture><source media="(prefers-color-scheme: dark)" srcset="../../docs/media/nav/up-mqttintegrator-dark.svg"><img src="../../docs/media/nav/up-mqttintegrator-light.svg" alt="Up to MQTTIntegrator" title="Up to MQTTIntegrator" width="160" height="28"></picture></a><a href="https://github.com/VolkerChristian#banner" title="Volker Christian account"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../docs/media/nav/account-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../docs/media/nav/account-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../docs/media/nav/account-dark.svg"><img align="right" src="../../docs/media/nav/account-light.svg" alt="Volker Christian account" title="Volker Christian account"></picture></a><a href="https://github.com/SNodeC#banner" title="SNode.C organization"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../docs/media/nav/organization-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../docs/media/nav/organization-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../docs/media/nav/organization-dark.svg"><img align="right" src="../../docs/media/nav/organization-light.svg" alt="SNode.C organization" title="SNode.C organization"></picture></a><a href="../../README.md#banner" title="MQTTSuite repository"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../docs/media/nav/repository-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../docs/media/nav/repository-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../docs/media/nav/repository-dark.svg"><img align="right" src="../../docs/media/nav/repository-light.svg" alt="MQTTSuite repository" title="MQTTSuite repository"></picture></a><br clear="all"></p>
<!-- snodec:end page-header -->

# MQTTIntegrator documentation

[Application and installation](../README.md#banner) · [Examples](examples/) · [Settings and interfaces](reference/README.md#banner) · [Rebuild the editions](../../docs/guides/development.md#rebuild-the-reading-editions)

If you installed binaries, open the [MQTTSuite repository](https://github.com/SNodeC/mqttsuite), select the tag or revision matching your installation and choose **Code → Download ZIP**. Extract it and open the folder containing both `mqttbroker` and `mqttintegrator`. Run the commands from that folder.

| Guide | Task | Edition |
| --- | --- | --- |
| [Quickstart](quickstart.md) | Translate the roof sensor without changing the readers | [PDF](quickstart.pdf) |
| [User’s Guide](user-guide.md) | Choose the simplest mapping that fits the message | [PDF](user-guide.pdf) |
| [Operator’s Guide](operator-guide.md) | Deploy and recover a mapping | [PDF](operator-guide.pdf) |
| [System Guide](system-guide.md) | Follow a transformation through the shared mapper | [PDF](system-guide.pdf) |

[Mapping fields, button lookup and room summary](reference/mapping.md#banner) · [Browser edit](../ui/README.md#change-one-output) · [Drafts and rollback](reference/README.md#management-api)

Choose a file by the input you have. [Button](examples/mapping.json) matches exact text. [Thermometer](examples/raw.json) copies arbitrary text. [Summary](examples/summary.json) reads two JSON fields. [Threshold](examples/alerts.json) can emit two outputs. [Greenhouse](examples/workshop.json) translates a [sensor report](examples/machine.json). Send the report as a message and load the mapping as configuration.

## Figures

- [One report across two topic names](figures/quickstart.svg)
- [From a filter to an output](figures/user-guide.svg)
- [A controlled rule change](figures/operator-guide.svg)
- [Transformation responsibilities](figures/system-guide.svg)
- [Two editors share a named draft](figures/revision.svg)
- [From vendor keys to a stable topic](figures/translation.svg)
