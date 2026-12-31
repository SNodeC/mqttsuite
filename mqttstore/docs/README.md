<!-- snodec:begin page-header -->
<a id="banner"></a><a id="page-overview"></a>
<p><picture><source media="(max-width: 640px)" srcset="../../docs/media/nav/banner-mqttstore-compact.svg"><img src="../../docs/media/nav/banner-mqttstore.svg" alt="MQTTSuite — MQTTStore" width="100%"></picture></p>
<p><a href="../README.md#banner" title="Up to MQTTStore"><picture><source media="(prefers-color-scheme: dark)" srcset="../../docs/media/nav/up-mqttstore-dark.svg"><img src="../../docs/media/nav/up-mqttstore-light.svg" alt="Up to MQTTStore" title="Up to MQTTStore" width="160" height="28"></picture></a><a href="https://github.com/VolkerChristian#banner" title="Volker Christian account"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../docs/media/nav/account-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../docs/media/nav/account-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../docs/media/nav/account-dark.svg"><img align="right" src="../../docs/media/nav/account-light.svg" alt="Volker Christian account" title="Volker Christian account"></picture></a><a href="https://github.com/SNodeC#banner" title="SNode.C organization"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../docs/media/nav/organization-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../docs/media/nav/organization-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../docs/media/nav/organization-dark.svg"><img align="right" src="../../docs/media/nav/organization-light.svg" alt="SNode.C organization" title="SNode.C organization"></picture></a><a href="../../README.md#banner" title="MQTTSuite repository"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../docs/media/nav/repository-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../docs/media/nav/repository-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../docs/media/nav/repository-dark.svg"><img align="right" src="../../docs/media/nav/repository-light.svg" alt="MQTTSuite repository" title="MQTTSuite repository"></picture></a><br clear="all"></p>
<!-- snodec:end page-header -->

# MQTTStore documentation

[Application and installation](../README.md#banner) · [Examples](examples/) · [Settings and interfaces](reference/README.md#banner) · [Rebuild the editions](../../docs/guides/development.md#rebuild-the-reading-editions)

Begin with the Quickstart if you have a disposable MariaDB instance, permission to create a test schema and user, and the matching MQTTSuite checkout. The writer needs a broker and a publisher. You can run all three applications on a single development host.

If you already recorded a sample, [verify your existing socket and restart](user-guide.md#1-choose-the-subscription). To investigate a missing measurement, [compare the two tables](operator-guide.md#2-detect-loss-and-drift) before restarting anything.

| Guide | Task | Edition |
| --- | --- | --- |
| [Quickstart](quickstart.md) | Record a morning measurement | [PDF](quickstart.pdf) |
| [User’s Guide](user-guide.md) | Turn publications into a time series | [PDF](user-guide.pdf) |
| [Operator’s Guide](operator-guide.md) | Operate and recover a MariaDB archive | [PDF](operator-guide.pdf) |
| [System Guide](system-guide.md) | Follow a publication into SQL | [PDF](system-guide.pdf) |

[Worked temperature example](reference/temperature.md#banner)

## Figures

- [One sample in two tables](figures/quickstart.svg)
- [Choose a useful record](figures/user-guide.svg)
- [Operating an archive](figures/operator-guide.svg)
- [Independent write outcomes](figures/system-guide.svg)
- [An incomplete measurement](figures/constraint.svg)
- [One raw insert is submitted for each delivery](figures/classification.svg)
