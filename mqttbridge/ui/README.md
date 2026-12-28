<!-- snodec:begin page-header -->
<a id="banner"></a><a id="page-overview"></a>
<p><picture><source media="(max-width: 640px)" srcset="../../docs/media/nav/banner-mqttbridge-compact.svg"><img src="../../docs/media/nav/banner-mqttbridge.svg" alt="MQTTSuite — MQTTBridge" width="100%"></picture></p>
<p><a href="../README.md#banner" title="Up to MQTTBridge"><picture><source media="(prefers-color-scheme: dark)" srcset="../../docs/media/nav/up-mqttbridge-dark.svg"><img src="../../docs/media/nav/up-mqttbridge-light.svg" alt="Up to MQTTBridge" title="Up to MQTTBridge" width="160" height="28"></picture></a><a href="https://github.com/VolkerChristian#banner" title="Volker Christian account"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../docs/media/nav/account-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../docs/media/nav/account-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../docs/media/nav/account-dark.svg"><img align="right" src="../../docs/media/nav/account-light.svg" alt="Volker Christian account" title="Volker Christian account"></picture></a><a href="https://github.com/SNodeC#banner" title="SNode.C organization"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../docs/media/nav/organization-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../docs/media/nav/organization-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../docs/media/nav/organization-dark.svg"><img align="right" src="../../docs/media/nav/organization-light.svg" alt="SNode.C organization" title="SNode.C organization"></picture></a><a href="../../README.md#banner" title="MQTTSuite repository"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../docs/media/nav/repository-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../docs/media/nav/repository-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../docs/media/nav/repository-dark.svg"><img align="right" src="../../docs/media/nav/repository-light.svg" alt="MQTTSuite repository" title="MQTTSuite repository"></picture></a><br clear="all"></p>
<!-- snodec:end page-header -->

# MQTTBridge topology editor

Mara wants to hear from the office when a shift report is ready. Does that subscription belong on the office side or the greenhouse side? Use the [private administration example](../docs/operator-guide.md#1-establish-a-maintenance-window) to start both brokers and a bridge with a writable copy of the definition. Then open [MQTT Bridge Configuration](http://127.0.0.1:18081/config/index.html) on the same computer.

Work on the copy. The page can save changes as soon as you leave a field. An edit can interrupt both connections, even when you change only one subscription.

## Trace a direction

Under **Bridges**, find `garden`. Expand **Broker 1** and **Broker 2**. The first connects to port 18883 at the greenhouse and the second to 18884 at the office. Scroll to **Topics** in each panel. The greenhouse supplies `greenhouse/measurements`. The shift report originates at the office, so that is where the bridge subscribes to `reports/#`.

Try admitting just the shift reports. In **Broker 2**, replace `reports/#` with `reports/shift` and press Tab. Open [the active configuration](http://127.0.0.1:18081/api/bridge/config) in a second tab. Search for `reports/shift` and wait for both connections to return. If the editor reports a save error, read the active value before trying again.

Follow [Return a shift report](../docs/quickstart.md#3-return-a-shift-report). The message `checked` should still arrive at the greenhouse. Repeat the publication with `--topic reports/stock`. The reader should stay quiet. Restore `reports/#` in the office panel, press Tab and wait for reconnection. Send the stock report again. Now you should see `relay/office/site/reports/stock`.

Changing a subscription decides which messages cross. To change the name at the destination, follow the [prefix exercise](../docs/operator-guide.md#2-apply-one-change) in the Operator’s Guide. It uses the configuration API. Reload the editor after a change made outside the browser.

## Build the editor

Use Node.js 22 (22.12 or newer) or Node.js 24, with npm. From this directory, run `npm ci` and `npm run build` to replace `../html/`. Commit source changes, the lockfile, and generated HTML together. Ordinary C++ builds and cross builds install the checked-in HTML without requiring Node or npm.

After configuring MQTTSuite with CMake, `cmake --build <build-directory> --target mqttbridge-ui` performs the same clean dependency installation and production build. Reconfigure CMake after regeneration so IDE asset lists reflect the new files.

The runtime option is `bridge --html-dir <directory>`, validated as an existing directory. Its default is `<install-prefix>/var/www/mqttsuite/mqttbridge`. CMake installs the complete HTML tree in the corresponding application component. Custom directories must contain the production build, including its assets.

The interface is served at `/config/index.html`; its API and event stream remain at `/api/bridge/*`. The broker client dashboard is independent of these sources.
