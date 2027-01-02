# MQTTMCP — Quickstart Guide

*A day in the tomato greenhouse*

Copyright © 2026 Volker Christian · [me@vchrist.at](mailto:me@vchrist.at)

MQTTMCP is an MCP server and an AI agent for MQTT in one program. This guide sets up the agent. A fresh sensor report on a commissioned topic can start a turn in the greenhouse conversation. The agent assesses the reading and can ask MQTTMCP to publish a request. MQTTMCP checks the destination before sending it. What the agent does with a message is written in plain text files. To give it a different job, you edit the text. There is nothing to program and nothing to recompile. The same program can serve an energy meter, a house or a pump.

In this guide the job is a greenhouse, the complete demonstrator for MQTTMCP. Mara grows young tomato plants in two beds. In the morning the sun reaches the east bed while the building next door shades the west. Sensors report the temperature, the humidity, the sunlight on each bed and the soil moisture of a test pot. From these readings the agent decides when to request water, shade, fresh air, light or heat.

You will first read the five text files that turn a general agent into Mara's greenhouse agent. Then you start the system and send it the measurements of a sunny morning. At the end you change one rule in the text and see how the agent answers the same reading differently.

The Greenhouse Console runs in your browser. It is an ordinary MQTT client. Over WebSocket it publishes the sensor readings to MQTTBroker under names called topics, and it shows the agent's requests and its explanation, called the assessment. An ESP32 can take over one sensor, and a controller can receive the same commands alongside the browser. The agent uses the same topics whether the devices are virtual, physical or a mix of both.

Try the controls offline first. The live exercise uses a private desktop and a configured inference provider, the service that runs the model. Each exchange with the agent is called a turn and can incur charges. Keep equipment disconnected during this exercise.

## 1. The greenhouse and what the agent should do

Mara has a soil probe in the test pot and a dripper to supply water. The air above the leaves can be humid while the soil around the roots is dry. That explains why the agent can request water on a humid morning. The dripper serves only that pot, and the watering rule uses only its soil reading.

In the **Morning** preset, the air sensors measure 34.8 °C and 82% relative humidity for the whole greenhouse. The probe reads 24% soil moisture in the test pot. Sunlight reaches 820 W/m² over the east bed and 180 W/m² over the west.

![In the Morning preview the east shade is 80% closed and the west shade 15% closed. The roof vent is open, the grow lights are off and the simulated 50 mL dose for the test pot is complete.](figures/greenhouse-morning.png)

The recorded reply requests 80% closure for the east shade and 15% for the west, an 80% opening for the vent and 50 mL for the pot.

The two beds share the same air and infrared heater. A thermometer can tell Mara how warm the greenhouse is, but it cannot tell her which plants need protection from the sun. The neighbouring building casts a long shadow over the west bed while the east bed receives much more light. Each bed has its own sunlight sensor, a roof shade and three grow lights that share one power setting. A hinged roof vent lets air out. A third shade covers its glass and can move independently of the vent.

To see these devices before you start the agent, extract the [application archive](../examples/greenhouse/AI-Driven-MQTT-Greenhouse.tar.gz) and open `static/greenhouse/index.html` in a browser. Check for **Offline preview**. Choose **Morning** under **Presets** and press **Publish all sensors**. The page plays a stored reply for that morning. Later you will change just the soil reading and follow the new request back to the dripper. A changed custom value needs the live agent.

## 2. The five text files that make it a greenhouse agent

Mara can change the watering rule with a text editor because the rule is part of the instructions she gives to Codex. Codex manages the agent’s conversation and the tools it can call. The same MQTTMCP executable also runs the unit converter in Bootstrap 9.1, an example that gives the agent a different set of instructions.

