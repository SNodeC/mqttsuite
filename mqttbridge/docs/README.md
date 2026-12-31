<!-- snodec:begin page-header -->
<a id="banner"></a><a id="page-overview"></a>
<p><picture><source media="(max-width: 640px)" srcset="../../docs/media/nav/banner-mqttbridge-compact.svg"><img src="../../docs/media/nav/banner-mqttbridge.svg" alt="MQTTSuite — MQTTBridge" width="100%"></picture></p>
<p><a href="../README.md#banner" title="Up to MQTTBridge"><picture><source media="(prefers-color-scheme: dark)" srcset="../../docs/media/nav/up-mqttbridge-dark.svg"><img src="../../docs/media/nav/up-mqttbridge-light.svg" alt="Up to MQTTBridge" title="Up to MQTTBridge" width="160" height="28"></picture></a><a href="https://github.com/VolkerChristian#banner" title="Volker Christian account"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../docs/media/nav/account-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../docs/media/nav/account-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../docs/media/nav/account-dark.svg"><img align="right" src="../../docs/media/nav/account-light.svg" alt="Volker Christian account" title="Volker Christian account"></picture></a><a href="https://github.com/SNodeC#banner" title="SNode.C organization"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../docs/media/nav/organization-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../docs/media/nav/organization-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../docs/media/nav/organization-dark.svg"><img align="right" src="../../docs/media/nav/organization-light.svg" alt="SNode.C organization" title="SNode.C organization"></picture></a><a href="../../README.md#banner" title="MQTTSuite repository"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../docs/media/nav/repository-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../docs/media/nav/repository-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../docs/media/nav/repository-dark.svg"><img align="right" src="../../docs/media/nav/repository-light.svg" alt="MQTTSuite repository" title="MQTTSuite repository"></picture></a><br clear="all"></p>
<!-- snodec:end page-header -->

# MQTTBridge documentation

[Application and installation](../README.md#banner) · [Examples](examples/) · [Settings and interfaces](reference/README.md#banner) · [Rebuild the editions](../../docs/guides/development.md#rebuild-the-reading-editions)

MQTTBridge forwards selected traffic between brokers. Start with the workshop and office definitions to see how subscriptions determine direction and prefixes identify the route.

For installed binaries select the matching tag or revision in the [MQTTSuite repository](https://github.com/SNodeC/mqttsuite) and choose **Code → Download ZIP**. Extract the archive and run each terminal from the folder containing `mqttbroker` and `mqttbridge`. For a source build use that checkout.

| Guide | Task | Edition |
| --- | --- | --- |
| [Quickstart](quickstart.md) | Carry a report to the office and send a reply | [PDF](quickstart.pdf) |
| [User’s Guide](user-guide.md) | Design topic routes across installations | [PDF](user-guide.pdf) |
| [Operator’s Guide](operator-guide.md) | Maintain a live topology | [PDF](operator-guide.pdf) |
| [System Guide](system-guide.md) | Trace membership and fan-out | [PDF](system-guide.pdf) |

[Build a route and configure TLS](reference/topology.md#banner) · [Machine measurements and shift reports](examples/workshop.json) · [Telemetry and commands](examples/bridge.json) · [Topology editor](../ui/README.md#banner)

## Figures

- Compare both output names on [desktop](figures/bridge-topics.svg) or [mobile](figures/bridge-topics-mobile.svg).
- [Two independent routes](figures/quickstart.svg)
- [Build a destination name](figures/user-guide.svg)
- [Change a live route](figures/operator-guide.svg)
- [Which peers receive a publication?](figures/system-guide.svg)
- [Losing one destination](figures/reconnect.svg)
- [One logical bridge, two distinct inputs](figures/directions.svg)
