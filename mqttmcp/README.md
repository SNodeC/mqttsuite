<!-- snodec:begin page-header -->
<a id="banner"></a><a id="page-overview"></a>
<p><picture><source media="(max-width: 640px)" srcset="../docs/media/nav/banner-mqttmcp-compact.svg"><img src="../docs/media/nav/banner-mqttmcp.svg" alt="MQTTSuite — MQTTMCP" width="100%"></picture></p>
<p><a href="../README.md#banner" title="Up to MQTTSuite"><picture><source media="(prefers-color-scheme: dark)" srcset="../docs/media/nav/up-mqttsuite-dark.svg"><img src="../docs/media/nav/up-mqttsuite-light.svg" alt="Up to MQTTSuite" title="Up to MQTTSuite" width="160" height="28"></picture></a><a href="https://github.com/VolkerChristian#banner" title="Volker Christian account"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../docs/media/nav/account-icon-dark.svg"><source media="(max-width: 640px)" srcset="../docs/media/nav/account-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../docs/media/nav/account-dark.svg"><img align="right" src="../docs/media/nav/account-light.svg" alt="Volker Christian account" title="Volker Christian account"></picture></a><a href="https://github.com/SNodeC#banner" title="SNode.C organization"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../docs/media/nav/organization-icon-dark.svg"><source media="(max-width: 640px)" srcset="../docs/media/nav/organization-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../docs/media/nav/organization-dark.svg"><img align="right" src="../docs/media/nav/organization-light.svg" alt="SNode.C organization" title="SNode.C organization"></picture></a><a href="../README.md#banner" title="MQTTSuite repository"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../docs/media/nav/repository-icon-dark.svg"><source media="(max-width: 640px)" srcset="../docs/media/nav/repository-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../docs/media/nav/repository-dark.svg"><img align="right" src="../docs/media/nav/repository-light.svg" alt="MQTTSuite repository" title="MQTTSuite repository"></picture></a><br clear="all"></p>
<!-- snodec:end page-header -->

# MQTTMCP

*MCP server and AI agent for MQTT*

<!-- snodec:begin menu -->
<p>
  <a href="#quickstart" title="Start"><img src="../docs/media/menu/start.svg" alt="Start" width="160" height="28"></a>
  <a href="#installation" title="Install"><img src="../docs/media/menu/install.svg" alt="Install" width="160" height="28"></a>
  <a href="../docs/guides/build-from-source.md#banner" title="Build"><img src="../docs/media/menu/build.svg" alt="Build" width="160" height="28"></a>
  <a href="docs/user-guide.md" title="Use"><img src="../docs/media/menu/use.svg" alt="Use" width="160" height="28"></a>
  <a href="#configuration" title="Configure"><img src="../docs/media/menu/configure.svg" alt="Configure" width="160" height="28"></a>
  <a href="#architecture" title="Architecture"><img src="../docs/media/menu/architecture.svg" alt="Architecture" width="160" height="28"></a>
</p>

<!-- snodec:end menu -->

