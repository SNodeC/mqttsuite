<!-- snodec:begin page-header -->
<a id="banner"></a><a id="page-overview"></a>
<p><picture><source media="(max-width: 640px)" srcset="../../docs/media/nav/banner-mqttbroker-compact.svg"><img src="../../docs/media/nav/banner-mqttbroker.svg" alt="MQTTSuite — MQTTBroker" width="100%"></picture></p>
<p><a href="../README.md#banner" title="Up to MQTTBroker"><picture><source media="(prefers-color-scheme: dark)" srcset="../../docs/media/nav/up-mqttbroker-dark.svg"><img src="../../docs/media/nav/up-mqttbroker-light.svg" alt="Up to MQTTBroker" title="Up to MQTTBroker" width="160" height="28"></picture></a><a href="https://github.com/VolkerChristian#banner" title="Volker Christian account"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../docs/media/nav/account-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../docs/media/nav/account-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../docs/media/nav/account-dark.svg"><img align="right" src="../../docs/media/nav/account-light.svg" alt="Volker Christian account" title="Volker Christian account"></picture></a><a href="https://github.com/SNodeC#banner" title="SNode.C organization"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../docs/media/nav/organization-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../docs/media/nav/organization-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../docs/media/nav/organization-dark.svg"><img align="right" src="../../docs/media/nav/organization-light.svg" alt="SNode.C organization" title="SNode.C organization"></picture></a><a href="../../README.md#banner" title="MQTTSuite repository"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../docs/media/nav/repository-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../docs/media/nav/repository-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../docs/media/nav/repository-dark.svg"><img align="right" src="../../docs/media/nav/repository-light.svg" alt="MQTTSuite repository" title="MQTTSuite repository"></picture></a><br clear="all"></p>
<!-- snodec:end page-header -->

# MQTTBroker documentation

[Application and installation](../README.md#banner) · [Examples](examples/) · [Settings and interfaces](reference/README.md#banner) · [Rebuild the editions](../../docs/guides/development.md#rebuild-the-reading-editions)

MQTTBroker routes messages and can keep the latest value for a new subscriber. With three terminals you can leave the broker running and use the other two to compare late and live delivery.

For a package installation, select the matching source tag or commit on [MQTTSuite on GitHub](https://github.com/SNodeC/mqttsuite) and choose **Code → Download ZIP**. Extract the entire archive to keep the offline links between guides, examples and PDFs intact. If you compiled the programs, use that checkout. Start each terminal in the directory containing `mqttbroker/` and `mqttcli/`.

| Guide | Task | Edition |
| --- | --- | --- |
| [Quickstart](quickstart.md) | Give a late subscriber a useful answer | [PDF](quickstart.pdf) |
| [User’s Guide](user-guide.md) | Choose topics, delivery and session lifetimes | [PDF](user-guide.pdf) |
| [Operator’s Guide](operator-guide.md) | Operate a private broker and recover its state | [PDF](operator-guide.pdf) |
| [System Guide](system-guide.md) | Trace one MQTT publication through the broker | [PDF](system-guide.pdf) |

## Figures

- [A late reader tests two deliveries](figures/quickstart.svg)
- [Broker state and external history](figures/user-guide.svg)
- [A restart you can verify](figures/operator-guide.svg)
- [From socket to subscriber](figures/system-guide.svg)
- [A retained mode has two delivery paths](figures/snapshot.svg)
- [A reader joins an active site](figures/session.svg)

[Dashboard component credits](../ui/src/Attributions.md)
