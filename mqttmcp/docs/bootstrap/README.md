# MQTTMCP bootstrap scenarios

[Interactive guide and script generator](MQTTMCP-bootstrap.html) · [PDF](MQTTMCP-bootstrap.pdf) · [Markdown](MQTTMCP-bootstrap.md) · [Download all scripts and guides](MQTTMCP-bootstrap.zip)

Which example would you like to try? In the greenhouse, a reading can prompt the agent to recommend water for a plant. In the unit converter, you send a pressure reading and listen for its equivalent in bar. Both are in section 9.1 because MQTTMCP starts the bridge and the bridge starts the app-server in each case.

To open the creator on GitHub, follow the interactive guide link above and choose **Download raw file**. Open the saved `MQTTMCP-bootstrap.html` in a browser. If you downloaded the complete ZIP, extract it and open the HTML file beside `bootstrap.sh`. You can explore the choices offline.

For an explanation of every field open [the deployment tables](../operator-guide.md#which-settings-belong-together). To trace the settings into a running conversation open [the greenhouse files](../operator-guide.md#take-over-maras-installation).

## Greenhouse Quickstart · 9.1

For a guided first run open [A day in the tomato greenhouse](../quickstart.md). The [greenhouse commands](MQTTMCP-bootstrap.md#quickstart-in-the-tomato-greenhouse) use [greenhouse/deployment.json](../../bootstrap/greenhouse/deployment.json) beside the instructions. The private broker listens on 18883, the tool server on 13337. Look for **MQTT Greenhouse** in CodexUI.

To prepare your own paths, select **9** under **Startup topology** and **Tomato greenhouse** under **Application example**. Choose **Generate scripts**, open **Conversation and paths** and check the private directory and executables. Select **Download scenario ZIP**. Extract this smaller archive and open `START.txt` for your commands. Return to **Checks** in the browser to follow the six readings.

## Try the unit converter instead

For this exercise select **Unit converter** in 9.1. Open `scenarios/09/agent/deployment.json` under `mqttmcp/bootstrap/` or in the complete ZIP. Check the executable paths. You need a Linux desktop, Bash, Python 3.11+, jq, OpenSSL, an agent-enabled MQTTMCP, Codex, the bridge, CodexUI, MQTTCLI, snodec-mcp-client and a test broker at `127.0.0.1:1883`.

Extract the complete ZIP into a private `mqtt-work` directory or copy the contents of `mqttmcp/bootstrap/` there. Start each terminal beside `bootstrap.sh`. Reserve the setup terminal for the scenario folder and checks.

On the isolated host check `ss -H -ltn 'sport = :1883'`. If a service is already listening, stop here unless you started it as your private test broker.

In the **setup terminal**, first run `cd scenarios/09/agent`.

Preview `./setup.sh --dry-run` after extraction. On Linux the resolved socket name must fit in 107 bytes. Use a short private directory. Use a dedicated test account. The provider may charge for the opening turn. If setup is interrupted, inspect `creation/id` and the account before retrying. Never repeat an uncertain creation.

Run setup.sh once. It creates a private profile, signs in, sends one opening turn, saves the new thread ID and registers mqtt. The first turn says Ready without publishing. For device login use --device-auth. Never repeat an uncertain thread creation. Keep the saved directory and skip setup on restart.

```bash
./setup.sh
```

If you need a broker, now run the following in a separate **broker terminal** beside `bootstrap.sh`. This deployment uses the saved setup directory, so the launcher checks the conversation even for the broker role. Leave the broker running until the clients have stopped.

```bash
./bootstrap.sh mqttbroker scenarios/09/agent/deployment.json
```

In terminal 1 run

```bash
./scenarios/09/agent/01-mqttmcp.sh
```

When the bridge is listening, in terminal 2 run

```bash
./scenarios/09/agent/02-codex-ui.sh
```

Run `./check.sh` in the setup terminal. Right-click **MQTT 09.1** in CodexUI, choose **Copy thread ID** and compare it with the saved ID. Select that row. Claim control to answer prompts while MQTTMCP runs. Verify the broker and subscription as well as agent.controller, providerReady, bindingReady and agent.conversation.

## What triggers a reply

In the unit converter, a fresh measurement on `test/in/#` can start a turn. The server allows publication only on `test/out/#` and the private profile preapproves mqtt_publish. Reserve both trees for the example. Several sessions on the same filter can each answer. The model chooses the tool call. Confirm the actual result in the conversation and on the broker.

Open a **monitor terminal**. Subscribe before sending the reading so you can see a live answer even if it arrives immediately.

```bash
mqttcli \
    --config-file "" \
    in-mqtt \
        --disabled=false \
        remote \
            --host 127.0.0.1 \
            --port 1883 \
        session \
            --qos 1 \
        sub \
            --topic 'test/out/#'
```

Wait for `r: 1`. In the **setup terminal** send one pressure reading at QoS 1 without retain.

```bash
mqttcli \
    --config-file "" \
    in-mqtt \
        --disabled=false \
        remote \
            --host 127.0.0.1 \
            --port 1883 \
        socket \
            --reconnect=false \
        session \
            --qos 1 \
        pub \
            --topic test/in/line1/pressure \
            --message '705 kPa'
```

Compare the monitor’s reply on `test/out/line1/pressure` with this example. If the conversation explains the conversion but the monitor stays quiet, inspect the tool outcome and output grant before sending anything else.

```json
{
    "equivalent": "7.05 bar",
    "reading": "705 kPa"
}
```

The [skill](../../bootstrap/scenarios/common/agent/SKILL.md) also covers temperature and voltage. Invalid readings should get an explanation without a publication.

In **.2** publish to `test/in`, then ask CodexUI to use mqtt_peek with that filter. Ordinary tools grant no publication rights. Chapters 9 to 11 require the agent to start the bridge.

## Terminal order

Open the folder for the number you chose. Each script calls `bootstrap.sh` with the local `deployment.json`. Use one foreground terminal per numbered script. Wait for the listener before starting its client. For MCP over stdio let the app-server launch its child. In 11.1 the session client requires Python websockets with its sync API. Run it only if the provider has yet to open the saved conversation. Stop in reverse order.

| Topology and mode | Setup | Runtime terminals in order | Inspect |
|---|---|---|---|
| [1.1](../../bootstrap/scenarios/01/agent/) | [setup](../../bootstrap/scenarios/01/agent/setup.sh) | [01-codex-ui.sh](../../bootstrap/scenarios/01/agent/01-codex-ui.sh) | [check](../../bootstrap/scenarios/01/agent/check.sh) |
| [1.2](../../bootstrap/scenarios/01/tools/) | [setup](../../bootstrap/scenarios/01/tools/setup.sh) | [01-codex-ui.sh](../../bootstrap/scenarios/01/tools/01-codex-ui.sh) | [check](../../bootstrap/scenarios/01/tools/check.sh) |
| [2.1](../../bootstrap/scenarios/02/agent/) | [setup](../../bootstrap/scenarios/02/agent/setup.sh) | [01-mqttmcp.sh](../../bootstrap/scenarios/02/agent/01-mqttmcp.sh) → [02-codex-ui.sh](../../bootstrap/scenarios/02/agent/02-codex-ui.sh) | [check](../../bootstrap/scenarios/02/agent/check.sh) |
| [2.2](../../bootstrap/scenarios/02/tools/) | [setup](../../bootstrap/scenarios/02/tools/setup.sh) | [01-mqttmcp.sh](../../bootstrap/scenarios/02/tools/01-mqttmcp.sh) → [02-codex-ui.sh](../../bootstrap/scenarios/02/tools/02-codex-ui.sh) | [check](../../bootstrap/scenarios/02/tools/check.sh) |
| [2.2-https](../../bootstrap/scenarios/02/tools/https/) | [setup](../../bootstrap/scenarios/02/tools/https/setup.sh) | [01-mqttmcp.sh](../../bootstrap/scenarios/02/tools/https/01-mqttmcp.sh) → [02-codex-ui.sh](../../bootstrap/scenarios/02/tools/https/02-codex-ui.sh) | [check](../../bootstrap/scenarios/02/tools/https/check.sh) |
| [3.1](../../bootstrap/scenarios/03/agent/) | [setup](../../bootstrap/scenarios/03/agent/setup.sh) | [01-app-server.sh](../../bootstrap/scenarios/03/agent/01-app-server.sh) → [02-codex-ui.sh](../../bootstrap/scenarios/03/agent/02-codex-ui.sh) | [check](../../bootstrap/scenarios/03/agent/check.sh) |
| [3.2](../../bootstrap/scenarios/03/tools/) | [setup](../../bootstrap/scenarios/03/tools/setup.sh) | [01-app-server.sh](../../bootstrap/scenarios/03/tools/01-app-server.sh) → [02-codex-ui.sh](../../bootstrap/scenarios/03/tools/02-codex-ui.sh) | [check](../../bootstrap/scenarios/03/tools/check.sh) |
| [4.1](../../bootstrap/scenarios/04/agent/) | [setup](../../bootstrap/scenarios/04/agent/setup.sh) | [01-mqttmcp.sh](../../bootstrap/scenarios/04/agent/01-mqttmcp.sh) → [02-app-server.sh](../../bootstrap/scenarios/04/agent/02-app-server.sh) → [03-codex-ui.sh](../../bootstrap/scenarios/04/agent/03-codex-ui.sh) | [check](../../bootstrap/scenarios/04/agent/check.sh) |
| [4.2](../../bootstrap/scenarios/04/tools/) | [setup](../../bootstrap/scenarios/04/tools/setup.sh) | [01-mqttmcp.sh](../../bootstrap/scenarios/04/tools/01-mqttmcp.sh) → [02-app-server.sh](../../bootstrap/scenarios/04/tools/02-app-server.sh) → [03-codex-ui.sh](../../bootstrap/scenarios/04/tools/03-codex-ui.sh) | [check](../../bootstrap/scenarios/04/tools/check.sh) |
| [5.1](../../bootstrap/scenarios/05/agent/) | [setup](../../bootstrap/scenarios/05/agent/setup.sh) | [01-codex-bridge.sh](../../bootstrap/scenarios/05/agent/01-codex-bridge.sh) → [02-codex-ui.sh](../../bootstrap/scenarios/05/agent/02-codex-ui.sh) | [check](../../bootstrap/scenarios/05/agent/check.sh) |
| [5.2](../../bootstrap/scenarios/05/tools/) | [setup](../../bootstrap/scenarios/05/tools/setup.sh) | [01-codex-bridge.sh](../../bootstrap/scenarios/05/tools/01-codex-bridge.sh) → [02-codex-ui.sh](../../bootstrap/scenarios/05/tools/02-codex-ui.sh) | [check](../../bootstrap/scenarios/05/tools/check.sh) |
| [6.1](../../bootstrap/scenarios/06/agent/) | [setup](../../bootstrap/scenarios/06/agent/setup.sh) | [01-mqttmcp.sh](../../bootstrap/scenarios/06/agent/01-mqttmcp.sh) → [02-codex-bridge.sh](../../bootstrap/scenarios/06/agent/02-codex-bridge.sh) → [03-codex-ui.sh](../../bootstrap/scenarios/06/agent/03-codex-ui.sh) | [check](../../bootstrap/scenarios/06/agent/check.sh) |
| [6.1-tcp4](../../bootstrap/scenarios/06/agent/tcp4/) | [setup](../../bootstrap/scenarios/06/agent/tcp4/setup.sh) | [01-mqttmcp.sh](../../bootstrap/scenarios/06/agent/tcp4/01-mqttmcp.sh) → [02-codex-bridge.sh](../../bootstrap/scenarios/06/agent/tcp4/02-codex-bridge.sh) → [03-codex-ui.sh](../../bootstrap/scenarios/06/agent/tcp4/03-codex-ui.sh) | [check](../../bootstrap/scenarios/06/agent/tcp4/check.sh) |
| [6.1-tcp6](../../bootstrap/scenarios/06/agent/tcp6/) | [setup](../../bootstrap/scenarios/06/agent/tcp6/setup.sh) | [01-mqttmcp.sh](../../bootstrap/scenarios/06/agent/tcp6/01-mqttmcp.sh) → [02-codex-bridge.sh](../../bootstrap/scenarios/06/agent/tcp6/02-codex-bridge.sh) → [03-codex-ui.sh](../../bootstrap/scenarios/06/agent/tcp6/03-codex-ui.sh) | [check](../../bootstrap/scenarios/06/agent/tcp6/check.sh) |
| [6.1-tls4](../../bootstrap/scenarios/06/agent/tls4/) | [setup](../../bootstrap/scenarios/06/agent/tls4/setup.sh) | [01-mqttmcp.sh](../../bootstrap/scenarios/06/agent/tls4/01-mqttmcp.sh) → [02-codex-bridge.sh](../../bootstrap/scenarios/06/agent/tls4/02-codex-bridge.sh) → [03-codex-ui.sh](../../bootstrap/scenarios/06/agent/tls4/03-codex-ui.sh) | [check](../../bootstrap/scenarios/06/agent/tls4/check.sh) |
| [6.1-tls6](../../bootstrap/scenarios/06/agent/tls6/) | [setup](../../bootstrap/scenarios/06/agent/tls6/setup.sh) | [01-mqttmcp.sh](../../bootstrap/scenarios/06/agent/tls6/01-mqttmcp.sh) → [02-codex-bridge.sh](../../bootstrap/scenarios/06/agent/tls6/02-codex-bridge.sh) → [03-codex-ui.sh](../../bootstrap/scenarios/06/agent/tls6/03-codex-ui.sh) | [check](../../bootstrap/scenarios/06/agent/tls6/check.sh) |
| [6.1-ws4](../../bootstrap/scenarios/06/agent/ws4/) | [setup](../../bootstrap/scenarios/06/agent/ws4/setup.sh) | [01-mqttmcp.sh](../../bootstrap/scenarios/06/agent/ws4/01-mqttmcp.sh) → [02-codex-bridge.sh](../../bootstrap/scenarios/06/agent/ws4/02-codex-bridge.sh) → [03-codex-ui.sh](../../bootstrap/scenarios/06/agent/ws4/03-codex-ui.sh) | [check](../../bootstrap/scenarios/06/agent/ws4/check.sh) |
| [6.1-ws6](../../bootstrap/scenarios/06/agent/ws6/) | [setup](../../bootstrap/scenarios/06/agent/ws6/setup.sh) | [01-mqttmcp.sh](../../bootstrap/scenarios/06/agent/ws6/01-mqttmcp.sh) → [02-codex-bridge.sh](../../bootstrap/scenarios/06/agent/ws6/02-codex-bridge.sh) → [03-codex-ui.sh](../../bootstrap/scenarios/06/agent/ws6/03-codex-ui.sh) | [check](../../bootstrap/scenarios/06/agent/ws6/check.sh) |
| [6.1-wss4](../../bootstrap/scenarios/06/agent/wss4/) | [setup](../../bootstrap/scenarios/06/agent/wss4/setup.sh) | [01-mqttmcp.sh](../../bootstrap/scenarios/06/agent/wss4/01-mqttmcp.sh) → [02-codex-bridge.sh](../../bootstrap/scenarios/06/agent/wss4/02-codex-bridge.sh) → [03-codex-ui.sh](../../bootstrap/scenarios/06/agent/wss4/03-codex-ui.sh) | [check](../../bootstrap/scenarios/06/agent/wss4/check.sh) |
| [6.1-wss6](../../bootstrap/scenarios/06/agent/wss6/) | [setup](../../bootstrap/scenarios/06/agent/wss6/setup.sh) | [01-mqttmcp.sh](../../bootstrap/scenarios/06/agent/wss6/01-mqttmcp.sh) → [02-codex-bridge.sh](../../bootstrap/scenarios/06/agent/wss6/02-codex-bridge.sh) → [03-codex-ui.sh](../../bootstrap/scenarios/06/agent/wss6/03-codex-ui.sh) | [check](../../bootstrap/scenarios/06/agent/wss6/check.sh) |
| [6.1-https](../../bootstrap/scenarios/06/agent/https/) | [setup](../../bootstrap/scenarios/06/agent/https/setup.sh) | [01-mqttmcp.sh](../../bootstrap/scenarios/06/agent/https/01-mqttmcp.sh) → [02-codex-bridge.sh](../../bootstrap/scenarios/06/agent/https/02-codex-bridge.sh) → [03-codex-ui.sh](../../bootstrap/scenarios/06/agent/https/03-codex-ui.sh) | [check](../../bootstrap/scenarios/06/agent/https/check.sh) |
| [6.2](../../bootstrap/scenarios/06/tools/) | [setup](../../bootstrap/scenarios/06/tools/setup.sh) | [01-mqttmcp.sh](../../bootstrap/scenarios/06/tools/01-mqttmcp.sh) → [02-codex-bridge.sh](../../bootstrap/scenarios/06/tools/02-codex-bridge.sh) → [03-codex-ui.sh](../../bootstrap/scenarios/06/tools/03-codex-ui.sh) | [check](../../bootstrap/scenarios/06/tools/check.sh) |
| [7.1](../../bootstrap/scenarios/07/agent/) | [setup](../../bootstrap/scenarios/07/agent/setup.sh) | [01-app-server.sh](../../bootstrap/scenarios/07/agent/01-app-server.sh) → [02-codex-bridge.sh](../../bootstrap/scenarios/07/agent/02-codex-bridge.sh) → [03-codex-ui.sh](../../bootstrap/scenarios/07/agent/03-codex-ui.sh) | [check](../../bootstrap/scenarios/07/agent/check.sh) |
| [7.2](../../bootstrap/scenarios/07/tools/) | [setup](../../bootstrap/scenarios/07/tools/setup.sh) | [01-app-server.sh](../../bootstrap/scenarios/07/tools/01-app-server.sh) → [02-codex-bridge.sh](../../bootstrap/scenarios/07/tools/02-codex-bridge.sh) → [03-codex-ui.sh](../../bootstrap/scenarios/07/tools/03-codex-ui.sh) | [check](../../bootstrap/scenarios/07/tools/check.sh) |
| [8.1](../../bootstrap/scenarios/08/agent/) | [setup](../../bootstrap/scenarios/08/agent/setup.sh) | [01-mqttmcp.sh](../../bootstrap/scenarios/08/agent/01-mqttmcp.sh) → [02-app-server.sh](../../bootstrap/scenarios/08/agent/02-app-server.sh) → [03-codex-bridge.sh](../../bootstrap/scenarios/08/agent/03-codex-bridge.sh) → [04-codex-ui.sh](../../bootstrap/scenarios/08/agent/04-codex-ui.sh) | [check](../../bootstrap/scenarios/08/agent/check.sh) |
| [8.1-provider4](../../bootstrap/scenarios/08/agent/provider4/) | [setup](../../bootstrap/scenarios/08/agent/provider4/setup.sh) | [01-mqttmcp.sh](../../bootstrap/scenarios/08/agent/provider4/01-mqttmcp.sh) → [02-app-server.sh](../../bootstrap/scenarios/08/agent/provider4/02-app-server.sh) → [03-codex-bridge.sh](../../bootstrap/scenarios/08/agent/provider4/03-codex-bridge.sh) → [04-codex-ui.sh](../../bootstrap/scenarios/08/agent/provider4/04-codex-ui.sh) | [check](../../bootstrap/scenarios/08/agent/provider4/check.sh) |
| [8.1-provider6](../../bootstrap/scenarios/08/agent/provider6/) | [setup](../../bootstrap/scenarios/08/agent/provider6/setup.sh) | [01-mqttmcp.sh](../../bootstrap/scenarios/08/agent/provider6/01-mqttmcp.sh) → [02-app-server.sh](../../bootstrap/scenarios/08/agent/provider6/02-app-server.sh) → [03-codex-bridge.sh](../../bootstrap/scenarios/08/agent/provider6/03-codex-bridge.sh) → [04-codex-ui.sh](../../bootstrap/scenarios/08/agent/provider6/04-codex-ui.sh) | [check](../../bootstrap/scenarios/08/agent/provider6/check.sh) |
| [8.2](../../bootstrap/scenarios/08/tools/) | [setup](../../bootstrap/scenarios/08/tools/setup.sh) | [01-mqttmcp.sh](../../bootstrap/scenarios/08/tools/01-mqttmcp.sh) → [02-app-server.sh](../../bootstrap/scenarios/08/tools/02-app-server.sh) → [03-codex-bridge.sh](../../bootstrap/scenarios/08/tools/03-codex-bridge.sh) → [04-codex-ui.sh](../../bootstrap/scenarios/08/tools/04-codex-ui.sh) | [check](../../bootstrap/scenarios/08/tools/check.sh) |
| [9.1](../../bootstrap/scenarios/09/agent/) | [setup](../../bootstrap/scenarios/09/agent/setup.sh) | [01-mqttmcp.sh](../../bootstrap/scenarios/09/agent/01-mqttmcp.sh) → [02-codex-ui.sh](../../bootstrap/scenarios/09/agent/02-codex-ui.sh) | [check](../../bootstrap/scenarios/09/agent/check.sh) |
| [10.1](../../bootstrap/scenarios/10/agent/) | [setup](../../bootstrap/scenarios/10/agent/setup.sh) | [01-app-server.sh](../../bootstrap/scenarios/10/agent/01-app-server.sh) → [02-mqttmcp.sh](../../bootstrap/scenarios/10/agent/02-mqttmcp.sh) → [03-codex-ui.sh](../../bootstrap/scenarios/10/agent/03-codex-ui.sh) | [check](../../bootstrap/scenarios/10/agent/check.sh) |
| [11.1](../../bootstrap/scenarios/11/agent/) | [setup](../../bootstrap/scenarios/11/agent/setup.sh) | [01-app-server.sh](../../bootstrap/scenarios/11/agent/01-app-server.sh) → [02-session-client.sh](../../bootstrap/scenarios/11/agent/02-session-client.sh) → [03-codex-ui.sh](../../bootstrap/scenarios/11/agent/03-codex-ui.sh) | [check](../../bootstrap/scenarios/11/agent/check.sh) |

## Profiles and control

Scenario 9.1 uses folder 09/agent and the saved name MQTT 09.1. Start in `mqtt-work` beside `bootstrap.sh`. The scripts find the programs on PATH. Setup creates `case-09.1` beside `deployment.json`. Other modes and transport presets have their own directories. To keep an existing conversation, select **Use an existing conversation** in the HTML generator. It requires a dedicated signed-in profile with no mqtt registration and checks the saved ID and workspace.

The agent recipes enable shared control. In 1.1, 3.1, 5.1 and 7.1 claim control in CodexUI and select the row to resume. You can keep control while the agent runs. Check each request before answering. Release control when you leave. Without an interactive owner the bridge refuses prompts. For ordinary tools retain control in CodexUI. Confirm coverage with mqtt_status and mqtt_subscriptions on the same server. A readiness file only confirms the agent binding.

For secure local links setup creates and verifies a 30-day server certificate covering localhost, 127.0.0.1 and ::1. The default broker still uses plain MQTT. Loopback ports are 3337 for HTTP, 3338 for HTTPS, 4600 for IP frontends and 4500 for IP providers.

See [Rebuild all five guides](../README.md#rebuild-all-five-guides) for the documentation sources and build command.
