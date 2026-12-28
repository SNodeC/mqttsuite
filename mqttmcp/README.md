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

MQTTMCP gives a Model Context Protocol client access to selected MQTT messages. A person can ask for the last reading, or an autonomous agent can bring a new observation to a conversation without waiting for someone to ask.

**[Open the interactive scenario creator](docs/bootstrap/MQTTMCP-bootstrap.html#09.1-greenhouse)** · [Download the offline collection](docs/bootstrap/MQTTMCP-bootstrap.zip) · [Bootstrap PDF](docs/bootstrap/MQTTMCP-bootstrap.pdf) · [Markdown](docs/bootstrap/MQTTMCP-bootstrap.md) · [Individual deployments](docs/bootstrap/README.md#terminal-order)

GitHub shows the HTML source. Use **Download raw file** and open the saved HTML in a browser, or extract the ZIP and open `MQTTMCP-bootstrap.html`. No network connection is needed to configure a scenario. For a browser preview from the repository root run `python3 -m http.server 8765 --bind 127.0.0.1 --directory mqttmcp/docs/bootstrap` and open [the local creator](http://127.0.0.1:8765/MQTTMCP-bootstrap.html#09.1-greenhouse). Stop the preview with Ctrl+C. The same static file can be served as `text/html` on [GitHub Pages](https://docs.github.com/en/pages/getting-started-with-github-pages/what-is-github-pages) after publication approval. There is no hosted edition assumed here.

## Motivation

A topic filter grants access to data. It says nothing about whether an old reading still matters, who should interpret it or which reply is allowed. Separate the broker connection, MCP permissions, observation policy and task instructions so an operator can check each decision.

## Practical example

Mara’s greenhouse is humid, yet one pot is dry. Select **9**, **Autonomous agent**, **Tomato greenhouse**, **Default · local**. Inspect the paths under **Generate scripts** and compare the files with the [greenhouse deployment](bootstrap/greenhouse/deployment.json). Choose **Unit converter** to work on `test/in/#` and `test/out/#` in a separate conversation. The startup topology determines who launches whom. Changing an example changes its task and permissions.

## Architecture

![Three MQTTMCP applications exchange messages with MQTTBroker. The greenhouse receives requests. Operators receive the energy report and the pump assessment.](docs/figures/mqtt-application-ecosystem.svg)

The arrows follow MQTT publications. The energy meter sends readings and the pump monitor sends alarms. MQTTMCP sends its reports to people through the broker. The greenhouse also receives requests for the shades, roof vent and watering. A local controller decides whether to act.

| What should happen when a reading arrives? | Observation policy | Where the result goes |
| --- | --- | --- |
| [Ask about readings later](docs/user-guide.md#four-samples-one-question) | `context` adds readings to a conversation | The analyst asks in CodexUI. This job has no publication grant. |
| [Report a power shortfall](docs/user-guide.md#report-a-power-shortfall-to-an-operator) | `turn` requests an assessment | An operator subscribes to `building/energy/assessment`. The operator decides what to do. |
| [Request a shade position](docs/quickstart.md#11-check-all-five-recipients) | `turn` requests a decision | A controller subscribes to a specific shade target. Feedback requires its own measurement. |

The diagram shows the reporting variant. The [pump example](docs/user-guide.md#16-a-low-flow-alarm) follows the same principle. A technician receives an assessment of the shortfall. No command goes back to the pump.

One process owns a broker connection. Ordinary subscription demand, latest-value resources and autonomous commissions can need the same broker coverage. The observation path binds to a conversation through the AISuite bridge. In 9.1 MQTTMCP launches the bridge over stdio. The bridge launches the Codex app-server over stdio. CodexUI joins over Unix and the app-server calls the HTTP tool endpoint.

## Communication possibilities

Choose IPv4 MQTT over TCP or TLS and MCP over stdio, HTTP or HTTPS. An MCP host owns its stdio child and decides when to launch it. A listening server can outlive a client. Bridge and app-server links are separate choices in the [deployment guide](docs/deployment.md).

## Capabilities and limitations

Use `mqtt_status` and `mqtt_subscriptions` to distinguish demand from active coverage. `mqtt_subscribe` and `mqtt_unsubscribe` change ordinary demand. `mqtt_peek` inspects without consuming, `mqtt_wait` consumes an eligible result and `mqtt_publish` sends within its grants. A latest-value resource retains its own admitted value. Ordinary consumers in one process share an inbox. Use separate processes for independent consumption. A model response alone cannot confirm MQTT delivery.

## Installation

Install `mqttsuite-mcp` for the packaged tools, plus `mqttsuite-broker` and `mqttsuite-cli` for a local test. Check the [package build settings](../docs/guides/packages.md#choose-a-feed). For autonomous operation build [with AISuite 4](../docs/guides/build-from-source.md#optional-aisuite-and-graphical-client) and `-DMQTTMCP_AGENT=ON`. Check `mqttmcp mcp --help` for `--agent-config`. Install Codex CLI, codex-bridge and CodexUI for the shared demonstration.

## Quickstart

For an offline check of the agent arrangement, start at the repository root. No login, inference or broker is needed to inspect the two roles.

```bash
cd mqttmcp/bootstrap
./bootstrap.sh mqttbroker greenhouse/deployment.json --dry-run
./bootstrap.sh mqttmcp greenhouse/deployment.json --dry-run
```

Look for loopback port 18883, client `greenhouse-agent`, HTTP port 13337 and five publication grants. For the live simulation choose a fresh writable private directory and matching socket path. Run [setup and the six readings](docs/quickstart.md) in order. Setup signs in and sends a real initial turn. Start broker, MQTTMCP, check the binding, join in CodexUI and start the independent MQTTCLI monitor before publishing. Keep the system isolated from equipment.

For ordinary tools, start the [private broker](../mqttbroker/docs/examples/private.conf) with `mqttbroker --config-file mqttbroker/docs/examples/private.conf` from the repository root. Configure an MCP host to launch this command with stdio connected.

```bash
mqttmcp \
    --config-file /dev/null \
    mcp \
        --subscribe greenhouse/measurements \
        --resource greenhouse/measurements \
    in-mqtt \
        remote \
            --host 127.0.0.1 \
            --port 18883
```

Publish on `greenhouse/measurements` with [MQTTCLI](../mqttcli/docs/quickstart.md). Ask the client to call `mqtt_wait` with these arguments.

```json
{
    "timeoutMs": 0
}
```

Read `mqtt://latest/topic-greenhouse%2Fmeasurements`. Expect the same sample from the first wait and the resource. Repeat the wait to check that the inbox is empty. The [four-terminal exercise](docs/reference/tools.md) also tests an authorized reply.

## Operating modes

Ordinary tools respond to calls. An agent’s `turn` policy can start inference, `context` records observations without starting a turn and `display` logs locally. Human interactive control can coexist with the MQTT observation grant. A reading can arrive while a person is typing. Do not use ownership of the prompt as a pause switch.

## Configuration

The [launcher](bootstrap/bootstrap.sh) resolves [deployment choices](bootstrap/deployment.schema.json) into native commands. Use [the command reference](docs/bootstrap/MQTTMCP-command-lines.md) to inspect ownership. Edit the [commission](bootstrap/greenhouse/agent.json), [base](bootstrap/greenhouse/base.md), [developer rules](bootstrap/greenhouse/developer.md), [workspace](bootstrap/greenhouse/AGENTS.md), [skill](bootstrap/greenhouse/SKILL.md) and [initial prompt](bootstrap/greenhouse/first-turn.md) together for a new task. Keep instructions out of MQTT payloads.

## Integration with other applications

Send normalized observations from MQTTIntegrator. Record decisions independently with MQTTStore. A second MQTTCLI subscriber proves which topics really received requests. The [comparative study](docs/comparative-study/README.md) examines other ways to arrange MQTT and AI applications.

## Operation and maintenance

Record the confirmed conversation ID. Restart with that profile and skip creation. Capacity, minimum interval, age and byte limits bound pending work. Bursts can leave fewer turns than publications. Inspect counters and the actual conversation after a disconnect. Never automatically repeat a possibly submitted observation or dose.

## Security

Keep a dedicated profile, distinct credentials for ordinary and agent calls, narrow grants and private listeners. Use HTTPS with verified trust across a network boundary. Constrain output in the server even when the skill lists only safe topics. Avoid entering secret values in the creator or sharing private runtime directories.

## Troubleshooting

If the broker is connected but nothing happens, check the subscription acknowledgement, retention policy, conversation ID, controller, provider and binding readiness. For a missing reply check the tool result and independent subscriber. See [agent recovery](docs/reference/agent.md), [tool semantics](docs/reference/tools.md), [qualification](docs/qualification-agent.md) and [design boundaries](docs/design/README.md).

## Detailed documentation and downloads

[Documentation index](docs/README.md#banner) · [Shared deployment and security](../docs/guides/deployment.md#banner)

| Guide | Download |
| --- | --- |
| [Quickstart](docs/quickstart.md) | [PDF](docs/quickstart.pdf) |
| [User’s Guide](docs/user-guide.md) | [PDF](docs/user-guide.pdf) |
| [Operator’s Guide](docs/operator-guide.md) | [PDF](docs/operator-guide.pdf) |
| [System Guide](docs/system-guide.md) | [PDF](docs/system-guide.pdf) |

<!-- snodec:begin footer -->
Copyright © Volker Christian and contributors. MQTTSuite is dual-licensed under **[MIT](../LICENSE-MIT) OR [GPL-3.0-or-later](../LICENSE-GPL-3.0-or-later)**. SNode.C and bundled dependencies retain their own licensing terms.

Maintainer: [Volker Christian](https://github.com/VolkerChristian#banner). [Organization](https://github.com/SNodeC#banner) · [Contributing](../README.md#contributing) · [Security](https://github.com/SNodeC/.github/blob/main/SECURITY.md)
<!-- snodec:end footer -->
