# MQTTMCP bootstrap scenarios

Pick a directory from the table. Run its `setup.sh` once. Each numbered script runs in a separate foreground terminal and loads the same saved profile and thread. Use `check.sh` in the setup terminal. Lines starting with `+` show the expanded command arguments before execution. Tokens stay in private files and environment variables. Start, exit and failure messages go to stderr.

## What triggers a reply

**A1–A11 and all transport variants except httpsP** commission `test/in/#` for inference. Each new matching observation starts an agent turn when the binding is ready and capacity permits. Only `test/out/#` is granted for publication. The grant belongs to the MQTTMCP server and applies to its authorized callers. The isolated Codex profile preapproves the `mqtt_publish` tool specifically. Use a broker where the example topics are reserved for these tests. Agents sharing this broker and filter can each answer the same input.

Setup writes the base instructions, developer instructions, workspace `AGENTS.md` and [mqtt-reading skill](common/mqtt-reading/SKILL.md) before the opening prompt. The first turn says `Ready.` without publishing. For subsequent readings the model should call `mqtt_publish` once with QoS 1 and retain disabled. The model chooses the call. A completed inference alone does not confirm delivery. Check the subscriber and the tool result in the conversation.

**Existing profiles** keep their saved instructions and grants. An observation-only profile needs fresh setup to use the reply examples. Stop its terminals first and preserve its private directory before creating a new profile. Never repeat an unresolved thread creation.

**P1–P8 and httpsP** use ordinary MCP tools. They subscribe to `test/in` without an output grant and require a prompt.

## A1 from scratch

Use Bash on the desktop with a running MQTT broker at `127.0.0.1:1883`. The setup terminal runs these commands.

```bash
cd /home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/A1
./setup.sh
```

Setup prepares the private workspace, base and developer instructions and `AGENTS.md`, signs in to Codex and uses **one real model turn** to create and name the thread. It saves the returned ID, prepares the credentials and agent configuration, then registers MQTTMCP. No existing thread ID or running CodexUI is required.

In terminal 1, start MQTTMCP. It launches the bridge and the bridge launches the app-server.

```bash
/home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/A1/01-mqttmcp.sh
```

In terminal 2, once the bridge is listening, open CodexUI.

```bash
/home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios/A1/02-codex-ui.sh
```

Back in the setup terminal, inspect the saved thread, broker and subscriptions.

```bash
./check.sh
```

In CodexUI, right-click **MQTT A1** and choose **Copy thread ID**. Compare it with the printed ID, then select that row. Leave control with MQTTMCP. Check that the broker is connected, `test/in/#` has active coverage, `agent.controller`, `providerReady` and `bindingReady` are true and the conversation ID matches.

Subscribe to `test/out/#` with your MQTT client first. Use your publisher to send a fresh, non-retained reading at QoS 1. Wait for one result before sending the next reading. The report preserves the part of the topic after `test/in`.

| Publish to | Payload | Expected reply topic | Expected JSON |
| --- | --- | --- | --- |
| `test/in/line1/pressure` | `705 kPa` | `test/out/line1/pressure` | `{"reading":"705 kPa","equivalent":"7.05 bar"}` |
| `test/in/room2/temperature` | `20 °C` | `test/out/room2/temperature` | `{"reading":"20 °C","equivalent":"68 °F"}` |
| `test/in/board/supply` | `3.3 V` | `test/out/board/supply` | `{"reading":"3.3 V","equivalent":"3300 mV"}` |

Invalid measurements should get an explanation in CodexUI without an MQTT reply. Outbound topics cannot retrigger the commission. If CodexUI seems stale, right-click the thread and choose **Reload**.

## Scenario directory and terminal order

For each row, use the linked setup script once, then start the numbered entries from left to right in separate terminals. Wait for each listener before starting its client. When the bridge starts later, wait only for the MQTTMCP HTTP(S) listener before proceeding. Run the linked check after starting the applications.

