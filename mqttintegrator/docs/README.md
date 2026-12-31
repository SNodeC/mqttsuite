<!-- snodec:begin page-header -->
<a id="banner"></a><a id="page-overview"></a>
<p><picture><source media="(max-width: 640px)" srcset="../../docs/media/nav/banner-mqttintegrator-compact.svg"><img src="../../docs/media/nav/banner-mqttintegrator.svg" alt="MQTTSuite — MQTTIntegrator" width="100%"></picture></p>
<p><a href="../README.md#banner" title="Up to MQTTIntegrator"><picture><source media="(prefers-color-scheme: dark)" srcset="../../docs/media/nav/up-mqttintegrator-dark.svg"><img src="../../docs/media/nav/up-mqttintegrator-light.svg" alt="Up to MQTTIntegrator" title="Up to MQTTIntegrator" width="160" height="28"></picture></a><a href="https://github.com/VolkerChristian#banner" title="Volker Christian account"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../docs/media/nav/account-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../docs/media/nav/account-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../docs/media/nav/account-dark.svg"><img align="right" src="../../docs/media/nav/account-light.svg" alt="Volker Christian account" title="Volker Christian account"></picture></a><a href="https://github.com/SNodeC#banner" title="SNode.C organization"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../docs/media/nav/organization-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../docs/media/nav/organization-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../docs/media/nav/organization-dark.svg"><img align="right" src="../../docs/media/nav/organization-light.svg" alt="SNode.C organization" title="SNode.C organization"></picture></a><a href="../../README.md#banner" title="MQTTSuite repository"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../docs/media/nav/repository-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../docs/media/nav/repository-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../docs/media/nav/repository-dark.svg"><img align="right" src="../../docs/media/nav/repository-light.svg" alt="MQTTSuite repository" title="MQTTSuite repository"></picture></a><br clear="all"></p>
<!-- snodec:end page-header -->

# MQTTIntegrator documentation

[Application and installation](../README.md#banner) · [Examples](examples/) · [Settings and interfaces](reference/README.md#banner) · [Rebuild the editions](../../docs/guides/development.md#rebuild-the-reading-editions)

MQTTIntegrator reads one MQTT publication and applies the rules in a mapping file. The Quickstart keeps the originating device and the receiving display independent so you can compare both messages.

For installed binaries select the matching tag or revision in the [MQTTSuite repository](https://github.com/SNodeC/mqttsuite) and choose **Code → Download ZIP**. Extract the archive and run each terminal from the folder containing `mqttbroker` and `mqttintegrator`. For a source build use that checkout.

| Guide | Task | Edition |
| --- | --- | --- |
| [Quickstart](quickstart.md) | Translate machine reports without changing the readers | [PDF](quickstart.pdf) |
| [User’s Guide](user-guide.md) | Choose the simplest mapping that fits the message | [PDF](user-guide.pdf) |
| [Operator’s Guide](operator-guide.md) | Deploy and recover a mapping | [PDF](operator-guide.pdf) |
| [System Guide](system-guide.md) | Follow a transformation through the shared mapper | [PDF](system-guide.pdf) |

[Mapping fields, button lookup and room summary](reference/mapping.md#banner) · [Browser edit](../ui/README.md#change-one-output) · [Drafts and rollback](reference/README.md#management-api)

Choose the example that fits your input. [Button](examples/mapping.json) looks up exact text and [Thermometer](examples/raw.json) copies an arbitrary value. [Summary](examples/summary.json) reads two JSON fields and [Threshold](examples/alerts.json) can produce two results. For the [workshop](examples/workshop.json), load the mapping as configuration and send the [machine report](examples/machine.json) as data.

## Figures

- [One report across two topic names](figures/quickstart.svg)
- [From a filter to an output](figures/user-guide.svg)
- [A controlled rule change](figures/operator-guide.svg)
- [Transformation responsibilities](figures/system-guide.svg)
- [Two editors share a named draft](figures/revision.svg)
- [From vendor keys to a stable topic](figures/translation.svg)
