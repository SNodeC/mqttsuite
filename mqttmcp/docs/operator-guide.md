# MQTTMCP — Operator’s Guide

*Commissioning MQTT tools, autonomous observations and replies*

Copyright © 2026 Volker Christian · [me@vchrist.at](mailto:me@vchrist.at)

A temperature reading reaches the broker. Should it wait for someone to ask, appear in a conversation, or start a turn that can publish a reply? Choose the intended outcome before you grant access or start a service.

For a new installation, use chapters 1–4 to choose the owners and prepare their files. Chapter 5 takes a single test reading from the broker to an ordinary client, then to an agent. The first check needs no model account. The last checks a reply on a separate subscriber.

For an existing site, choose the procedures in chapters 6–9 that match your hosts. Chapters 10–14 cover limits, control, maintenance and recovery. Use the [Bootstrap Guide](bootstrap/MQTTMCP-bootstrap.md) for numbered launch scripts and the [System Guide](system-guide.md) to trace an exchange across processes.

## 1. Preparing the installation

Start with the MQTT broker’s operator. Obtain a reachable address, the required trust material, a client identity and permission to use a test topic. If you operate the broker yourself, reserve a listener and choose a test topic that no production application consumes.

![MQTTMCP owns the broker connection. An ordinary client calls tools through MCP. The optional agent also connects to a Codex bridge and can submit a reading without a tool call.](figures/mqttmcp-peers.svg)

Install MQTTMCP on the host that starts it over stdio or on the host that provides the HTTP(S) listener. Each process has its own MQTT connection. Give it a distinct client ID.

For Codex, decide who should control the bridge. The interactive terminal and CodexUI can take control for a person. For automatic observations the AISuite agent inside MQTTMCP must hold it. An operator can still follow the same conversation in CodexUI.

### Selecting compatible components

The procedures target MQTTSuite 2 with SNode.C 7 and, for the integrated agent, AISuite 4. Record the actual revisions, install prefixes and build options. Two executables can report the same framework version and expose different tools or transports.

| Installation | Required capabilities |
|---|---|
| Ordinary tools | MQTTMCP with SNode.C MQTT, MCP, HTTP and TLS support. The default build needs no AISuite installation. An agent-capable executable also runs ordinary tools when the agent options are omitted. |
| Automatic observations | Build with `-DMQTTMCP_AGENT=ON` against AISuite 4. Install `codex-bridge` and a compatible Codex app-server. Check WebSocket support on both sides before choosing WS or WSS. |
| Local acceptance | Linux, Bash, jq, OpenSSL with `req -addext`, `ss`, MQTTBroker, MQTTCLI and `snodec-mcp-client`. The role launcher reads its schema and jq program beside the script. |
| Interactive Codex | Use `codex-controller` for a terminal or CodexUI for a graphical session. Codex Manager can operate the selected profile. Neither is required as a second controller for the agent. |
| Claude Code | Use ordinary tools or a dedicated stdio channel. Check the client’s channel eligibility separately. |

MQTTBroker combines overlapping subscription matches per client. Verify a broad ordinary filter and an exact commission with a single test publication. Equal values alone cannot identify duplicates.

An application account may send observations and conversation history to the provider and incur charges. Use synthetic data for commissioning. Reserve the test topics and leave actuators disconnected.

> **Check the installed program.** Run `mqttmcp mcp --help` under the service account. Look for `--agent-config` and `--agent-token-file` when deploying an agent. Check the path with `command -v mqttmcp` if either option is missing.

### Installing and checking a native build

Start at the MQTTSuite root with matching sibling sources, initialized submodules, Ninja and the native dependencies in the [build instructions](../../docs/guides/build-from-source.md). Use fresh private prefixes for this toolchain. Build the framework before its consumers.

```bash
build_root="$PWD/../build/codex"
framework="$build_root/snode.c/mqttmcp-operator"
aisuite="$build_root/AISuite/mqttmcp-operator"
suite="$build_root/mqttsuite/mqttmcp-operator"

cmake -S ../snode.c -B "$framework" -G Ninja \
  -DSNODEC_BUILD_APPS=ON -DSNODEC_BUILD_TESTS=OFF \
  -DCMAKE_INSTALL_PREFIX="$framework/stage"
cmake --build "$framework" --parallel 4
cmake --install "$framework"

cmake -S ../AISuite -B "$aisuite" -G Ninja \
  -DCMAKE_PREFIX_PATH="$framework/stage" \
  -DAISUITE_BUILD_APPS=ON -DCMAKE_INSTALL_PREFIX="$aisuite/stage"
cmake --build "$aisuite" --parallel 4
cmake --install "$aisuite"

cmake -S . -B "$suite" -G Ninja -DMQTTMCP_AGENT=ON \
  -DCMAKE_PREFIX_PATH="$aisuite/stage;$framework/stage" \
  -DCMAKE_INSTALL_PREFIX="$suite/stage"
cmake --build "$suite" --parallel 4
cmake --install "$suite" --component mcp
```

For the standalone build skip AISuite, select `-DMQTTMCP_AGENT=OFF` in a separate build directory and supply only the framework prefix. The `mcp` component installs MQTTMCP. The broker and CLI below run from the build tree. Adapt `lib` to the installation layout.

```bash
export PATH="$suite/stage/bin:$suite/mqttbroker:$suite/mqttcli:$PATH"
export PATH="$aisuite/stage/bin:$framework/src/apps/mcp:$PATH"
export LD_LIBRARY_PATH="$aisuite/stage/lib:$framework/stage/lib"
export MQTTBROKER_HTML="$PWD/mqttbroker/html"
command -v mqttbroker mqttcli snodec-mcp-client mqttmcp
ldd "$(command -v mqttmcp)"
mqttmcp mcp --help
cd mqttmcp/bootstrap
./bootstrap.sh --help
```

Check the resolved libraries and executables. Carry this environment into every test terminal. For the agent also check `codex` and `codex-bridge`. Run subsequent launcher commands from `mqttmcp/bootstrap`.

## 2. Selecting a deployment

Decide first who must remain available when a user closes a window. An HTTP(S) service can keep its MQTT session while clients come and go. An app-server that starts MQTTMCP over stdio controls the child’s lifetime.

![Choose a broker, a process owner and an AI host. Combine the relevant procedures when those responsibilities belong to different people.](figures/deployment-selection.svg)

The letters identify procedures in this guide. Start with **A** for a local test, **B** for an existing broker or **C** for a separate MCP service. **D** distributes services, **E** separates applications, **F** adds a graphical frontend and **G** covers Claude Code.

The Bootstrap Guide numbers complete deployments. In `1` through `8`, suffix `.1` selects an agent and `.2` ordinary tools. In `9` through `11` MQTTMCP starts its bridge, which requires the agent. Choose one set of launch instructions per installation.

An app-server can launch several stdio children. Each can subscribe and attempt control. Check client IDs and filters. For one shared consumer, register a single HTTP(S) endpoint.

### Allocating startup and shutdown responsibility

![A parent starts a child over private pipes. A listener has its own owner and can outlive a connecting client.](figures/process-ownership.svg)

| Arrangement | Who starts what |
|---|---|
| Private MCP stdio | Codex app-server or another MCP client starts MQTTMCP when needed. The child uses the host’s registration. An agent child also needs its own path to the bridge. |
| HTTP(S) service | Start MQTTMCP independently. Register its URL with the app-server. Keep the service and its broker identity under one owner. |
| Listening bridge | Start the bridge through its service owner. The agent and CodexUI can connect separately. Check which frontend holds control. |
| Private bridge | The terminal, CodexUI or MQTTMCP starts its child. A second frontend can join only if the bridge also exposes a listener. |
| Codex app-server | The bridge starts its stdio child or connects to an existing listener. The app-server owns its profile and MCP registrations. |

## 3. Configuration and ownership

Keep the durable application files separate from the login session. A service restart should find the same deployment, account and workspace even when its socket directory has been recreated.

![The operating account needs access to several directories. Only the application workspace is intended to provide project material to the conversation.](figures/operational-directories.svg)

Store the deployment and its native configuration files in a directory controlled by the operator. Restrict credentials and private keys to the accounts that need them. Keep provider profiles, signing material and service configuration outside the workspace.

With `conversation` set to `new` the gateway checks for an existing absolute workspace directory. The app-server must also be able to use that path. When attaching by ID, verify the workspace on the app-server host. The agent checks the selected conversation without replacing its working directory.

Use a private, account-owned `XDG_RUNTIME_DIR` with mode `0700` for transient files. Arrange for the service environment to supply it independently of a desktop login.

### Changing the right setting

![One MQTTMCP process holds ordinary messages and the agent’s commissions. The same MQTT connection can serve both roles.](figures/mqttmcp-runtime.svg)

| Setting | Owner and file |
|---|---|
| Launch order and peers | The selected Bootstrap scripts or a deployment JSON file and `bootstrap.sh`. |
| MQTT identity and broker access | MQTTMCP native `session` settings and the selected `in-mqtt` or `in-mqtts` instance. |
| Tool access and limits | The native `mcp` section holds permissions, token paths and inbox limits. |
| Automatic work | `--agent-config` names a separate JSON file containing the conversation, policy, source grants and commissions. The corresponding `agent-` instance supplies the bridge address. |
| Model and task | The app-server account selects `CODEX_HOME`, workspace and MCP registration. Instructions describe what to do. The tool policy and topic grants determine what can be done. |

Before upgrading, save the configuration with its matching executables. List the approved inputs in the agent file and check them with `display` before enabling turns.

### Reading a deployment description

The role launcher reads a deployment description. This file differs from the agent configuration. Use `deployment.controller.json` for a private interactive terminal, `deployment.codexui.json` for a private graphical owner and `deployment.json` for a listening bridge. File references and site addresses require local preparation.

| Field | How to supply it |
|---|---|
| `mqttbroker`, `mqttmcp`, `app-server`, `bridge` | Describe all four roles, including services operated elsewhere. A description never starts every role automatically. |
| `controller` and `codex-ui` | Include the clients you need. A listener requires at least one of them. A private stdio bridge defaults to the controller when present and otherwise to CodexUI. |
| `bridge.owner` | Choose `mqttmcp`, `controller` or `codex-ui` for a child bridge. A non-stdio transport then provides an additional listener. Omit the owner to start a listening bridge independently. |
| `command` | One executable. A bare name uses the launch environment’s `PATH`. A relative name containing a slash resolves from the JSON directory. |
| `config` | Native file for broker, MQTTMCP, bridge or either frontend. The launcher otherwise selects `/dev/null`. Relative paths start at the JSON directory. |
| `app-server.codex-home` | Selects `CODEX_HOME` for this app-server. Relative paths also start at the JSON directory. Otherwise export a dedicated `CODEX_HOME` before launch. |
| `mqttmcp.args` | A stdio-only array of individual strings appended to the MCP arguments. A leading `--config-file` and path supply `config` instead. Specify it only once. |
| Endpoint fields | Use `transport` and, where applicable, `family`, `security`, `host` and `port`. Unix sockets use `path`. RFCOMM uses `host` and `channel`. A WS bridge may set `endpoint`. |

### Choose the lifetime before the address

A grower who wants reports after the office closes needs a gateway that survives the window. In `greenhouse/deployment.json`, `bridge.owner` is `mqttmcp` and the bridge transport is `unix`. The gateway starts the child on private pipes. Only the window needs the listener. For a terminal that should disappear with its private conversation service, use `deployment.controller.json` instead.

