<!-- snodec:begin page-header -->
<a id="banner"></a><a id="page-overview"></a>
<p><picture><source media="(max-width: 640px)" srcset="../docs/media/nav/banner-mqttmcp-compact.svg"><img src="../docs/media/nav/banner-mqttmcp.svg" alt="MQTTSuite — MQTTMCP" width="100%"></picture></p>
<p><a href="../README.md#banner" title="Up to MQTTSuite"><picture><source media="(prefers-color-scheme: dark)" srcset="../docs/media/nav/up-mqttsuite-dark.svg"><img src="../docs/media/nav/up-mqttsuite-light.svg" alt="Up to MQTTSuite" title="Up to MQTTSuite" width="160" height="28"></picture></a><a href="https://github.com/VolkerChristian#banner" title="Volker Christian account"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../docs/media/nav/account-icon-dark.svg"><source media="(max-width: 640px)" srcset="../docs/media/nav/account-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../docs/media/nav/account-dark.svg"><img align="right" src="../docs/media/nav/account-light.svg" alt="Volker Christian account" title="Volker Christian account"></picture></a><a href="https://github.com/SNodeC#banner" title="SNode.C organization"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../docs/media/nav/organization-icon-dark.svg"><source media="(max-width: 640px)" srcset="../docs/media/nav/organization-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../docs/media/nav/organization-dark.svg"><img align="right" src="../docs/media/nav/organization-light.svg" alt="SNode.C organization" title="SNode.C organization"></picture></a><a href="../README.md#banner" title="MQTTSuite repository"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../docs/media/nav/repository-icon-dark.svg"><source media="(max-width: 640px)" srcset="../docs/media/nav/repository-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../docs/media/nav/repository-dark.svg"><img align="right" src="../docs/media/nav/repository-light.svg" alt="MQTTSuite repository" title="MQTTSuite repository"></picture></a><br clear="all"></p>
<!-- snodec:end page-header -->

# MQTTMCP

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

MQTTMCP connects the world of sensors and machines with the world of AI agents. Either side can start the exchange.

Imagine asking an assistant, “Which side of the greenhouse needs more shade?” Through the Model Context Protocol (MCP), the assistant can use MQTTMCP to read the latest measurements from the greenhouse. It can explain what the readings mean and, with permission, send a request to each shade controller over MQTT.

Now imagine the sun reaching the other side of the roof while you are away. With **autonomous operation** enabled, the next sensor report can start the work you would otherwise have to ask for. The agent follows the instructions you gave it, considers the new readings and can publish its recommendations on the topics you have allowed. When you return, you can open the same conversation in CodexUI and ask why it chose those settings.

