<!-- snodec:begin page-header -->
<a id="banner"></a><a id="page-overview"></a>
<p><picture><source media="(max-width: 640px)" srcset="../../docs/media/nav/banner-mqttbridge-compact.svg"><img src="../../docs/media/nav/banner-mqttbridge.svg" alt="MQTTSuite — MQTTBridge" width="100%"></picture></p>
<p><a href="../README.md#banner" title="Up to MQTTBridge"><picture><source media="(prefers-color-scheme: dark)" srcset="../../docs/media/nav/up-mqttbridge-dark.svg"><img src="../../docs/media/nav/up-mqttbridge-light.svg" alt="Up to MQTTBridge" title="Up to MQTTBridge" width="160" height="28"></picture></a><a href="https://github.com/VolkerChristian#banner" title="Volker Christian account"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../docs/media/nav/account-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../docs/media/nav/account-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../docs/media/nav/account-dark.svg"><img align="right" src="../../docs/media/nav/account-light.svg" alt="Volker Christian account" title="Volker Christian account"></picture></a><a href="https://github.com/SNodeC#banner" title="SNode.C organization"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../docs/media/nav/organization-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../docs/media/nav/organization-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../docs/media/nav/organization-dark.svg"><img align="right" src="../../docs/media/nav/organization-light.svg" alt="SNode.C organization" title="SNode.C organization"></picture></a><a href="../../README.md#banner" title="MQTTSuite repository"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../docs/media/nav/repository-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../docs/media/nav/repository-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../docs/media/nav/repository-dark.svg"><img align="right" src="../../docs/media/nav/repository-light.svg" alt="MQTTSuite repository" title="MQTTSuite repository"></picture></a><br clear="all"></p>
<!-- snodec:end page-header -->

# MQTTBridge topology editor

Start the [private administration example](../docs/operator-guide.md) and open the HTTP address on the same host. The server owns the topology. Editing a shared live definition can disconnect clients, so practise with the working copy.

## Trace a direction

Select the greenhouse bridge and identify the site and office brokers by address and client ID. Inspect the subscription at the site, then follow the path to the office. Predict the output on paper by concatenating the three prefixes and the input. Check that the office subscription excludes the result.

Change the bridge prefix from `relay/` to `audit/`, apply the edit and reload. Read the [configuration endpoint](../docs/reference/README.md#banner) to check the stored value. Send a fresh measurement and look for `audit/site/office/greenhouse/measurements` on the second broker. Restore `relay/` and test both directions. If the editor shows an error, fetch the live definition before retrying. Keep this unauthenticated service private.

## Build the editor

Use Node.js 22 (22.12 or newer) or Node.js 24, with npm. From this directory, run `npm ci` and `npm run build` to replace `../html/`. Commit source changes, the lockfile, and generated HTML together. Ordinary C++ builds and cross builds install the checked-in HTML without requiring Node or npm.

After configuring MQTTSuite with CMake, `cmake --build <build-directory> --target mqttbridge-ui` performs the same clean dependency installation and production build. Reconfigure CMake after regeneration so IDE asset lists reflect the new files.

The runtime option is `bridge --html-dir <directory>`, validated as an existing directory. Its default is `<install-prefix>/var/www/mqttsuite/mqttbridge`. CMake installs the complete HTML tree in the corresponding application component. Custom directories must contain the production build, including its assets.

The interface is served at `/config/index.html`; its API and event stream remain at `/api/bridge/*`. The broker client dashboard is independent of these sources.
