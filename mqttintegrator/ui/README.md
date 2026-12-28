<!-- snodec:begin page-header -->
<a id="banner"></a><a id="page-overview"></a>
<p><picture><source media="(max-width: 640px)" srcset="../../docs/media/nav/banner-mqttintegrator-compact.svg"><img src="../../docs/media/nav/banner-mqttintegrator.svg" alt="MQTTSuite — MQTTIntegrator" width="100%"></picture></p>
<p><a href="../README.md#banner" title="Up to MQTTIntegrator"><picture><source media="(prefers-color-scheme: dark)" srcset="../../docs/media/nav/up-mqttintegrator-dark.svg"><img src="../../docs/media/nav/up-mqttintegrator-light.svg" alt="Up to MQTTIntegrator" title="Up to MQTTIntegrator" width="160" height="28"></picture></a><a href="https://github.com/VolkerChristian#banner" title="Volker Christian account"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../docs/media/nav/account-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../docs/media/nav/account-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../docs/media/nav/account-dark.svg"><img align="right" src="../../docs/media/nav/account-light.svg" alt="Volker Christian account" title="Volker Christian account"></picture></a><a href="https://github.com/SNodeC#banner" title="SNode.C organization"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../docs/media/nav/organization-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../docs/media/nav/organization-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../docs/media/nav/organization-dark.svg"><img align="right" src="../../docs/media/nav/organization-light.svg" alt="SNode.C organization" title="SNode.C organization"></picture></a><a href="../../README.md#banner" title="MQTTSuite repository"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../docs/media/nav/repository-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../docs/media/nav/repository-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../docs/media/nav/repository-dark.svg"><img align="right" src="../../docs/media/nav/repository-light.svg" alt="MQTTSuite repository" title="MQTTSuite repository"></picture></a><br clear="all"></p>
<!-- snodec:end page-header -->

# MQTTIntegrator mapping editor

Use the [private editor exercise](../docs/operator-guide.md) to start the management listener with a writable copy. Open the HTTP address on the same host and authenticate. A browser session and an MQTT connection have different lifetimes.

## Change one output

Open a draft of the active mapping. Follow `vendor` to `roof` and inspect the JSON subscription. Keep the input filter fixed, change the mapped topic to `audit/roof` and validate. Preview the [sample payload](../docs/examples/roof.json) against the rule and compare the extracted keys with the [mapping reference](../docs/reference/mapping.md#banner).

Deploy only after checking that no other client needs the original output. Subscribe to `audit/#` and publish a fresh sample. A successful validation checks the configuration, while the subscriber verifies routing and rendering. Reload after a conflict and reconcile the edits against the active draft revision. Use the configuration history to restore the saved mapping and check delivery again.

## Build the editor

Use Node.js 22 (22.12 or newer) or Node.js 24, with npm. From this directory, run `npm ci` and `npm run build` to replace `../html/`. Commit source changes, the lockfile, and generated HTML together. Ordinary C++ builds and cross builds install the checked-in HTML without requiring Node or npm.

After configuring MQTTSuite with CMake, `cmake --build <build-directory> --target mqttintegrator-ui` performs the same clean dependency installation and production build. Reconfigure CMake after regeneration so IDE asset lists reflect the new files.

The runtime option is `integrator --html-dir <directory>`, validated as an existing directory. Its default is `<install-prefix>/var/www/mqttsuite/mqttintegrator`. CMake installs the complete HTML tree in the corresponding application component. Custom directories must contain the production build, including its assets.

The admin entry point is `/ui/index.html`. Production API calls use the same origin as the interface; Angular navigation uses URL fragments so refreshes do not require server-side route fallback. Authentication remains HTTP Basic authentication on the existing admin router. For development, `npm start` uses the `/api` proxy to the integrator on port 8085.