**[Read the greenhouse example](#practical-example)** · [Open the interactive scenario creator](docs/bootstrap/MQTTMCP-bootstrap.html#09.1-greenhouse) · [Download the offline collection](docs/bootstrap/MQTTMCP-bootstrap.zip) · [Bootstrap PDF](docs/bootstrap/MQTTMCP-bootstrap.pdf) · [Markdown](docs/bootstrap/MQTTMCP-bootstrap.md) · [Individual deployments](docs/bootstrap/README.md#terminal-order)

**Reading on GitHub?** GitHub displays the HTML source. Follow [Open the greenhouse in the scenario creator](#open-the-greenhouse-in-the-scenario-creator) below to open the working page in your browser. You can explore it without installing anything.

## Motivation

Mara grows young tomato plants under a glass roof. The building next door casts a long shadow across one bed while the other gets the full morning sun. A single temperature reading tells her how hot the greenhouse is. To decide which shade to lower, she also needs to know where the light is falling.

Her sensors already send these measurements over MQTT. The shade controllers already understand numbers. Mara wants something else as well. If a shade stays open on a very hot day, she wants to know whether the plants underneath it are already in shadow or whether a reading was missing.

MQTTMCP lets her give those measurements to an assistant without changing how the sensors work. She can start by asking questions, then let the agent watch for new readings. She decides separately whether it may send a report to her screen or request a change at the roof.

## Practical example

### Would you water this plant?

Mara is packing the morning’s tomato orders when a message arrives from the greenhouse. The agent recommends **50 mL of water** for the test pot. The air is already at **82% relative humidity**. Why would the plant need water?

![Morning sunlight falls mainly on the east bed. The air is at 34.8 °C and 82% relative humidity, while the probe in the test pot reads 24% soil moisture.](docs/figures/greenhouse-climate.svg)

The humidity sensor hangs above the leaves. Only the probe in the pot tells Mara about the soil around the roots. For this simulation she has asked the agent to request 50 mL whenever the probe reads below 30%. This morning it reads 24%.

Here is how that recommendation reaches her. In the [greenhouse Quickstart](docs/quickstart.md), you play the part of the sensors. You use MQTTCLI to send one report to `greenhouse/measurements`. That name is an MQTT **topic**. MQTTBroker delivers the report to programs that have subscribed to the topic, including MQTTMCP.

Leave the message box in CodexUI empty. When the report arrives, MQTTMCP asks the agent to work on it in Mara’s saved conversation. You can watch the answer take shape in CodexUI. In a second terminal, MQTTCLI listens for the messages that come back through the broker.

Look for two messages in particular. On `greenhouse/assessment` you should see an explanation for Mara. On `greenhouse/water/pot/set` you should see just `50`, the number of millilitres requested. Three more messages give the two shade positions and the opening of the roof vent.

Now change only the soil reading to 38%. The air is just as hot and humid. This time the water request should be `0`. Ask the agent in CodexUI, “How much water actually reached the pot?” Neither message can tell you. You supplied the second reading yourself, and there is no flow meter in the simulation.

### Open the greenhouse in the scenario creator

The **Quickstart** tells the story and gives you six readings to try. The **scenario creator** shows how the programs fit together and prepares the scripts for your computer. You can explore the creator offline before deciding whether to run the experiment.

1. **On GitHub**, open [MQTTMCP-bootstrap.html](docs/bootstrap/MQTTMCP-bootstrap.html) and choose **Download raw file**. Open the saved `MQTTMCP-bootstrap.html` in your browser. If you downloaded the [complete ZIP](docs/bootstrap/MQTTMCP-bootstrap.zip), extract it and open the HTML file beside `bootstrap.sh`. In a local checkout, open `mqttmcp/docs/bootstrap/MQTTMCP-bootstrap.html`.
2. At the top of **MQTTMCP Bootstrap**, open **Startup topology** and choose **9 · MQTTMCP starts the bridge and app-server**. This arrangement lets the greenhouse keep working when Mara closes CodexUI. **Operating mode** should now read **Autonomous agent**.
3. In **Application example**, choose **Tomato greenhouse**. Leave **Transport preset** at **Default · local** so the programs communicate on your computer. Look for **9.1** above the diagram and **Tomato greenhouse** in its title.
4. Below the diagram, find **Startup scripts**. Open **Checks** to see how to listen for a reading and send the morning report. Open **Files** to inspect `09/agent/greenhouse/deployment.json`. Compare its five permitted destinations with the messages you expect to see.

If the instructions mention a pressure reading on `test/in/line1/pressure`, you have opened the **Unit converter**. It uses the same startup arrangement with its own conversation, instructions and permissions. Change **Application example** to **Tomato greenhouse** to return to Mara’s experiment.

### Run the experiment

For your first run, open [A day in the tomato greenhouse](docs/quickstart.md) or its [PDF edition](docs/quickstart.pdf). Start with [Prepare the desktop](docs/quickstart.md#3-prepare-the-desktop) when you are ready to use the terminals. The guide uses the [greenhouse files in this repository](bootstrap/greenhouse/) and explains each command. You do not need to generate a second set of scripts.

If you prefer the creator to prepare the commands for you, select **Generate scripts**. Under **Conversation and paths**, check the program names against your PATH. Keep `case` to create a private directory beside the generated deployment. Select **Download scenario ZIP** and extract `mqttmcp-09.1-greenhouse.zip` into a fresh private `mqtt-work` folder. Open `START.txt` in the extracted folder. It lists the commands for your settings in the same order as **Startup order** in the browser. Run them from the folder containing `START.txt` and `bootstrap.sh`.

Use an isolated test broker with no equipment attached. Running setup signs you in to a dedicated profile and sends a real request to the model. Your provider may charge for that request and the readings you send afterwards.

## Architecture

Who receives the answer? That depends on the job you give the agent. Follow the arrows in the illustration from each source to MQTTBroker and then back through the broker to the intended reader.

![The greenhouse sends measurements and receives requests. The energy meter and pump monitor send readings and alarms. Operators receive the resulting reports through MQTTBroker.](docs/figures/mqtt-application-ecosystem.svg)

In the [energy example](docs/user-guide.md#report-a-power-shortfall-to-an-operator), the meter reports generation and demand. When demand exceeds generation, the agent can publish the shortfall on `building/energy/assessment`. An operator can read it on an MQTT display without opening CodexUI. The meter receives no command. In the [pump example](docs/user-guide.md#16-a-low-flow-alarm), a technician receives an assessment of a low-flow alarm and decides what to inspect.

The greenhouse has a second audience. Alongside the explanation for Mara, the agent can publish [four requests for the controllers](docs/quickstart.md#11-check-all-five-recipients). A controller decides whether it can carry out a request. To know whether a shade moved, Mara needs a position reading from the roof.

### How a reading reaches a conversation

MQTTMCP plays two roles. It is an MQTT client of the broker and an MCP server for the AI application. One MQTTMCP process shares one broker connection between ordinary tool calls, the latest readings it makes available to clients and the agent’s observations.

![MQTTMCP starts the AISuite bridge, which starts the Codex app-server. CodexUI connects to the bridge. The app-server calls MQTTMCP over HTTP.](docs/figures/local-deployment.svg)

In the greenhouse, MQTTMCP starts the AISuite bridge. The bridge starts the Codex app-server, which manages the conversation. When a measurement arrives, the agent sends it through the bridge to that conversation. When the model asks to publish a result, the app-server calls the `mqtt_publish` tool on MQTTMCP. MQTTMCP checks the destination before sending the message to the broker.

CodexUI joins the same conversation through the bridge. You can close the window and return later because MQTTMCP keeps the bridge running. The [User’s Guide](docs/user-guide.md#1-who-should-keep-the-greenhouse-running) introduces the programs one at a time.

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

Look for `--agent-config` in the help text. If it is missing, compare the path printed by the first command with your installation directory. Installing AISuite alongside a tools-only build does not enable the agent. The [desktop checklist](docs/quickstart.md#3-prepare-the-desktop) also checks for `codex-bridge`, Codex CLI, CodexUI and the programs used to verify delivery.

## Quickstart

Choose one exercise at a time. Both use a private MQTT broker on port 18883. Start in the top-level MQTTSuite directory, the one containing `mqttmcp/` and `mqttcli/`.

### Preview the greenhouse without signing in

You can see what the supplied deployment will start before you create a conversation. With Bash and jq installed, run these two previews in one terminal.

```bash
(
    cd mqttmcp/bootstrap || exit 1
    ./bootstrap.sh mqttbroker greenhouse/deployment.json --dry-run
    ./bootstrap.sh mqttmcp greenhouse/deployment.json --dry-run
)
```

The first command prints the broker’s listening address. Look for `127.0.0.1` and port `18883`. The second shows how the client `greenhouse-agent` connects to that broker. Farther along the same command you will find the five topics it may publish to and the HTTP port `13337` where the app-server can call its tools. Neither preview starts a service.

To see the agent respond, open [the Quickstart Guide](docs/quickstart.md) alongside your terminal. Chapters 3 to 6 show how to prepare a private directory, check the program paths and read the instructions the agent will receive. In [chapter 7](docs/quickstart.md#7-prepare-one-conversation-and-start-the-broker) you create the conversation once and start the broker. Keep it running while you open the remaining terminals.

In [chapter 8](docs/quickstart.md#8-start-the-agent-and-join-the-conversation) you start MQTTMCP and open **MQTT Greenhouse** in CodexUI. Once the saved conversation ID matches the running agent’s ID, [listen for the replies and send the morning report](docs/quickstart.md#9-send-a-sunny-morning). You can now follow the same reading in the conversation and on the broker.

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

**Terminal 2.** From the same top-level directory, send [the morning reading](../mqttcli/docs/examples/morning.json) with [MQTTCLI’s sample publisher](../mqttcli/docs/examples/publish-reading.sh). It uses jq to check the file and GNU `timeout` to limit the time spent waiting for the broker.

```bash
bash mqttcli/docs/examples/publish-reading.sh mqttcli/docs/examples/morning.json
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

Suppose Mara wants to change the watering threshold. Which file should she open? The broker still receives the same report, and the dripper still listens on the same topic. The decision belongs in the [greenhouse skill](bootstrap/greenhouse/SKILL.md), where the agent learns how to interpret the soil reading.

Open the [greenhouse folder](bootstrap/greenhouse/) to follow the other decisions. These files prepare a new exercise. Setup copies instructions into the private workspace, so editing the example files alone will not change a running conversation.

| Question | File to open |
| --- | --- |
| Which programs run, where do they connect and where may the agent publish? | [deployment.json](bootstrap/greenhouse/deployment.json) names the private directory, the socket, the ports and the five output topics. |
| Which local listeners use address reuse? | [mqttbroker.conf](bootstrap/greenhouse/mqttbroker.conf) sets it for the MQTT listener and [mqttmcp.conf](bootstrap/greenhouse/mqttmcp.conf) for the HTTP tool service. The deployment supplies both ports. |
| Which messages can start work? | [agent.json](bootstrap/greenhouse/agent.json) selects `greenhouse/measurements`. Each entry under `commissions` describes an observation the agent should watch for. |
| What is the agent’s job? | [base.md](bootstrap/greenhouse/base.md) sets its role. [developer.md](bootstrap/greenhouse/developer.md) explains when to publish and how to answer a question from Mara. |
| What does the agent know about this greenhouse? | [AGENTS.md](bootstrap/greenhouse/AGENTS.md) describes the two beds and the single test pot. [SKILL.md](bootstrap/greenhouse/SKILL.md) explains how to turn one report into five replies. |
| How does the conversation begin? | [first-turn.md](bootstrap/greenhouse/first-turn.md) gives the opening task. Expect a short readiness reply before you send a measurement. |

The [launcher](bootstrap/bootstrap.sh) reads the deployment each time you start a role. To see the available settings, open the [deployment schema](bootstrap/deployment.schema.json). To see the resulting commands for other ways of starting the programs, open the [command-line reference](docs/bootstrap/MQTTMCP-command-lines.md).

## Integration with other applications

A new roof sensor may label the temperature `t` and humidity `rh`. [MQTTIntegrator](../mqttintegrator/docs/quickstart.md) can translate the manufacturer’s report into the five fields the agent already understands. [MQTTCLI](../mqttcli/docs/quickstart.md) lets you compare the translated report with a known sample before you let it start a conversation.

If Mara wants to review yesterday’s decisions, [MQTTStore](../mqttstore/docs/quickstart.md) can record the measurements and the replies as they pass through the broker. The [suite greenhouse walkthrough](../docs/guides/greenhouse.md) shows where each program fits. For a comparison with other ways of connecting MQTT and AI, open the [engineering study](docs/comparative-study/README.md).

## Operation and maintenance

**Taking over an installation?** Open the [worked terminal deployment](docs/operator-guide.md#reading-a-deployment-description) beside the [field tables](docs/operator-guide.md#which-settings-belong-together). To trace a real application, follow [Mara’s input files](docs/operator-guide.md#take-over-maras-installation) into the prepared profile. If the broker received a measurement but the answer never appeared, [follow the implementation](docs/system-guide.md#17-following-the-implementation) from the MQTT callback to the model and back.

When the demonstration ends, stop sending readings and run the [greenhouse check](docs/quickstart.md#11-check-all-five-recipients). Wait until the agent has finished its work. Keep the private directory and record the conversation ID. Follow [Stop, return and diagnose](docs/quickstart.md#12-stop-return-and-diagnose) to shut down and reopen the same conversation. Running setup again could create a different one.

If readings arrive faster than the agent can assess them, a newer report may replace a waiting one. The greenhouse leaves room for one pending reading. The agent also limits how large a reading may be, how long it may wait and how soon another can be submitted. See [Limits and accounting](docs/reference/agent.md#limits-and-accounting) before relying on a particular sampling rate.

After a connection failure, check the conversation and the independent subscriber before sending more data. Asking twice for the same shade position may have little effect. Asking twice for 50 mL could deliver two doses. Never replay an uncertain watering request to see whether it worked.

## Security

Treat a sensor message as data. A sentence inside a payload cannot grant the agent permission to publish somewhere new. Put instructions in the private workspace and enforce the permitted destinations in MQTTMCP. Give the exercise a dedicated profile and protect the private directory, which holds credentials and the saved conversation details.

In the HTTP example, ordinary clients and the agent use different tokens. Keep the listeners on the local computer for the demonstration. If you move a client to another host, review [HTTPS and remote deployment](docs/reference/tools.md#https-and-remote-deployment) and [certificate and trust checks](../docs/guides/deployment.md#configure-tls). Keep secrets out of the scenario creator and any ZIP you share.

## Troubleshooting

If Mara’s screen stays blank, start with the measurement and follow it one step at a time.

1. **Did the broker receive the report?** Open the [subscriber terminal](docs/quickstart.md#9-send-a-sunny-morning) before publishing. If you cannot see `greenhouse/measurements`, check the broker address, port and subscription acknowledgement at both ends.
2. **Did the report reach the right conversation?** In the setup terminal, run [the check in chapter 8](docs/quickstart.md#8-start-the-agent-and-join-the-conversation). Compare the conversation ID with **Copy thread ID** in CodexUI. Check whether the agent can contact the provider and has permission to use this conversation. The example skips retained reports.
3. **Did the agent ask to publish?** Open that conversation and inspect the results of `mqtt_publish`. Check each topic against the five permitted destinations. A written recommendation alone leaves the MQTT display blank.
4. **Did an independent reader receive the reply?** Look for `greenhouse/assessment` and the four numeric requests in the subscriber terminal. If a number is missing, check the exact topic and the time the subscriber started. A subscriber that joins late can miss a request.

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

### Preview the creator over HTTP

If you want a browser link that opens directly on the greenhouse, start a local preview from the top-level MQTTSuite directory.

```bash
python3 -m http.server 8765 --bind 127.0.0.1 --directory mqttmcp/docs/bootstrap
```

Leave the terminal open and follow [Tomato greenhouse in the local creator](http://127.0.0.1:8765/MQTTMCP-bootstrap.html#09.1-greenhouse). Stop the preview with Ctrl+C. A project maintainer can serve the same static HTML file on [GitHub Pages](https://docs.github.com/en/pages/getting-started-with-github-pages/what-is-github-pages) after publication approval.

<!-- snodec:begin footer -->
Copyright © Volker Christian and contributors. MQTTSuite is dual-licensed under **[MIT](../LICENSE-MIT) OR [GPL-3.0-or-later](../LICENSE-GPL-3.0-or-later)**. SNode.C and bundled dependencies retain their own licensing terms.

Maintainer: [Volker Christian](https://github.com/VolkerChristian#banner). [Organization](https://github.com/SNodeC#banner) · [Contributing](../README.md#contributing) · [Security](https://github.com/SNodeC/.github/blob/main/SECURITY.md)
<!-- snodec:end footer -->
