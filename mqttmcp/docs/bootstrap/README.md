# MQTTMCP bootstrap scenarios

[Interactive guide and script generator](MQTTMCP-bootstrap.html) · [PDF](MQTTMCP-bootstrap.pdf) · [Markdown](MQTTMCP-bootstrap.md) · [Download all scripts and guides](MQTTMCP-bootstrap.zip)

Every numbered script passes a role and its deployment.json to the same bootstrap.sh. Use --dry-run for a preview or --verbose for a traced start. Download the HTML file and open it locally. Select topology, mode, application and transport, then choose **Generate scripts** to edit the settings and instructions. The browser builds a ZIP offline. In the checkout you can run the defaults directly.

## Greenhouse Quickstart · 9.1

Follow [the day in the tomato greenhouse](../quickstart.md) or go straight to the [9.1 greenhouse commands](MQTTMCP-bootstrap.md#quickstart-in-the-tomato-greenhouse). Choose topology 9 and **Tomato greenhouse** under Application example or [open it directly](MQTTMCP-bootstrap.html#09.1-greenhouse). Generate scripts to customize the download. The [deployment](../../bootstrap/greenhouse/deployment.json) uses the same launch order as 9.1 and adds its own broker on 18883. Its saved conversation, port 13337 and five exact output topics are separate from the unit converter.

## Start one scenario

Use Linux desktop Bash, Python 3.11+, jq, OpenSSL and an existing MQTT broker on 127.0.0.1 port 1883. Check the executable paths in deployment.json. Use snodec-mcp-client for the HTTP check and Python websockets with its sync API for the optional session client in 11.1.

Run setup.sh once. It creates a private profile, signs in, sends one opening turn, saves the new thread ID and registers mqtt. The first turn says Ready without publishing. For device login use --device-auth. Never repeat an uncertain thread creation. Keep the saved directory and skip setup on restart.

For example, in **9.1** MQTTMCP starts the bridge and the bridge starts the app-server. In the setup terminal run

```bash
cd /home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/09/agent
./setup.sh
```

In terminal 1 run

```bash
/home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/09/agent/01-mqttmcp.sh
```

When the bridge is listening, in terminal 2 run

```bash
/home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/09/agent/02-codex-ui.sh
```

Run `./check.sh` in the setup terminal. Right-click **MQTT 09.1** in CodexUI, choose **Copy thread ID** and compare it with the saved ID. Select that row. Claim control to answer prompts while MQTTMCP runs. Verify the broker and subscription as well as agent.controller, providerReady, bindingReady and agent.conversation.

## What triggers a reply

In the default **.1** scripts the agent starts turns for eligible observations on `test/in/#`. The server allows publication only on `test/out/#` and the private profile preapproves mqtt_publish. Reserve both trees for the example. Several sessions on the same filter can each answer. The model chooses the tool call. Confirm the actual result in the conversation and on the broker.

Subscribe to `test/out/#` first. Publish `705 kPa` to `test/in/line1/pressure` at QoS 1 without retain. Compare the reply on `test/out/line1/pressure` with this example.

```json
{
    "equivalent": "7.05 bar",
    "reading": "705 kPa"
}
```

The [skill](../../bootstrap/scenarios/common/agent/SKILL.md) also covers temperature and voltage. Invalid readings should get an explanation without a publication.

In **.2** publish to `test/in`, then ask CodexUI to use mqtt_peek with that filter. Ordinary tools grant no publication rights. Chapters 9 to 11 require the agent to start the bridge.

## Terminal order

Use one foreground terminal per numbered script. Wait for the listener before starting its client. For MCP over stdio let the app-server launch its child. In 11.1 run the session client only if the provider has yet to open the saved conversation. Stop in reverse order.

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

Scenario 9.1 uses folder 09/agent and the saved name MQTT 09.1. The scripts use the desktop builds shown in deployment.json. Private state goes into `/home/voc/projects/snodec/build/codex/mqttsuite/operator/` under the numbered mode and optional transport suffix. To keep an existing conversation, select **Use an existing conversation** in the HTML generator. It requires a dedicated signed-in profile with no mqtt registration and checks the saved ID and workspace.

The agent recipes enable shared control. In 1.1, 3.1, 5.1 and 7.1 claim control in CodexUI and select the row to resume. You can keep control while the agent runs. Check each request before answering. Release control when you leave. Without an interactive owner the bridge refuses prompts. For ordinary tools retain control in CodexUI. Confirm coverage with mqtt_status and mqtt_subscriptions on the same server. A readiness file only confirms the agent binding.

For secure local links setup creates and verifies a 30-day server certificate covering localhost, 127.0.0.1 and ::1. The default broker still uses plain MQTT. Loopback ports are 3337 for HTTP, 3338 for HTTPS, 4600 for IP frontends and 4500 for IP providers.

See [Rebuild all five guides](../README.md#rebuild-all-five-guides) for the documentation sources and build command.
