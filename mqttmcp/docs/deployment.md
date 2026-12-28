<!-- snodec:begin page-header -->
<a id="banner"></a><a id="page-overview"></a>
<p><picture><source media="(max-width: 640px)" srcset="../../docs/media/nav/banner-mqttmcp-compact.svg"><img src="../../docs/media/nav/banner-mqttmcp.svg" alt="MQTTSuite — MQTTMCP" width="100%"></picture></p>
<p><a href="README.md#banner" title="Up to Guides"><picture><source media="(prefers-color-scheme: dark)" srcset="../../docs/media/nav/up-guides-dark.svg"><img src="../../docs/media/nav/up-guides-light.svg" alt="Up to Guides" title="Up to Guides" width="160" height="28"></picture></a><a href="https://github.com/VolkerChristian#banner" title="Volker Christian account"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../docs/media/nav/account-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../docs/media/nav/account-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../docs/media/nav/account-dark.svg"><img align="right" src="../../docs/media/nav/account-light.svg" alt="Volker Christian account" title="Volker Christian account"></picture></a><a href="https://github.com/SNodeC#banner" title="SNode.C organization"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../docs/media/nav/organization-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../docs/media/nav/organization-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../docs/media/nav/organization-dark.svg"><img align="right" src="../../docs/media/nav/organization-light.svg" alt="SNode.C organization" title="SNode.C organization"></picture></a><a href="../../README.md#banner" title="MQTTSuite repository"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../docs/media/nav/repository-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../docs/media/nav/repository-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../docs/media/nav/repository-dark.svg"><img align="right" src="../../docs/media/nav/repository-light.svg" alt="MQTTSuite repository" title="MQTTSuite repository"></picture></a><br clear="all"></p>
<!-- snodec:end page-header -->

# Who starts the Codex bridge?

Imagine closing CodexUI to take your laptop home. Should the next greenhouse reading still reach the agent? The answer depends on which program started the bridge. A bridge that belongs to the window goes away with it. In Mara’s installation, MQTTMCP stays in the nursery and keeps the bridge running.

Open `mqttmcp/bootstrap/greenhouse/deployment.json` in the checkout. In the `bridge` object, `owner` tells you who starts the bridge. The `transport` and `path` fields tell a second program, such as CodexUI, how to join it. Now look at `app-server`. Its transport describes a different connection, between the bridge and Codex. The [deployment schema](../bootstrap/deployment.schema.json) lists the available settings.

The examples below are alternatives. For a first greenhouse installation follow [A day in the tomato greenhouse](quickstart.md). To try another arrangement, open the corresponding deployment file in the first column and keep it beside its configuration files.

