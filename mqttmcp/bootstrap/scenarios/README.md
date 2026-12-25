# MQTTMCP bootstrap scenarios

[Interactive guide and script generator](../../docs/bootstrap/MQTTMCP-bootstrap.html) · [PDF](../../docs/bootstrap/MQTTMCP-bootstrap.pdf) · [Markdown](../../docs/bootstrap/MQTTMCP-bootstrap.md) · [Download all scripts and guides](../../docs/bootstrap/MQTTMCP-bootstrap.zip)

Download the HTML file and open it locally. Select the topology and mode, then choose **Generate scripts** to edit the settings and instructions. The browser builds a ZIP offline. In the checkout you can run the defaults directly.

## Start one scenario

Use Linux desktop Bash, Python 3.11+, jq, OpenSSL and an existing MQTT broker on 127.0.0.1 port 1883. Check the executable paths in setup.sh. Use snodec-mcp-client for the HTTP check and Python websockets with its sync API for the optional session client in 11.1.

Run setup.sh once. It creates a private profile, signs in, sends one opening turn, saves the new thread ID and registers mqtt. The first turn says Ready without publishing. For device login use --device-auth. Never repeat an uncertain thread creation. Keep the saved directory and skip setup on restart.

For example, in **09.1** MQTTMCP starts the bridge and the bridge starts the app-server. In the setup terminal run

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

Run `./check.sh` in the setup terminal. Right-click **MQTT 09.1** in CodexUI, choose **Copy thread ID** and compare it with the saved ID. Select that row and leave control with MQTTMCP. Verify the broker and subscription as well as agent.controller, providerReady, bindingReady and agent.conversation.

## What triggers a reply

In **.1** the agent starts turns for eligible observations on `test/in/#`. The server allows publication only on `test/out/#` and the private profile preapproves mqtt_publish. Reserve both trees for the example. Several sessions on the same filter can each answer. The model chooses the tool call. Confirm the actual result in the conversation and on the broker.

Subscribe to `test/out/#` first. Publish `705 kPa` to `test/in/line1/pressure` at QoS 1 without retain. Look for `{"reading":"705 kPa","equivalent":"7.05 bar"}` on `test/out/line1/pressure`. The [skill](common/agent/SKILL.md) also covers temperature and voltage. Invalid readings should get an explanation without a publication.

In **.2** publish to `test/in`, then ask CodexUI to use mqtt_peek with that filter. Ordinary tools grant no publication rights. Chapters 09 to 11 require the agent to start the bridge.

## Terminal order

Use one foreground terminal per numbered script. Wait for the listener before starting its client. For MCP over stdio let the app-server launch its child. In 11.1 run the session client only if the provider has yet to open the saved conversation. Stop in reverse order.