| Directory | Thread | MCP | Setup | Terminal 1 | Terminal 2 | Terminal 3 | Terminal 4 | Inspect |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| [A1](A1/) | MQTT A1 | HTTP | [setup](A1/setup.sh) | [mqttmcp](A1/01-mqttmcp.sh) | [codex-ui](A1/02-codex-ui.sh) | — | — | [check](A1/check.sh) |
| [A2](A2/) | MQTT A2 | HTTP | [setup](A2/setup.sh) | [app-server](A2/01-app-server.sh) | [mqttmcp](A2/02-mqttmcp.sh) | [codex-ui](A2/03-codex-ui.sh) | — | [check](A2/check.sh) |
| [A3](A3/) | MQTT A3 | HTTP | [setup](A3/setup.sh) | [mqttmcp](A3/01-mqttmcp.sh) | [codex-ui](A3/02-codex-ui.sh) | — | — | [check](A3/check.sh) |
| [A4](A4/) | MQTT A4 | HTTP | [setup](A4/setup.sh) | [mqttmcp](A4/01-mqttmcp.sh) | [app-server](A4/02-app-server.sh) | [codex-ui](A4/03-codex-ui.sh) | — | [check](A4/check.sh) |
| [A5](A5/) | MQTT A5 | HTTP | [setup](A5/setup.sh) | [mqttmcp](A5/01-mqttmcp.sh) | [codex-bridge](A5/02-codex-bridge.sh) | [codex-ui](A5/03-codex-ui.sh) | — | [check](A5/check.sh) |
| [A6](A6/) | MQTT A6 | HTTP | [setup](A6/setup.sh) | [mqttmcp](A6/01-mqttmcp.sh) | [app-server](A6/02-app-server.sh) | [codex-bridge](A6/03-codex-bridge.sh) | [codex-ui](A6/04-codex-ui.sh) | [check](A6/check.sh) |
| [A7](A7/) | MQTT A7 | stdio | [setup](A7/setup.sh) | [codex-ui](A7/01-codex-ui.sh) | — | — | — | [check](A7/check.sh) |
| [A8](A8/) | MQTT A8 | stdio | [setup](A8/setup.sh) | [app-server](A8/01-app-server.sh) | [codex-ui](A8/02-codex-ui.sh) | — | — | [check](A8/check.sh) |
| [A9](A9/) | MQTT A9 | stdio | [setup](A9/setup.sh) | [codex-bridge](A9/01-codex-bridge.sh) | [codex-ui](A9/02-codex-ui.sh) | — | — | [check](A9/check.sh) |
| [A10](A10/) | MQTT A10 | stdio | [setup](A10/setup.sh) | [app-server](A10/01-app-server.sh) | [codex-bridge](A10/02-codex-bridge.sh) | [codex-ui](A10/03-codex-ui.sh) | — | [check](A10/check.sh) |
| [A11](A11/) | MQTT A11 | stdio | [setup](A11/setup.sh) | [app-server](A11/01-app-server.sh) | [session-client¹](A11/02-session-client.sh) | [codex-ui](A11/03-codex-ui.sh) | — | [check](A11/check.sh) |
| [P1](P1/) | MQTT P1 | stdio | [setup](P1/setup.sh) | [codex-ui](P1/01-codex-ui.sh) | — | — | — | [check](P1/check.sh) |
| [P2](P2/) | MQTT P2 | HTTP | [setup](P2/setup.sh) | [mqttmcp](P2/01-mqttmcp.sh) | [codex-ui](P2/02-codex-ui.sh) | — | — | [check](P2/check.sh) |
| [P3](P3/) | MQTT P3 | stdio | [setup](P3/setup.sh) | [app-server](P3/01-app-server.sh) | [codex-ui](P3/02-codex-ui.sh) | — | — | [check](P3/check.sh) |
| [P4](P4/) | MQTT P4 | HTTP | [setup](P4/setup.sh) | [mqttmcp](P4/01-mqttmcp.sh) | [app-server](P4/02-app-server.sh) | [codex-ui](P4/03-codex-ui.sh) | — | [check](P4/check.sh) |
| [P5](P5/) | MQTT P5 | stdio | [setup](P5/setup.sh) | [codex-bridge](P5/01-codex-bridge.sh) | [codex-ui](P5/02-codex-ui.sh) | — | — | [check](P5/check.sh) |
| [P6](P6/) | MQTT P6 | HTTP | [setup](P6/setup.sh) | [mqttmcp](P6/01-mqttmcp.sh) | [codex-bridge](P6/02-codex-bridge.sh) | [codex-ui](P6/03-codex-ui.sh) | — | [check](P6/check.sh) |
| [P7](P7/) | MQTT P7 | stdio | [setup](P7/setup.sh) | [app-server](P7/01-app-server.sh) | [codex-bridge](P7/02-codex-bridge.sh) | [codex-ui](P7/03-codex-ui.sh) | — | [check](P7/check.sh) |
| [P8](P8/) | MQTT P8 | HTTP | [setup](P8/setup.sh) | [mqttmcp](P8/01-mqttmcp.sh) | [app-server](P8/02-app-server.sh) | [codex-bridge](P8/03-codex-bridge.sh) | [codex-ui](P8/04-codex-ui.sh) | [check](P8/check.sh) |
| [tcp4](tcp4/) | MQTT A5 | HTTP | [setup](tcp4/setup.sh) | [mqttmcp](tcp4/01-mqttmcp.sh) | [codex-bridge](tcp4/02-codex-bridge.sh) | [codex-ui](tcp4/03-codex-ui.sh) | — | [check](tcp4/check.sh) |
| [tcp6](tcp6/) | MQTT A5 | HTTP | [setup](tcp6/setup.sh) | [mqttmcp](tcp6/01-mqttmcp.sh) | [codex-bridge](tcp6/02-codex-bridge.sh) | [codex-ui](tcp6/03-codex-ui.sh) | — | [check](tcp6/check.sh) |
| [tls4](tls4/) | MQTT A5 | HTTP | [setup](tls4/setup.sh) | [mqttmcp](tls4/01-mqttmcp.sh) | [codex-bridge](tls4/02-codex-bridge.sh) | [codex-ui](tls4/03-codex-ui.sh) | — | [check](tls4/check.sh) |
| [tls6](tls6/) | MQTT A5 | HTTP | [setup](tls6/setup.sh) | [mqttmcp](tls6/01-mqttmcp.sh) | [codex-bridge](tls6/02-codex-bridge.sh) | [codex-ui](tls6/03-codex-ui.sh) | — | [check](tls6/check.sh) |
| [ws4](ws4/) | MQTT A5 | HTTP | [setup](ws4/setup.sh) | [mqttmcp](ws4/01-mqttmcp.sh) | [codex-bridge](ws4/02-codex-bridge.sh) | [codex-ui](ws4/03-codex-ui.sh) | — | [check](ws4/check.sh) |
| [ws6](ws6/) | MQTT A5 | HTTP | [setup](ws6/setup.sh) | [mqttmcp](ws6/01-mqttmcp.sh) | [codex-bridge](ws6/02-codex-bridge.sh) | [codex-ui](ws6/03-codex-ui.sh) | — | [check](ws6/check.sh) |
| [wss4](wss4/) | MQTT A5 | HTTP | [setup](wss4/setup.sh) | [mqttmcp](wss4/01-mqttmcp.sh) | [codex-bridge](wss4/02-codex-bridge.sh) | [codex-ui](wss4/03-codex-ui.sh) | — | [check](wss4/check.sh) |
| [wss6](wss6/) | MQTT A5 | HTTP | [setup](wss6/setup.sh) | [mqttmcp](wss6/01-mqttmcp.sh) | [codex-bridge](wss6/02-codex-bridge.sh) | [codex-ui](wss6/03-codex-ui.sh) | — | [check](wss6/check.sh) |
| [provider4](provider4/) | MQTT A6 | HTTP | [setup](provider4/setup.sh) | [mqttmcp](provider4/01-mqttmcp.sh) | [app-server](provider4/02-app-server.sh) | [codex-bridge](provider4/03-codex-bridge.sh) | [codex-ui](provider4/04-codex-ui.sh) | [check](provider4/check.sh) |
| [provider6](provider6/) | MQTT A6 | HTTP | [setup](provider6/setup.sh) | [mqttmcp](provider6/01-mqttmcp.sh) | [app-server](provider6/02-app-server.sh) | [codex-bridge](provider6/03-codex-bridge.sh) | [codex-ui](provider6/04-codex-ui.sh) | [check](provider6/check.sh) |
| [httpsP](httpsP/) | MQTT P2 | HTTPS | [setup](httpsP/setup.sh) | [mqttmcp](httpsP/01-mqttmcp.sh) | [codex-ui](httpsP/02-codex-ui.sh) | — | — | [check](httpsP/check.sh) |
| [httpsA](httpsA/) | MQTT A5 | HTTPS | [setup](httpsA/setup.sh) | [mqttmcp](httpsA/01-mqttmcp.sh) | [codex-bridge](httpsA/02-codex-bridge.sh) | [codex-ui](httpsA/03-codex-ui.sh) | — | [check](httpsA/check.sh) |

