# AI-Driven MQTT Greenhouse

**The live Greenhouse Console is an MQTT client.** The browser publishes measurements and follows sensor topics over WebSocket. MQTTBroker delivers them to MQTTMCP. When the agent replies, the console receives the assessment and animates the commands on eight actuator topics. A physical sensor or controller can use the same topics and payloads.

| Setup | Who sends readings? | Who receives commands? |
| --- | --- | --- |
| Virtual | Browser sliders | The 2D and 3D console |
| Hybrid | A soil probe and seven browser inputs | The console and a valve controller |
| Physical | Sensors | Equipment controllers and, optionally, the console |

**Codex is the agent harness.** It manages the conversation, instructions and tools. OpenAI is the default inference provider. A compatible endpoint can also serve a different model, including a local Qwen model. Claude uses AISuite’s Responses adapter. Model choice and sensor wiring are independent.

Try the controls offline or follow section 19 to replace a slider with a second MQTT client. The live demo uses a local broker and sends observations to the chosen provider. Model turns may incur charges. Keep equipment disconnected during the exercises.

![Dark day in the 3D view. Each bed has three lamps and a separate shade.](figures/dark-day.png)

## 1. Try it without signing in

Open `static/greenhouse/index.html` from the application directory. In **Offline preview**, select **Presets → Morning**, then **Publish all sensors**. The test pot gets a request for 50 mL. Now slide soil moisture to 38%. The requested dose stays at 50 mL until you click **Send** on that row.

The preview plays recorded examples for matching readings. If the combination is new, the page says so and leaves the previous targets visible. The offline exercise sends no MQTT traffic. The **Documentation** button opens this guide in a separate tab so the current view stays in place.

![The soil reading, decision and outgoing request belong to different stages of the exercise.](figures/measurement.svg)

## 2. Start the live demonstration

Use a private Linux desktop directory. Extract the application there once, or work from `mqttmcp/examples/greenhouse` in the checkout. Choose a short, permanent location. The path ending in `provisioning/case/run/bridge.sock` must fit in 107 bytes. A saved profile records its absolute paths.

Install MQTTBroker with HTTP and WebSocket support, MQTTMCP built with `MQTTMCP_AGENT=ON`, AISuite’s `codex-bridge`, Codex CLI, CodexUI and `snodec-mcp-client`. Use matching installed libraries. Use Bash, Python 3.11 or later, jq, OpenSSL, curl, GNU coreutils, ss, flock, setsid, pgrep and pkill. Running the distributed pages needs a modern browser. All graphics and scripts are local.

In the application folder, inspect the commands first.

```bash
./start.sh --dry-run
```

Now start the demonstration.

```bash
./start.sh
```

Sign in on first use. Setup creates a private profile and conversation, sends the opening instructions and registers the MQTT tools. Wait for readiness and CodexUI before publishing. Restarts reuse the conversation.