[Signed packages](../docs/guides/packages.md#banner) · [Build from source](../docs/guides/build-from-source.md#banner) · [All MQTTMCP guides](docs/README.md#banner)

## Introduction

MQTTMCP is an MCP server and an AI agent for MQTT in one program. As a server it gives AI applications tools to read messages, wait for the next one, manage subscriptions and publish. As an agent it works on its own: an incoming MQTT message can start an inference, the model assesses the message and decides what to do, and it asks MQTTMCP to publish if an action is needed. You can also have messages only displayed, or added to the conversation without an inference. The operator decides beforehand which topics may be used in each direction, and MQTTMCP checks this on every request.

The first step can therefore come from either side. A person asks a question, and the application gets the answer from MQTT. Or a device publishes a reading, and the agent starts to work without anyone asking. It keeps its conversation, so a person can open it later and see how a decision was reached. The agent runs through Codex, with OpenAI, another provider or a local model. It stays inactive until you configure it, and the tools work without it.

MQTTMCP knows nothing about the devices behind the topics. An energy meter, a house or a pump all look the same to it. The meaning comes from the topics you permit and, for an agent, from the text files with its instructions.

### AI-Driven MQTT Greenhouse

![In the Morning preview the east shade is 80% closed and the west shade 15% closed. The roof vent is open, the grow lights are off and the simulated 50 mL dose for the test pot is complete.](docs/figures/greenhouse-morning.png)

The AI-Driven MQTT Greenhouse is the complete demonstrator for MQTTMCP. Mara grows young tomato plants in two beds. She uses the Greenhouse Console in her browser to see how the agent responds as sunlight moves from one bed to the other. The browser connects to MQTTBroker over WebSocket as an ordinary MQTT client. It publishes sensor readings and subscribes to the agent’s assessment and eight commands for the devices, or actuators. The commands animate the 2D and 3D views.

[Five text files](#configuration) provision the agent for a new conversation. Mara has a test pot with a soil probe and a dripper. The rule in [SKILL.md](examples/greenhouse/provisioning/SKILL.md) tells the agent when to request 50 mL for that pot. The same MQTTMCP executable serves other applications.

Each bed has a roof shade. A fresh sensor report can start an exchange with the agent, called a turn, even while Mara is away. If the agent requests a setting for either shade, MQTTMCP checks the destination before publishing. Later Mara can ask about that decision in the same conversation. The greenhouse instructions tell the agent to answer her there without sending a command.

An ordinary Model Context Protocol (MCP) client can also subscribe to permitted sensor topics. To read the latest publication on a particular topic, configure both a subscription that covers it and a latest-value resource for that exact topic. The [ordinary-tools example](#read-a-measurement-with-ordinary-tools) shows both settings for a combined report.

Codex manages the conversation, turns and tools. AISuite’s `codex-bridge` starts the Codex app-server and connects the agent and its monitor, CodexUI, to that conversation.

![MQTT traffic flows both ways. The bridge connects monitoring and agent turns to the app-server, which calls MCP tools and selects an inference provider.](examples/greenhouse/docs/figures/architecture.svg)

The model runs behind Codex: OpenAI by default, another hosted provider, a local model such as Qwen, or Claude through AISuite. Changing it leaves MQTTMCP and the device topics untouched. Not every model uses the tools reliably. Check [section 9 of the handbook](examples/greenhouse/docs/greenhouse.md#9-select-an-inference-provider) before relying on one.

Real devices can replace the browser one at a time. When an ESP32 probe publishes `38` on `greenhouse/sensor/soil_moisture`, the slider shows 38%. Use **Send** on another row to publish just that field. **Publish all sensors** always includes all eight displayed values. A valve controller can subscribe alongside the browser to `greenhouse/water/pot/set`. The console displays the requested dose. Only independent feedback can confirm delivery. [Try the exchange with two terminals](examples/greenhouse/docs/greenhouse.md#19-mix-virtual-and-physical-devices) on the local broker before connecting hardware.

[Application README](examples/greenhouse/README.md) · [Handbook](examples/greenhouse/docs/greenhouse.md) · [Quickstart](docs/quickstart.md) · [Download the application](examples/greenhouse/AI-Driven-MQTT-Greenhouse.tar.gz)

## Motivation

Mara grows young tomato plants under a glass roof. The building next door casts a long shadow across one bed while the other gets the full morning sun. A single temperature reading tells her how hot the greenhouse is. To decide which shade to lower, she also needs to know where the light is falling.

Her sensors already send these measurements over MQTT. The shade controllers already understand numbers. Mara wants something else as well. If a shade stays open on a very hot day, she wants to know whether the plants underneath it are already in shadow or whether a reading was missing.

MQTTMCP lets her give those measurements to an assistant without changing how the sensors work. She can start by asking questions, then let the agent watch for new readings. She decides separately whether it may send a report to her screen or request a change at the roof.

## Practical example

### Would you water this plant?

Mara is packing the morning’s tomato orders when a message arrives from the greenhouse. The agent recommends **50 mL of water** for the test pot. The air is already at **82% relative humidity**. Why would the plant need water?

![Morning sunlight falls mainly on the east bed. The air is at 34.8 °C and 82% relative humidity, while the probe in the test pot reads 24% soil moisture.](docs/figures/greenhouse-climate.svg)

The humidity sensor hangs above the leaves. Only the probe in the pot tells Mara about the soil around the roots. For this simulation she has asked the agent to request 50 mL whenever the probe reads below 30%. This morning it reads 24%.

In the [Quickstart](docs/quickstart.md) you play the part of the sensors. The console sends one report to the MQTT topic `greenhouse/measurements`. MQTTBroker delivers it to subscribers, including MQTTMCP.

Leave the message box in CodexUI empty. MQTTMCP submits the new report to Mara’s saved conversation. You can follow the turn there and see the replies in the console.

Read the explanation on `greenhouse/assessment` and compare it with `50` on `greenhouse/water/pot/set`. The number is a request in millilitres. The other seven targets cover three shades, ventilation, two lighting groups and heating.

Now change only the soil reading to 38%. The air is just as hot and humid. This time the water request should be `0`. Ask the agent in CodexUI, “How much water actually reached the pot?” Neither message can tell you. You supplied the second reading yourself, and there is no flow meter in the simulation.

### Run the experiment

From the checkout, enter `mqttmcp/examples/greenhouse`. Open `static/greenhouse/index.html` directly for an offline preview, or run `./start.sh` for the live exercise. The [handbook](examples/greenhouse/docs/greenhouse.md) explains sign-in before the first turn. For a minimal exercise using the same launch topology, choose the [9.1 unit converter](docs/bootstrap/README.md).
## Architecture

Who receives the answer? That depends on the job you give the agent. Follow the arrows in the illustration from each source to MQTTBroker and then back through the broker to the intended reader.

![The greenhouse sends measurements and receives requests. The energy meter and pump monitor send readings and alarms. Operators receive the resulting reports through MQTTBroker.](docs/figures/mqtt-application-ecosystem.svg)

In the [energy example](docs/user-guide.md#report-a-power-shortfall-to-an-operator), the meter reports generation and demand. When demand exceeds generation, the agent can publish the shortfall on `building/energy/assessment`. An operator can read it on an MQTT display without opening CodexUI. The meter receives no command. In the [pump example](docs/user-guide.md#16-a-low-flow-alarm), a technician receives an assessment of a low-flow alarm and decides what to inspect.

A full greenhouse report can yield eight controller requests and an assessment. A partial update may leave some targets unchanged. Only a fresh soil observation can request water. To know whether a shade moved, Mara needs a position reading from the roof.

### How a reading reaches a conversation

MQTTMCP plays two roles. It is an MQTT client of the broker and an MCP server for the AI application. One MQTTMCP process shares one broker connection between ordinary tool calls, the latest readings it makes available to clients and the agent’s observations.

![MQTTMCP starts the AISuite bridge, which starts the Codex app-server. CodexUI connects to the bridge. The app-server calls MQTTMCP over HTTP.](docs/figures/local-deployment.svg)

In the greenhouse, MQTTMCP starts the AISuite bridge. The bridge starts the Codex app-server, which manages the conversation. When a measurement arrives, the agent sends it through the bridge to that conversation. When the model asks to publish a result, the app-server calls the `mqtt_publish` tool on MQTTMCP. MQTTMCP checks the destination before sending the message to the broker.

CodexUI joins the same conversation through the bridge. With the application launcher, closing CodexUI stops the group. With the [separate terminals](examples/greenhouse/README.md), MQTTMCP keeps the bridge running when the observer closes.

## Communication possibilities

Start by deciding which program should stay running when you close your AI client.

For a **private session**, the client can start MQTTMCP and talk to it through standard input and output, called *stdio*. Closing the session ends that connection. This is a convenient way to try the tools on one computer.

For a **service** that should remain available, start MQTTMCP independently and connect the client over HTTP or HTTPS. In the greenhouse the Codex app-server calls MQTTMCP over HTTP on the same computer. CodexUI uses a separate local Unix socket to reach the bridge.

The connection to the MQTT broker is a separate choice. MQTTMCP supports MQTT 3.1.1 over IPv4 TCP, with TLS available for encryption. Securing the broker connection leaves the MCP and bridge connections to configure individually. The [deployment guide](docs/deployment.md) explains the choices for each connection.

## Capabilities and limitations

Suppose the thermometer sends three readings while you are away. Do you want to examine them in order, or do you just want to know how hot it is now?

| What you want to find out | What to ask the MCP client to do |
| --- | --- |
| Is the server connected and listening to the right topic? | Call `mqtt_status` for the connection and `mqtt_subscriptions` to see which subscriptions the broker has accepted. |
| Can I start or stop following a topic? | Call `mqtt_subscribe` or `mqtt_unsubscribe` for an authorized filter. The agent can still need that same subscription. |
| What arrived first? | Use `mqtt_peek` to inspect the oldest matching message in the inbox. It stays there for the next call. |
| Can I take the next reading? | Call `mqtt_wait`. It removes one matching message from the inbox and can wait for one to arrive. |
| How hot is it now? | Read the latest-value resource for the topic. It keeps the most recent reading it received, even after a wait has consumed that message. Check the time of the reading. |
| Can I reply? | Call `mqtt_publish` with a topic and payload. The server checks whether it permits publication on that topic. |

Ordinary clients that connect to the same MQTTMCP process share an inbox. If one client takes a message, the other client cannot take it again. Give independent readers their own processes and MQTT client IDs if each needs a copy. The [tool reference](docs/reference/tools.md) explains the permissions and the results of each call.

## Installation

**To try the tools with an MCP client**, open [Install signed packages](../docs/guides/packages.md#choose-a-feed), choose your system and install `mqttsuite-mcp`. Add `mqttsuite-broker` and `mqttsuite-cli` to run the local exercise below. If you prefer to compile the tools yourself, follow the [native Linux build](../docs/guides/build-from-source.md#native-linux-build) with `agent=OFF`.

**To run Mara’s greenhouse**, follow the [source installation guide](../docs/guides/build-from-source.md#native-linux-build). After installing SNode.C, complete the [AISuite 4 and CodexUI steps](../docs/guides/build-from-source.md#optional-aisuite-and-graphical-client). Set `agent=ON` when you build MQTTSuite. This sets `-DMQTTMCP_AGENT=ON` so the same executable can run the autonomous agent as well as serve ordinary tools.

Open a terminal in the environment you will use for the demonstration. Check which executable the shell finds and which features it offers.

```bash
command -v mqttmcp
mqttmcp mcp --help
```

Look for `--agent-config` in the help text. If it is missing, compare the path printed by the first command with your installation directory. Installing AISuite alongside a tools-only build does not enable the agent. The [desktop checklist](docs/quickstart.md#prepare-the-desktop) covers the agent and its monitor, the independent MQTTCLI subscriber, and the MQTTStore and MariaDB programs that keep the greenhouse history.

## Quickstart

Choose one exercise at a time. Both use a private MQTT broker on port 18883. Start in the top-level MQTTSuite directory, the one containing `mqttmcp/` and `mqttcli/`.

### Preview the greenhouse without signing in

Inspect the broker, agent and monitoring commands before creating a conversation.

```bash
cd mqttmcp/examples/greenhouse
./start.sh --dry-run
```

Look for the MQTT port 18883, the browser port 18080 and the HTTP MCP port 13337. Follow the [Quickstart](docs/quickstart.md) to publish a report. Return to the top-level checkout before the separate tools exercise.

### Read a measurement with ordinary tools

This exercise uses an MCP client that can launch a local server, call its tools and read its resources. If you prefer to work entirely from Bash, open the [four-terminal exercise](docs/reference/tools.md#bidirectional-example-over-streamable-http). It uses `snodec-mcp-client` and includes a return message. Neither exercise requires model access.

**Terminal 1.** From the top-level MQTTSuite directory, start MQTTBroker with the [private listener configuration](../mqttbroker/docs/examples/private.conf). Leave the terminal open.

```bash
mqttbroker --config-file mqttbroker/docs/examples/private.conf
```

**In your MCP client**, open the settings for local MCP servers. Choose the standard input and output transport, usually called **stdio**. Use `mqttmcp` as the executable and supply the arguments shown below. Let the client start the process so that it can use the two pipes to exchange requests and replies. The [stdio reference](docs/reference/tools.md#local-stdio) shows how to supply an argument list if your client uses separate fields.

```bash
mqttmcp \
    --config-file "" \
    mcp \
        --subscribe greenhouse/measurements \
        --resource greenhouse/measurements \
    in-mqtt \
        remote \
            --host 127.0.0.1 \
            --port 18883
```

The subscription puts incoming measurements in the inbox. The resource gives you a second way to read the latest one. Call `mqtt_subscriptions` in the client and wait until the broker has accepted `greenhouse/measurements`. If you send the sample too early, the broker has no saved copy to deliver later.

**Terminal 2.** From the same top-level directory, send [the morning reading](docs/examples/morning.json) with [MQTTCLI’s sample publisher](docs/examples/publish-reading.sh). It uses jq to check the file and GNU `timeout` to limit the time spent waiting for the broker.

```bash
bash mqttmcp/docs/examples/publish-reading.sh mqttmcp/docs/examples/morning.json
```

**Back in the MCP client**, call `mqtt_wait` with the following arguments. A zero timeout asks for an immediate answer.

```json
{
    "timeoutMs": 0
}
```

Look for the morning reading with a soil moisture value of 24. Call `mqtt_wait` again. You should now see `empty` because your first call took the only message. Open the client’s resource list and read `mqtt://latest/topic-greenhouse%2Fmeasurements`. You should still find the morning reading there. Close the local server in the client, then stop the broker with Ctrl+C in terminal 1.

## Operating modes

Mara may want an answer every time a measurement arrives. An energy analyst may prefer to collect readings all afternoon and ask one question in the evening. Choose when the agent should involve the model before deciding what it may publish.

| What should happen when a reading arrives? | How to arrange it |
| --- | --- |
| Let me ask for it myself | Use the ordinary tools. A client can request a reading whenever it needs one. |
| Show me what the agent receives | Choose `display`. Inspect the local information log to check the readings before involving the model. |
| Save it for a later question | Choose `context`. The agent adds the observation to the conversation. The [meter exercise](docs/user-guide.md#four-samples-one-question) shows how to ask about several readings together. |
| Consider a response now | Choose `turn`. A matching observation can start a new round of work in the conversation. The greenhouse uses this policy. |

In CodexUI, **Claim control** lets you type a question or respond to a prompt. The agent keeps its own permission to submit observations. If you need a quiet moment to examine an earlier answer, pause the simulated sensor before you type.

## Configuration

Suppose Mara wants to change the watering threshold. Which file should she open? The broker still receives the same report, and the dripper still listens on the same topic. The decision belongs in the [greenhouse skill](examples/greenhouse/provisioning/SKILL.md), where the agent learns how to interpret the soil reading.

Open the [greenhouse folder](examples/greenhouse/provisioning/) to follow the other decisions. These files prepare a new exercise. Setup prepares a private profile and workspace before sending the opening prompt. A restart resumes the saved conversation.

| Question | File to open |
| --- | --- |
| Which programs run, where do they connect and where may the agent publish? | [deployment.json](examples/greenhouse/provisioning/deployment.json) names the private directory, the socket, the ports and the nine output topics. |
| Which listeners use address reuse? | [dashboard.conf](examples/greenhouse/dashboard.conf) sets the two broker listeners. [mqttmcp.conf](examples/greenhouse/provisioning/mqttmcp.conf) sets the MCP listener. |
| Which messages can start work? | [agent.json](examples/greenhouse/provisioning/agent.json) commissions one combined input and eight individual sensors. |
| What is the agent’s job? | [base.md](examples/greenhouse/provisioning/base.md) sets its role. [developer.md](examples/greenhouse/provisioning/developer.md) explains when to publish and how to answer a question from Mara. |
| What does the agent know about this greenhouse? | [AGENTS.md](examples/greenhouse/provisioning/AGENTS.md) describes the two beds and the single test pot. [SKILL.md](examples/greenhouse/provisioning/SKILL.md) explains how to turn observations into supported requests. |
| How does the conversation begin? | [first-turn.md](examples/greenhouse/provisioning/first-turn.md) gives the opening task. Expect a short readiness reply before you send a measurement. |

### Follow the text into the conversation

The [setup script](bootstrap/scenarios/common/setup.bash) takes the instructions from the directory named by `setup.instructions`. In the greenhouse this is `provisioning/`. Inside the private `case/`, `profile/config.toml` points to `base.md` through `model_instructions_file` and holds the text of `developer.md` in `developer_instructions`. The conversation starts in `work/` with its own `AGENTS.md` and the skill at `.agents/skills/mqtt-reading/SKILL.md`.

The [setup client](bootstrap/scenarios/common/thread.py) sends `first-turn.md` once as a user message. The expected reply is `Ready`. All eight readings are unknown. After the turn completes, setup binds the saved thread to the commissions in `case/run/agent.json` and registers the MQTT tools. In CodexUI compare the conversation ID with `case/thread-id`.

**What changes when the same number arrives over MQTT?** Ask “What if the soil reads 24%?” in CodexUI. The developer instructions call for a conversational answer. Send `24` on `greenhouse/sensor/soil_moisture` and commission 11 can start a turn. The skill calls for `50` on `greenhouse/water/pot/set` and one assessment. A later humidity reading alone cannot justify a second dose. MQTTMCP checks each destination. The model applies the watering rule.

To test a policy change, preserve the original case and [change one threshold in a fresh installation](examples/greenhouse/docs/greenhouse.md#change-one-rule). The [complete provisioning walkthrough](examples/greenhouse/README.md#provision-the-greenhouse-agent-with-text) maps every text to its destination. Changing a rule needs no rebuild. Adding a new MQTT input or output also requires the corresponding subscription and commission or publication grant.

The [launcher](bootstrap/bootstrap.sh) reads the deployment each time you start a role. To see the available settings, open the [deployment schema](bootstrap/deployment.schema.json). To see the resulting commands for other ways of starting the programs, open the [command-line reference](docs/bootstrap/MQTTMCP-command-lines.md).

## Integration with other applications

A new roof sensor may label the temperature `t` and humidity `rh`. [MQTTIntegrator](../mqttintegrator/docs/quickstart.md) can translate the manufacturer’s report into a five-field subset of the eight readings. [MQTTCLI](../mqttcli/docs/quickstart.md) lets you compare the translated report with a known sample before you let it start a conversation.

If Mara wants to review yesterday’s decisions, [MQTTStore](../mqttstore/docs/quickstart.md) can record the measurements and the replies as they pass through the broker. The [suite greenhouse walkthrough](../docs/guides/greenhouse.md) shows where each program fits. For a comparison with other ways of connecting MQTT and AI, open the [engineering study](docs/comparative-study/README.md).

## Operation and maintenance

**Taking over an installation?** Open the [worked terminal deployment](docs/operator-guide.md#reading-a-deployment-description) beside the [field tables](docs/operator-guide.md#which-settings-belong-together). Follow [the input files](docs/operator-guide.md#take-over-an-installation) into the prepared profile. If the broker received a measurement but the answer never appeared, [follow the implementation](docs/system-guide.md#17-following-the-implementation) from the MQTT callback to the model and back.

When the demonstration ends, stop sending readings and run the [greenhouse check](docs/quickstart.md#check-all-nine-replies). Wait until the agent has finished its work. Keep the private directory and record the conversation ID. Follow [Stop, resume and diagnose](docs/quickstart.md#7-stop-resume-and-diagnose) to shut down and reopen the same conversation. Running setup again could create a different one.

If readings arrive faster than the agent can assess them, a newer report may replace a waiting one. The greenhouse configures eight pending places shared by all nine sources. When they fill up, a new observation displaces the oldest waiting one. The agent also limits how large a reading may be, how long it may wait and how soon another can be submitted. See [Limits and accounting](docs/reference/agent.md#limits-and-accounting) before relying on a particular sampling rate.

After a connection failure, check the conversation and the independent subscriber before sending more data. Asking twice for the same shade position may have little effect. Asking twice for 50 mL could deliver two doses. Never replay an uncertain watering request to see whether it worked.

## Security

Treat a sensor message as data. A sentence inside a payload cannot grant the agent permission to publish somewhere new. Put instructions in the private workspace and enforce the permitted destinations in MQTTMCP. Give the exercise a dedicated profile and protect the private directory, which holds credentials and the saved conversation details.

In the HTTP example, ordinary clients and the agent use different tokens. Keep the listeners on the local computer for the demonstration. If you move a client to another host, review [HTTPS and remote deployment](docs/reference/tools.md#https-and-remote-deployment) and [certificate and trust checks](../docs/guides/deployment.md#configure-tls). Keep secrets out of the scenario creator and any ZIP you share.

## Troubleshooting

If Mara’s screen stays blank, start with the measurement and follow it one step at a time.

1. **Did the broker receive the report?** Open the [subscriber terminal](docs/quickstart.md#send-a-sunny-morning) before publishing. If you cannot see the combined topic `greenhouse/measurements` or the selected individual sensor topic, check the broker address, port and subscription acknowledgement at both ends.
2. **Did the report reach the right conversation?** In the setup terminal, run [the check in chapter 4](docs/quickstart.md#start-the-agent-and-join-the-conversation). Compare the conversation ID with **Copy thread ID** in CodexUI. Check whether the agent can contact the provider and has permission to use this conversation. The example skips retained reports.
3. **Did the agent ask to publish?** Open that conversation and inspect the results of `mqtt_publish`. Check each topic against the nine permitted destinations. A written recommendation alone leaves the MQTT display blank.
4. **Did an independent reader receive the reply?** For a complete report, look for `greenhouse/assessment` and eight numeric requests in the subscriber terminal. An individual reading can produce fewer commands. If a number is missing, check the exact topic and the time the subscriber started. A subscriber that joins late can miss a request.

For a service you operate, use [Monitoring and diagnosis](docs/operator-guide.md#13-monitoring-and-diagnosis) and [Recovery and return to service](docs/operator-guide.md#14-recovery-and-return-to-service). The [agent reference](docs/reference/agent.md), [qualification checklist](docs/qualification-agent.md) and [design notes](docs/design/README.md) explain the checks in more detail.

## Detailed documentation and downloads

| What you want to do | Read online | Download |
| --- | --- | --- |
| Spend a day in the simulated greenhouse | [Quickstart](docs/quickstart.md) | [PDF](docs/quickstart.pdf) |
| Try a meter, pump or home automation example | [User’s Guide](docs/user-guide.md) | [PDF](docs/user-guide.pdf) |
| Set up, monitor and recover an installation | [Operator’s Guide](docs/operator-guide.md) | [PDF](docs/operator-guide.pdf) |
| Follow a message through the software | [System Guide](docs/system-guide.md) | [PDF](docs/system-guide.pdf) |
| Choose how the programs start | [Bootstrap Guide](docs/bootstrap/MQTTMCP-bootstrap.md) | [PDF](docs/bootstrap/MQTTMCP-bootstrap.pdf) · [Complete ZIP](docs/bootstrap/MQTTMCP-bootstrap.zip) |

The [documentation index](docs/README.md#banner) also lists the figure galleries and rebuild instructions. The [shared deployment guide](../docs/guides/deployment.md#banner) covers service supervision, security and backups.

### Preview the creator

Save the [Bootstrap creator](docs/bootstrap/MQTTMCP-bootstrap.html) as raw HTML and open it locally. Select topology 9 and the agent mode for the unit converter. The [greenhouse](examples/greenhouse/README.md) uses the same ownership arrangement with its own inputs and permissions.

<!-- snodec:begin footer -->
Copyright © Volker Christian and contributors. MQTTSuite is dual-licensed under **[MIT](../LICENSE-MIT) OR [GPL-3.0-or-later](../LICENSE-GPL-3.0-or-later)**. SNode.C and bundled dependencies retain their own licensing terms.

Maintainer: [Volker Christian](https://github.com/VolkerChristian#banner). [Organization](https://github.com/SNodeC#banner) · [Contributing](../README.md#contributing) · [Security](https://github.com/SNodeC/.github/blob/main/SECURITY.md)
<!-- snodec:end footer -->