¹ In **A11**, use the session client only if the independent app-server has not already opened the saved thread. It resumes that thread without submitting a turn. Keep it open. Wait for the bridge socket before starting CodexUI. Reload the selected row if the answer does not appear automatically.

- **A7–A10** — In CodexUI, claim control, select the saved row, wait for resume, then release control. The app-server owns the MCP child. Leave it to launch MQTTMCP.
- **Other agents** — Select the saved thread and leave control with MQTTMCP. For `httpsA`, the readiness file covers only the agent binding. Confirm the broker subscription separately. For stdio, check the child and broker directly.
- **Ordinary tools** — Keep control in CodexUI. For stdio and `httpsP`, ask `Use mqtt_status and mqtt_subscriptions. Is test/in active? Do not publish.`

For agents, use the A1 round trip above. For ordinary tools, manually publish one fresh, non-retained `705 kPa` to `test/in` at QoS 1. Enter `Use mqtt_peek with filter test/in. Report the topic, value and unit.` in the selected conversation. Expect `test/in` and `705 kPa` in the reply.

Close CodexUI, then stop the other terminals in reverse order with Ctrl+C. To restart, keep the scenario directory and run just the numbered scripts and checks. The HTTP, HTTPS, frontend IP and provider IP examples reuse loopback ports 3337, 3338, 4600 and 4500 respectively.