An agent that joins someone else’s bridge needs a Unix or IP listener. If the gateway owns the bridge and Codex starts the gateway over stdio, operate the app-server independently. Otherwise each member of the chain would be waiting for its own parent to start.

**Supply the native settings**

| Field | What the launcher passes on |
|---|---|
| `mqttbroker.ca` and `sni` | The broker client’s trust file and expected TLS server name. Set them together for an existing secured broker. Keep the server’s key on the broker host. |
| `mqttmcp.session` | Client identity, keep-alive, QoS, session retention and store. Choose a different identity for each simultaneous connection. |
| `mqttmcp.mcp` | Native keys for inbox and payload limits, acknowledgement timeout, subscription and publication grants, resources and retained output. Arrays produce repeated options. Use absolute paths for native file options. |
| `mqttmcp.agent` | Path to a native agent file. In a prepared deployment it points to the template used to write `run/agent.json`. Omit this field for ordinary tools. |

For a deployment without `setup` the operator supplies any HTTP token files, the agent’s actual conversation and its matching transport. Check these against the native settings in chapters 10 and 11. For a prepared deployment leave the token files and the extra stdio `args` out of the description. Setup manages those parts of the registration.

Validate proposed files against `deployment.schema.json`. Preview the actual roles as well. The launcher applies overrides, resolves defaults and checks combinations with `deployment.jq`. It performs only part of the validation a JSON Schema processor provides.

## 4. Bootstrap reference

Run `./bootstrap.sh ROLE [deployment.json] [options]`. Put the optional file immediately after the role. Without it, the script reads `deployment.json` beside itself. The role runs in the foreground. With a prepared profile, the launcher also reports startup and the final exit status. Use a separate terminal or service for each independently operated role.

![The controller profile defaults to TLS on 8883. Both previews override that port. The controller starts its private bridge and MQTTMCP runs below the app-server.](figures/bootstrap-resolution.svg)

```bash
./bootstrap.sh mqttbroker deployment.controller.json \
  --mqttbroker-port 9883 --dry-run
./bootstrap.sh controller deployment.controller.json \
  --mqttbroker-port=9883 --dry-run
```

Check the broker’s local address and the remote address in the MQTTMCP command. If the change is permanent, put it in the shared deployment file and retire the overrides together.

When changing a listener, preview the client as well. A preview of `bridge` with a private frontend identifies its owner. Preview the named owner to see the child command in `--exec`.

### Choosing the role to start

| Role | Result |
|---|---|
| `mqttbroker` | Starts `mqttbroker` with the selected MQTT listener enabled and the other standard broker listeners disabled. |
| `mqttmcp` | Starts `mqttmcp` as an HTTP or HTTPS service. For stdio, preview the child and start its parent. |
| `app-server` | Runs Codex on a Unix or IP WebSocket listener. A bridge starts its own stdio app-server. |
| `bridge` | Runs a listening `codex-bridge` and starts or contacts its app-server. A private bridge requires its frontend. |
| `controller` | Runs the interactive `codex-controller`. It starts a private bridge or contacts a listener. The agent runs inside MQTTMCP. |
| `codex-ui` | Runs the window. It launches an owned bridge or connects to the selected listener. |
| `setup` | Creates the private files and registers `mqtt`. Use once, before the service roles, for a deployment with a `setup` section. |
| `check` | Reads the saved ID and checks any agent file. For HTTP it calls `mqtt_status` and `mqtt_subscriptions`. For an HTTPS agent it reads the readiness file. |
| `session` | Resumes the selected thread on a Unix app-server. In scenario 11.1 this is an optional client. Codex decides when to launch stdio tools. |
| `certificates` | Creates test certificates in a new directory specified by `--tls-dir`. Exits after creation. |

### Command-line options

Replace `ROLE` below with `mqttbroker`, `mqttmcp`, `app-server` or `bridge`. Both `--option value` and `--option=value` work for valued options. The last supplied value for a field wins.

| Option | Effect |
|---|---|
| `--ROLE-transport` | Select an allowed transport for that endpoint. |
| `--ROLE-family` | Select `ipv4` or, where supported, `ipv6`. |
| `--ROLE-security` | Select `tls` or `legacy`. The latter uses cleartext. |
| `--ROLE-host` | Set a host name or address without scheme, path or IPv6 brackets. RFCOMM takes a Bluetooth address. |
| `--ROLE-port` | Set a decimal IP port from 1 to 65535. |
| `--tls-dir DIR` | Use loopback test files. Relative paths start at the current working directory. |
| `--verbose` | Show the launch on stderr. SNode.C programs also report the options supplied by the launcher with `--command-line=standard`. |
| `--device-auth` | Ask Codex for device authentication during setup. |
| `--signed-in` | Continue a prepared sign-in before the first creation attempt. Do not combine with device authentication. |
| `--dry-run` | Preview commands or certificate paths. Extra stdio arguments are counted and omitted. No service starts. |
| `-h`, `--help` | Show usage, alone or after a role. |

Consider a technician moving the greenhouse broker for a test. The MQTTMCP gateway still needs to connect to the broker after it moves. Before starting either process, check the change from both sides.

```bash
./bootstrap.sh mqttbroker greenhouse/deployment.json \
  --mqttbroker-port 18884 --dry-run
./bootstrap.sh mqttmcp greenhouse/deployment.json \
  --mqttbroker-port 18884 --dry-run
```

The broker’s `local` section and the gateway’s `remote` section should now name the same port. The override expires with each invocation. A separately launched sensor and monitor must also use the test port. Leave the file unchanged if you want to return to the original port on the next start.

### Prepare a profile without losing its identity

The numbered terminal scripts all call the same `bootstrap.sh`. Their deployment files describe what to prepare and where to find it after a restart. Start with a preview. This one shows which tool address the greenhouse conversation will use.

```bash
./bootstrap.sh setup greenhouse/deployment.json --dry-run
./bootstrap.sh mqttmcp greenhouse/deployment.json --dry-run
```

**For a new conversation**, choose a `setup.name` and a fresh private `setup.directory`. Point `setup.instructions` at a directory with `base.md`, `developer.md`, `AGENTS.md` and `first-turn.md`. Include `SKILL.md` for a workspace procedure. Read these files first. The setup trusts the new workspace. It uses a dedicated Codex home under the private directory, signs in and sends a billable opening turn before it registers the server. Set `setup.approve` to true only if unattended publication is intended. Limit the destinations independently.

**For an existing conversation**, set `setup.thread` to the ID copied from CodexUI, `setup.workspace` to its working directory and `app-server.codex-home` to the signed-in, dedicated profile that owns it. Supply the setup directory, name and instructions path as above. The existing profile keeps its instructions. Setup checks the conversation and workspace, skips the opening turn and adds the registration. Resolve an existing `mqtt` registration first.

**On restart**, keep the private directory. The file `thread-id` identifies the conversation. The saved registration names either a URL or the complete command for a stdio child. Changing a launch override does not rewrite it. If you move an endpoint, compare the new preview with `codex mcp get mqtt` in that profile and update the registration before restarting the provider. A changed agent template also requires a deliberate update of the bound file. Never repeat setup to repair an uncertain creation.

Use `--verbose` when a real launch differs from the preview. The launcher runs a separate native inspection with `/dev/null` in place of the configuration file, then starts the application with its real file. Read that file separately. Keep secrets in private files or environment variables. A saved ID or readiness file alone cannot prove that a current process is receiving messages.

### Supported endpoints and defaults

| Role and transport | Listener and client |
|---|---|
| `mqttbroker` · `tcp` | IPv4. MQTT over TLS on 8883, or plain MQTT on 1883. MQTTMCP connects to this address. |
| `mqttmcp` · `stdio` | Default. The MCP client starts the executable locally. |
| `mqttmcp` · `http` | IPv4. HTTPS on 3338, or HTTP on 3337. The MCP path is `/mcp`. |
| `app-server` · `stdio` | Default. The bridge starts Codex as a child. |
| `app-server` · `unix` | Absolute socket `path` shared by the server and bridge. |
| `app-server` · `ws` | IPv4 or IPv6 on 4500. Explicit `security: legacy` is required. This listener has no WSS mode. |
| `bridge` · `tcp` | Default. TLS or plain TCP on 4600, IPv4 or IPv6. |
| `bridge` · `ws` | WSS or plain WS on 4600, IPv4 or IPv6. `endpoint` defaults to `/codex` and must begin with a slash. |
| `bridge` · `unix` | Absolute socket `path` in a protected local directory. |
| `bridge` · `rfcomm` | Bluetooth address and channel 1–30, TLS or plain. Omit IP family and port. Verify hardware support locally. |
| `bridge` · `stdio` | Only the parent has access to the private pipe. To add a listener, select its transport and specify the parent separately with `owner`. |

IP defaults are `ipv4` and `127.0.0.1`, or `::1` for `ipv6`. Security defaults to `tls` where applicable. A supplied port survives a change of security mode. Omit network fields entirely for Unix and stdio. Edit JSON for socket paths, WS paths, channels, commands, arguments and files. A transport override leaves existing fields in place and can make them invalid.

For example, the following preview uses the default listening deployment and moves the bridge to IPv6 loopback. The app-server remains a private stdio child.

```bash
./bootstrap.sh bridge --bridge-family ipv6 --bridge-port 4601 --dry-run
./bootstrap.sh controller --bridge-family ipv6 --bridge-port 4601 --dry-run
```

Only combinations built into the installed programs work. The bootstrap selects TCP for the MQTT leg. A broker’s native MQTT over WS and WSS listeners and the bridge’s WebSocket transport are separate facilities.

### Credentials and trust

![Verify each connection using its own client identity. The Codex account, controller grant, MCP role and MQTT permissions are separate decisions.](figures/application-trust.svg)

Provision the certificate chain and matching private key on each TLS server. Give clients the appropriate trust anchors and expected server name. Keep keys on the host that terminates TLS. Store passwords and tokens in access-restricted files. Avoid passing secret values on command lines. Restrict access to the deployment itself because it selects executable programs.

On HTTP(S), `--token-file` selects the ordinary role. An agent service also requires a different `--agent-token-file`. The role launcher tells Codex to read `MCP_BEARER_TOKEN`. Give the app-server only the credential for its intended role. Protect both files and restart affected processes after rotation. Use HTTPS across hosts.

A local preview cannot check permissions, identity, listener availability, provider access or the contents of native configuration. Test these under the service account. Never include a bearer value, provider profile or complete process environment in a support request.

## 5. A · Commissioning a local installation

Begin with one fresh reading on `ops/check/in`. In A1 an ordinary client inspects it and consumes it. In A2 an agent handles a second reading on the same topic without a consuming tool call. Neither test asks a model to interpret the reading. A3 uses a separate Bootstrap profile to test a real inference and a reply.

![A peek lets the operator inspect the first record. A wait consumes it. If a latest value is configured, it remains readable after the inbox has emptied.](figures/ordinary-inbox.svg)

Use an isolated Linux host. Start three Bash terminals under the same account in `mqttmcp/bootstrap` with the tools from chapter 1 on their paths. A1 uses an MQTT listener with a local test certificate and a loopback HTTP endpoint with a private bearer file. It gives MQTTMCP no publication grant.

> **Existing broker?** Leave it under its owner. Use B to adapt the client endpoint and trust material. Never publish commissioning data on a production input.