| Deployment | Bridge lifetime | Controller use |
|---|---|---|
| [Listening bridge](../bootstrap/deployment.json) | Its launcher or service manager starts and stops it. CodexUI can connect and disconnect. | A separate `codex-controller` can acquire control for interactive use. In shared mode MQTTMCP may also submit observations to its assigned thread. |
| [Controller-owned private bridge](../bootstrap/deployment.controller.json) | The terminal starts one bridge on private pipes. | Run the controller role for an interactive terminal. |
| [CodexUI-owned private bridge](../bootstrap/deployment.codexui.json) | CodexUI starts the bridge and owns the pipes and child process. | There is no listener for a separate controller. Use this profile for interactive work. |
| [Local TCP and TLS](../bootstrap/deployment.local.json) | A listening bridge starts its app-server. | The [four local files](operator-guide.md#prepare-the-four-local-files) connect the terminal to the bridge and the gateway to the broker. |
| [Distributed hosts](../bootstrap/deployment.distributed.json) | Each service starts separately. | [Place the files](operator-guide.md#place-the-distributed-files) on the hosts that use them. |
| [Greenhouse](../bootstrap/greenhouse/deployment.json) | MQTTMCP owns the bridge and the bridge starts the app-server. | CodexUI uses the Unix listener while the agent uses private pipes. |

By default a private deployment with a `controller` object gives that terminal process ownership of the bridge. Omitting the object selects CodexUI. A listener requires `controller` or `codex-ui`. Give the bridge an explicit owner to add a private pipe alongside the listener. Without an owner the listener runs independently.

For a complete example open [Reading a deployment description](operator-guide.md#reading-a-deployment-description). Chapter 3 of the Operator’s Guide walks through the controller file and the schema together, then explains [each available field](operator-guide.md#which-settings-belong-together). Chapter 4 follows the [nine greenhouse files](operator-guide.md#take-over-maras-installation) through setup. To check a field in the formal definition, open the [complete schema](operator-guide.md#complete-deploymentschemajson).

## Select a role

Prepare the [private working copy](quickstart.md#3-prepare-the-desktop) and open a Bash terminal in `mqtt-work`. A relative `path` on a Unix bridge or app-server starts in the folder containing its deployment. A `bridge.path` of `case/run/bridge.sock` in `greenhouse/deployment.json` therefore points to `greenhouse/case/run/bridge.sock` from this terminal. A **role** is the part of the installation you want the launcher to start. Use `./bootstrap.sh ROLE [deployment.json] [options]` with `mqttbroker`, `mqttmcp`, `app-server`, `bridge`, `codex-ui` or `controller` in place of `ROLE`. If you leave out the file, the launcher reads `deployment.json` beside the script. The [Operator’s Guide](operator-guide.md#4-bootstrap-reference) also describes `setup`, `check`, `session` and `certificates`.

The default `deployment.json` selects a listening bridge and three independently started roles. The private terminal example uses `deployment.controller.json` and starts two roles. The [numbered scenarios](bootstrap/MQTTMCP-bootstrap.md) use short scripts that invoke this launcher with their own deployment files. Use `--verbose` during startup to inspect native options. Preview the default deployment with the same broker port override on the listener and its client.

```bash
./bootstrap.sh mqttbroker --mqttbroker-port 18883 --dry-run
./bootstrap.sh bridge --mqttbroker-port 18883 --dry-run
./bootstrap.sh controller --dry-run
```

In this deployment the bridge starts the app-server, which starts MQTTMCP. Start either child separately only when its configured transport provides a listener. Use `./bootstrap.sh --help` for the endpoint options.

## Endpoint defaults

You can omit `transport`, `family` and `security` in the [default deployment](../bootstrap/deployment.json). The launcher applies command-line overrides first and fills in missing values from the schema. Each client uses the settings of the listener it contacts.

| Endpoint | Default | Other choices |
|---|---|---|
| MQTTBroker | TCP with TLS on `127.0.0.1:8883` | `legacy` selects plain MQTT on port 1883. |
| MQTTMCP | stdio | `http` selects HTTPS on port 3338. Adding `"security": "legacy"` selects HTTP on port 3337. |
| Codex app-server | stdio | Unix socket or `ws` on port 4500. The app-server has no WSS listener, so WS requires explicit `"security": "legacy"`. |
| Codex bridge | TCP with TLS on `127.0.0.1:4600` | WebSocket, Unix socket, Bluetooth RFCOMM or a private stdio connection. TCP, WebSocket and RFCOMM default to TLS. |

IP endpoints default to `ipv4`. The bridge and app-server also support `ipv6`, with `::1` as the default host. Both IP connections of this MQTTMCP build use IPv4. An explicit host or port takes precedence over a derived default. Omit IP and security fields on stdio and Unix sockets.

Use the same overrides on both sides of a connection. For example, these commands preview a bridge and controller using WSS over IPv6.

```bash
./bootstrap.sh bridge --bridge-transport ws --bridge-family ipv6 --dry-run
./bootstrap.sh controller --bridge-transport ws --bridge-family ipv6 --dry-run
```

## Local test certificates

For a loopback test, choose a new directory outside the checkout. Its parent must already exist. The first command below creates a separate seven-day self-signed certificate and private key for each TLS listener using [OpenSSL req](https://docs.openssl.org/3.6/man1/openssl-req/). The remaining commands preview how the default deployment uses them.

```bash
tls_dir="$PWD/mqttmcp-test-tls"
./bootstrap.sh certificates --tls-dir "$tls_dir"
./bootstrap.sh mqttbroker --tls-dir "$tls_dir" --dry-run
./bootstrap.sh bridge --tls-dir "$tls_dir" --dry-run
./bootstrap.sh controller --tls-dir "$tls_dir" --dry-run
```

Use the same deployment file and overrides for certificate creation and startup. The launcher refuses to overwrite an existing directory. It restricts the directory and keys to the current user. Only the server command receives the path to its private key. Ordinary startup never generates keys or installs certificates.

For remote endpoints, configure certificates and trust in the applications' native configuration files and omit `--tls-dir`. When MQTTMCP serves HTTPS, configure the Codex client's trust separately, even for a loopback test. The app-server also needs `MCP_BEARER_TOKEN` to match the MQTTMCP token configuration.

## Private graphical session

Codex Manager retains the profile and passes the launch instructions to CodexUI. It starts neither a second bridge nor a separate readiness client on the private pipes. CodexUI establishes readiness over its own connection and shuts down its child when the session ends.

In the graphical example, three independent stdio relationships happen to form a single process tree.

```text
CodexUI
└── codex-bridge
    └── codex app-server
        └── mqttmcp
```

The broker runs separately. If the app-server uses WebSocket instead, the bridge connects to the existing app-server. Closing CodexUI then stops its bridge and leaves that independent app-server running. The same ownership rule applies to MQTTMCP over HTTP or HTTPS.

Omit `controller` and all listener settings from a CodexUI-owned private bridge deployment. The following check runs from `mqtt-work` and starts no processes from the deployment.

```bash
./bootstrap.sh bridge deployment.codexui.json --dry-run
./bootstrap.sh codex-ui deployment.codexui.json --dry-run
```

The script reports CodexUI ownership. A standalone bridge or controller start is rejected. Use a listener for explicit handover.

For a listening profile, Manager runs the selected `codex-controller` executable with the `codex-controller` application options `--json`. This readiness check does not arm observation processing. Manager retains the account sign-in flow for listeners. For private stdio, sign in with the profile’s Codex environment before launching CodexUI.

## Private terminal session

Use [deployment.controller.json](../bootstrap/deployment.controller.json) with an authorized native `controller.conf` beside it. Configure the broker, MQTTMCP topic grant, provider and workspace for your installation. The controller role includes the entire child command. Do not start a separate bridge or attach a UI to those pipes.

For a terminal that displays JSON replies, save these two lines as `controller.conf` in the same folder as the deployment. Leave the bridge endpoint to the launcher.

```ini
[codex-controller]
json=true
```

In `mqtt-work` create a private `probes` directory for this trial. Run `realpath probes` and keep the result to paste in place of `WORKSPACE` at the controller prompt. Preview the controller. Check that it starts the bridge over private pipes. Run the second command only when the profile and broker are ready.

```bash
./bootstrap.sh controller deployment.controller.json --dry-run
./bootstrap.sh controller deployment.controller.json
```

The terminal supports interactive commands and exits on EOF. For a private session use `start --cwd WORKSPACE` or `resume <id>`. Use `turn <id> Check the reading` or select an installed skill with `turn <id> --skill review-probe -- Check the reading`. For a shared bridge launch `bridge` and `controller` separately, then use `release` for handover and `quit` to close the terminal.

For unattended observation follow [MQTTMCP agent setup](reference/agent.md). For the greenhouse, launch the HTTP gateway with its own agent credential. Its registration belongs to the prepared profile. An agent over MCP stdio instead runs when the host starts a child. Give that agent a separate path to its bridge.

Inspect `codex-controller --config-file controller.conf -S` for the endpoint and selected instances. In Manager use **Check installed transports** and inspect the launch instructions.

## CodexUI command line

Codex Manager translates the selected bridge endpoint into a named SNode.C client instance. CodexUI already requires exactly one enabled outgoing instance. Its default is `codex-ui-unix`. The examples use `--config-file ""` to isolate the command from saved settings.

### Connect to a listening bridge

The Unix command assumes the greenhouse bridge is listening. Start in `mqtt-work`. The existing instances use the `remote` section for the address and the `tls` section for trust settings. The WebSocket path belongs to the `codex-ui` application subcommand. Closing the frontend leaves the listening bridge running.

```bash
codex-ui \
    --config-file "" \
    codex-ui-unix \
        remote \
            --sun-path "$PWD/greenhouse/case/run/bridge.sock"

codex-ui \
    --config-file "" \
    codex-ui-unix \
        --disabled=true \
    codex-ui-tls-ipv4 \
        --disabled=false \
        remote \
            --host 127.0.0.1 \
            --port 4600 \
        tls \
            --ca-cert "$tls_dir/bridge.crt" \
            --sni localhost

codex-ui \
    --config-file "" \
    codex-ui \
        --bridge-websocket-endpoint /codex \
    codex-ui-unix \
        --disabled=true \
    codex-ui-wss-ipv6 \
        --disabled=false \
        remote \
            --host bridge.example.org \
            --port 4600 \
        tls \
            --ca-cert-dir-use-default=true \
            --sni bridge.example.org
```

For plain TCP use `codex-ui-ipv4` or `codex-ui-ipv6`. Plain WebSocket uses `codex-ui-websocket-ipv4` or `codex-ui-websocket-ipv6`. Bluetooth builds provide `codex-ui-rfcomm` and `codex-ui-rfcomm-tls` with `remote --host ADDRESS --channel NUMBER`. Select only transports available in the build.

### Launch a private bridge over stdio

From `mqtt-work` create an empty `bridge.conf` with `touch bridge.conf` for this example. If the file exists, inspect its contents before launching the child.

The `codex-ui-stdio` client and `codex-bridge-stdio` server use SNode.C stdio. Both instances are disabled by default.

```bash
codex-ui \
    --config-file "" \
    codex-ui-unix \
        --disabled=true \
    codex-ui-stdio \
        --disabled=false \
        remote \
            --exec 'codex-bridge --config-file bridge.conf --daemonize=false codex-bridge --disabled=true codex-bridge-stdio --disabled=false'
```

The inner `codex-bridge --disabled=true` disables the bridge's default Unix listener. The bridge's connection to its app-server remains independently configurable through `codex --app-server-transport`. A managed deployment can supply a native bridge configuration file in the child command.

Manager passes the complete child command as one `--exec` value using SNode.C's CLI11 quoting rules. The stdio client executes the program directly and owns its lifetime. Reserve the child's stdin and stdout for the frontend protocol and send diagnostics to stderr. Report an invalid selection, missing program or launch failure without falling back to another transport. Configuration inspection must never start a child.
