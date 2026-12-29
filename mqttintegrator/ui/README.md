<!-- snodec:begin page-header -->
<a id="banner"></a><a id="page-overview"></a>
<p><picture><source media="(max-width: 640px)" srcset="../../docs/media/nav/banner-mqttintegrator-compact.svg"><img src="../../docs/media/nav/banner-mqttintegrator.svg" alt="MQTTSuite — MQTTIntegrator" width="100%"></picture></p>
<p><a href="../README.md#banner" title="Up to MQTTIntegrator"><picture><source media="(prefers-color-scheme: dark)" srcset="../../docs/media/nav/up-mqttintegrator-dark.svg"><img src="../../docs/media/nav/up-mqttintegrator-light.svg" alt="Up to MQTTIntegrator" title="Up to MQTTIntegrator" width="160" height="28"></picture></a><a href="https://github.com/VolkerChristian#banner" title="Volker Christian account"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../docs/media/nav/account-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../docs/media/nav/account-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../docs/media/nav/account-dark.svg"><img align="right" src="../../docs/media/nav/account-light.svg" alt="Volker Christian account" title="Volker Christian account"></picture></a><a href="https://github.com/SNodeC#banner" title="SNode.C organization"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../docs/media/nav/organization-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../docs/media/nav/organization-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../docs/media/nav/organization-dark.svg"><img align="right" src="../../docs/media/nav/organization-light.svg" alt="SNode.C organization" title="SNode.C organization"></picture></a><a href="../../README.md#banner" title="MQTTSuite repository"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../docs/media/nav/repository-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../docs/media/nav/repository-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../docs/media/nav/repository-dark.svg"><img align="right" src="../../docs/media/nav/repository-light.svg" alt="MQTTSuite repository" title="MQTTSuite repository"></picture></a><br clear="all"></p>
<!-- snodec:end page-header -->

# MQTTIntegrator mapping editor

Mara wants to send the next roof report to a test display. Can she prepare the change while the greenhouse still receives its readings? Start the [private editor exercise](../docs/operator-guide.md#1-protect-the-administration-port) with its copy of the greenhouse mapping. On that computer, open [the editor](http://127.0.0.1:18085/ui/index.html) and enter `admin` for both fields at the sign-in prompt. Use this example only on a private host.

## Change one output

On a large screen use the tree at the left. On a small screen choose **Topic tree** in the toolbar first. Under **Topics**, expand `vendor` with the arrow beside it and select `roof`. Find **Mapped Topic** in the JSON rule. The input is still `vendor/roof`. The field you are editing tells the translator where to publish the result.

Replace `greenhouse/measurements` with `audit/roof` and choose **Save changes** (the disk icon on a phone). The notice **Changes saved.** refers to your work in the browser. Open [the active configuration](http://127.0.0.1:18085/config) in a second tab and search for `mapped_topic`. It should still say `greenhouse/measurements`. Keep the editor tab open.

Choose **Upload to server** in the toolbar. This opens **Review mapping changes**. Inspect the whole comparison, including connection defaults, metadata and every output. The editor can expand defaults or use an array for a single rule. A mixed subscription exposes one kind, in the order static, value and JSON. Other kinds stay in the document. Changing kind or disabling that subscription is locked. Use a named API draft for other kinds or if the editor refuses unsupported data.

Choose **Deploy reviewed changes** only after you have checked the comparison. The editor creates a separate named draft, checks its base revision, replaces and validates that draft, then asks to deploy exactly that revision. If another writer intervenes, inspect the active rules and the draft list before trying again. Reopen the editor and reapply reviewed changes to the fresh version. The browser does not deploy an existing API draft called `trial`.

Look for **Active revision** and **Saved to file**. **Memory only** means a restart will lose the change. A hot edit of the destination should report zero subscription requests. If reconnection is requested, wait for the MQTT connection and grant before testing. Refresh the configuration tab and find `audit/roof`.

Follow [Deploy and measure](../docs/operator-guide.md#3-deploy-and-measure) from the terminal 4 subscriber onwards. Watch for the five numbers on the new topic. To reverse this one change, return to `roof` and change **Mapped Topic** back. Save, upload, review, deploy and test again. A manual edit reverses only the field you changed. Use the [history and rollback requests](../docs/operator-guide.md#4-recover-a-known-state) to restore several changes together. Those operations are available through the API.

## Build the editor

Use Node.js 22 (22.12 or newer) or Node.js 24, with npm. From this directory, run `npm ci` and `npm run build` to replace `../html/`. Commit source changes, the lockfile, and generated HTML together. Ordinary C++ builds and cross builds install the checked-in HTML without requiring Node or npm.

After `npm ci`, return to the repository root and run [the editor checks](../../tests/routing_editor.sh) with `bash tests/routing_editor.sh`. They import and export all five teaching configurations and exercise a mixed subscription with a destination edit. A loss of outputs or metadata fails the test.

After configuring MQTTSuite with CMake, `cmake --build <build-directory> --target mqttintegrator-ui` performs the same clean dependency installation and production build. Reconfigure CMake after regeneration so IDE asset lists reflect the new files.

The runtime option is `integrator --html-dir <directory>`, validated as an existing directory. Run `mqttintegrator integrator --help` to see the installed default. CMake installs the complete HTML tree in the corresponding application component. Custom directories must contain the production build, including its assets.

The admin entry point is `/ui/index.html`. Production API calls use the same origin as the interface. Angular navigation uses URL fragments so refreshes do not require server-side route fallback. Authentication remains HTTP Basic authentication on the existing admin router. For development, `npm start` uses the `/api` proxy to the integrator on port 8085.