### A1 · Preparing the broker and service

In terminal 1, check the operating account and both ports. Expect a private runtime directory owned by this account with mode `700` and no listening sockets in the result. If either port is in use, identify the owner before proceeding.

```bash
id -un
stat -c '%U %a %n' "${XDG_RUNTIME_DIR:?}"
ss -H -ltn 'sport = :8883 or sport = :3337'
```

Create the test files once. Stop if the directory already exists. The deployment selects ordinary MCP over HTTP and keeps the broker on TLS. The exact startup filter gives the ordinary client immediate interest in the test topic.

```bash
(
  set -eu
  umask 077
  run_dir="${XDG_RUNTIME_DIR:?}/mqttmcp-check"
  mkdir -m 700 "$run_dir"
  openssl rand -hex 32 > "$run_dir/ordinary.token"
  jq -S --indent 4 '.mqttmcp = {
      config: "mqttmcp.conf",
      security: "legacy",
      transport: "http"
  }' \
    deployment.controller.json > "$run_dir/site.json"
  cat > "$run_dir/mqttmcp.conf" <<EOF
[session]
client-id="ops-gateway-01"

[mcp]
token-file="$run_dir/ordinary.token"
subscribe="ops/check/in"
resource="ops/check/in"
EOF
  ./bootstrap.sh certificates "$run_dir/site.json" \
    --tls-dir "$run_dir/tls"
  ./bootstrap.sh mqttmcp "$run_dir/site.json" \
    --tls-dir "$run_dir/tls" --dry-run
)
```

Expect one seven-day certificate pair, `mqttbroker.crt` and `mqttbroker.key`. The preview should name the native configuration file, the peer `127.0.0.1:8883` and the listener `127.0.0.1:3337`. It cannot confirm that either endpoint works.

### A1 · Starting the two services

**Terminal 1 · Broker.** Keep the broker in the foreground. Start it from the test directory so any relative state files remain there. The launcher disables the other standard listeners.

```bash
run_dir="${XDG_RUNTIME_DIR:?}/mqttmcp-check"
launcher="$PWD/bootstrap.sh"
(
  cd "$run_dir" &&
  "$launcher" mqttbroker "$run_dir/site.json" --tls-dir "$run_dir/tls"
)
```

**Terminal 2 · MQTTMCP.** Confirm the broker is listening. Start the service and keep this terminal open for its connection and subscription messages.

```bash
run_dir="${XDG_RUNTIME_DIR:?}/mqttmcp-check"
ss -H -ltn 'sport = :8883'
./bootstrap.sh mqttmcp "$run_dir/site.json" --tls-dir "$run_dir/tls"
```

**Terminal 3 · Inspection.** Define this Bash function once. It supplies the selected role’s token only to the client invocation. Use the same terminal for the remaining checks.

```bash
run_dir="${XDG_RUNTIME_DIR:?}/mqttmcp-check"
inspect_gateway() {
  local role=$1
  shift
  MCP_BEARER_TOKEN="$(cat "$run_dir/$role.token")" \
    snodec-mcp-client \
        --config-file /dev/null \
        --log-console stderr \
        client \
            --command call \
            --name "$@" \
        mcp-client-http \
            remote \
                --host 127.0.0.1 \
                --port 3337
}
inspect_gateway ordinary mqtt_status
inspect_gateway ordinary mqtt_subscriptions
```

Wait for `mcpReady` and `connected` to be true. Find `ops/check/in` with `desired` true, `state` equal to `active` and a reported `grantedQos`. Record `eligible`, `consumed`, `buffered` and `dropped`. If the inventory is empty, check the credential and native file before publishing.

### A1 · Proving delivery without a model

In terminal 3, publish a single non-retained sample. The test publisher has its own MQTT identity. The socket option keeps this one-shot client from reconnecting.

```bash
publish_check() {
    mqttcli \
        --config-file /dev/null \
        in-mqtts \
            --disabled=false \
            remote \
                --host 127.0.0.1 \
                --port 8883 \
            socket \
                --reconnect=false \
            tls \
                --ca-cert "$run_dir/tls/mqttbroker.crt" \
                --ca-cert-accept-unknown=false \
                --sni localhost \
            session \
                --client-id ops-publisher-01 \
            pub \
                --topic ops/check/in \
                --message "$1"
}
publish_check 'check-01 21.6 C'
inspect_gateway ordinary mqtt_peek --arguments '{"filter":"ops/check/in"}'
```

### A1 · Check what the inbox keeps

Wait until the peek shows `check-01 21.6 C`. If it returns `empty`, inspect the subscription, broker and counters before sending another sample. Once the value is present, consume it and check the same queue again.

```bash
inspect_gateway ordinary mqtt_wait \
    --arguments '{"filter":"ops/check/in","timeoutMs":0}'
inspect_gateway ordinary mqtt_wait \
    --arguments '{"filter":"ops/check/in","timeoutMs":0}'
inspect_gateway ordinary mqtt_status
```

| Evidence | Expected result on this quiet topic |
|---|---|
| First wait | Same topic, ID and payload as the peek. |
| Second wait | `empty`. A zero deadline consumes an available match immediately. |
| Ordinary counters | `eligible` and `consumed` each rose by one. `buffered` returned to zero. `dropped` did not rise. |
| Latest value | An ordinary resource client can still read `mqtt://latest/topic-ops%2Fcheck%2Fin` until replacement or restart. |

Stop MQTTMCP in terminal 2 with Ctrl+C. Continue to A2 with terminal 1 running and terminal 3 open. To finish here, stop the test broker last. Retire the private test files according to site policy.

### A2 · Commissioning the agent

Reuse the A1 broker and HTTP endpoint. The service will now admit the same topic in two independent ways. The ordinary client retains its inbox. The agent has its own commission with source ID 7. Use a disposable Codex profile for this check.

![The greenhouse example shows the local display path. In this test, source 7 is the probe on `ops/check/in`. Neither reading requires a model turn.](figures/local-display.svg)

In terminal 2 prepare the test profile and a second token. Keep the ordinary credential. The additional credential selects agent operations on the same HTTP service. Use a fresh profile and workspace outside the test runtime directory.

```bash
umask 077
profile=$(mktemp -d "$HOME/ops-profile.XXXXXXXX")
mkdir -m 700 "$profile/codex" "$profile/work"
printf '%s\n' "$profile" > "$run_dir/profile-path"
openssl rand -hex 32 > "$run_dir/agent.token"
```

The next step creates a conversation. A fresh process with `new` asks for another one. Record the returned ID and inspect any uncertain result before restarting.

### A2 · Binding the agent to its own conversation

Continue in terminal 2. Keep the ordinary subscription so you can verify both paths. The new deployment gives the bridge a Unix socket and points the agent at the same listener. The additional token stays in the gateway’s native configuration. Run this preparation once.

```bash
cat > "$run_dir/agent.json" <<EOF
{
    "allowSubscribe": [
        "ops/check/in"
    ],
    "commissions": [
        {
            "documentBytes": 8192,
            "filter": "ops/check/in",
            "name": "probe",
            "qos": 1,
            "rawBytes": 4096,
            "retained": false,
            "source": 7
        }
    ],
    "conversation": "new",
    "policy": "display",
    "startupMs": -1,
    "transport": "unix",
    "workspace": "$profile/work"
}
EOF
printf 'agent-token-file="%s/agent.token"\n' "$run_dir" \
  >> "$run_dir/mqttmcp.conf"
jq -S --indent 4 --arg run "$run_dir" --arg home "$profile/codex" '
    .mqttmcp.agent="agent.json" |
    .bridge = {
        transport: "unix",
        path: ($run+"/bridge.sock")
    } |
    .["app-server"]["codex-home"]=$home |
    .controller={}' "$run_dir/site.json" > "$run_dir/probe.json"
```

In terminal 4, sign in with the saved profile. Once login succeeds, start the listening bridge. It gives its private app-server the registration for this launch. The agent can hold an observation grant while an authorized person inspects the binding.

```bash
run_dir="${XDG_RUNTIME_DIR:?}/mqttmcp-check"
profile=$(cat "$run_dir/profile-path")
export CODEX_HOME="${profile:?Check the saved path}/codex"
codex login
export MCP_BEARER_TOKEN="$(cat "$run_dir/agent.token")"
./bootstrap.sh bridge "$run_dir/probe.json"
```

### A2 · Checking both paths with one reading

In terminal 2, verify the Unix listener and start the same service with its updated native file. With `startupMs` set to `-1` the first broker connection waits for a ready binding. If the broker sees no connection, check the binding first.

```bash
ss -H -lx | grep -F "$run_dir/bridge.sock"
./bootstrap.sh mqttmcp "$run_dir/probe.json" --tls-dir "$run_dir/tls"
```

In terminal 3 compare both views. Look inside `agent` for `controller`, `providerReady` and `bindingReady`. All three must be true. Save `agent.conversation`. Check `connected` and confirm the same active filter in both inventories. The agent row must identify source 7 and owner `configuration`. Record a counter baseline.

```bash
inspect_gateway ordinary mqtt_status
inspect_gateway ordinary mqtt_subscriptions
inspect_gateway agent mqtt_subscriptions
```

Send one new reading. Allow the local display callback to finish before comparing the counters. If needed, repeat the status calls without publishing again.

```bash
publish_check 'check-02 22.1 C'
inspect_gateway ordinary mqtt_peek
inspect_gateway ordinary mqtt_status
inspect_gateway agent mqtt_status
```

| Path | Expected change |
|---|---|
| Ordinary client | The peek shows `check-02 22.1 C`. `eligible` and `buffered` each rise by one. Agent processing leaves the message available. |
| Agent | `matched`, `offered` and `displayed` each rise by one. `inserted` and `started` stay unchanged. Log settings determine whether the INFO message is visible. |
| Agent credential | Status omits ordinary inbox counters. Its holder cannot peek or consume the ordinary sample. |

Stop test inputs. Stop MQTTMCP in terminal 2, then the bridge in terminal 4 and the test broker in terminal 1. Preserve the profile and ID if needed. A thread without persisted history may be unavailable to a fresh provider. Chapter 11 covers reattachment.

### A3 · Verifying inference and publication

