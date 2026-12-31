# MQTTMCP — Quickstart Guide

*A day in the tomato greenhouse*

[Guide collection](README.md) · [Install MQTTMCP](../README.md#installation) · [Examples](../examples/greenhouse/README.md) · [Next · User’s Guide](user-guide.md)

Copyright © 2026 Volker Christian · [me@vchrist.at](mailto:me@vchrist.at)

Mara sees a request for water even though the air is humid. Follow the reading from the soil probe to the agent and back to the dripper. Then change just one measurement and watch what happens.

**The live console is an MQTT client.** The browser publishes sensor readings to MQTTBroker over WebSocket. It subscribes to actuator commands and the agent’s assessment. An ESP32 can take over one sensor topic. A device controller can subscribe alongside the browser. The agent uses the same topics whether the devices are virtual, physical or a mix of both.

Try the controls offline first. The live exercise uses a private desktop and a configured inference provider. Model turns can incur charges. Keep equipment disconnected during this exercise.

## 1. A morning among the tomatoes

A building casts a long shadow across the west bed. The plants on the east side receive much more light. Air temperature alone cannot tell Mara which side needs protection.

![The soil probe measures water in one pot. The air sensors describe the whole room.](figures/greenhouse-climate.svg)

Two roof shades, a separate vent shade and a hinged vent control light and air. Each bed has three grow lights that share one power setting. An infrared heater serves both beds. The dripper serves only the test pot.

Open `static/greenhouse/index.html` from the extracted [application archive](../examples/greenhouse/AI-Driven-MQTT-Greenhouse.tar.gz) in a browser. Check for **Offline preview**. Choose **Morning** in Presets and publish all sensors. The reply is an example stored in the page. In the offline check the page showed **Example · Morning** and **50 mL**. If it says **Offline preview** after you intended to connect, check that you opened the broker’s HTTP page instead of the extracted file. A changed custom value needs the live agent.

## 2. Keep the greenhouse running

![MQTTMCP starts the bridge. The bridge starts the app-server, and CodexUI joins the same conversation.](figures/local-deployment.svg)

MQTTBroker serves the console and carries MQTT messages. MQTTMCP sends observations to a saved conversation via AISuite’s codex-bridge. Codex manages the conversation, invokes tools and sends inference requests to the configured model. OpenAI is the default. The [handbook](../examples/greenhouse/docs/greenhouse.md) describes other providers, including local models and Claude via AISuite.

The **commission** selects eligible messages and the action to take. A **binding** identifies the saved conversation. A subscription **grant** is the broker’s permission to receive matching publications. A **turn** is one request to the model and the work it prompts. Receiving a grant alone cannot establish that a turn ran.

MQTTMCP owns the bridge in both modes. Who stops the run when you close CodexUI?

| Start mode | What stops |
| --- | --- |
| `start.sh` supervises the group | Closing CodexUI stops this run, including the broker and gateway. |
| Separate launchers in chapter 8 | Only the monitor closes. Stop the gateway and broker in their terminals. |

## 3. Prepare the desktop

Extract the application archive into a private, short, permanent Linux directory. Alternatively use `mqttmcp/examples/greenhouse` in the checkout. Start a terminal there. Use the archive from your checkout or the exact source edition in the PDF footer. The application uses the installed MQTTBroker with HTTP and WebSocket support, MQTTMCP built with `MQTTMCP_AGENT=ON`, AISuite, Codex CLI, CodexUI and the SNode.C MCP client.

### Check the programs and private directory

```bash
for command in mqttbroker mqttcli mqttmcp codex-bridge codex codex-ui \
    snodec-mcp-client bash jq openssl python3 curl ss \
    flock setsid pgrep pkill timeout; do
    command -v "$command" || printf 'Missing %s\n' "$command"
done
mqttmcp --config-file /dev/null mcp --help
./start.sh --dry-run
```

Stop before sign-in if any program is missing. MQTTCLI is the independent observer. Check that the selected MQTTMCP offers `--agent-config` and `--agent-token-file`. The private socket pathname ending in `provisioning/case/run/bridge.sock` must fit in 107 bytes. Use Bash, Python 3.11 or later and the normal desktop environment. If any listener is already in use, identify its owner before continuing.

## 4. Read the deployment file

Open `provisioning/deployment.json`. The broker port matches the one in `dashboard.conf`. The bridge owner is `mqttmcp`. The app-server uses stdio. Compare the entries with the previews below.

```bash
./01-mqttbroker.sh --dry-run
./02-mqttmcp.sh --dry-run
./03-codex-ui.sh --dry-run
```

| Endpoint | What uses it |
| --- | --- |
| 18883 | MQTT clients and the gateway |
| 18080 | Dashboard, console, handbook and browser MQTT over WebSockets |
| 13337 | MCP requests from the app-server |
| `case/run/bridge.sock` | CodexUI, relative to the provisioning folder |

Open `dashboard.conf` and `provisioning/mqttmcp.conf` to check address reuse. The demo keeps the listeners on loopback. A second active service still needs a different address.

## 5. Give the agent a job

Open `provisioning/agent.json`. Nine commissions select the combined report and eight individual sensors. Each has a distinct source number and requests QoS 1. A retained message cannot start this exercise.

```bash
jq -r '.commissions[] | [.source,.filter,.qos] | @tsv' \
    provisioning/agent.json
jq -r '.mqttmcp.mcp["allow-publish"][]' \
    provisioning/deployment.json
```

Compare both lists. Measurements enter on one set of topics. Assessment and commands leave on a different set. The gateway checks publication authority separately from the instructions. Giving the model a new rule cannot widen that grant.

## 6. Give the greenhouse its instructions

**Mara can change the watering rule with a text editor.** The same MQTTMCP executable also runs the unit converter in Bootstrap 9.1. Here five Markdown files in `provisioning/` tell Codex how to handle a greenhouse observation. Read them before starting the application.

| File | What to look for |
| --- | --- |
| `base.md` | The grower needs an explanation. An accepted request cannot prove that water reached a plant. |
| `developer.md` | Only a fresh external observation can justify publishing. A typed question gets a conversational answer. |
| `AGENTS.md` | The two beds share the air. Only the test pot has a soil probe and a dripper. |
| `SKILL.md` | The `mqtt-reading` skill checks values, combines them with earlier readings and chooses which commands to request. |
| `first-turn.md` | The opening prompt starts with eight unknown readings. It asks for `Ready` and no publication. |

Open **Documentation** in the console and go to [section 16](../examples/greenhouse/docs/greenhouse.md#16-provision-the-greenhouse-agent-with-text). It includes all five texts and shows how to try a different watering threshold in a separate installation.

### How Mara chooses the targets

Temperature and relative humidity determine the initial vent opening. Outdoor temperature can change the decision. Shade closure depends on sunlight. The vent shade can move independently of the vent. The lighting decision uses a separate daylight reading because a dark day and night can both report zero solar power.

Find the word “below” in the watering rule. At 29% the test pot gets a request for 50 mL. At 30% the request is zero. A humidity update alone calls for no water message at all, even if the last soil reading was 29%. Watch the activity log because the previous dose can stay visible.

## 7. Prepare one conversation and start the broker

Open `static/greenhouse/documentation.html` before sign-in if you need help obtaining credentials. For the supervised exercise run just this command.

```bash
./start.sh
```

On first use select the OpenAI sign-in method. The [handbook](../examples/greenhouse/docs/greenhouse.md) explains how to obtain each credential and how other providers connect. For ChatGPT you can use the browser or a one-time device code. Choose `--with-api-key` or `--with-access-token` for a hidden prompt. Keep secrets out of the command line. Setup sends one potentially billable opening turn. Subsequent launches use the saved thread.

Setup prepares the private profile and workspace before sending `first-turn.md` as a user message. It then binds the commissioned topics to that conversation and registers the MQTT tools. Read the opening reply in CodexUI. **Ready** tells you what the model answered. The gateway still has to connect and subscribe.

If setup stops partway through, inspect the private case before retrying. A creation record may mean that a conversation exists even if the reply was lost. Keep the case in place. Never send its contents to a support channel.

## 8. Start the agent and join the conversation

Wait for the launcher to report readiness. In CodexUI choose **MQTT Greenhouse** and compare its thread ID with `provisioning/case/thread-id`. From a second terminal in the application folder run `./check.sh`. Check the controller, provider, binding and nine active subscriptions.

![The monitor observes the same conversation to which the agent submits readings.](figures/observation.svg)

For independent terminals instead of the supervised launch, run `./setup.sh` once for a fresh case. Start `./01-mqttbroker.sh`, then `./02-mqttmcp.sh` in another terminal. Verify with `./check.sh` and start `./03-codex-ui.sh`. Do not mix the two launch methods.

## 9. Send a sunny morning

Open [Greenhouse Console](http://127.0.0.1:18080/clients/greenhouse/index.html). Wait for **Connected**. In a separate terminal, start the MQTTCLI subscriber before publishing. Keep it open until the last turn ends.

```bash
mqttcli --config-file "" in-mqtt --disabled=false \
    remote --host 127.0.0.1 --port 18883 \
    socket --reconnect=false session --qos 1 --client-id site-observer \
    sub --topic 'greenhouse/#'
```

In the subscriber terminal wait for `r: 1` for `greenhouse/#`. Stop on refusal (`r: 128`), a lower grant or no acknowledgement. Check the broker, filter and access before sending.

### Publish the first measurement

Select **Morning**. Indoor air reads 34.8 °C and 82% humidity. The test pot reads 24%. The east and west meters read 820 and 180 W/m². Outdoor temperature is 24 °C. Cloud cover is 15% and the sun is up. Selecting the preset only edits the draft.

Press **Publish all sensors** once. Expect one JSON object on `greenhouse/measurements` and a turn in CodexUI. Look for more shade in the east, ventilation and a request for 50 mL. Compare the broker receipts with the assessment.

### Did the water reach the pot?

The animation shows the requested amount. Only feedback could establish actual delivery. Change **Soil moisture** to 38% and press its **Send** button. Expect the numeric payload `38` on `greenhouse/sensor/soil_moisture` and a water request of zero. Do not repeat a dose to diagnose a missing reply.

To try a hybrid setup without a board, follow the [two-terminal exercise](../examples/greenhouse/docs/greenhouse.md#19-mix-virtual-and-physical-devices) after this tour. When a client publishes 38% soil moisture, the slider follows it. The other seven sliders stay in place. Use **Send** for each reading you supply. Publishing all eight would report soil moisture again. A second client receives the water command alongside the browser.

## 10. Follow the moving shadow

Load **Afternoon** and publish the complete observation. The brighter side moves west. Compare the two shade requests.

![Light shifts between beds. Compare the direction of the change, since the agent can choose different percentages.](figures/greenhouse-shade-targets.svg)

### The air cools before it dries

Try **Cloud cover** and **Cool air**, waiting for each turn. Both roof shades should retract. High humidity can still justify ventilation in the cooler room. **Freezing winter** lets you see heat and light together.

Publish **Dark day**. Both beds read zero irradiance with 100% cloud and daylight present. Each group should request 100%. Change only **Daylight** to **Night** and send it. All six lights should switch off. Send **Day** to see how the remembered cloud and sunlight readings affect the result.

## 11. Check all nine replies

For one complete, accepted report, check the eight actuator topics and the assessment. Inspect each tool result and independently verify receipt. A failure on one topic does not roll back earlier publications.

| Destination under `greenhouse/` | Meaning |
| --- | --- |
| `shade/east/set`, `shade/west/set` | Percent closed over each bed |
| `shade/vent/set` | Percent closed over the vent glass |
| `vent/roof/set` | Percent open |
| `light/east/set`, `light/west/set` | Percent power for each group of three |
| `heating/infrared/set` | Percent power |
| `water/pot/set` | 0 or 50 mL |
| `assessment` | Explanation, uncertainties and missing inputs |

Partial observations can legitimately produce fewer commands. Zero actively changes a setting. An omitted topic leaves the last request in place.

## 12. Stop, return and diagnose

After the last turn finishes, stop your independent subscriber. Press Ctrl+C in the launcher terminal. If you used three independent processes, close CodexUI, stop MQTTMCP and stop the broker last.

Restart with `./start.sh` and verify the same conversation. A fresh browser tab does not reconstruct past sensor drafts or actuator positions from conversation history. Send a fresh observation when appropriate.

If a measurement appears to go unanswered, find it first on the broker, then in the active subscription list, then in the correct thread. Inspect the result of each publication before changing credentials or repeating anything. A monitor attached to the wrong conversation can make a healthy agent appear silent.