## Profiles and prerequisites

The scripts use the existing desktop builds below. Installations elsewhere on `PATH` do not select a different MQTTMCP. Bash, Python 3, jq and OpenSSL are required. The optional A11 client uses Python `websockets.sync`. HTTP checks use `snodec-mcp-client`. TLS, WSS and HTTPS setup create and verify a local 30-day server certificate for localhost, 127.0.0.1 and ::1. The broker still uses plain MQTT.

```text
/usr/lib/chatgpt/resources/codex
/home/voc/projects/snodec/build/codex/mqttsuite/agent-v4/mqttmcp/mqttmcp
/home/voc/projects/snodec/build/codex/AISuite/agent-v4/sdk/bin/codex-bridge
/home/voc/projects/snodec/build/codex/CodexUI/agent-v4/codex-ui
```

Each directory has its own private state under `/home/voc/projects/snodec/build/codex/mqttsuite/operator/`. For example, A1 uses `A1/profile` as `CODEX_HOME` and stores its final ID in `A1/thread-id`. Keep these profiles, tokens and keys private.

Use `./setup.sh --device-auth` for device sign-in if supported. Use `./setup.sh --signed-in` only after completing the private profile, instructions and login steps manually, before any thread request. Both paths stop if a creation attempt is recorded. If setup is interrupted, inspect `creation/id` and the saved conversation before doing anything else. An empty directory alone cannot establish that the server received no request. Never retry an uncertain creation automatically.