Use [Bootstrap scenario 9.1](bootstrap/MQTTMCP-bootstrap.md#start-09-1) for this separate test. Its defaults use an existing plain MQTT broker at `127.0.0.1:1883`, a new signed-in profile and the two topic trees `test/in/#` and `test/out/#`. Reserve both. Check the executable paths in `deployment.json`. The HTML generator can prepare scripts for other paths.

In the setup terminal, starting in `mqttmcp/bootstrap`, run the following once. This step sends an opening turn and saves the real thread ID before registering the tool. It can incur model usage.

```bash
./bootstrap.sh setup scenarios/09/agent/deployment.json
```

Use a separate terminal for each service, starting in `mqttmcp/bootstrap`. The gateway starts the bridge and the bridge starts the app-server. Wait for the bridge listener before opening the window. Run the last command back in the setup terminal.

```bash
./bootstrap.sh mqttmcp scenarios/09/agent/deployment.json
./bootstrap.sh codex-ui scenarios/09/agent/deployment.json
./bootstrap.sh check scenarios/09/agent/deployment.json
```

In CodexUI right-click **MQTT 09.1**, choose **Copy thread ID**, compare with the saved ID and select that row. Leave control with the agent.

Confirm the binding and active commission. In another terminal start the monitor and wait for its subscription acknowledgement.

```bash
mqttcli \
    --config-file /dev/null \
    in-mqtt \
        --disabled=false \
        remote \
            --host 127.0.0.1 \
            --port 1883 \
        session \
            --client-id ops-monitor-09 \
        sub \
            --topic 'test/out/#'
```

### A3 · Check the conversion at the subscriber

In the setup terminal send one fresh input. Leave the monitor running.

```bash
mqttcli \
    --config-file /dev/null \
    in-mqtt \
        --disabled=false \
        remote \
            --host 127.0.0.1 \
            --port 1883 \
        socket \
            --reconnect=false \
        session \
            --client-id ops-publisher-09 \
        pub \
            --topic test/in/freezer/temperature \
            --message '20 °C'
```

Look for this reply on `test/out/freezer/temperature`.

```json
{
    "equivalent": "68 °F",
    "reading": "20 °C"
}
```

Check the turn, the `mqtt_publish` result and the monitor’s copy separately. The model chooses whether to call the tool. If the answer is missing, use chapter 13 before sending another sample. On restart reuse the saved profile and skip setup.

## 6. B and C · Reusing services

**B1 and B2.** Obtain the endpoint from the broker operator. Verify the supported protocol, port, authentication method, trusted issuer, assigned client ID and permitted topics. A remote broker changes the address and trust requirements. The owner of a local broker may equally well be another service.

![In either arrangement MQTTMCP makes the outbound connection. Leave the existing broker under its current owner throughout commissioning and shutdown.](figures/existing-broker.svg)

For B1, keep the loopback address if the existing broker accepts it. For B2, set `mqttbroker.host` to the supplied name. Its value must be usable by MQTTMCP on its own host. Omit the `mqttbroker` launch entirely and supply client credentials through `mqttmcp.config`. Keep `mqttbroker` in the description so the client can derive its peer.

On a busy site begin with an isolated test filter. A retained publication can arrive as soon as interest is established. Select `display` and check retained policy before starting an agent.

### B · Changing the broker connection

Derive an ordinary private terminal profile for B2. Replace the illustrative DNS name, trust path, client ID and test topic with approved values. Prepare a dedicated signed-in Codex profile and export its `CODEX_HOME` in this terminal. This profile starts no autonomous agent.

```bash
umask 077
site=$(mktemp -d "$HOME/mqtt-site.XXXXXXXX")
jq -S --indent 4 '.mqttbroker = {
    host: "meter.example.org",
    port: 8883
}
| .mqttmcp.config = "mqttmcp.conf"' \
  deployment.controller.json > "$site/deployment.json"

printf '[codex-controller]\njson=true\n' > "$site/controller.conf"
cat > "$site/mqttmcp.conf" <<'EOF'
[session]
client-id="ops-meter-01"

[in-mqtts.tls]
ca-cert="/etc/mqtt/site-ca.pem"
ca-cert-accept-unknown=false
sni="meter.example.org"

[mcp]
subscribe="ops/check/in"
EOF

./bootstrap.sh controller "$site/deployment.json" --dry-run
```

If the broker requires authentication, provision `username` and `password` in the protected `session` section. Add any required client identity under the TLS instance. Inspect `mqttmcp in-mqtts tls --help` for the installed build. Keep credentials out of JSON and shell history. Use native TLS settings and omit `--tls-dir`.

Once the preview, account and topic agree, run the controller.

```bash
./bootstrap.sh controller "$site/deployment.json"
```

At the prompt use `start --cwd` with an existing absolute workspace or `resume` with a saved thread ID. Verify `mqtt_subscriptions` on the child started by that session. After the subscription becomes active, have the publisher send a sample. Use `mqtt_peek` on the same server to inspect it. A model-assisted request may incur charges.

If a previously stable MQTT connection begins cycling as soon as this one starts, compare client IDs with the broker operator. Two processes connecting under the same identity can displace each other. Stop the new process until the identities are distinct.

### C · Operating a separate MCP endpoint

![C1 uses HTTP on an isolated loopback interface. C2 uses HTTPS across hosts. Both services require a bearer token on requests to `/mcp`.](figures/mqttmcp-service.svg)

Select `mqttmcp.transport` = `http`. Move any stdio `args` into the service’s native configuration. Set `security` to `legacy` explicitly for C1 or use the TLS default for C2. Start the `mqttmcp` role once. The broker and MCP listener use separate connections and trust settings.

For a deployment without `setup`, the bootstrap supplies the URL and bearer environment variable name when it starts the app-server. For stdio it supplies the executable and arguments instead. These settings apply to that invocation. Do not register a second `mqtt` server with `codex mcp add`. Inspect the selected profile for conflicting entries.

If another operator supplies the app-server, confirm its active registration and environment with that operator. Changing the bridge’s copy of the JSON cannot reconfigure a running Codex process.

### C1 · Checking the service without inference

Continue from B2 in the terminal where `site` was set. Quit the private controller and verify child exit before reusing its MQTT identity. The following lines append one option to the final `[mcp]` section. For an existing file put the option in that section explicitly.

```bash
umask 077
openssl rand -hex 32 > "$site/mcp.token"
printf 'token-file="%s"\n' "$site/mcp.token" >> "$site/mqttmcp.conf"

jq -S --indent 4 '.mqttmcp += {
    transport: "http",
    security: "legacy"
}' \
  "$site/deployment.json" > "$site/service.json"
printf 'Site directory %s\n' "$site"
./bootstrap.sh mqttmcp "$site/service.json"
```

In a second terminal set `site` to the printed directory. With the matching SNode.C example client on `PATH`, inspect the service and its broker connection. The subshell limits the lifetime of the test environment variable.

```bash
(
  export MCP_BEARER_TOKEN="$(cat "$site/mcp.token")"
    snodec-mcp-client \
        --config-file /dev/null \
        --log-console stderr \
        client \
            --command tools \
        mcp-client-http \
            remote \
                --host 127.0.0.1 \
                --port 3337
    snodec-mcp-client \
        --config-file /dev/null \
        --log-console stderr \
        client \
            --command call \
            --name mqtt_status \
        mcp-client-http \
            remote \
                --host 127.0.0.1 \
                --port 3337
)
```

### C1 · Inspect the shared inbox

Expect seven MQTT tools and `connected` true. The B2 file requests the test filter at startup. Verify broker coverage, then use an independent test publisher and inspect the inbox on that same endpoint.

```bash
(
  export MCP_BEARER_TOKEN="$(cat "$site/mcp.token")"
  for tool in mqtt_subscriptions mqtt_peek; do
    snodec-mcp-client \
        --config-file /dev/null \
        --log-console stderr \
        client \
            --command call \
            --name "$tool" \
        mcp-client-http \
            remote \
                --host 127.0.0.1 \
                --port 3337
  done
)
```

An interactive Codex session can reuse this service. Supply `MCP_BEARER_TOKEN` in the environment of the process that launches the app-server. In the B2 private arrangement this is the controller terminal. Use `service.json` for that invocation.

For C2, provision the `mcp-https` listener’s certificate and key and client trust for the gateway name. Verify the authenticated HTTPS endpoint from the app-server host. Restrict any browser access to the exact trusted origins using `mcp --allowed-origin`.

### Deciding whether a service may be shared

![Two ordinary sessions use one inbox. Each successful wait removes one reading. Peeking or reading a latest value leaves the queue untouched.](figures/shared-inbox.svg)

Allow multiple clients to share a process only when they can also share its permissions, subscriptions and consumption of messages. An additional diagnostic session can change application behavior merely by receiving the next reading. Monitoring with `mqtt_status` and `mqtt_subscriptions` leaves the inbox intact.

Check `eligible`, `consumed`, `waits` and `dropped` if the inbox is empty. A pending `mqtt_wait` may have taken a matching publication directly. A commission on the same filter can still receive the reading independently.

Where two applications must each receive every eligible sample, give each its own MQTTMCP process and broker identity. If either requires a service, allocate a separate endpoint and token. Chapter 8 describes the remaining isolation choices.

## 7. D · Distributing the services

**D1.** Put an ordinary tool server on a gateway near the broker when the AI host should reach only an authenticated MCP endpoint. Give the gateway its own MQTT identity and topic grants. Keep the Codex account and workspace on the AI host. D3 adds an agent and a second connection in the opposite direction.

![Four independently launched roles run on three hosts. The operator on host C starts a listening bridge and a controller. The bridge owns its app-server.](figures/distributed-mqttmcp.svg)

Use the same deployment description on the three hosts. Each role reads the files it needs on its own machine. Distribute public trust material to the corresponding clients and provision secret files only where they are used. The bootstrap launches processes locally. Run each command on its assigned host under the designated account.

The host names in the description serve both the listener and its clients. Use addresses that resolve appropriately on both sides. A wildcard bind address is unsuitable as a client destination. Check DNS and the route from the actual client host before commissioning.

### D1 · Preparing the three hosts

Save this example as `deployment.json` in the deployment directory on each host. Substitute the site’s names and the absolute socket path in a private runtime directory on host C. Set `site` in each shell to its local deployment directory.

```json
{
    "app-server": {
        "transport": "stdio"
    },
    "bridge": {
        "path": "/run/user/1000/energy.sock",
        "transport": "unix"
    },
    "controller": {
        "config": "controller.conf"
    },
    "mqttbroker": {
        "config": "broker.conf",
        "host": "broker.example.org"
    },
    "mqttmcp": {
        "config": "mqttmcp.conf",
        "host": "gateway.example.org",
        "transport": "http"
    }
}
```

| Host | Local preparation |
|---|---|
| A · Broker | Give the `in-mqtts` listener its server certificate and key. Verify which clients may reach this network. MQTTBroker alone does not enforce topic ACLs. |
| B · Gateway | In `mqttmcp.conf` set a distinct client ID, broker credentials, client trust and HTTPS server identity. Request the meter topic at startup. |
| C · AI host | Give the app-server trust for the gateway and the matching `MCP_BEARER_TOKEN` through the bridge’s launch environment. Use a dedicated signed-in `CODEX_HOME` and the interactive controller file below. |

A private stdio bridge on C is another valid choice when handover is unnecessary. In `bridge`, keep only the `transport` field and set it to `stdio`. Start only the controller on C. The gateway and broker remain unchanged.

### D1 · Connecting the gateway to both sides

On B, the same service acts as a TLS client to A and a TLS server for C. Use different files for those two purposes. The following `mqttmcp.conf` assumes that the site has already provisioned its certificate chain, key, CA and bearer file. Supply any required broker credentials in the protected session section.

```ini
[session]
client-id="energy-gateway-01"

[in-mqtts.tls]
ca-cert="/etc/mqtt/broker-ca.pem"
ca-cert-accept-unknown=false
sni="broker.example.org"

[mcp]
token-file="/etc/mqtt/energy.token"
subscribe="building/energy/measurements"

[mcp-https.tls]
cert="/etc/mqtt/gateway-chain.pem"
cert-key="/etc/mqtt/gateway.key"
```

On C, keep the gateway’s server key off the AI host. Configure trust for `gateway.example.org` and supply the ordinary token through the protected environment that starts Codex. The interactive `controller.conf` can be as short as the following.

```ini
[codex-controller]
json=true
```

Preview the `mqttmcp` command on B and the `bridge` command on C with the D1 file. Look for an MQTT peer at `broker.example.org:8883` and an MCP URL of `https://gateway.example.org:3338/mcp`. The controller on C should name only the local bridge socket as its peer.

For D1 with an existing broker, run only the gateway, bridge and controller roles. Coordinate the test publication with the broker operator.

### D2 · Moving the app-server

![A separate app-server takes responsibility for the Codex profile and MCP registration with it. The bridge connects to the selected listener.](figures/app-server-ownership.svg)

For a separate local service, replace the D1 `app-server` object with a Unix endpoint. For a separate host use WS only on a trusted isolated path. The following commands produce alternatives from D1. Select one file for all affected roles.

```bash
jq -S --indent 4 '.["app-server"] = {
    transport: "unix",
    path: "/run/user/1000/provider.sock"
}' "$site/deployment.json" > "$site/unix.json"

jq -S --indent 4 '.["app-server"] = {
    transport: "ws",
    security: "legacy",
    host: "ai.example.org",
    port: 4500
}' "$site/deployment.json" > "$site/ws.json"
```

Run the `app-server` role on its host before connecting the bridge. Move gateway trust and the token to that service’s launch environment. If MQTTMCP itself uses stdio, its executable and broker credentials must also be available on the app-server host.

### D3 · Commissioning a remote agent

An analyst should be able to close CodexUI while the gateway continues recording meter readings in a conversation. Replace D1’s Unix bridge listener with WSS. The gateway now connects to the AI host for control. In the other direction the app-server calls the gateway’s HTTPS listener for tools.

![The analyst observes the same bridge as the agent. Only the gateway needs the MQTT credentials. The app-server needs the agent credential for the gateway.](figures/meter-gateway.svg)

Use the D1 file on the participating hosts. Save this alternative as `desk.json`. Give the bridge host a matching certificate and key in `bridge.conf` under `[codex-bridge-wss-ipv4.tls]`.

```bash
jq -S --indent 4 '.bridge = {
    transport: "ws",
    security: "tls",
    host: "ai.example.org",
    endpoint: "/codex",
    config: "bridge.conf"
} |
.mqttmcp.agent="energy-agent.json" |
.["codex-ui"] = {
    config: "screen.conf"
}' \
  "$site/deployment.json" > "$site/desk.json"
```

A WSS connection to the bridge carries frontend messages. The HTTPS connection to `/mcp` carries MCP calls. Verify each client’s trust and server name independently.

### D3 · Configuring the gateway and workstation

The agent entry enables shared control and observer reads on the bridge. Restrict its listener to trusted frontends. Use the agent token for `MCP_BEARER_TOKEN` when starting this app-server.

Use a conversation already established in that profile. In CodexUI right-click the intended row, choose **Copy thread ID** and verify its workspace. On the gateway set `thread_id` to this value. Use a protected `site` directory. For the native example below it is `/etc/mqtt`.

```bash
umask 077
jq -Sn --indent 4 --arg id "${thread_id:?Select the existing conversation}" '
    {
        transport: "wss4",
        endpoint: "/codex",
        conversation: $id,
        policy: "context",
        allowSubscribe: [
            "building/energy/measurements"
        ],
        commissions: [
            {
                source: 7,
                name: "meter",
                qos: 1,
                retained: false,
                filter: "building/energy/measurements"
            }
        ]
    }' \
  > "$site/energy-agent.json"
```

In the gateway’s D1 file replace the ordinary `subscribe` line with `agent-token-file` under `[mcp]`. Keep the ordinary token and HTTPS settings. The deployment supplies the agent file and address. Add the client trust section below.

```ini
agent-token-file="/etc/mqtt/energy-agent.token"

[agent-wss4.tls]
ca-cert="/etc/mqtt/bridge-ca.pem"
sni="ai.example.org"
ca-cert-accept-unknown=false
```

On the workstation copy the three trust settings into `screen.conf` under `[codex-ui-wss-ipv4.tls]`. Use the local copy of the public CA certificate. The launcher supplies the WSS address and endpoint `/codex`. Select the same row and leave control with MQTTMCP. Start with one agreed test reading. Verify `inserted` and the thread contents. The `context` policy starts no turn and the gateway has no publication grant.

### Bringing a distributed installation into service

![For ordinary tools, check the selected server and its active subscription before testing the inbox. Independent service owners can prepare their hosts in parallel.](figures/distributed-startup.svg)

For D1 use a separate terminal for each line. For D2 substitute the chosen D2 file throughout and start `./bootstrap.sh app-server` with it on the provider host before the bridge. Skip externally supplied roles.

```bash
./bootstrap.sh mqttbroker "$site/deployment.json" # A
./bootstrap.sh mqttmcp "$site/deployment.json" # B
./bootstrap.sh bridge "$site/deployment.json" # C
./bootstrap.sh controller "$site/deployment.json" # C
```

For D3 use `desk.json` for the first three roles. Instead of the terminal controller, join the bridge from the workstation.

```bash
./bootstrap.sh codex-ui "$site/desk.json"
```

Confirm the commissioned filter with the agent credential, check the thread ID and test one fresh reading.

## 8. E and F · Independent and managed operation

**E.** A building can run several AI applications through one MQTT broker. Give each independently controlled application a distinct MQTTMCP agent and bridge. Two frontends attached to one bridge compete for the same control grant.

![Three applications share the broker. Each gateway has its own identity, source filters, policy, output grants and conversation.](figures/independent-agents.svg)

Start from the smallest working description for each application. Assign a unique client ID, a private session store if used, and a distinct profile and workspace where histories or access must be separated. Allocate nonconflicting socket paths and listener ports. Private stdio children need no port reservation.

Test isolation before enabling automatic turns. Send one sample to each input in turn and check the change in each agent’s counters. For the arrangement shown, only the matching agent should advance. Stop one application and verify that the other two continue receiving.

### F · Adding Codex Manager and CodexUI

![Two ordinary tool deployments use the same local transport. One operator starts a terminal and a listener. The other opens a managed graphical profile.](figures/headless-and-managed.svg)

In Manager, select the profile’s Codex home, executables and ownership of the bridge and app-server separately. Use **Check installed transports** after a build or ownership change. Verify the profile’s MCP registration, trust and credentials under the app-server account. An invocation override expires with that process. A registration written by the setup role stays in its chosen profile.

For a listener, use **Start & open** and check the account state. Manager’s `codex-controller` probe uses `--json`. It checks access to the listener. Confirm the MQTT connection and subscription separately.

For autonomous operation select the listener used by the MQTTMCP agent. Match the row’s **Copy thread ID** value against `agent.conversation`. If the agent owns its bridge, select the existing endpoint and leave that process under the gateway’s ownership.

### Choosing the graphical owner

![F1 has one private frontend. F2 and F3 allow another authorized frontend to take control after the previous holder releases it.](figures/bridge-ownership.svg)

**F1 · Private.** Select **Stdio · owned child** for the bridge. Disable listening frontends in its native configuration. Sign in using the selected profile’s Codex setup instructions. Manager gives CodexUI the launch command. Use **Check readiness** on the existing window. Closing the UI stops its bridge and any owned app-server. Check the equivalent ownership selection with `./bootstrap.sh bridge deployment.codexui.json --dry-run`.

**F2 · Managed listener.** Let Manager start the local listener and open CodexUI. Use the profile’s **Account / Sign in** flow where needed. Closing the window ends that frontend session. Stop the managed service through Manager when all clients have finished.

**F3 · External listener.** Select the existing endpoint and its trust settings. Confirm reachability and control with the service owner. Leave the listener operating when closing CodexUI. In all three cases avoid launching an extra copy of a managed role.

## 9. G · Connecting Claude Code

Claude Code can use MQTTMCP without a Codex app-server, bridge or controller. Choose the connection according to who must keep the MQTT session alive and whether a publication should reach the open AI session without a tool request.

![G1 and G2 provide ordinary tools. G3 additionally delivers eligible channel events to an enabled session over a dedicated stdio connection.](figures/claude-deployments.svg)

**G1.** Register a stdio executable for one session. Verify `mqtt` in `/mcp`, then check `mqtt_subscriptions`. Exit the session to close the private server.

**G2.** Register the authenticated Streamable HTTP endpoint from C, including `/mcp`. Configure trust and bearer authorization in the client’s protected configuration. The service stays available after the session closes. Give it a separate consumer identity if another application uses the same broker.

**G3.** Use a dedicated stdio process, a startup subscription and a matching channel grant. Confirm session and organizational eligibility before sending a sample. Channel delivery may initiate billable model processing.

### Checking tools and channel delivery

For G1, prepare a protected native MQTTMCP file with broker TLS, credentials and a distinct client ID. In `[mcp]` set `broker="mqtts"`, `transport="stdio"` and `subscribe="factory/pump-07/alarm"`. Save the following client configuration as `tools.json` in a private directory. Replace the example absolute path.

```json
{
    "mcpServers": {
        "mqtt": {
            "args": [
                "--config-file",
                "/srv/pump/mqttmcp.conf"
            ],
            "command": "mqttmcp",
            "type": "stdio"
        }
    }
}
```

```bash
claude --strict-mcp-config --mcp-config "$PWD/tools.json"
```

Once the subscription is active, send a synthetic alarm. An ordinary connection stays idle until a client requests work. Inspect the queued alarm with `mqtt_peek` or consume it with `mqtt_wait` and `timeoutMs` set to zero. End this session before reusing its MQTT identity.

For G3 add `claude-channel="factory/pump-07/alarm"` to the same `[mcp]` section. Keep the startup subscription. Review the [channel requirements](reference/tools.md#claude-code-channels). Use the following switch only in an approved development environment. It admits the named local server as a development channel.

```bash
MCP_PROTOCOL_NEGOTIATION=legacy claude --strict-mcp-config \
  --mcp-config "$PWD/tools.json" \
  --dangerously-load-development-channels server:mqtt
```

Confirm the channel notice, then publish a fresh alarm. Check for a channel event before looking for a model response. Review `claudeRejected` for local refusals. An ordinary tool connection can succeed while the channel remains unavailable. Close the session after the test and return the native file to the intended operating policy.

## 10. MQTT access and service limits

Separate ordinary subscription permissions from agent commissions. In the greenhouse the technician reads sensor status through a wildcard. The agent receives one commissioned measurement and may request an assessment and two shade targets.

![Ordinary status subscriptions and the measurement commission use the same MQTT client. The output grants apply to both MCP roles.](figures/greenhouse-grants.svg)

An ordinary grant for `greenhouse/sensors/+/status` allows that exact filter in a request. To request just `greenhouse/sensors/air/status` give it its own grant. An agent needs its own `allowSubscribe` entry for the filter it commissions.

The grant `greenhouse/shade/+/set` permits any shade name at that level. For two actuators grant `greenhouse/shade/east/set` and `greenhouse/shade/west/set` separately. Keep every output outside the commissioned inputs. Check for external routing rules that could feed replies back into the gateway.

### Native session and access options

Use `mqttmcp session --help` and `mqttmcp mcp --help` for the installed build. The following tables use native option names. In a file, place the key without its leading dashes in the corresponding section. The bootstrap sets the selected endpoints. Keep their policy and credentials in the native files.

| `session` option | Effect |
|---|---|
| `--client-id` | Empty by default. Assign a unique stable ID for retained sessions. |
| `--keep-alive` | MQTT keep-alive in seconds, default 60. |
| `--username`, `--password` | Optional broker credentials. Supply a username when using a password. |
| `--qos` | Default subscription QoS, 0 initially. Values 0, 1 and 2 are supported. Verify the granted level. |
| `--retain-session`, `--session-store` | Clean session by default. Persistence needs a stable ID and a dedicated private, writable file location. |

| `mcp` option | Effect |
|---|---|
| `--broker`, `--transport` | Native selectors `mqtt` or `mqtts` and `stdio`, `http` or `https`. Native defaults are `mqtt` and `stdio`. The bootstrap selects MQTT over TLS by default. |
| `--token-file` | Ordinary token file for HTTP(S). Store one nonempty line containing only the token. |
| `--agent-config` | Agent-enabled build only. Path to the JSON file in chapter 11. |
| `--agent-token-file` | Agent-enabled HTTP(S) also needs a second, distinct token. Omit both token options on stdio. |
| `--allow-subscribe` | Permit the exact ordinary filter. Default deny. |
| `--subscribe` | Authorize and request ordinary interest at startup. |
| `--resource` | Provide the latest value of a concrete ordinary topic. Establish matching interest separately. |
| `--allow-publish` | Permit matching concrete names for both roles. Default deny. |
| `--allow-retain` | Permit retained publishing, including clearing a retained value with an empty payload. Default off. |
| `--claude-channel` | Enable a specific authorized channel topic on stdio. Repeat for additional topics. Default off. |

Repeat filter options where required. Each direction accepts up to 64 filters, each at most 256 bytes. Up to 64 resources can each hold one latest value.

### Capacity and deadlines

Size the inbox for the data that can accumulate between reads. At two admitted messages per second, an empty 256-entry inbox reaches its count limit in 128 seconds without consumption. At 8,192 serialized bytes each, the default byte limit is reached in 64 seconds. Measure the complete serialized observation, including metadata and any Base64 expansion.

| `mcp` option | Default and permitted setting |
|---|---|
| `--max-messages` | 256 entries. Range 1–4096. |
| `--max-bytes` | 1,048,576 bytes of serialized inbox data. Range 1–67,108,864. |
| `--max-incoming-payload-bytes` | 65,536 decoded bytes per incoming payload. Range 0–16,777,216. Zero admits only empty payloads. |
| `--max-outgoing-payload-bytes` | 65,536 decoded bytes per publication. Same range, independent of input. |
| `--max-wait-ms` | Default and maximum `mqtt_wait` duration, 10,000 ms. Range 1–300,000. |
| `--ack-timeout-ms` | Wait for acknowledgement, 10,000 ms. Range 1–300,000. |
| `--deadline-ms` | Framework request deadline, 30,000 ms. Allow time beyond both application waits. |
| `--maximum-message-bytes`, `--maximum-output-bytes` | 1,048,576 bytes each. Allow for discovery, framing and encoded results. |
| `--claude-min-interval-ms` | 1,000 ms across channel topics. Range 100–3,600,000. |

Keep ordinary waits within the service maximum. Check client, HTTP and proxy deadlines. A shorter outer deadline can end the request before MQTTMCP returns its timeout result. A timeout ends that wait and leaves the subscription in place.

When `dropped` rises, compare payload and response sizes with these limits before enlarging the inbox. Admission can fail before buffering. Under inbox pressure the oldest entries are discarded first. A single oversized entry that cannot fit on its own can be dropped while smaller entries remain.

Use `mqttmcp --config-file FILE --show-config` to inspect native settings locally. To generate a fresh native file, use `-w FILE` with the desired configuration arguments. SNode.C reports a successful configuration write with exit status 2. Verify the destination and values before using that file. Keep configuration dumps private.

### Inspecting the seven MQTT tools

Use the client attached to the application’s actual server. Opening a second private server gives you another inbox and another MQTT connection. On HTTP(S), check which bearer file the client used. On stdio the process has the agent role when configured with `--agent-config` and the ordinary role otherwise.

| Tool | Operator check |
|---|---|
| `mqtt_status` | Call with `{}`. Both roles can see the connection and agent status when enabled. Only the ordinary role sees its inbox counters. |
| `mqtt_subscriptions` | Call with `{}`. Find the exact filter in the current role’s inventory. An agent commission also reports `source` and `owner`. |
| `mqtt_subscribe` | With the appropriate grant, set ordinary interest or request a new agent commission. |
| `mqtt_unsubscribe` | Withdraw ordinary interest or remove an agent-owned commission. A configuration-owned commission stays under operator control. |
| `mqtt_peek` | Ordinary only. Inspect the oldest queued match without consuming. Omit `filter` to select from the whole inbox. |
| `mqtt_wait` | Ordinary only. A zero deadline consumes immediately or returns `empty`. A positive deadline can return `timeout`. A matching arrival may go straight to a pending wait. |
| `mqtt_publish` | Supply a concrete `topic` and a string `payload`. Optional `encoding`, `qos` and `retain` default to `utf8`, 0 and false. Check the returned outcome in chapter 13. |

Ordinary clients alone can read configured latest values. A read leaves the inbox intact. A consuming wait removes one match for all ordinary sessions. The agent keeps its own observation path.

### Check an ordinary subscription

With a grant for `ops/check/in`, pass these arguments to `mqtt_subscribe`. Check the granted QoS before sending a test message.

```json
{
    "filter": "ops/check/in",
    "qos": 1
}
```

Call `mqtt_wait` on the same server to consume the oldest queued message immediately. Omitting `timeoutMs` uses the configured maximum wait.

```json
{
    "timeoutMs": 0
}
```

When the test is over, withdraw ordinary interest with `mqtt_unsubscribe`.

```json
{
    "filter": "ops/check/in"
}
```

### Reading a shared subscription

A grant permits a request. A desired filter records local intent. Only a successful broker acknowledgement confirms coverage. An incoming publication can reach the application while SUBACK is still pending. Read the inventory again when an operation settles.

| Field or state | What to check |
|---|---|
| `desired` and `qos` | Interest and requested QoS for this role. A filter may be authorized and idle. |
| `effectiveQos` | Highest level requested by the current owners of this exact filter. |
| `grantedQos` | Broker’s confirmed level for active coverage. A lower successful grant is possible. |
| `inactive` | This role can have no interest while the other role still needs the subscription. Check both inventories. |
| `pending` or `pending-timeout` | A broker operation is outstanding. The caller can time out before the broker replies. Check the final state before changing it again. |
| `rejected` or `unavailable` | Check broker permissions, the connection and the surviving demand. Inspect `agent.rejectedCommissions` for a refused dynamic creation. |

**Example.** An ordinary subscription requests QoS 0. An agent adds a commission at QoS 1 for the same filter. MQTTMCP requests 1 from the broker. The ordinary row can now show `qos` 0, `effectiveQos` 1 and `grantedQos` 1. Removing that commission leaves ordinary demand at 0. Only the last withdrawal needs an MQTT unsubscribe.

Change ordinary QoS directly with `mqtt_subscribe`. A change during a pending operation can return `submitted`. A local completion can return `acknowledged` without another broker exchange. Confirm the final role inventory after the change. Changes attempted offline fail locally. Earlier ordinary records can still be read after withdrawal.

A rejected configured commission remains in the inventory. MQTTMCP can remove a newly requested agent commission after a negative SUBACK. Inspect the owner and `rejectedCommissions` before restoring the intended coverage.

## 11. Operating the AISuite agent

MQTTMCP maps each commissioned filter to a labelled source. All sources in one process use one binding, one policy and one selected conversation. Give applications that need different conversations separate processes and bridges.

![A commission feeds the agent directly. Each policy has a different observable result. No ordinary wait has to be running.](figures/observation-binding.svg)

With **display**, look for `displayed` and check the INFO log. With **context**, look for `inserted` and inspect the conversation later. With **turn**, inspect the turn outcome and every tool request. Only the last policy asks Codex to start work on arrival.

A change to the agent file takes effect at startup. Pause inputs, settle outstanding work and record the conversation ID before changing the binding. Use an existing ID when resuming the same task.

### Selecting MCP and bridge transports

The MCP transport determines how the app-server calls MQTTMCP. The `transport` field in the agent file independently selects how MQTTMCP reaches the bridge. Do not copy one setting into the other.

| MCP service | Configuration |
|---|---|
| Ordinary stdio | The host starts MQTTMCP without agent options. The child provides ordinary tools to its host. |
| Agent stdio | The host starts MQTTMCP with `--agent-config` and no token files. The child serves the agent role. A private incoming pipe gives it no route back to a bridge. Configure that route separately. |
| Ordinary HTTP(S) | Start a service with `--token-file`. Register the URL and the ordinary bearer variable. |
| Agent HTTP(S) | Supply all three file options. Register the same URL with the agent credential for the intended app-server. Use the ordinary credential for inbox operations. |

| Agent transport | Native instance and peer |
|---|---|
| `unix` (default) | `agent-unix remote --sun-path` and a protected socket path. |
| `stdio` | `agent-stdio remote --exec` with the complete private bridge command as one argument. Enable the bridge’s stdio frontend. |
| `tcp4`, `tcp6` | `agent-tcp4` or `agent-tcp6` with the listener’s remote host and port. Use only on a trusted path. |
| `tls4`, `tls6` | Matching `agent-tls4` or `agent-tls6` instance plus TLS trust and server name. |
| `ws4`, `ws6`, `wss4`, `wss6` | Matching `agent-` instance in a WebSocket build. Match `endpoint` to the bridge path, default `/codex`. Use WSS and verify trust across hosts. |

In `1.1` CodexUI starts a bridge with both stdio and a Unix listener. The app-server starts MQTTMCP through MCP stdio. The agent connects back over Unix. In `9.1` the agent starts its bridge over stdio and Codex calls back over HTTP. In `11.1` the bridge connects to the already running app-server. Leave child launch timing to the app-server.

### Reading the agent file

Start from A2 for a local example or D3 for an existing conversation across hosts. Use one JSON object. The file must be readable, regular, nonempty and at most 1 MiB. Keep credentials outside it.

| Binding field | Selection |
|---|---|
| `conversation` | Required. An existing thread ID or `new`. For `new` supply `workspace` as an existing absolute directory. |
| `instructionsFile` | Creation only. A nonempty UTF-8 regular file up to 1 MiB without NUL bytes. Its text becomes developer instructions. |
| `policy` | `display` by default, `context` or `turn`. |
| `capacity` | Pending readings across all sources. Default 1, range 0–1024. |
| `intervalMs` | Minimum processing interval. Default 1,000 ms, range 100–3,600,000. |
| `maxAgeMs` | Maximum age including queue time. Default 60,000 ms, range 1,000–86,400,000. |
| `maxBytes` | Serialized observation limit. Default 8,192 bytes, range 256–65,536. Insertion and turn input also have an 8,192-byte ceiling. |
| `startupMs` | Initial delay before MQTT connection. Default 30,000 ms. See chapter 12 for zero, positive and indefinite waits. |
| `readyFd` | Default 0, off. Otherwise supply an inherited, open, writable descriptor numbered 3 or higher. |
| `maxBackoffSeconds` | Private bridge respawn delay ceiling. Default 60 seconds, range 1–3,600. Socket transports use their own retry settings. |

**Validate the file in two steps.** Use `jq -S --indent 4 .` on a protected terminal to check syntax. Then start the gateway in isolation and inspect the actual subscription inventory, conversation ID and status. A native configuration preview cannot verify the agent’s runtime JSON, its provider or the broker grant.

### Commissioning a filter

`allowSubscribe` is a required array of exact filter grants. An empty array grants no sources. The optional `commissions` array establishes sources at startup. The following fragment grants two filters but commissions only the first. Combine these fields with the binding in A2.

```json
{
    "allowSubscribe": [
        "ops/line/+/temperature",
        "ops/lab/pressure"
    ],
    "commissions": [
        {
            "documentBytes": 8192,
            "filter": "ops/line/+/temperature",
            "name": "temperature",
            "namespace": "mqttmcp",
            "qos": 1,
            "rawBytes": 4096,
            "retained": false,
            "source": 7
        }
    ]
}
```

| Check | Rule |
|---|---|
| Filter | At most 64 grants, each up to 256 bytes. `ops/#` permits requesting `ops/#` itself. It does not grant an arbitrary narrower filter. |
| Source | Assign a unique unsigned ID below the maximum 64-bit value. Use nonempty `namespace` and `name` of at most 256 bytes each. The namespace defaults to `mqttmcp`. |
| Coverage | Commissions cannot intersect one another or any publication grant. Ordinary filters may overlap. Check broker remapping separately for feedback loops. |
| Delivery | QoS defaults to 0. Choose 0–2. Retained deliveries are skipped unless `retained` is true. |
| Size | `rawBytes` permits 0–65,536 payload bytes. `documentBytes` permits 1 through `maxBytes` for the serialized document. Both default to `maxBytes`. |

With the agent credential, `mqtt_subscribe` can commission `ops/lab/pressure`. MQTTMCP generates the source ID and label, skips retained readings and applies the binding limits. Inspect `owner` for `agent` or `configuration`. Only the former can be removed with `mqtt_unsubscribe`. Removal discards unsent work for that source.

### Sizing a burst of observations

![An observation waits for an idle thread. If the age limit expires first, that reading never starts a turn.](figures/queued-reading.svg)

Suppose five readings arrive while a turn is running. With the default capacity of one, the latest pending reading can replace the four earlier waiting readings. Compare `agent.displaced` with `agent.offered`. Enlarging the ordinary inbox cannot change this result.

| Capacity | When dispatch is busy |
|---|---|
| 0 | Displace the incoming reading immediately. |
| 1 | Keep only the newest waiting reading across all sources. |
| 2–1024 | Queue in arrival order. Evict the oldest pending reading when full. |

The binding reserves one additional slot. The document bound is `(capacity + 1) × maxBytes` before metadata and temporary encoding. A capacity of 5 at 8,192 bytes allows 49,152 bytes for documents. A longer queue cannot prevent expiry. Time the slowest relevant turn and allow for `intervalMs` and the number of readings ahead. Check `expired` after a representative burst.

### Preserving the conversation and the task

**An existing thread.** In CodexUI right-click the row and choose **Copy thread ID**. Select the same row to observe it. Compare the ID with `agent.conversation` and confirm the account, workspace and task. The agent reads the ID and resumes the thread if necessary. The Bootstrap scripts also check the workspace of a selected existing thread.

**A new thread.** Only creation checks the directory locally and sends it to the app-server as `cwd`. Both hosts must be able to use that path. The optional `instructionsFile` is read on the gateway. A true `specialized` flag records that this binding supplied instructions at creation. A later attachment can report false even though the thread retains those instructions.

**Before restarting.** Save the confirmed ID. Replace `new` with that ID in `conversation`. Remove the creation-only instructions file setting. A thread with no saved history may be unavailable after a cold start. A lost creation reply requires reconciliation before any further creation.

**What guides a reply?** The numbered agent setup prepares `AGENTS.md`, the skill’s `SKILL.md`, profile instructions and an opening turn. The profile uses `model_instructions_file` for the base instructions and `developer_instructions` for the developer brief. The agent’s later `turn/start` carries the labelled reading as `toolOutput` with an empty typed input list. It does not repeat the opening prompt or attach a skill on every reading.

**What permits a reply?** The autonomous controller refuses interactive approval requests. For an approved unattended application registered as `mqtt`, the Bootstrap profile contains the following setting in `config.toml`.

```toml
[mcp_servers.mqtt.tools.mqtt_publish]
approval_mode = "approve"
```

This permits unattended calls to the tool. Keep `--allow-publish` narrow because it applies to both roles. The broker still has to accept the publication. Treat payloads as untrusted data. A reading can never grant permission to act.

### Handing control to an operator

![This handover uses a separate listening bridge. Stopping an independently run gateway leaves the bridge available to CodexUI. A private bridge would end with its owner.](figures/agent-handover.svg)

For observation alone, leave control with the agent and use an authorized observer. For interactive changes, pause the input source and let work settle. Save the ID. In the arrangement shown, stop the independent agent service, claim control in CodexUI and open the intended conversation. The gateway’s tools are offline while it is stopped.

When finished, release control. Restart the gateway with the saved ID. Confirm `controller`, `providerReady`, `bindingReady` and the active commission before resuming the source. If the gateway owns the bridge, stopping it would also stop that bridge. Plan for that lifetime before choosing this procedure.

### When the app-server starts MQTTMCP

For Bootstrap `1.1`, `3.1`, `5.1` and `7.1`, claim control in CodexUI, select the saved row and wait for resume. Release control so the agent can claim it. Opening the intended thread lets the app-server launch its registered child when needed. A separate manual MQTTMCP launch would create a different consumer.

For `11.1` the app-server is independent. Use its normal session lifecycle or the supplied session client to open the saved thread. The agent starts its bridge only after the app-server has launched MQTTMCP. No initial MQTT publication is needed to start the child.

| Operator question | Where to check |
|---|---|
| Is the right process running? | Match the child to its parent, broker client ID and profile. A discovery process may have a separate, short-lived connection. |
| Is the agent waiting for control? | Check `agent.controller` and `agent.reason`. Stop competing control attempts. Release the current grant deliberately. |
| Can I use the terminal instead? | Connect `codex-controller` to the listener. Use `acquire` for interactive control and `release` when finished. Use `quit` to close the terminal. |
| Is the correct thread open? | Compare the saved ID with the selected row and `agent.conversation`. A matching workspace alone is insufficient. |
| Can I inspect stdio from another client? | The parent owns the pipes. Use tools through that session. An HTTP client can inspect the same gateway only when the deployment actually uses HTTP(S). |

If the app-server creates several children, check for duplicate input coverage and client IDs. For independent tasks give each its own identity and scope. For shared service operation give the app-server a single URL instead of a child command.

### Using the interactive terminal

Choose the terminal for interactive work or inspection of an existing listener. The following example joins the independent bridge in A2 under the same account. Use it only after arranging access with the agent’s operator. Opening another private bridge would give you a different control session.

```bash
run_dir="${XDG_RUNTIME_DIR:?}/mqttmcp-check"
./bootstrap.sh controller "$run_dir/probe.json"
```

Enter the commands below at the controller prompt. Substitute the IDs returned by the provider. Access to observer reads depends on bridge policy. For a change requiring control, first follow the handover procedure and verify the resulting role.

| Command | Purpose |
|---|---|
| `help`, `watch on` | Inspect supported commands and follow live notifications. There is no retained bridge event log. |
| `threads`, `read ID` | Identify the intended thread and inspect its history. |
| `acquire`, `release` | Request or relinquish control of the current bridge. Check who holds it before proceeding. |
| `resume ID` | Load a known conversation under the current profile. |
| `start --cwd /work/probes` | Create a separate conversation in an existing workspace. Save its returned ID. |
| `skills --cwd /work/probes` | Check skills visible to the app-server in that workspace. |
| `turn ID Check the reading` | Ask a question under the selected account. This can incur model usage and request tools. |
| `interrupt ID TURN` | Request interruption of a specific turn. Reconcile any tool calls already made. |
| `reconnect`, `quit` | Reconnect to the service or end the client. A private bridge ends with its owner. |

The terminal takes interactive commands. The MQTTMCP agent owns automatic handling. To change its policy, edit the agent file under the procedure in this chapter.

## 12. Supervision and shutdown

Supervise the processes you start independently. A private child already has a parent. For example, when MQTTMCP launches a bridge the service manager starts MQTTMCP, and MQTTMCP manages the bridge. Starting a second copy can create a competing control client.

![A service owner can supervise an HTTP gateway and a listening bridge separately. The bridge in this arrangement starts its own app-server.](figures/process-supervision.svg)

Record the working directory, executable search path, account, profile, native files and environment for each service. Keep stdio pipes available to their parent and diagnostics on stderr. Give the service its own private runtime directory when no desktop login supplies one.

Plan restarts around the saved conversation ID. A service definition that still specifies `new` asks for another conversation on every fresh process start.

### Setting a readiness condition

Agent startup begins once, on the first successful MCP listener or stdio attachment. MQTTMCP then starts the selected bridge connection. The `startupMs` field controls when the first MQTT connection may begin. It imposes no deadline on subsequent reconnects.

| `startupMs` | First MQTT connection |
|---|---|
| 0 | Begin immediately. Readings offered before the binding is ready can be rejected. |
| 1 to 3,600,000 | Begin on readiness or expiry, whichever comes first. The default is 30,000 ms. Ordinary tools can then work even while the agent is unavailable. |
| −1 | Wait through recoverable loss. A permanent initial refusal or unresolved creation ends startup with a diagnostic. Check the bridge, control holder and provider before suspecting the broker. |

If `readyFd` is configured, pass an open writable descriptor to the process. The agent writes `ready` followed by a newline once when the binding becomes ready. A file left by an earlier process cannot establish current health. The numbered launch scripts use descriptor 3 where their owner can supply it.

**Before admitting traffic**, check each of the following on the same gateway.

1. `mqtt_status` answers and `mcpReady` is true.
2. The agent holds `controller`. Check `providerReady`, `bindingReady` and the expected `conversation` under `agent`.
3. `connected` is true. Use `mqtt_subscriptions` with the appropriate role to verify the exact filter, active coverage and granted QoS.
4. For a reply, check the app-server’s MCP registration and a permitted call. `agent.toolReachability` reports `unknown`. A readiness signal cannot certify that return path.

After a private bridge exits, MQTTMCP can relaunch it with increasing delays up to `maxBackoffSeconds`. A socket client uses its own retry and reconnect settings. Check the endpoint and the process owner before adding another launch job.

### Stopping without losing the last result

![Keep the independent monitor running until the disposition of the last accepted sample and any publications is known.](figures/controlled-shutdown.svg)

Pause test inputs. Inspect `queued`, `inFlight` and `running` under `agent`. Check the last turn, each publication outcome and the subscriber’s copy. An interrupted connection may leave work in progress. Record any unknown result before proceeding.

For an app-server child, close its owning session through the host. For a separately run gateway, stop the foreground process or its service after work settles. When MQTTMCP owns the bridge, that stop also ends its private bridge. Keep any external broker or shared listener under its original owner.

Verify child exit and remaining listeners. Retain the thread ID and session records. Stop the independent monitor and the dedicated test broker last.

## 13. Monitoring and diagnosis

Observe one identified publication from an independent MQTT client through the application. Record the time, topic, test value and expected policy. Take counter readings before and after the test. A busy broker may deliver unrelated messages during the same interval.

![Follow the individual reading as far as the selected policy requires. For a model-selected reply, verify the turn, the authorized publication and the independent receiving client.](figures/operational-evidence.svg)

For regular monitoring, use a dedicated MQTT subscriber with a separate client ID and read access only to the required topics. Begin before publishing and confirm its SUBACK. A live dashboard can show the age of the latest report. An existing MQTTStore installation can supply historical evidence if it was already recording the relevant topics.

Keep operational logs separate from confidential payloads. Redact provider details, prompts and credentials before sharing traces. Capture status while the affected process still exists. Restarting it can erase the evidence needed to distinguish overload from a missing subscription.

### Reading status and counters

Call `mqtt_status` at both ends of a quiet test interval. The first line below describes the ordinary role. The other lines use fields inside `agent`. These checks apply at settled boundaries within the same process lifetime.

```text
eligible = consumed + dropped + buffered
matched = ineligible + retainedSkipped + tooLarge + encodingFailed
        + offered
offered = rejected + displaced + expired + discarded + displayed
        + inserted + started + refused + uncertain + queued + inFlight
started = completed + failed + interrupted + unresolved + running
```

| Evidence | Follow the reading |
|---|---|
| `connected`, `rejection`, `pending` | Check broker acceptance and outstanding sender transactions. Offline, `pending` can be zero while results remain unknown. |
| `consumed`, `buffered`, `waits` | An ordinary wait may consume directly. Compare `bytes` and `dropped` with admission and queue limits. |
| `matched`, `ineligible` | A match can involve a filter being withdrawn. If that is the only match, both counters rise without an offer. |
| `retainedSkipped`, `tooLarge`, `encodingFailed` | Inspect the retain flag, decoded payload and serialized document before checking the bridge. |
| `offered`, `rejected` | Check binding readiness, source, age and document limits. Offers during a suspension can be rejected. |
| `displaced`, `expired`, `discarded` | Check the burst, queue age, loss of control and any source withdrawal. |
| `displayed`, `inserted`, `started` | Confirm the callback, accepted insertion or turn start appropriate to the policy. |
| `refused`, `uncertain`, `unresolved` | Separate a refused request, an unknown submission outcome and a confirmed turn whose final result is unknown. |

`failedRefusals` counts failures to send the autonomous controller’s refusal of a server request. For Claude channels check `claudeRejected` separately from ordinary drops.

### Locating a missing reading or response

![A new reading can start a turn and lead to several publications. Check the individual results and the receiving clients.](figures/measurement-turn.svg)

**No reading.** Confirm the broker and publisher with a live monitor. Compare the active filter with the concrete topic. For ordinary tools inspect competing waits. For the agent follow `matched` through `offered`.

**No turn.** Verify the thread ID and policy. Display ends locally. Context inserts a reading for later use. For a turn check control, pending work, displacement, expiry and provider readiness.

**No answer on MQTT.** Inspect the instructions and tool calls in this conversation. Check the app-server registration, approval policy, concrete destination and tool result. If no call was made, a wider broker grant cannot produce a reply.

### Resolving startup failures

Work from the failing role’s own environment. Repeat its `--dry-run` with the original file and overrides. Compare executable, native configuration, socket, host, port and security with the peer’s preview. Inspect native configuration locally because it can contain sensitive values.

| Symptom | Corrective action and verification |
|---|---|
| Invalid deployment or rejected role | Remove stale network fields from stdio or Unix objects. Supply absolute socket paths and explicit `legacy` for app-server WS. Start a private child through its owner. |
| Address in use | Identify the existing owner with `ss -ltnp` or `ss -lxnp` under the relevant account. Check Manager and supervision state. Reuse an intended service or change both peers together. |
| Certificate or handshake failure | Check expiry, intended server identity, trust chain, listener type and system time. For a loopback test, generate a fresh directory and update both sides. |
| HTTP 401 or missing tools | Check `/mcp`, the bearer file, app-server environment and selected `mqtt` registration. Verify the app-server’s HTTPS trust separately. Confirm discovery in the affected thread. |
| Bridge connected, provider unavailable | Check its owned child or independent app-server endpoint. Confirm the selected Codex home, account sign-in and provider access. A successful socket connection proves only the transport. |
| Control refused | Identify the current holder. Arrange release and check for a surviving readiness client or previous controller. Verify the next claimant’s role. |
| Thread creation or resume fails | Check the workspace, file access, frame limit, profile and saved ID. Reconcile any uncertain creation first. Preserve existing history while investigating. |
| Agent idle | Check `agent.reason`, `startupMs`, transport and the actual control holder. Check the commission with the agent credential. An ordinary subscription alone starts no inference. |

### Interpreting publication outcomes

Record the turn ID, concrete destination, requested QoS and tool result for each publication. Where a single assessment is accompanied by two shade commands, there are three outcomes to reconcile. The first success establishes nothing about the remaining two.

| Result | What the operator can conclude |
|---|---|
| No `mqtt_publish` request | Inspect the selected conversation’s instructions and the model’s decision. The turn may have required only an explanation. |
| Refused or invalid | Check the host’s tool policy, permitted filter, retain flag and decoded byte limit. Correct the specific refusal before another attempt. |
| `Busy` | Local admission pressure prevented the request. Allow the sender to drain. The writer can refuse further sends at any QoS. At 128 active transactions a new QoS 1 or 2 publication is refused. |
| `submitted` | QoS 0 was submitted locally. Look for an independent receiving client. There is no MQTT publication acknowledgement at this level. |
| `acknowledged` | MQTTMCP received PUBACK at QoS 1 or PUBCOMP at QoS 2. Compare the subscriber’s actual topic and payload. |
| `timeout_unknown` or `disconnected_unknown` | The request may already have reached the broker. Keep the packet ID and time, inspect later evidence and reconcile the destination before approving a retry. |

A packet identifier can be reused. Correlate it with the connection, topic, time and payload. A subscriber’s copy establishes delivery to that subscriber. If a physical actuator is involved, verify its own feedback before claiming a change of position.

If one result is missing, avoid replaying the complete input to obtain it. Another model turn can repeat the successful publications or produce a different set of decisions. Record any unresolved result for the responsible application operator.

## 14. Recovery and return to service

Identify the first process that exited and each child that ended with it. Establish what survived before issuing any start command. A listening bridge may still be serving other users.

![Recovery follows ownership. Stored conversation history, MQTT session state and a running MQTTMCP inbox have different lifetimes.](figures/restart-recovery.svg)

Pause inputs where possible and keep the independent subscriber running. Note the last accepted sample, active turn, outstanding tool calls, process identities and endpoints. Disable automatic restart temporarily if repeated launches would create new threads or obscure an uncertain outcome.

Restore the smallest affected part of the deployment. Recheck its dependencies and their owners. Recover the original profile and thread before allowing automatic turns. A surviving gateway can still contain older entries. Check their age and the application’s treatment of retained messages before re-enabling observations.

### Restoring broker and application state

**Broker connection.** After a transient loss, check `connected` and active coverage. A surviving gateway can retain ordinary queued records, desired filters and waits with their original deadlines. It can reuse confirmed coverage when the session resumes. If the broker lost the session, check that demand is reissued. Distinguish an old record from a fresh arrival.

**Gateway restart.** Expect the inbox, latest values, counters and pending waits to be empty. Configured interests and commissions come from the startup files. Re-establish required dynamic ordinary interest. A retained broker session cannot reconstruct an inbox.

**Persistent client.** With `--retain-session` use a unique `--client-id` and its own private `--session-store`. Preserve the protocol file together with the agent’s sibling `.commissions` file. The latter is a 256 KiB mapped file of dynamic commissions. MQTTMCP validates it before connecting and restores those commissions on restart. Writes are asynchronous. Power loss can interrupt an update.

**If restoration fails**, preserve the evidence and check permissions, free space and the correspondence between broker, ID, grants and files. A malformed commission store prevents startup. Do not copy another client’s file. For a different authorization scope agree on a fresh identity and store.

**Broker state.** MQTTBroker’s own `broker --mqtt-session-store` belongs to the broker operator. It is separate from the gateway’s files. Preserve any required recovery copy before broker startup. The broker reads and removes its store and writes session state on orderly shutdown.

**Credential rotation.** Update a bearer file and the matching client environment together. Keep the two credentials distinct. Restart the affected owners and plan for loss of the gateway’s in-memory data. Check authenticated discovery, subscription and fresh reception.

### Recovering the binding without replay

![The sender cannot tell whether a request was lost or a reply was lost. Submitting the same reading again can create another turn.](figures/revoked-observation.svg)

**Recoverable loss.** Losing control or provider readiness invalidates the binding and discards waiting readings. The agent can check the same thread again once it has control and a ready provider. Confirm the saved ID and use a fresh sample.

**Refusal.** An explicit refusal or `local transport refused request` can suspend the binding. A frame limit and a connection already closing can both cause local refusal. Reconnecting alone does not clear this condition. Check `agent.reason` and the failing request before restarting.

**Unknown outcome.** Inspect the conversation and outgoing actions. The agent does not replay an uncertain insertion or turn. If `creationUnresolved` is true, check the provider’s history. Select the intended existing ID before restarting. Never repeat `new` to find out what happened.

### Planning an upgrade or rollback

Record the build identifiers, active deployment, native settings, agent file and profile references. Keep the previous configuration with the executables that understood it. Allow for changed tool names, role credentials and session formats when planning rollback.

| Change | Check before returning traffic |
|---|---|
| MQTTMCP build or limits | Discover the tools and compare grants, payload limits, subscriptions and latest values using a fresh sample. |
| Bridge or frontend | Preview the selected transport. Confirm who owns the bridge and who holds control. Check the saved conversation ID. |
| Provider or profile | Verify sign-in, model availability, MCP registration, workspace access and continuity of the intended thread. |
| Broker address or identity | Check TLS, MQTT session outcome, desired filters and any replayed transactions before enabling traffic. |
| Workspace procedure | Determine whether the change applies to a new conversation or an existing one. Preserve the previously accepted ID until the replacement has been tested. |

Use an isolated test topic and `display` first. If the check fails, stop the changed group through its owner and restore the known compatible binaries and configuration. Verify that retained state can still be read before reconnecting. Never restore an old sender state blindly over a connection that may already have delivered newer publications.

Record which observations could have arrived during the change. Use a broker-side record or a source operator’s log to determine the gap where available. If no such record exists, report the interval as unverified. A newly successful sample cannot establish what arrived earlier.

### Accepting the recovered installation

Return to service when the actual deployment can be reconciled with the recorded one and a fresh sample produces the expected outcome. Use a test input approved for the active application. Where an automatic action would be inappropriate, commission with `display` and arrange a separately authorized check of the final operating policy.

| Check | Evidence to retain |
|---|---|
| Ownership | Expected services and private children, one owner per listener, no duplicate MQTT client ID. |
| Access | Intended account and profile, verified endpoint trust, authenticated MCP access and the required MQTT grants. |
| Reception | Exact active filter, source and topic, measured counter change and a fresh sample with a known time. |
| Conversation | Saved thread ID, intended procedure, current controller and effective policy. Record any approved replacement. |
| Processing | For `display`, local observation. For `context`, confirmed insertion without a turn. For `turn`, identified inference outcome and any tool results. |
| Delivery | Independent receipt of each required output, plus device feedback where the application depends on physical state. |
| Continuity | Supervisor restored to the agreed policy, shared services still available, previous uncertain outcomes recorded and assigned. |

Resume the normal input and observe the next expected publication. Record the deployment revision, any remaining overrides, time of the check and the last confirmed outcome. If an external dependency could not be exercised, name it in the handover and state exactly where verification stopped.