Before starting the live application, open the five Markdown files in `provisioning/`. You can also read them together in [section 16](../examples/greenhouse/docs/greenhouse.md#16-provision-the-greenhouse-agent-with-text) under **Documentation** in the console. That section describes how to try a different watering threshold in a separate installation.

| File | What to look for |
| --- | --- |
| `base.md` | The grower needs an explanation. An accepted request cannot prove that water reached a plant. |
| `developer.md` | Instructs the agent to publish only in response to fresh external observations and to answer typed questions in the conversation. |
| `AGENTS.md` | The two beds share the air. Only the test pot has a soil probe and a dripper. |
| `SKILL.md` | The `mqtt-reading` skill checks values, combines them with earlier readings and chooses which commands to request. |
| `first-turn.md` | The opening prompt starts with eight unknown readings. It asks for `Ready` and no publication. |

### How Mara chooses the targets

The decision procedure in `SKILL.md` is called `mqtt-reading`. It calls for one 50 mL dose when a fresh soil reading is below 30%. The word “below” matters. A fresh reading of 29% calls for 50 mL, whereas 30% calls for zero. If the next reading gives only the humidity, the agent can remember the 29% reading but must omit the water command. Watch the activity log because the previous dose can stay visible.

Other decisions depend on several readings. Indoor temperature and relative humidity set the initial vent opening, which the agent can adjust for the outside temperature. Sunlight determines how far to close each shade, including the independent shade over the vent. Both a dark day and a night can give zero solar power. A separate daylight sensor tells the agent whether the sun is above the horizon. At night the lights must stay off.

## 3. What it may observe and publish

Two JSON configuration files set the limits on Mara’s agent. Read them now and run these commands from the application directory after the program check in chapter 4.

### The topics for readings and replies

MQTTBroker delivers a message to clients that subscribe to its name, or topic. In `provisioning/agent.json`, a rule selecting messages for the agent is called a commission. Use the JSON reader `jq` to compare input and output topics.

```bash
jq -r '.commissions[] | [.source,.filter,.qos] | @tsv' \
    provisioning/agent.json
jq -r '.mqttmcp.mcp["allow-publish"][]' \
    provisioning/deployment.json
```

The nine commissions cover one combined report and eight individual sensors. Each has a distinct source number, a topic filter and a requested quality of service (QoS) of 1. A retained message that the broker delivers when the agent subscribes cannot start this exercise. A live message can, even if the publisher also asked the broker to retain it.

The second list limits publication to the agent’s assessment and actuator commands. MQTTMCP checks each request. Giving the model a new rule cannot widen that grant.

![The broker carries readings to MQTTMCP and requests back to the devices. The agent sends observations through the bridge to Codex. Tool calls return to MQTTMCP over HTTP.](figures/greenhouse-architecture.svg)

### The connections between programs

In `provisioning/deployment.json`, a bridge connects MQTTMCP and the conversation monitor, CodexUI, to the Codex app-server. To check how each program uses these settings before starting it, preview its command line.

```bash
./01-mqttbroker.sh --dry-run
./02-mqttmcp.sh --dry-run
./03-codex-ui.sh --dry-run
```

Check the broker port against `dashboard.conf`. The bridge owner is `mqttmcp`. The app-server uses standard input and output (`stdio`) for the bridge and the Model Context Protocol (MCP) for tools.

| Endpoint | What uses it |
| --- | --- |
| 18883 | MQTT clients and the gateway |
| 18080 | Dashboard, console, handbook and browser MQTT over WebSockets |
| 13337 | MCP requests from the app-server |
| `case/run/bridge.sock` | CodexUI, relative to the provisioning folder |

The listeners use loopback. Check address reuse in `dashboard.conf` and `provisioning/mqttmcp.conf`. A second active service still needs a different address.

## 4. Prepare the desktop and start the system

### Prepare the desktop

Setup saves the instructions and the conversation ID in a private directory called the case. Its location matters because the programs use a socket in that directory to communicate. Choose a short, permanent, private directory on a Linux desktop for the extracted application, or use `mqttmcp/examples/greenhouse` in the checkout. Open a terminal there in your normal desktop environment. Use Bash and Python 3.11 or later.

The combined launcher uses MQTTBroker with HTTP and WebSocket support, an agent-enabled MQTTMCP build (`MQTTMCP_AGENT=ON`), AISuite’s `codex-bridge`, Codex CLI, CodexUI and `snodec-mcp-client`. MQTTCLI gives you an independent view of broker traffic. The archive requires MQTTStore with SQL projection support, the MariaDB server (`mariadbd`), the client (`mariadb`) and the initializer (`mariadb-install-db` or `mysql_install_db`).

From the greenhouse application directory, run the launcher’s prerequisite check before signing in. It checks the installed programs and required features, then previews the startup commands.

```bash
./start.sh --dry-run
```

If the check reports a missing program or feature, install it and repeat the dry run. On success, check the addresses in the preview. The private socket pathname ending in `provisioning/case/run/bridge.sock` must fit in 107 bytes. If any listener is already in use, identify its owner before continuing. You can now run the checks in chapter 3 and compare the individual previews with the combined one.

### Keep the greenhouse running

MQTTBroker serves the console and carries the messages. MQTTMCP runs the MCP server and the agent together. The server provides the MQTT tools. The agent sends readings that match a commission through AISuite’s `codex-bridge` to Mara’s saved conversation. Codex manages each exchange, called a turn. It invokes tools and sends requests to the configured model for inference.

![MQTTMCP starts the bridge. The bridge starts the app-server, and CodexUI joins the same conversation.](figures/local-deployment.svg)

The launcher starts a private MariaDB instance and the broker, then waits for MQTTStore and the independent MQTTCLI subscriber to receive QoS 1 grants for `greenhouse/#` before connecting MQTTMCP. Closing CodexUI ends the supervised run. The database keeps its history for the next start.

### Prepare one conversation and start the broker

OpenAI is the default inference provider. Before signing in, open `static/greenhouse/documentation.html` for help obtaining credentials. The [handbook](../examples/greenhouse/docs/greenhouse.md) also explains how to connect to other providers, including local models and Claude via AISuite.

For the supervised run, use the following command to prepare the conversation and start the services. Setup sends one potentially billable opening turn. Subsequent launches use the saved thread, which is the record of that conversation.

```bash
./start.sh
```

On first use, select an OpenAI sign-in method. For ChatGPT, sign in through the browser or use a one-time device code. The API key and access token choices correspond to `--with-api-key` and `--with-access-token`. Both use a hidden prompt. Keep secrets out of the command line.

Setup prepares a private profile and workspace, then sends `first-turn.md` as a user message. It binds the commissioned topics to that conversation and registers the MQTT tools. In CodexUI, look for the reply the file asks for. **Ready** tells you what the model answered. The gateway still has to connect and subscribe.

If setup stops partway through, inspect the private case before retrying. A creation record may mean that a conversation exists even if the reply was lost. Keep the case in place. Never send its contents to a support channel.

### Start the agent and join the conversation

Wait for the launcher to print the controller link. The same terminal prints an `Archive SQL` command for read-only access to this run’s database. Select **MQTT Greenhouse** in CodexUI. The thread ID identifies the conversation and should match the value in `provisioning/case/thread-id`. To verify that MQTTMCP can deliver readings to that thread, open a second terminal in the application directory and run `./check.sh`. Confirm that MQTTMCP has control, that the provider is available and that the subscriptions are bound to the saved thread. All nine subscriptions should be active.

![The monitor observes the same conversation to which the agent submits readings.](figures/observation.svg)

The separate launchers below let you close and reopen CodexUI while the agent keeps running. They start the broker, gateway and monitor only. Use `./start.sh` for the demonstration with MariaDB, MQTTStore and the supervised MQTTCLI subscriber. For the separate launchers, prepare a fresh case once with `./setup.sh`. Start the broker with `./01-mqttbroker.sh`, then run `./02-mqttmcp.sh` in another terminal. Use `./check.sh` to verify the subscriptions before opening the monitor with `./03-codex-ui.sh`. Compare the thread IDs as above. Do not mix the two launch methods.

## 5. Send a morning, follow the shadow, check the replies

### Send a sunny morning

Open the live [Greenhouse Console](http://127.0.0.1:18080/clients/greenhouse/index.html) and wait for **Connected**. To compare the agent’s account in CodexUI with what the broker delivers, use MQTTCLI in a separate terminal. The filter `greenhouse/#` selects all the greenhouse topics.

```bash
mqttcli --config-file "" in-mqtt --disabled=false \
    remote --host 127.0.0.1 --port 18883 \
    socket --reconnect=false session --client-id site-observer --qos 1 \
    sub --topic 'greenhouse/#'
```

Before publishing, wait for the broker’s subscription grant `r: 1` in the subscriber terminal. Stop if the broker refuses the subscription (`r: 128`), grants a lower QoS (`r: 0`) or does not answer.

#### Publish the first measurement

Select **Morning**. The sun is up and cloud cover is 15%. The east bed receives 820 W/m² and the west bed 180 W/m². The air is 24 °C outside and 34.8 °C inside, with 82% relative humidity indoors. The probe in the pot reads 24%. Selecting the preset only edits the draft.

Press **Publish all sensors** once. The subscriber should receive one JSON object on `greenhouse/measurements` and CodexUI should show a new turn. Compare the messages in the subscriber terminal with the agent’s assessment. Expect more shade in the east, an open vent and a request for 50 mL despite the humid air.

#### Follow the request to the dripper

The animation shows the requested amount. Only feedback could establish actual delivery. Once the turn finishes, change **Soil moisture** to 38% and press **Send** on that row. Look for the number `38` on `greenhouse/sensor/soil_moisture`. The agent should now request zero water. Do not repeat a dose to diagnose a missing reply. In a supervised run you can also check the history from a second terminal. Run the command printed beside `Archive SQL` to open a read-only connection. The [handbook’s SQL examples](../examples/greenhouse/docs/greenhouse.md#what-mariadb-stores-and-how-to-check-it) show how to read the original messages and the individual device tables.

After the tour you can use the [two-terminal exercise](../examples/greenhouse/docs/greenhouse.md#19-mix-virtual-and-physical-devices) to try the same exchange without a physical board. One MQTT client takes the place of the probe and sends 38%. The soil slider follows it while the other seven stay in place. Use **Send** for each reading you supply. Publishing all eight would report soil moisture again. A second client receives the water command alongside the browser.

### Follow the moving shadow

<a id="10-follow-the-moving-shadow"></a>

Select **Afternoon** and publish all the readings together. Sunlight now falls more strongly on the west bed. Compare the two shade requests with the morning pair.

![Light shifts between beds. Compare the direction of the change, since the agent can choose different percentages.](figures/greenhouse-shade-targets.svg)

#### The air cools before it dries

Publish **Cloud cover**, then **Cool air**, waiting for each turn. Both roof shades should retract. Humidity can still justify ventilation. **Freezing winter** shows heating and lighting together.

Publish **Dark day**. Both beds receive zero sunlight under 100% cloud. In daylight, expect 100% power for each group. Send only **Daylight** set to **Night**. All six lights should switch off. Send **Day** to see how the agent uses the remembered cloud and sunlight readings.

### Check all nine replies

For a complete, accepted report, verify each tool result and receipt for eight commands and one assessment. A failure on one topic does not roll back earlier publications.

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

## 6. Change one watering rule and see a different decision

Mara can use a reading of 27% to see whether a change to the text affects the decision. It falls below the original threshold of 30% but above her proposed threshold of 25%. Keep the equipment disconnected. In the original installation, select **Soil moisture**, set it to 27% and press **Send** on that row. With the rule “below 30%”, expect a request for 50 mL. In CodexUI, record the result of `mqtt_publish`, the tool the agent uses to publish a request. The subscriber should receive `50` on `greenhouse/water/pot/set`.

Wait for the turn to finish, then stop the run as described in chapter 7. Keep the original installation intact. Setup copies the text files into the private case. The launcher rejects later edits to the templates. The offline preview plays recorded examples and cannot show the effect of this change.

Follow [Change one rule](../examples/greenhouse/docs/greenhouse.md#change-one-rule) in section 16 of the handbook to prepare a second, fresh installation with its own conversation. Extract a clean application archive into a different permanent directory. Before the first start, open `provisioning/SKILL.md` there and replace “below 30%” with “below 25%” in the watering rule. Leave the MQTTMCP executable, topics, permissions and console unchanged.

To check the launch commands for this installation, run `./start.sh --dry-run` in the new directory. Inspect the preview, then start the system with `./start.sh`. Verify the new thread ID, opening reply and subscriptions as in chapter 4. Reconnect the console and start the independent subscriber as in chapter 5. Wait for `r: 1`.

Send just the soil reading of 27% again. This time expect the explicit payload `0` for 0 mL. After the turn finishes, send 24%. That reading still falls below 25%, so the expected request is `50` for 50 mL. Compare the actual tool results with the two messages the subscriber receives.

## 7. Stop, resume and diagnose

The original installation still holds Mara’s 30% rule. The second holds her 25% rule in a separate conversation. To return to the same watering rule later, keep the application directory and its private case together.

After the last turn finishes, stop your independent subscriber. Press Ctrl+C in the launcher terminal. If you used three independent processes, close CodexUI, stop MQTTMCP and stop the broker last.

To resume a supervised run, open a terminal in the installation you want and run `./start.sh`. Compare the thread ID in CodexUI with the saved ID to confirm that you have returned to the same conversation. A fresh browser tab does not reconstruct past sensor drafts or actuator positions from conversation history. Send a fresh observation when appropriate.

If a reading seems to have gone unanswered, first look for the measurement at the broker. Then check that the subscription for its topic is active and that the observation reached the expected thread. A monitor attached to the wrong conversation can make a healthy agent appear silent. Inspect the result of each publication before changing credentials or repeating anything.