| Topology and mode | Setup | Runtime terminals in order | Inspect |
|---|---|---|---|
| [01.1](01/agent/) | [setup](01/agent/setup.sh) | [01-codex-ui.sh](01/agent/01-codex-ui.sh) | [check](01/agent/check.sh) |
| [01.2](01/tools/) | [setup](01/tools/setup.sh) | [01-codex-ui.sh](01/tools/01-codex-ui.sh) | [check](01/tools/check.sh) |
| [02.1](02/agent/) | [setup](02/agent/setup.sh) | [01-mqttmcp.sh](02/agent/01-mqttmcp.sh) → [02-codex-ui.sh](02/agent/02-codex-ui.sh) | [check](02/agent/check.sh) |
| [02.2](02/tools/) | [setup](02/tools/setup.sh) | [01-mqttmcp.sh](02/tools/01-mqttmcp.sh) → [02-codex-ui.sh](02/tools/02-codex-ui.sh) | [check](02/tools/check.sh) |
| [02.2-https](02/tools/https/) | [setup](02/tools/https/setup.sh) | [01-mqttmcp.sh](02/tools/https/01-mqttmcp.sh) → [02-codex-ui.sh](02/tools/https/02-codex-ui.sh) | [check](02/tools/https/check.sh) |
| [03.1](03/agent/) | [setup](03/agent/setup.sh) | [01-app-server.sh](03/agent/01-app-server.sh) → [02-codex-ui.sh](03/agent/02-codex-ui.sh) | [check](03/agent/check.sh) |
| [03.2](03/tools/) | [setup](03/tools/setup.sh) | [01-app-server.sh](03/tools/01-app-server.sh) → [02-codex-ui.sh](03/tools/02-codex-ui.sh) | [check](03/tools/check.sh) |
| [04.1](04/agent/) | [setup](04/agent/setup.sh) | [01-mqttmcp.sh](04/agent/01-mqttmcp.sh) → [02-app-server.sh](04/agent/02-app-server.sh) → [03-codex-ui.sh](04/agent/03-codex-ui.sh) | [check](04/agent/check.sh) |
| [04.2](04/tools/) | [setup](04/tools/setup.sh) | [01-mqttmcp.sh](04/tools/01-mqttmcp.sh) → [02-app-server.sh](04/tools/02-app-server.sh) → [03-codex-ui.sh](04/tools/03-codex-ui.sh) | [check](04/tools/check.sh) |
| [05.1](05/agent/) | [setup](05/agent/setup.sh) | [01-codex-bridge.sh](05/agent/01-codex-bridge.sh) → [02-codex-ui.sh](05/agent/02-codex-ui.sh) | [check](05/agent/check.sh) |
| [05.2](05/tools/) | [setup](05/tools/setup.sh) | [01-codex-bridge.sh](05/tools/01-codex-bridge.sh) → [02-codex-ui.sh](05/tools/02-codex-ui.sh) | [check](05/tools/check.sh) |
| [06.1](06/agent/) | [setup](06/agent/setup.sh) | [01-mqttmcp.sh](06/agent/01-mqttmcp.sh) → [02-codex-bridge.sh](06/agent/02-codex-bridge.sh) → [03-codex-ui.sh](06/agent/03-codex-ui.sh) | [check](06/agent/check.sh) |
| [06.1-tcp4](06/agent/tcp4/) | [setup](06/agent/tcp4/setup.sh) | [01-mqttmcp.sh](06/agent/tcp4/01-mqttmcp.sh) → [02-codex-bridge.sh](06/agent/tcp4/02-codex-bridge.sh) → [03-codex-ui.sh](06/agent/tcp4/03-codex-ui.sh) | [check](06/agent/tcp4/check.sh) |
| [06.1-tcp6](06/agent/tcp6/) | [setup](06/agent/tcp6/setup.sh) | [01-mqttmcp.sh](06/agent/tcp6/01-mqttmcp.sh) → [02-codex-bridge.sh](06/agent/tcp6/02-codex-bridge.sh) → [03-codex-ui.sh](06/agent/tcp6/03-codex-ui.sh) | [check](06/agent/tcp6/check.sh) |
| [06.1-tls4](06/agent/tls4/) | [setup](06/agent/tls4/setup.sh) | [01-mqttmcp.sh](06/agent/tls4/01-mqttmcp.sh) → [02-codex-bridge.sh](06/agent/tls4/02-codex-bridge.sh) → [03-codex-ui.sh](06/agent/tls4/03-codex-ui.sh) | [check](06/agent/tls4/check.sh) |
| [06.1-tls6](06/agent/tls6/) | [setup](06/agent/tls6/setup.sh) | [01-mqttmcp.sh](06/agent/tls6/01-mqttmcp.sh) → [02-codex-bridge.sh](06/agent/tls6/02-codex-bridge.sh) → [03-codex-ui.sh](06/agent/tls6/03-codex-ui.sh) | [check](06/agent/tls6/check.sh) |
| [06.1-ws4](06/agent/ws4/) | [setup](06/agent/ws4/setup.sh) | [01-mqttmcp.sh](06/agent/ws4/01-mqttmcp.sh) → [02-codex-bridge.sh](06/agent/ws4/02-codex-bridge.sh) → [03-codex-ui.sh](06/agent/ws4/03-codex-ui.sh) | [check](06/agent/ws4/check.sh) |
| [06.1-ws6](06/agent/ws6/) | [setup](06/agent/ws6/setup.sh) | [01-mqttmcp.sh](06/agent/ws6/01-mqttmcp.sh) → [02-codex-bridge.sh](06/agent/ws6/02-codex-bridge.sh) → [03-codex-ui.sh](06/agent/ws6/03-codex-ui.sh) | [check](06/agent/ws6/check.sh) |
| [06.1-wss4](06/agent/wss4/) | [setup](06/agent/wss4/setup.sh) | [01-mqttmcp.sh](06/agent/wss4/01-mqttmcp.sh) → [02-codex-bridge.sh](06/agent/wss4/02-codex-bridge.sh) → [03-codex-ui.sh](06/agent/wss4/03-codex-ui.sh) | [check](06/agent/wss4/check.sh) |
| [06.1-wss6](06/agent/wss6/) | [setup](06/agent/wss6/setup.sh) | [01-mqttmcp.sh](06/agent/wss6/01-mqttmcp.sh) → [02-codex-bridge.sh](06/agent/wss6/02-codex-bridge.sh) → [03-codex-ui.sh](06/agent/wss6/03-codex-ui.sh) | [check](06/agent/wss6/check.sh) |
| [06.1-https](06/agent/https/) | [setup](06/agent/https/setup.sh) | [01-mqttmcp.sh](06/agent/https/01-mqttmcp.sh) → [02-codex-bridge.sh](06/agent/https/02-codex-bridge.sh) → [03-codex-ui.sh](06/agent/https/03-codex-ui.sh) | [check](06/agent/https/check.sh) |
| [06.2](06/tools/) | [setup](06/tools/setup.sh) | [01-mqttmcp.sh](06/tools/01-mqttmcp.sh) → [02-codex-bridge.sh](06/tools/02-codex-bridge.sh) → [03-codex-ui.sh](06/tools/03-codex-ui.sh) | [check](06/tools/check.sh) |
| [07.1](07/agent/) | [setup](07/agent/setup.sh) | [01-app-server.sh](07/agent/01-app-server.sh) → [02-codex-bridge.sh](07/agent/02-codex-bridge.sh) → [03-codex-ui.sh](07/agent/03-codex-ui.sh) | [check](07/agent/check.sh) |
| [07.2](07/tools/) | [setup](07/tools/setup.sh) | [01-app-server.sh](07/tools/01-app-server.sh) → [02-codex-bridge.sh](07/tools/02-codex-bridge.sh) → [03-codex-ui.sh](07/tools/03-codex-ui.sh) | [check](07/tools/check.sh) |
| [08.1](08/agent/) | [setup](08/agent/setup.sh) | [01-mqttmcp.sh](08/agent/01-mqttmcp.sh) → [02-app-server.sh](08/agent/02-app-server.sh) → [03-codex-bridge.sh](08/agent/03-codex-bridge.sh) → [04-codex-ui.sh](08/agent/04-codex-ui.sh) | [check](08/agent/check.sh) |
| [08.1-provider4](08/agent/provider4/) | [setup](08/agent/provider4/setup.sh) | [01-mqttmcp.sh](08/agent/provider4/01-mqttmcp.sh) → [02-app-server.sh](08/agent/provider4/02-app-server.sh) → [03-codex-bridge.sh](08/agent/provider4/03-codex-bridge.sh) → [04-codex-ui.sh](08/agent/provider4/04-codex-ui.sh) | [check](08/agent/provider4/check.sh) |
| [08.1-provider6](08/agent/provider6/) | [setup](08/agent/provider6/setup.sh) | [01-mqttmcp.sh](08/agent/provider6/01-mqttmcp.sh) → [02-app-server.sh](08/agent/provider6/02-app-server.sh) → [03-codex-bridge.sh](08/agent/provider6/03-codex-bridge.sh) → [04-codex-ui.sh](08/agent/provider6/04-codex-ui.sh) | [check](08/agent/provider6/check.sh) |
| [08.2](08/tools/) | [setup](08/tools/setup.sh) | [01-mqttmcp.sh](08/tools/01-mqttmcp.sh) → [02-app-server.sh](08/tools/02-app-server.sh) → [03-codex-bridge.sh](08/tools/03-codex-bridge.sh) → [04-codex-ui.sh](08/tools/04-codex-ui.sh) | [check](08/tools/check.sh) |
| [09.1](09/agent/) | [setup](09/agent/setup.sh) | [01-mqttmcp.sh](09/agent/01-mqttmcp.sh) → [02-codex-ui.sh](09/agent/02-codex-ui.sh) | [check](09/agent/check.sh) |
| [10.1](10/agent/) | [setup](10/agent/setup.sh) | [01-app-server.sh](10/agent/01-app-server.sh) → [02-mqttmcp.sh](10/agent/02-mqttmcp.sh) → [03-codex-ui.sh](10/agent/03-codex-ui.sh) | [check](10/agent/check.sh) |
| [11.1](11/agent/) | [setup](11/agent/setup.sh) | [01-app-server.sh](11/agent/01-app-server.sh) → [02-session-client.sh](11/agent/02-session-client.sh) → [03-codex-ui.sh](11/agent/03-codex-ui.sh) | [check](11/agent/check.sh) |

