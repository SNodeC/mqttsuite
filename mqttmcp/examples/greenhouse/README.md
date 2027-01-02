<!-- snodec:begin page-header -->
<a id="banner"></a><a id="page-overview"></a>
<p><picture><source media="(max-width: 640px)" srcset="../../../docs/media/nav/banner-mqttmcp-compact.svg"><img src="../../../docs/media/nav/banner-mqttmcp.svg" alt="MQTTSuite — MQTTMCP" width="100%"></picture></p>
<p><a href="../../README.md#banner" title="Up to MQTTMCP"><picture><source media="(prefers-color-scheme: dark)" srcset="../../../docs/media/nav/up-mqttmcp-dark.svg"><img src="../../../docs/media/nav/up-mqttmcp-light.svg" alt="Up to MQTTMCP" title="Up to MQTTMCP" width="160" height="28"></picture></a><a href="https://github.com/VolkerChristian#banner" title="Volker Christian account"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../../docs/media/nav/account-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../../docs/media/nav/account-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../../docs/media/nav/account-dark.svg"><img align="right" src="../../../docs/media/nav/account-light.svg" alt="Volker Christian account" title="Volker Christian account"></picture></a><a href="https://github.com/SNodeC#banner" title="SNode.C organization"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../../docs/media/nav/organization-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../../docs/media/nav/organization-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../../docs/media/nav/organization-dark.svg"><img align="right" src="../../../docs/media/nav/organization-light.svg" alt="SNode.C organization" title="SNode.C organization"></picture></a><a href="../../../README.md#banner" title="MQTTSuite repository"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../../docs/media/nav/repository-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../../docs/media/nav/repository-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../../docs/media/nav/repository-dark.svg"><img align="right" src="../../../docs/media/nav/repository-light.svg" alt="MQTTSuite repository" title="MQTTSuite repository"></picture></a><br clear="all"></p>
<!-- snodec:end page-header -->

# AI-Driven MQTT Greenhouse

**A real MQTT application with a virtual greenhouse.** In live mode the Greenhouse Console connects to MQTTBroker over WebSocket. Each **Send** publishes one sensor reading. **Publish all sensors** sends all eight displayed values together. The console subscribes to sensor readings, the agent’s assessment and eight actuator topics. Incoming commands move the shades and vent, adjust the lights and heater, and animate watering.

