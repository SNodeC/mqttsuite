<!-- snodec:begin page-header -->
<a id="banner"></a><a id="page-overview"></a>
<p><picture><source media="(max-width: 640px)" srcset="../../docs/media/nav/banner-mqttintegrator-compact.svg"><img src="../../docs/media/nav/banner-mqttintegrator.svg" alt="MQTTSuite — MQTTIntegrator" width="100%"></picture></p>
<p><a href="../README.md#banner" title="Up to MQTTIntegrator"><picture><source media="(prefers-color-scheme: dark)" srcset="../../docs/media/nav/up-mqttintegrator-dark.svg"><img src="../../docs/media/nav/up-mqttintegrator-light.svg" alt="Up to MQTTIntegrator" title="Up to MQTTIntegrator" width="160" height="28"></picture></a><a href="https://github.com/VolkerChristian#banner" title="Volker Christian account"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../docs/media/nav/account-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../docs/media/nav/account-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../docs/media/nav/account-dark.svg"><img align="right" src="../../docs/media/nav/account-light.svg" alt="Volker Christian account" title="Volker Christian account"></picture></a><a href="https://github.com/SNodeC#banner" title="SNode.C organization"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../docs/media/nav/organization-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../docs/media/nav/organization-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../docs/media/nav/organization-dark.svg"><img align="right" src="../../docs/media/nav/organization-light.svg" alt="SNode.C organization" title="SNode.C organization"></picture></a><a href="../../README.md#banner" title="MQTTSuite repository"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../docs/media/nav/repository-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../docs/media/nav/repository-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../docs/media/nav/repository-dark.svg"><img align="right" src="../../docs/media/nav/repository-light.svg" alt="MQTTSuite repository" title="MQTTSuite repository"></picture></a><br clear="all"></p>
<!-- snodec:end page-header -->

# MQTTIntegrator mapping editor

Mara wants to send the next roof report to a test display. Can she prepare the change while the greenhouse still receives its readings? Start the [private editor exercise](../docs/operator-guide.md#1-protect-the-administration-port) with its copy of the greenhouse mapping. On that computer, open [the editor](http://127.0.0.1:18085/ui/index.html) and enter `admin` for both fields at the sign-in prompt. Use this example only on a private host.

## Change one output

In the toolbar choose **Topic tree**. Under **Topics**, expand `vendor` with the arrow beside it and select `roof`. Find **Mapped Topic** in the JSON rule. The input is still `vendor/roof`. The field you are editing tells the translator where to publish the result.

Replace `greenhouse/measurements` with `audit/roof` and choose **Save changes**. The notice **Changes saved.** refers to your work in the browser. Open [the active configuration](http://127.0.0.1:18085/config) in a second tab and search for `mapped_topic`. It should still say `greenhouse/measurements`. Keep the editor tab open.

When the test installation is ready, choose **Upload to server** in the toolbar. This action writes the default draft, requests validation and proceeds to deployment on success. Look for **Deployed successfully**. Refresh the configuration tab and find `audit/roof`. If a step fails, read the reported stage and check the active document before trying again.

Follow [Deploy and measure](../docs/operator-guide.md#3-deploy-and-measure) from the MQTT check onwards. Watch for the five numbers on the new topic. To return to the original destination, change **Mapped Topic** back, save, upload and send another sample.

For a separate review before deployment, use [a named draft](../docs/operator-guide.md#2-inspect-without-changing-traffic) on a fresh copy. The toolbar works with the default draft. Uploading from the editor will not deploy a draft called `trial`.

## Build the editor

Use Node.js 22 (22.12 or newer) or Node.js 24, with npm. From this directory, run `npm ci` and `npm run build` to replace `../html/`. Commit source changes, the lockfile, and generated HTML together. Ordinary C++ builds and cross builds install the checked-in HTML without requiring Node or npm.

After configuring MQTTSuite with CMake, `cmake --build <build-directory> --target mqttintegrator-ui` performs the same clean dependency installation and production build. Reconfigure CMake after regeneration so IDE asset lists reflect the new files.

The runtime option is `integrator --html-dir <directory>`, validated as an existing directory. Its default is `<install-prefix>/var/www/mqttsuite/mqttintegrator`. CMake installs the complete HTML tree in the corresponding application component. Custom directories must contain the production build, including its assets.

The admin entry point is `/ui/index.html`. Production API calls use the same origin as the interface; Angular navigation uses URL fragments so refreshes do not require server-side route fallback. Authentication remains HTTP Basic authentication on the existing admin router. For development, `npm start` uses the `/api` proxy to the integrator on port 8085.