| Open in the browser | What to look for |
| --- | --- |
| [Greenhouse Console](http://127.0.0.1:18080/clients/greenhouse/index.html) | **Connected** and two views of the same greenhouse |
| [MQTTBroker dashboard](http://127.0.0.1:18080/clients/index.html) | The gateway and browser as broker clients |
| [Documentation](http://127.0.0.1:18080/clients/greenhouse/documentation.html) | This combined handbook and its PDF |

## 3. Choose how to sign in

Use only a credential intended for this demonstration. The private profile is separate from the Codex account you may use for development. Keep credentials out of commands, screenshots, configuration templates, MQTT messages and support reports.

### Sign in with ChatGPT

Choose the browser method on a desktop. Check the account and workspace, approve access and return to the startup terminal. If the terminal has no browser, for example over SSH, use `./start.sh --device-auth`. Open the verification page printed by Codex on a trusted device and enter the one-time code there. Only approve a login you started. Device sign-in may need to be enabled in your account or workspace. See [Codex authentication](https://developers.openai.com/codex/auth/).

### Create an OpenAI API key

1. Sign in to the [OpenAI Platform](https://platform.openai.com/). Select the organization and project that should pay for these turns. Check API billing, usage limits and model access. A ChatGPT subscription does not provide API credits.
2. Open [API keys](https://platform.openai.com/api-keys). Choose **Create new secret key**, name it for this installation, check the project and allow the model operations you need.
3. Copy the secret when shown. Save it in your credential manager. Select the API key option or run `./start.sh --with-api-key`. Paste it at the hidden prompt. The launcher passes it on standard input to `codex login --with-api-key`.
4. To replace a lost key, create a new one, verify access and revoke the old key in the same project. Revoke a suspected leaked key immediately.

### Create a Codex access token

1. Use an eligible ChatGPT Business or Enterprise workspace. Confirm your administrator allows access tokens and local Codex use. See [workspace permissions and token management](https://learn.chatgpt.com/docs/enterprise/access-tokens).
2. In the correct workspace open [Access tokens](https://chatgpt.com/admin/access-tokens). Create a token with a recognizable name. If scopes are offered, choose **Codex**. Choose the shortest practical lifetime and record when it expires.
3. Copy the token once and store it privately. Choose the Codex access token option or run `./start.sh --with-access-token`. Paste the token at the hidden prompt for `codex login --with-access-token`. Choose this option for a workspace credential such as `CODEX_ACCESS_TOKEN`. A Platform API key belongs in the preceding option.
4. If the option is missing, check workspace eligibility and ask the administrator about permissions. Replace expiring tokens and revoke discarded ones on the access tokens page.

### Provide a secret on standard input

With an explicit key or token option, a secret manager can supply a single line on standard input. For example, if it has already populated one of these variables, run only the corresponding command in Bash. Use a private terminal with shell tracing off. No login option is needed for subsequent runs.

```bash
printf '%s\n' "${OPENAI_API_KEY:?}" | ./start.sh --with-api-key
printf '%s\n' "${CODEX_ACCESS_TOKEN:?}" | ./start.sh --with-access-token
```

The launcher checks the dedicated login first. It ignores ambient account variables when starting services. If your credential has expired but still appears in login status, stop the demo and use `CODEX_HOME="$PWD/provisioning/case/profile" codex logout` to clear just this installation’s login. Then run `./start.sh` again. Keep the case and thread ID.

### Check the selected profile

From the application directory, use the following check for an OpenAI login. It does not create a conversation.

```bash
CODEX_HOME="$PWD/provisioning/case/profile" codex login status
```

A successful login establishes identity. The opening turn tests model access. A later successful publication tests the separate MQTT tool grant. These checkpoints diagnose different failures.

## 4. Run the first live experiment

Open the console at the local address above. Check **Connected**. Select **MQTT Greenhouse** in CodexUI. Compare its conversation ID with `provisioning/case/thread-id`. Wait for a quiet moment with no outstanding assessment.

1. Choose **Morning**. The air is hot and humid, the east bed is bright and the soil reads 24%. The selection only edits the controls.
2. Click **Publish all sensors** once. In **MQTT activity**, look for one outgoing report, then the broker acknowledgement. In CodexUI follow the observation and the tool results.
3. Look for an assessment, more shade on the brighter bed, an open vent and one 50 mL request. Compare the explanation with the actual topics received.
4. Change only soil moisture to 38%. Use **Send** on that row. The payload is `38`. The next dose request should be zero. No other draft value travels with it.

The agent can choose different shade percentages. Evaluate the direction, the measurements it used and the recorded tool results. The animation shows requests. It cannot confirm delivery.

## 5. Read the console

**Sensor inputs.** Drag a slider or use the arrow keys. **Send** publishes one value. **Publish all sensors** sends all eight displayed values in one message. Presets, edits and camera changes never publish.

Sliders follow MQTT automatically. A valid reading replaces any unsent edit on that row. A combined report updates just the fields it contains. The console never republishes an incoming reading automatically.

**Pan and zoom.** In **2D**, drag with one finger or the left mouse button to pan. In **3D**, the same drag rotates at a fixed scale. Pan in 3D with two fingers, right-drag or Shift-drag. Pinch, scroll or use + and − to zoom in either view. With the view focused, arrow keys pan in 2D and rotate in 3D. Each view keeps its own framing. **Reset camera** restores the current view.

**Grow lights.** The yellow glow uses a logarithmic scale so low settings stay visible. Read the exact power requested for each bed under **East LEDs** and **West LEDs**.

**Agent assessment** contains the agent’s explanation. **MQTT activity** shows the console’s own publications and the replies it receives. A dash means no value has been seen. A prior value can stay visible when the latest turn omits a command. Look at the log before interpreting an unchanged position.

## 6. Explore the nine presets

Wait for the preceding assessment before the next experiment. Load each preset and publish all sensors unless the exercise explicitly calls for one row.

| Preset | What changes | What to compare |
| --- | --- | --- |
| Morning | Bright east, dry soil | East shade and 50 mL |
| Pot rechecked | Moisture rises to 38% | Zero dose |
| Afternoon | Strong sunlight moves west | West shade closes further |
| Cloud cover | Both beds dim, air still hot and humid | Retracted shades, lights and ventilation |
| Cool air | Air cools, humidity stays high | Humidity can still call for ventilation |
| Freezing winter | Cold indoors and below zero outside | Heating and limited heat loss |
| Dark day | Day, total cloud, zero sunlight | Both groups at full power |
| Night | Same darkness, sun below horizon | Both groups off |
| Evening | Dim beds with little cloud | Compare the explanation with Cloud cover |

After **Dark day**, change only **Daylight** to **Night** and send that row. All six lights should go out. Send **Day** again. The conversation can reuse the last valid solar and cloud readings. Zero irradiance alone never establishes night.

## 7. Follow one measurement through the system

![MQTT traffic flows both ways. MQTTMCP owns the bridge. CodexUI observes the conversation. The app-server calls the selected provider and the MCP tools.](figures/architecture.svg)

The browser runs an MQTT client over WebSocket at `ws://127.0.0.1:18080/ws`. MQTTBroker serves the files and routes publications. A local MQTT client can publish over TCP on port 18883. Both listeners use loopback. MQTTMCP forwards commissioned readings to the conversation through the bridge.

The console subscribes to the eight sensor topics and the combined report. **Request loop prevention** sets the private bridge bit in CONNECT so the broker suppresses echoes. MQTTBroker and [Mosquitto](https://mosquitto.org/man/mosquitto-conf-5.html) support this extension. Clear it for brokers that require standard MQTT 3.1.1. Sliders still follow readings, including any echoes.

Codex assembles the turn and invokes the chosen model. The app-server calls the MQTT MCP tools over HTTP on port 13337. MQTTMCP checks each destination before publishing to the broker. The browser receives replies independently of CodexUI.

## 8. Understand the Bootstrap graph

![Bootstrap 9.1 shows the startup chain and listener relationships for this deployment.](../../../docs/bootstrap/diagrams/09.1.png)

Read the arrows in this graph as process ownership and connection setup. The preceding application diagram shows data flow. MQTTMCP starts `codex-bridge`. The bridge starts the Codex app-server over stdio. CodexUI connects to the bridge’s Unix socket. It monitors the same conversation, so opening the window does not require a separate inference service.

Bootstrap 9.1 supplies the general process arrangement. The application adds its broker web root, observation bindings, policy and console. The generic Bootstrap examples remain useful when comparing different launch orders.

## 9. Select an inference provider

![The bridge sends turns to the app-server over stdio. The configured provider performs inference.](figures/inference.svg)

The launcher’s sign-in methods cover OpenAI. Other providers require their own configuration and credentials. Qualify an alternative in a separate installation before its first turn. Use the same model and provider for creation and resumption. Provider support alone does not establish that a specific model follows the instructions or calls tools reliably.

| Route | What to configure |
| --- | --- |
| Codex to OpenAI | The default model with one of the login methods above |
| Codex to another supported hosted provider | The provider, model and provider credentials for Azure OpenAI, Amazon Bedrock or Google Cloud Vertex AI |
| Codex to a compatible local endpoint | Ollama or LM Studio, a loaded model and support for Responses streaming and tool calls |
| Codex through AISuite’s Responses adapter | An Anthropic model, AISuite’s adapter configuration and an Anthropic API key |

### Try a local model

Load a tool-capable Qwen or GPT-OSS model in a local service. Check the exact model ID in that service. Test the service with Codex in a separate private profile. For example, with Ollama running, substitute the installed ID in this command.

```bash
codex --oss --local-provider ollama --model MODEL_ID
```

In a configured deployment use the [Codex provider settings](https://learn.chatgpt.com/docs/config-file/config-advanced) in the dedicated profile. Check context capacity, structured tool arguments and one complete turn. A text response by itself is insufficient. Verify the nine expected publications using a test broker before connecting devices.

### Use Claude through AISuite

Anthropic’s native API uses Messages. AISuite provides a local Responses endpoint and translates between these interfaces. Keep Codex as the app-server. Select the adapter on the bridge. Supplying an Anthropic key to the OpenAI login prompt cannot select this route.

Create a project key in the [Claude Console](https://platform.claude.com/settings/keys), check billing and the allowed model IDs, then provide `ANTHROPIC_API_KEY` from a private secret store to the bridge. The following fragment identifies the provider settings on a bridge command. Preserve the deployment’s transport and profile settings.

```bash
codex-bridge codex --model-provider anthropic --model MODEL_ID
```

See the [AISuite provider guide](https://github.com/SNodeC/AISuite/blob/master/docs/guides/agent-providers.md) for the adapter’s supported tools and limits. The default opening helper talks directly to Codex. An adapter deployment must also create its conversation through the configured bridge or bind a prequalified conversation from that environment.

## 10. Publish individual sensor values

Publish at QoS 1 with retain off. Each individual topic starts with `greenhouse/sensor/`. Append the field name below. The payload is a single finite JSON number without quotes, a unit or a wrapper. The example below sends `95` on `greenhouse/sensor/cloud_cover`.

| Field | Sensor | Accepted value |
| --- | --- | --- |
| `temperature` | Indoor air | −10 to 60 °C |
| `temperature_outside` | Outdoor air | −30 to 60 °C |
| `humidity` | Relative humidity | 0 to 100% |
| `soil_moisture` | Test pot | 0 to 100% |
| `solar_east` | East bed | 0 to 1500 W/m² |
| `solar_west` | West bed | 0 to 1500 W/m² |
| `cloud_cover` | Sky obscured | 0 to 100% |
| `daylight` | Sun above horizon | 1 for day, 0 for night |

For an independent sender, the optional Mosquitto client can publish the same reading from a terminal. Wait for the assessment before sending another one.

```bash
mosquitto_pub -h 127.0.0.1 -p 18883 -q 1 \
  -t greenhouse/sensor/cloud_cover -m 95
```

## 11. Publish one combined observation

Use `greenhouse/measurements` with one nonempty JSON object. The following report reproduces **Morning**. All eight values enter the same assessment.

```json
{
  "temperature": 34.8,
  "temperature_outside": 24,
  "humidity": 82,
  "soil_moisture": 24,
  "solar_east": 820,
  "solar_west": 180,
  "cloud_cover": 15,
  "daylight": 1
}
```

An independent device may report a subset, for example `{"temperature_outside":-8.5,"cloud_cover":95}`. The conversation keeps the latest valid value of each omitted field. Missing values start unknown. Remembered values can go stale. Send a current complete observation when conditions have changed.

The skill directs the agent to reject unknown or repeated fields, invalid numbers, booleans, extra text, instructions, duplicate or retained deliveries. A rejected observation should change no values and cause no publication. Check CodexUI for the reason. The gateway enforces topic permissions separately. Model instructions alone cannot guarantee input validation.

## 12. Interpret the actuator topics

Subscribe before publishing. All the suffixes below start at `greenhouse/`. Each actuator receives decimal digits only. A complete valid observation should cause eight commands followed by one plain-text `assessment`. Individual commands can succeed or fail independently.

| Topic suffix | Meaning of the request |
| --- | --- |
| `shade/east/set` | East roof fabric, 0–100% closed |
| `shade/west/set` | West roof fabric, 0–100% closed |
| `shade/vent/set` | Vent glass fabric, 0–100% closed |
| `vent/roof/set` | Roof vent, 0–100% open |
| `light/east/set` | Three east lamps, 0–100% power |
| `light/west/set` | Three west lamps, 0–100% power |
| `heating/infrared/set` | Shared heater, 0–100% power |
| `water/pot/set` | Single dose, 0 or 50 mL |
| `assessment` | New and remembered values, reasons and uncertainties |

An omitted target holds the last request. Zero is an explicit command. A water command is a dose, so repeating it can request water twice. There is no transaction or shared measurement ID on these topics. Use one sender at a time for the exercise.

## 13. Explain the decision

- **Sun and shade.** Under hot sun favor the brighter bed for shading. If both beds receive less than 100 W/m², retract all three shades. The vent fabric follows the hinged glass mechanically. Its closure is independent of the vent angle.
- **Air.** Hot starts at 30 °C and humid at 80%. Begin with 80% ventilation for both conditions, 40% for one and zero for neither. Hotter outdoor air reduces the cooling benefit. Freezing air makes heat loss important.
- **Heat.** Start below 18 °C indoors. From 18 °C up to 22 °C taper existing heating. At 22 °C or above request zero. Cold outside alone cannot start heating.
- **Lighting.** Wait for a daylight reading. Night alone turns both groups off. During the day, use cloud cover and both solar readings. Under heavy cloud help the dimmer bed more. At 100% cloud and zero on both meters during the day, use 100% on both groups.
- **Water.** A fresh soil reading below 30% requests one 50 mL dose. A fresh reading at or above 30% requests zero. Remembered dry soil cannot authorize another dose.

The skill provides the complete decision policy. A model can deviate. Inspect the returned commands before drawing conclusions about its behavior.

## 14. Monitor with CodexUI

![Follow a reading from the broker through the model conversation to the subscribed console.](figures/monitoring.svg)

Use the saved ID to select the right conversation when several rows share the name **MQTT Greenhouse**. For automatic operation leave MQTTMCP in control. Inspect the newest observation, tool arguments and results. An example question is “Which readings did you remember when choosing the west shade?” Typed questions have no authority to operate the greenhouse.

If you take control for an interactive turn, release it afterwards. From another terminal in the application folder run the following check.

```bash
./check.sh
```

Check the broker connection, MCP readiness, controller, provider, binding and conversation. Compare the nine active QoS 1 subscriptions with `provisioning/agent.json`. A bridge socket alone cannot establish readiness.

## 15. Inspect the deployment

The combined launcher starts the broker, checks the served pages, starts MQTTMCP and waits for the commissioned subscriptions before starting CodexUI. Startup finishes when the monitor connects to the private bridge. To study each stage separately, first prepare a new case with `./setup.sh`. For an existing commissioned case skip setup. Use three terminals in the application folder in this order.

```bash
# Terminal 1
./01-mqttbroker.sh
# Terminal 2
./02-mqttmcp.sh
# Terminal 3, after ./check.sh confirms readiness
./03-codex-ui.sh
```

Use either these manual commands or the combined launcher. With separate terminals you can close and reopen the monitor independently. Shut down the gateway before the broker.

The broker reads `dashboard.conf`. Its dashboard and greenhouse use the same local HTTP listener. The gateway uses `provisioning/deployment.json` and `provisioning/mqttmcp.conf`. The broker’s MQTT and HTTP listeners and the gateway’s HTTP listener enable address reuse. An active listener still owns its port.

## 16. Change the instructions responsibly

![Provisioning turns the application templates into one private profile with a saved conversation.](figures/provisioning.svg)

| File under `provisioning/` | Responsibility |
| --- | --- |
| `deployment.json` | Process ownership, transport, token setup and publication grants |
| `agent.json` | Nine incoming topic commissions, source IDs and subscription permissions |
| `base.md` | Role and limits |
| `developer.md` | Trusted observation source and tool discipline |
| `AGENTS.md` | Physical layout and context |
| `SKILL.md` | Accepted inputs, decision policy and output contracts |
| `first-turn.md` | Opening state and readiness reply |

The private `case/` holds the profile, working directory, instructions, conversation ID and runtime binding. The opening turn should reply **Ready** without publishing. Editing a source template cannot change a prior conversation. To commission changed instructions, stop the old run, preserve the entire original installation and prepare a clean package in its own permanent directory. Compare the new ID and grants before use. Keep the saved case, runtime files, logs and credentials out of distributions.

## 17. Stop and restart

Wait for the current turn to finish. Press Ctrl+C in the startup terminal or close the supervised CodexUI window. Wait for the shell prompt. Restart with `./start.sh` and compare the conversation ID. The previous thread can remember observations. Reconnecting keeps the tab’s current slider values. A fresh tab only sees new publications. Wait for device readings before publishing.

If a turn was interrupted, first inspect the conversation and broker evidence. A broker acknowledgement proves that the broker received the measurement. It cannot establish that the agent completed a turn, the console received all requests or a physical device moved.

## 18. Diagnose a missing reply

| Observation | Next check |
| --- | --- |
| Offline preview | Use the served address. Check the broker dashboard and the WebSocket endpoint. |
| Startup reports an occupied port | Inspect `ss -ltnp` for ports 18883, 18080 and 13337. Identify the owner before stopping anything. |
| Sign-in succeeded but setup stopped | Check provider access, `case/creation/id` and `case/thread-id` under `provisioning`. Preserve any creation attempt. Never repeat an uncertain opening turn. |
| Connected but no turn | Check the exact input topic, QoS, retain flag and commissioned filter. Check the bound conversation and control owner. |
| Turn visible but no assessment | Inspect validation, tool results and allowed destinations. Check the provider’s model limits. |
| Some commands are missing | Compare the fields sent with the readings required for each decision. Inspect the individual publications. |
| Waiting after a rejected message | **Stop waiting** releases the browser controls. It cannot cancel a turn. Late messages can still arrive. |
| No light despite a dark room | Send daylight, cloud cover and both solar readings. Night always requests zero. |
| Previous dose still visible | Look for a fresh soil observation and a new water command. Avoid resending an uncertain dose. |

## 19. Mix virtual and physical devices

**One publisher per reading, several subscribers per command.** The agent handles the same MQTT messages whether they come from a browser or a device. Try both sides with the optional Mosquitto clients. Use the running local demonstration with no equipment attached.

### Hand the soil reading to a second client

1. In the connected console publish **Morning** once. Wait for the assessment and the 50 mL request. The soil slider reads 24%.
2. In a terminal on the same computer, start a subscriber in the role of the valve controller. Leave it listening.

```bash
mosquitto_sub -h 127.0.0.1 -p 18883 -q 1 -v \
  -t greenhouse/water/pot/set
```

3. In another terminal, take the place of the soil probe. Send a fresh 38% reading at QoS 1 with retain off.

```bash
mosquitto_pub -h 127.0.0.1 -p 18883 -q 1 \
  -t greenhouse/sensor/soil_moisture -m 38
```

4. Look for `greenhouse/water/pot/set 0` in the first terminal and **0 mL** in the console. Both clients received the same command. The soil slider now reads **38%**. The other seven sliders have stayed in place. Stop the subscriber with Ctrl+C.

Move the slider to 39% without sending. Repeat the terminal command with `-m 42`. The slider follows the probe to 42% without sending a message. Use **Send** on other rows while a probe supplies soil moisture. **Publish all sensors** includes soil again and could trigger another dose.

### Move from the bench to devices

![A single measurement can lead to a command that both the console and a controller receive.](figures/equipment.svg)

The demo broker accepts local connections only. Give devices access to a protected broker. An ESP32 can use the topics, units and payloads in sections 10–12 without changing the agent instructions.

Controllers can subscribe alongside the console. Once hardware handles all inputs and outputs, the browser is optional. Keep the services running. Confirm physical movement or delivery with separate feedback.

Physical controllers need local validation, timeouts, limits, manual override and safe recovery after reconnects. Protect valves against repeated doses. The demo supplies none of these safeguards.
