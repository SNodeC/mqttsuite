# AI-Driven MQTT Greenhouse

**A real MQTT application with a virtual greenhouse.** In live mode the Greenhouse Console connects to MQTTBroker over WebSocket. Each **Send** publishes one sensor reading. **Publish all sensors** sends all eight displayed values together. The console subscribes to sensor readings, the agent’s assessment and eight actuator topics. Incoming commands move the shades and vent, adjust the lights and heater, and animate watering.

**Mix virtual and physical devices.** Replace one browser input with an ESP32 probe, add a controller alongside the display or let hardware take over both roles. MQTTMCP and the agent keep using the same topics, units and payloads.

[Download the application](AI-Driven-MQTT-Greenhouse.tar.gz) · [Read the handbook](docs/greenhouse.md) · [Offline web edition](static/greenhouse/documentation.html) · [PDF](static/greenhouse/documentation.pdf)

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

Extract the archive into a private, permanent Linux directory. Keep an existing installation separate.

```bash
umask 077
tar -xzf AI-Driven-MQTT-Greenhouse.tar.gz
cd AI-Driven-MQTT-Greenhouse
```

Open `static/greenhouse/index.html` directly. Select **Morning** and **Publish all sensors** for an offline example. Choose **Documentation** for the full guide.

For live operation install MQTTBroker with WebSockets, agent-enabled MQTTMCP, AISuite’s codex-bridge, Codex CLI, CodexUI and snodec-mcp-client. Check the [desktop prerequisites](docs/greenhouse.md#2-start-the-live-demonstration). In this directory run the following commands.

```bash
./start.sh --dry-run
./start.sh
```

Follow the first-run login instructions. Creating a conversation and processing live readings can incur model charges. The launch terminal reports readiness once the broker, agent and subscriptions are available.

- Open the [3D console](http://127.0.0.1:18080/clients/greenhouse/index.html#3d) or [2D console](http://127.0.0.1:18080/clients/greenhouse/index.html#2d). The [original dashboard](http://127.0.0.1:18080/clients/index.html) remains available.
- Select **MQTT Greenhouse** in CodexUI. Confirm that the thread ID matches `provisioning/case/thread-id`. Keep MQTTMCP in control.
- Select **Dark day** and publish all sensors. Both groups of lamps should reach full power. Change daylight to **Night** and press **Send** on that row. Both groups should switch off. Editing controls alone never sends a reading.
- Wait for the assessment. Stop the combined run with Ctrl+C. Start again with `./start.sh` to resume the same case.

## Where the application lives

The [deployment](provisioning/deployment.json) uses the process arrangement from [Bootstrap 9.1](../../docs/bootstrap/README.md). The [commission template](provisioning/agent.json) selects inputs. The [skill](provisioning/SKILL.md) describes the device policy. The gateway checks publication grants independently. No greenhouse-specific binary is required.

Keep `provisioning/case` and `runtime` private. Never distribute a started directory. A fresh copy of the application should have neither a profile nor a saved conversation.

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

## Rebuild the handbook

Edit [the manuscript](docs/greenhouse.md), [illustrations](docs/figures/) and [page template](docs/handbook.html). From the application directory, use Pandoc 3.14 and the existing [Bootstrap diagram](../../docs/bootstrap/diagrams/09.1.png).

```bash
pandoc --standalone -f markdown-smart --toc --toc-depth=2 \
    --section-divs --embed-resources --template=docs/handbook.html \
    --resource-path=docs --syntax-highlighting=none \
    docs/greenhouse.md -o static/greenhouse/documentation.html
```

Print the resulting page to `static/greenhouse/documentation.pdf` in Chromium using A4, the document’s margins, background graphics, no browser headers or footers and the document outline. Verify the table of contents, illustrations and local links.