## Profiles and control

The scripts use the desktop builds shown in setup.sh. Private state goes into `/home/voc/projects/snodec/build/codex/mqttsuite/operator/` under the numbered mode and optional transport suffix. Profiles created under the old names stay untouched. To keep an existing conversation, select **Use an existing conversation** in the HTML generator. It requires a dedicated signed-in profile with no mqtt registration and checks the saved ID and workspace.

For 01.1, 03.1, 05.1 and 07.1 claim control in CodexUI, select the saved row, wait for resume, then release control. Other agents keep control. For ordinary tools retain control in CodexUI. Confirm coverage with mqtt_status and mqtt_subscriptions on the same server. A readiness file only confirms the agent binding.

For secure local links setup creates and verifies a 30-day server certificate covering localhost, 127.0.0.1 and ::1. The default broker still uses plain MQTT. Loopback ports are 3337 for HTTP, 3338 for HTTPS, 4600 for IP frontends and 4500 for IP providers.

## Rebuild the editions

The shared setup and session files here and `../../docs/bootstrap/src/recipes.js` define the scripts. The same JavaScript runs in Node and in the offline editor. Edit those sources, then regenerate the numbered directories and guides. Use Python 3 with Pycairo and pypdf, Node.js, Inkscape, Inter and DejaVu Sans Mono. From this directory use an empty output directory separate from the checkout.

```bash
export TMPDIR=/tmp/codex/artifacts/mqttsuite/bootstrap-guide
mkdir -p "$TMPDIR"
python3 -B ../../docs/bootstrap/src/atlas.py
```