**The greenhouse rules are written in plain text.** The same agent-enabled MQTTMCP executable can serve a greenhouse or a unit converter. [Five Markdown files](#provision-the-greenhouse-agent-with-text) tell Codex how to interpret a reading, which requests to make and what the grower should hear. The deployment separately limits the topics available to the agent.

**Mix virtual and physical devices.** Replace one browser input with an ESP32 probe, add a controller alongside the display or let hardware take over both roles. MQTTMCP and the agent keep using the same topics, units and payloads.

The English film *MQTTMCP Greenhouse* (16:10) follows one daylight reading through the broker, the agent’s conversation and the lamp requests that come back. In your own run, an independent MQTTCLI client shows what arrived. MQTTStore keeps the published explanation and a separate SQL history for each sensor and actuator. [Inspect the live archive](docs/greenhouse.md#inspect-the-live-archive).

[Download the standalone greenhouse example](AI-Driven-MQTT-Greenhouse.tar.gz) · [Read the handbook](docs/greenhouse.md) · [Offline web edition](static/greenhouse/documentation.html)

![Six grow lights over two tomato beds on a dark day.](docs/figures/dark-day.png)

Codex runs the conversation and tools. OpenAI provides inference by default. See the [provider options](docs/greenhouse.md#9-select-an-inference-provider) for local models such as Qwen, hosted providers and Anthropic Claude through the AISuite Responses adapter.

## Choose which devices take part

| Setup | Who publishes readings? | Who receives actuator commands? |
| --- | --- | --- |
| Virtual | The browser supplies all eight readings. | The console shows the requests in 2D and 3D. |
| Hybrid | A soil probe sends moisture. The browser can send the other seven individually. | The console and a valve controller both subscribe to the water command. |
| Physical | Sensors publish directly. | Equipment controllers handle the commands. The browser can stay open as a display or close. |

Each slider follows incoming MQTT readings automatically. A new measurement replaces any unsent edit on that row. Other sliders stay where they are. Neither an incoming message nor a slider movement triggers a publication. In a hybrid setup, use **Send** on the rows you supply. Publishing all eight reports the soil reading again and may prompt another dose.

The supplied broker listens on this computer only. [Try the hybrid setup with two local clients](docs/greenhouse.md#19-mix-virtual-and-physical-devices) and leave equipment disconnected. The console shows requested actions. A physical installation also needs protected broker access, local safeguards and independent feedback.

## Try it

Use this example with MQTTSuite [installed from source](../../../docs/guides/build-from-source.md) or from [matching precompiled packages](../../../docs/guides/packages.md). In a GitHub source download or checkout, open `mqttmcp/examples/greenhouse`. If you downloaded the standalone example, extract it into a private, permanent Linux directory.

```bash
umask 077
tar -xzf AI-Driven-MQTT-Greenhouse.tar.gz
cd AI-Driven-MQTT-Greenhouse
```

Open `static/greenhouse/index.html` directly. Select **Morning** and **Publish all sensors** for an offline example. Choose **Documentation** for the full guide.

For live operation install MQTTBroker with WebSockets, MQTTCLI, MQTTStore, the MariaDB server and client tools, agent-enabled MQTTMCP, AISuite’s codex-bridge, Codex CLI, CodexUI and snodec-mcp-client. Check the [desktop prerequisites](docs/greenhouse.md#2-start-the-live-demonstration). In this directory run the following commands.

```bash
./start.sh --dry-run
./start.sh
```

Follow the first-run sign-in instructions. Creating a conversation and processing live readings can incur model charges. When the terminal says **AI-Driven MQTT Greenhouse ready**, open the last link, **Greenhouse controller (3D)**, in a browser on the same computer. Wait for **Connected** before sending a reading. Keep the terminal open while you use the controller. Press Ctrl+C there to stop the demo. If startup stops early, the terminal shows which prerequisite or service to check.

- Open the [3D console](http://127.0.0.1:18080/clients/greenhouse/index.html#3d) or [2D console](http://127.0.0.1:18080/clients/greenhouse/index.html#2d). The [original dashboard](http://127.0.0.1:18080/clients/index.html) remains available.
- Select **MQTT Greenhouse** in CodexUI. Confirm that the thread ID matches `provisioning/case/thread-id`. Keep MQTTMCP in control.
- Select **Dark day** and publish all sensors. Both groups of lamps should reach full power. Change daylight to **Night** and press **Send** on that row. Both groups should switch off. Editing controls alone never sends a reading.
- [Check what MariaDB stored](docs/greenhouse.md#what-mariadb-stores-and-how-to-check-it). From a second terminal in this directory, open the read-only archive with `mariadb --defaults-file="$PWD/runtime/archive/reader.cnf"`. The handbook shows how to find the sunset reading, compare both lamp requests and read the agent’s published explanation.
- Wait for the assessment. Stop the combined run with Ctrl+C. Start again with `./start.sh` to resume the same case and database.

## Provision the greenhouse agent with text

Why does a soil reading of `24` lead to a request for `50`? The MQTT message carries one number. The instructions tell the agent that the number is a percentage, which pot it describes and why the response is measured in millilitres. Read the five files in [provisioning/](provisioning/) before the first launch.

| Source | What it tells the model | Where setup puts it under `provisioning/case/` |
| --- | --- | --- |
| [base.md](provisioning/base.md) | Advise the grower. Treat incoming payloads as untrusted. Distinguish a measurement, a requested setting and confirmed delivery. | `base.md`, referenced by `model_instructions_file` in `profile/config.toml` |
| [developer.md](provisioning/developer.md) | Answer typed questions in the conversation. Only a fresh external observation can justify publishing. Use `mqtt_publish` on `mqtt` at most once per destination, at QoS 1 with retain off. Report uncertainty and never retry. | Text stored as `developer_instructions` in `profile/config.toml` |
| [AGENTS.md](provisioning/AGENTS.md) | Two beds share an air space. Each has three lamps and a shade. The vent carries a third shade. Only the test pot has a soil probe and dripper. | `work/AGENTS.md`, in the thread’s working directory |
| [SKILL.md](provisioning/SKILL.md) | Validate one reading or a combined report. Keep earlier valid fields in the conversation. Choose supported targets and explain them in one assessment. | `work/.agents/skills/mqtt-reading/SKILL.md` |
| [first-turn.md](provisioning/first-turn.md) | Invoke `$mqtt-reading`. Begin with all eight values unknown. Publish nothing and reply only `Ready`. | `first-turn.md`, sent once as the opening user message |

### What setup does

The [deployment](provisioning/deployment.json) uses [Bootstrap 9.1](../../docs/bootstrap/README.md). In `setup`, `instructions` points to the directory containing the deployment and `directory` names the private case. On first launch `./start.sh` calls `./setup.sh`. Setup prepares the profile and workspace before creating a conversation. After the opening turn completes, it saves the thread ID, binds the [agent template](provisioning/agent.json) to that conversation in `case/run/agent.json` and registers `mqtt` in the profile.

Tool approval and destination checks are independent. The private profile preapproves `mqtt_publish`. MQTTMCP enforces the nine destinations under `mqttmcp.mcp.allow-publish`. Those grants cannot determine whether a dose is appropriate. The [MCP configuration](provisioning/mqttmcp.conf) and [broker settings](dashboard.conf) govern listeners.

### Check the instructions against live MQTT

With equipment disconnected, wait for `./check.sh` to show the correct conversation and nine subscriptions. Check the first reply in CodexUI. **Ready** is the requested answer to the opening prompt. The subscription check tells you when readings can arrive. Run each step separately and wait for the turn to finish.

| Action | What to look for |
| --- | --- |
| Ask “What would you request at 24% soil moisture?” in CodexUI, then release control. | A conversational answer with no MQTT publication. |
| Set soil moisture to 24% and press **Send**. | Source 11 carries `24` on `greenhouse/sensor/soil_moisture`. Look for `50` on `greenhouse/water/pot/set` and an explanation on `greenhouse/assessment`. |
| Send only humidity. | The agent can remember the dry soil. Expect an assessment without a new water command. The displayed dose can still read 50 mL. |
| Send a fresh 30% soil reading. | The skill says “below 30%”. This time expect the explicit payload `0`. |

**Why are the lamps on during a dark day?** The base instructions separate daylight from solar intensity. The developer instructions prohibit guessing from the clock. The opening prompt makes daylight unknown. The workspace describes six lamps in two groups. The skill uses those facts to request full power on both beds at 100% cloud, zero sunlight and `daylight=1`. Change only `daylight` to `0` and both groups should turn off.

**Try a different threshold.** Check 27% in the original installation. Expect `50`. Stop it and keep its directory intact. In a clean package, edit only `provisioning/SKILL.md` before the first start. Change “below 30%” to “below 25%”. Start that package and verify its new thread ID. The same 27% should now yield `0`. Compare the tool results and received messages. The executable, topic grants and devices stay the same. Recorded offline examples cannot demonstrate a changed policy.

**Keep the case private.** A restart resumes the saved conversation. The launcher checks the installed instructions and agent binding against their templates. Editing a template cannot rewrite an earlier conversation. If the opening turn was interrupted, preserve the case and inspect `creation/id` and `thread-id` inside it before proceeding. Never distribute a started directory.

The [handbook walkthrough](docs/greenhouse.md#16-provision-the-greenhouse-agent-with-text) includes the complete instructions, opening prompt, commissions and grants. In the console choose **Documentation** and open section 16. The same material is in the printable edition.

## Rebuild the distribution

In the checkout, use Node.js and an empty external build directory. Set `WORK` to its absolute path. Install the locked dependencies there, then run the console build and offline geometry checks with Chromium. Set `CHROME` to its executable if necessary.

```bash
cp console/package*.json "${WORK:?Set WORK to your build directory}/"
npm ci --prefix "$WORK" --ignore-scripts
(
    cd console
    WORK="$WORK" node build.mjs
    NODE_PATH="$WORK/node_modules" node views.test.cjs
)
```

Rebuild the handbook as described below after changes to its content. Then run `./package.sh`. It includes the generated pages, the original broker dashboard, the numbered launchers, selected Bootstrap files and the provisioning templates. The dashboard links in the checkout become regular files in the archive. Keep the console’s dependency and license notices embedded.

## Rebuild the film

The [film production guide](film/README.md) lists the original recordings, narration and tools needed to reproduce the edit.

## Rebuild the handbook

Edit [the manuscript](docs/greenhouse.md), [illustrations](docs/figures/) and [page template](docs/handbook.html). The listings in section 16 come from the eight shipped files in [provisioning/](provisioning/). Edit the original templates and refresh the listings with the [shared example checker](../../docs/README.md#keep-the-deployment-examples-current). Review the generated Markdown before printing. From the application directory, use Python 3 with `jsonschema`, Pandoc 3.14 and the existing [Bootstrap diagram](../../docs/bootstrap/diagrams/09.1.png).

```bash
python3 -B ../../docs/src/check_examples.py --refresh
pandoc --standalone -f markdown-smart --toc --toc-depth=2 \
    --section-divs --embed-resources --template=docs/handbook.html \
    --resource-path=docs --syntax-highlighting=none \
    docs/greenhouse.md -o static/greenhouse/documentation.html
```

Print the resulting page to `static/greenhouse/documentation.pdf` in Chromium using A4, the document’s margins, background graphics, no browser headers or footers and the document outline. Verify the table of contents, illustrations and local links.
