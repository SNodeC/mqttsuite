# MQTTMCP — Operator’s Guide

**Agent broker requirement.** With the SNode.C broker, use the first release containing `bf8e22e48` (merged in `ff3b033ac`) or later. It delivers one copy per matching client. SNode.C 7.0.3 and earlier deliver duplicates for overlapping subscriptions. MQTT 3.1.1 §3.3.5 permits extra copies for overlapping subscriptions. MQTTMCP keeps the wire subscriptions and processes every copy because it cannot distinguish copies from separate events. On other brokers duplicate delivery is accepted and one publication can start two agent turns. Avoid overlapping ordinary interest with commissions to prevent this.

### Integrated agent settings

A binary built without `MQTTMCP_AGENT` omits agent help and rejects agent options and `agent-*` sections on the command line and in files, including disabled instances. In an enabled build the four WebSocket clients exist only if the installed AISuite provides WebSocket support.

All `agent-*` bridge clients start disabled. With zero enabled, MQTTMCP runs standalone and rejects agent settings in `mcp`. Settings on disabled instances, including explicitly disabled ones, do not activate the agent. Enable exactly one, for example `agent-unix --disabled=false remote --sun-path /private/bridge.sock`. Multiple enabled clients are invalid. Use HTTP(S) with distinct ordinary and agent credentials. WebSocket instances take `--websocket-path`. Socket retry and reconnect belong to the instance. Only private stdio respawn uses `--agent-respawn-limit`. It caps the delay and sets the minimum child lifetime that resets the delay to one second.

In the `mcp` section use `--agent-token-file`, `--agent-conversation`, `--agent-workspace`, `--agent-instructions-file`, `--agent-policy`, `--agent-capacity`, `--agent-interval-ms`, `--agent-max-age-ms`, `--agent-max-bytes` and `--agent-ready-fd` as described in the [native configuration guide](../../docs/guides/mqttmcp-aisuite.md#native-configuration). Repeat `--agent-allow-subscribe FILTER` for grants and `--agent-commission FILTER SOURCE_ID NAMESPACE NAME QOS RETAINED RAW_BYTES DOCUMENT_BYTES` for configured inputs. Use eight separate tokens per commission. The same settings work in SNode.C configuration files.

`--mqtt-wait-for-inference-ms` affects initial startup only. Zero connects immediately. A positive value waits up to that many milliseconds (default 30000), then connects with inference suspended. Minus one waits until ready and treats a permanent failure as fatal.

With `session --retain-session` protect the session store and its `.commissions` sibling together. Creation reserves the SDK label before saving and activates the commission after rename. A failed replacement before rename refuses the change and releases any new label. After rename a directory sync failure leaves the change active and logs uncertain durability. Startup and each replacement remove stale temporary files. Startup drops commissions outside current policy. Correct a malformed committed file before restarting.

### Protecting the workspace

Use an existing absolute workspace for a new conversation. For an existing thread MQTTMCP checks the workspace when supplied or learned from the provider, including a cold resume. Keep it disjoint in both directions from the ordinary and agent token files, Codex home (`CODEX_HOME` or `$HOME/.codex`), configuration and its directory, the directory of a linked configuration target, runtime directory and local socket, session store and commission store. MQTTMCP resolves relative private paths, `..` and symbolic links. Multiple hard links to private files prevent establishing separation.

Separation is necessary but insufficient. Use owner-only directories (0700) and files (0600), including replacement files, owned by the service account that needs them. Deny model-executed processes read access using a separate OS user and permissions or an enforced sandbox read restriction. Same-user file modes alone cannot enforce that boundary. With a remote bridge or app-server MQTTMCP can enforce only local paths. The operator must enforce isolation on the remote side.

### Startup and recovery

Omit `--agent-ready-fd` to disable notification. Pass a writable pipe, FIFO or socket inherited at process entry with a descriptor number of at least 3. MQTTMCP rejects framework-created descriptors. AISuite takes ownership, sets close-on-exec and nonblocking mode, and closes the descriptor after the single notification attempt or on shutdown.

The SDK records the disposition of each request at settlement. A local refusal before submission and a definite provider refusal are permanent. A confirmed result belongs to its original operation. A disconnect or ambiguous forwarding failure is uncertain. `uncertainOperations` counts these across observation requests including checks and creation. `uncertain` counts only uncertain offers. Never replay a possibly submitted observation. A fresh read checks the existing ID after controller and provider authority return.

Disablement takes precedence over owner suspension, unresolved creation, permanent failure and recoverable loss, in that order. Only an explicit resume can lift owner suspension. Duplicate losses and stale generations cannot authorize recovery. With `--mqtt-wait-for-inference-ms -1`, recoverable loss during the first read waits for that fresh check. Permanent failure or `creationUnresolved` stops startup with the cause. Reconcile the actual thread ID before starting again. A confirmed turn remains correlated by provider generation, conversation and turn through suspension, closure and archival. Its terminal counts once, including a terminal before the start reply. Loss of the provider without a terminal leaves a confirmed start unresolved.

**Known framework limitation (F13).** In SNode.C a private-child launch can block the event loop in `waitpid` after `pidfd_open` fails. This is tracked separately in the framework.

### Checking commissions

Each namespace and name must be nonempty valid UTF-8 of at most 256 bytes. Configuration accepts distinct IDs from 0 through 18446744073709551614. Allocation starts at 1 or just above the highest configured or restored ID. It wraps to 1 before the reserved value 18446744073709551615 and skips occupied IDs. At most 64 grants can hold IDs. Even the largest configured ID leaves room for runtime creation.

The committed store must contain exactly one JSON array with only whitespace following it. Each object has exactly five distinct members, string `filter`, `namespace` and `name`, unsigned integer `source` and unsigned integer `qos` from 0 through 2. A raw NUL, duplicate member, extra data or truncation is a fatal malformed-store error naming the path. Valid entries incompatible with current grants or commission rules are diagnosed, dropped and the surviving set rewritten.

Read `desired` and `qos` for the caller’s role, plus `owner` and `source` for an agent commission. `revision` identifies local intent. `effectiveQos` is the current aggregate target. `appliedQos` is the target of the last successful SUBACK and `grantedQos` is the actual grant. A lower grant satisfies that request. A rejected upgrade can therefore show `state: rejected` alongside earlier coverage. `pending` means a packet still awaits acknowledgement, including after a caller timeout. A completed operation’s `operationRevision` can precede the current revision.

A local send refusal rolls back an immediate ordinary change or attempts to undo a new agent commission. Failure to save the rollback retains the commission and reports the error. A persisted withdrawal stays committed. On refused wire cleanup the call and a repeat for the absent commission return `status: committed`, `committed: true`, `pending: false` and `reconciliationOutstanding: true`. Inspect the current view before issuing another command after a new commission. A filter-only unsubscribe always addresses the current role’s demand.

Refused restore or deferred reconciliation also leaves reconciliation outstanding. Divergence can persist for an uninterrupted connection. At every CONNACK MQTTMCP reconciles unknown coverage and any difference between the current target and the last applied target without duplicating an outstanding operation. A newer revision by either owner supersedes an earlier withdrawal. Session Present preserves this process’s confirmations only. A lost session clears them. A new process establishes coverage afresh.

The MCP output cap applies to both roles. A 1024-byte limit can make `mqtt_status` fail for either credential. Large authorized grant sets can overflow `mqtt_subscriptions` even at 16384 bytes. Both return `-32603 Output limit exceeded`. Size `--maximum-output-bytes` for the populated views and verify both credentials before relying on them for monitoring.

> **Previous release guide.** The workflows, figures and accompanying PDF below describe the earlier controller. Use the [current agent quickstart](../../docs/guides/mqttmcp-aisuite.md) and [current MCP reference](../../docs/guides/mqttmcp.md) with AISuite 4. The interactive controller no longer takes event options. For immediate ordinary consumption replace `mqtt_receive` with `mqtt_wait` and `{"timeoutMs":0}`.

*Deploying and operating interactive and event-driven AI applications*

Copyright © 2026 Volker Christian · [me@vchrist.at](mailto:me@vchrist.at)

An MQTT publisher has sent a reading. Which process should be waiting for it, under whose account, and what should happen next? Those three questions determine how to start an MQTTMCP installation and how to tell whether it is working.

Use chapters 1–4 to select and configure the installation. Chapter 5 gives a complete local acceptance check without inference. For an existing installation, follow the applicable procedures in chapters 6–9, then use chapters 10–14 to operate and recover it.

The [Quickstart Guide](quickstart.md) demonstrates a complete greenhouse application. The [User’s Guide](user-guide.md) develops applications and procedures. The [System Guide](system-guide.md) explains how the components implement the behavior observed here.

## 1. Preparing the installation

Start with the MQTT broker’s operator. Obtain a reachable address, the required trust material, a client identity and permission to use a test topic. If you operate the broker yourself, reserve a listener and choose a test topic that no production application consumes.

![Follow the connections from each AI client through MQTTMCP to the broker. The Codex and Claude Code paths can be commissioned independently.](figures/operational-ecosystem.svg)

Install MQTTMCP where its parent will run, or on the machine that will provide the MCP service. A device publishing telemetry only needs its existing MQTT connection. It needs neither an MCP implementation nor an AI account.

For the local Codex check, use one Linux account with a private runtime directory. For a gateway installation, first establish which account on each machine will open the local files, bind the listener and retain state across restarts.

### Selecting compatible components

The examples use the coordinated development builds of MQTTSuite v1.3.0, AISuite v2.0.0 and SNode.C v5.0.1 with Codex v0.162.1. Record source revisions or package build identifiers alongside the versions. Several builds report the same version while providing different interfaces.

| Installation | Required capabilities |
|---|---|
| Every MQTTMCP host | MQTTMCP built against the matching SNode.C MQTT and MCP interfaces. Include the transports selected for both connections. |
| Bootstrap host | Linux, Bash with `mapfile -d`, jq and the complete `mqttmcp/bootstrap` directory. The launcher reads its schema and jq program beside the script. |
| Local acceptance | Full MQTTBroker, MQTTCLI with IPv4 TLS, OpenSSL with `req -addext` and `ss` from iproute2. An existing broker replaces the local broker in procedure B. |
| Codex backend | Codex with app-server, AISuite’s `codex-bridge` and `codex-controller` with private stdio support. Sign in under the operating profile before enabling the application. |
| Graphical profile | Compatible Codex Manager and CodexUI builds with the selected bridge transport. Use the profile’s configured executables. |
| Claude Code | A compatible signed-in Claude Code installation. Check channel availability separately if unsolicited delivery is required. |

The SNode.C development revision `820562faf99001710dbe2a364460b758ef8b924d` or a compatible successor provides the required interfaces. The released 5.0.1 SDK lacks them. The version printed by `mqttcli --version` identifies the framework. Identify MQTTCLI through its MQTTSuite build.

An account used for inference needs access to a suitable model and the required tools. Human questions and automatically initiated turns can transmit observations and conversation history to the provider and incur charges. Use synthetic data for commissioning.

### Installing and checking a native build

Install Ninja and the native Linux prerequisites in `docs/guides/build-from-source.md` in MQTTSuite and AISuite. Initialize the source submodules. With matching sources side by side, run the following from the MQTTSuite root. Choose a fresh build directory per toolchain and revision. The example stages the framework and MQTTMCP privately and runs the broker and CLI from their build directories.

```bash
root="$PWD/../build/codex"
sdk="$root/snode.c/mqttmcp-operator"
suite="$root/mqttsuite/mqttmcp-operator"

cmake -S ../snode.c -B "$sdk" -G Ninja -DCMAKE_BUILD_TYPE=Debug \
  -DSNODEC_BUILD_APPS=ON -DSNODEC_BUILD_TESTS=OFF \
  -DCMAKE_INSTALL_PREFIX="$sdk/stage"
cmake --build "$sdk" --parallel 4
cmake --install "$sdk"

cmake -S . -B "$suite" -G Ninja -DCMAKE_BUILD_TYPE=Debug \
  -DCMAKE_PREFIX_PATH="$sdk/stage" \
  -Dsnodec_DIR="$sdk/stage/lib/cmake/snodec" \
  -DCMAKE_INSTALL_PREFIX="$suite/install"
cmake --build "$suite" --parallel 4
cmake --install "$suite" --component mcp

export MQTTBROKER_HTML="$PWD/mqttbroker/html"
export PATH="$suite/install/bin:$suite/mqttbroker:$suite/mqttcli:$PATH"
ldd "$suite/install/bin/mqttmcp" | grep libsnodec
```

Adjust `lib` for the platform’s installation layout. Check that the framework libraries resolve to one stage. The `mcp` component installs only MQTTMCP. If you also have the matching AISuite sources beside MQTTSuite, stage its applications against the same SDK.

```bash
ai="$root/AISuite/mqttmcp-operator"
cmake -S ../AISuite -B "$ai" -G Ninja -DCMAKE_BUILD_TYPE=Debug \
  -DCMAKE_PREFIX_PATH="$sdk/stage" -DAISUITE_BUILD_APPS=ON \
  -DCMAKE_INSTALL_PREFIX="$ai/install"
cmake --build "$ai" --parallel 4
cmake --install "$ai"
export PATH="$ai/install/bin:$PATH"
```

Make the compatible Codex executable available to the operating account. Carry the environment into each terminal or service definition.

```bash
command -v bash jq openssl ss mqttbroker mqttcli mqttmcp \
  codex codex-bridge codex-controller
cd mqttmcp/bootstrap
./bootstrap.sh --help
```

Check each returned path. A service account may resolve a different installation from a login shell. All subsequent bootstrap commands run from this directory.

## 2. Selecting a deployment

Choose where each connection terminates and who keeps the receiving service available. Then choose what to do with a publication. An HTTPS MCP connection works equally well for a question from a user and for an observation controller waiting for a measurement.

![The letters identify procedures that can be combined. For example, an existing building broker, a gateway and a remote Codex installation use B, C and D.](figures/deployment-selection.svg)

**A1** is the smallest independent Codex installation with its own broker. Begin there when qualifying a host. Choose **B** for a broker already in operation and **C** when MQTTMCP needs its own lifetime. Use **D** to place listeners on separate hosts, **E** to separate applications and **F** to include a graphical frontend. **G** covers Claude Code.

Count the listeners, then identify the parent of each private child before allocating terminals or supervisor entries. The bootstrap launches one role on the machine where you invoke it.

### Allocating startup and shutdown responsibility

![A private pipe gives the parent responsibility for launching the child. Either kind of listener can outlive a connecting client.](figures/process-ownership.svg)

| Arrangement | Processes to start separately |
|---|---|
| A1, all private after the broker | `mqttbroker` and `controller`. The latter starts the private chain. |
| B, private chain | `controller` only. Verify the existing broker first. |
| C, separate MQTTMCP | Add `mqttmcp` on the service host. Remove the corresponding private launch from the app-server registration. |
| Listening bridge | Start `bridge` before the controller or UI, unless Manager or another owner already runs it. |
| Listening app-server | Start `app-server` before its bridge. Its owner also arranges MCP access. |

For a managed group, perform the same inventory using the profile. Record the owner of every externally supplied service. A shutdown of the group must leave those services available to their other clients.

## 3. Configuration and ownership

Keep the durable application files separate from the login session. A service restart should find the same deployment, account and workspace even when its socket directory has been recreated.

![The operating account needs access to several directories. Only the application workspace is intended to provide project material to the conversation.](figures/operational-directories.svg)

Store the deployment and its native configuration files in a directory controlled by the operator. Restrict credentials and private keys to the accounts that need them. Keep provider profiles, signing material and service configuration outside the workspace.

For a new observation conversation, choose an existing absolute workspace directory separate from the runtime directory, controller configuration and Codex home. The controller checks the path locally. If the app-server runs elsewhere, confirm its view of the workspace or select a conversation already established on that host.

Use a private, account-owned `XDG_RUNTIME_DIR` with mode `0700` for transient files. Arrange for the service environment to supply it independently of a desktop login.

### Changing the right setting

![Work from the symptom to the component that owns the setting. Changing application instructions cannot grant access to an MQTT topic.](figures/configuration.svg)

Keep a copy of the active deployment, its nonsecret overrides and the revisions of the corresponding native files. Record the selected profile, workspace, thread ID and controller policy. Retain secret references separately from any diagnostic report.

**Migrating an older installation.** Replace the executable `codex-bridge-client` and the old `codex-client` section with `codex-controller`. Update named `codex-bridge-client-*` instances to `codex-controller-*`. Inspect service definitions, profile commands and configuration files together. The filename can remain `client.conf` where a launcher requires it.

An obsolete section can be silently ignored. Restart with `display`, inspect the effective server, topic, thread and policy, and accept a fresh sample before restoring the intended policy. A successful process start alone cannot establish that the migration worked.

### Reading a deployment description

Each independently started role reads one JSON object. Empty role objects select defaults. Use `deployment.controller.json` for a private headless chain, `deployment.codexui.json` for the private graphical owner and `deployment.json` for the default listening bridge. Inspect `deployment.local.json` and `deployment.distributed.json` for explicit settings. Their file references and example addresses require local preparation.

| Field | How to supply it |
|---|---|
| `mqttbroker`, `mqttmcp`, `app-server`, `bridge` | Describe all four roles, including services operated elsewhere. A description never starts every role automatically. |
| `controller` | Include it for a listening bridge. With a private bridge, its presence selects the controller as parent. Omit it for CodexUI ownership. |
| `command` | One executable. A bare name uses the launch environment’s `PATH`. A relative name containing a slash resolves from the JSON directory. |
| `config` | Native file for broker, MQTTMCP, bridge or controller. The launcher otherwise selects `/dev/null`. Relative paths start at the JSON directory. |
| `app-server.codex-home` | Selects `CODEX_HOME` for this app-server. Relative paths also start at the JSON directory. Omit to use the normal profile environment. |
| `mqttmcp.args` | A stdio-only array of individual strings appended to the MCP arguments. A leading `--config-file` and path supply `config` instead. Specify it only once. |
| Endpoint fields | Use `transport` and, where applicable, `family`, `security`, `host` and `port`. Unix sockets use `path`. RFCOMM uses `host` and `channel`. A WS bridge may set `endpoint`. |

Validate proposed files against `deployment.schema.json`. Preview the actual roles as well. The launcher applies overrides, resolves defaults and checks combinations with `deployment.jq`. It performs only part of the validation a JSON Schema processor provides.

## 4. Bootstrap reference

Run `./bootstrap.sh ROLE [deployment.json] [options]`. Put the optional file immediately after the role. Without it, the script reads `deployment.json` beside itself. A foreground invocation replaces the launcher with the selected application. Use a separate terminal or service for each independently operated role.

![A port override changes the resolved endpoint for one invocation and its children. The broker and the independent controller must agree on the same value.](figures/bootstrap-endpoints.svg)

```bash
./bootstrap.sh mqttbroker deployment.controller.json \
  --mqttbroker-port 9883 --dry-run
./bootstrap.sh controller deployment.controller.json \
  --mqttbroker-port=9883 --dry-run
```

Check the broker’s local address and the remote address in the MQTTMCP command. If the change is permanent, put it in the shared deployment file and retire the overrides together.

When changing a listener, preview the client as well. A preview of `bridge` with a private frontend identifies its owner. Preview `controller` to inspect the complete private launch.

### Roles and command-line options

| Role | Result |
|---|---|
| `mqttbroker` | Starts `mqttbroker` with the selected MQTT listener enabled and the other standard broker listeners disabled. |
| `mqttmcp` | Starts `mqttmcp` as an HTTP or HTTPS service. For stdio, preview the child and start its parent. |
| `app-server` | Runs `codex app-server` on Unix or WS. A bridge starts its own stdio app-server. |
| `bridge` | Runs a listening `codex-bridge` and starts or contacts its app-server. A private bridge requires its frontend. |
| `controller` | Runs `codex-controller` with events enabled and server `mqtt`. Reads observation settings and starts or contacts the bridge. |
| `certificates` | Creates test certificates in a new directory specified by `--tls-dir`. Exits after creation. |

Replace `ROLE` below with `mqttbroker`, `mqttmcp`, `app-server` or `bridge`. Both `--option value` and `--option=value` work for valued options. The last supplied value for a field wins.

| Option | Effect |
|---|---|
| `--ROLE-transport` | Select an allowed transport for that endpoint. |
| `--ROLE-family` | Select `ipv4` or, where supported, `ipv6`. |
| `--ROLE-security` | Select `tls` or `legacy`. The latter uses cleartext. |
| `--ROLE-host` | Set a host name or address without scheme, path or IPv6 brackets. RFCOMM takes a Bluetooth address. |
| `--ROLE-port` | Set a decimal IP port from 1 to 65535. |
| `--tls-dir DIR` | Use loopback test files. Relative paths start at the current working directory. |
| `--dry-run` | Preview commands or certificate paths. Extra stdio arguments are counted and omitted. No service starts. |
| `-h`, `--help` | Show usage, alone or after a role. |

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
| `bridge` · `stdio` | One owning frontend. No listener or second connection. |

IP defaults are `ipv4` and `127.0.0.1`, or `::1` for `ipv6`. Security defaults to `tls` where applicable. A supplied port survives a change of security mode. Omit network fields entirely for Unix and stdio. Edit JSON for socket paths, WS paths, channels, commands, arguments and files. A transport override leaves existing fields in place and can make them invalid.

For example, the following preview uses the default listening deployment and moves the bridge to IPv6 loopback. The app-server remains a private stdio child.

```bash
./bootstrap.sh bridge --bridge-family ipv6 --bridge-port 4601 --dry-run
./bootstrap.sh controller --bridge-family ipv6 --bridge-port 4601 --dry-run
```

Only combinations built into the installed programs work. The bootstrap selects TCP for the MQTT leg. A broker’s native MQTT over WS and WSS listeners and the bridge’s WebSocket transport are separate facilities.

### Credentials and trust

![Verify each connection with the credentials of its actual client. A provider sign-in tells you nothing about access to the MQTT broker.](figures/trust-boundaries.svg)

Provision the certificate chain and matching private key on each TLS server. Give clients the appropriate trust anchors and expected server name. Keep keys on the host that terminates TLS. Store passwords and tokens in access-restricted files. Avoid passing secret values on command lines. Restrict access to the deployment itself because it selects executable programs.

For HTTP and HTTPS, MQTTMCP reads one bearer token from its token file. Supply the same value to the Codex app-server through `MCP_BEARER_TOKEN` in its protected launch environment. Use HTTPS across hosts. Keep plain HTTP and plain WS inside an appropriately isolated environment.

A local preview cannot check permissions, identity, listener availability, provider access or the contents of native configuration. Test these under the service account. Never include a bearer value, provider profile or complete process environment in a support request.

## 5. A · Commissioning a local backend

Use A1 to establish a known working installation on one host. The only listening service you start is the broker. The controller creates a conversation in a fresh workspace and displays the observation locally. You can check the delivery path before deciding whether to let a measurement start a turn.

![The private deployment has two foreground jobs. Three stdio links remain local to the operating account. Provider access still requires a configured Codex profile.](figures/local-deployment.svg)

Open three terminals under the same account with the same environment. Start each in `mqttmcp/bootstrap`. Reserve terminal 1 for the broker, terminal 2 for the controller and terminal 3 for a test publisher. The test uses `ops/check/in`, a non-retained message and a subscription grant for that exact topic. It grants no publish access to MQTTMCP.

Use an isolated host. The test certificate authenticates the server. Other local clients with broker access could also publish to this topic.

### Preparing the first run

In terminal 1, check that the runtime directory belongs to you and has mode `700`. The listener query should return no rows. If the port is occupied, identify the owner. Use B to reuse an approved broker, or choose another free port consistently for all participants.

```bash
id -un
stat -c '%U %a %n' "$XDG_RUNTIME_DIR"
ss -H -ltn 'sport = :8883'
```

Create a fresh run directory. If `mkdir` fails, stop and check the existing directory before writing any files. Keep the workspace path and the conversation ID in your commissioning record.

```bash
umask 077
run="${XDG_RUNTIME_DIR:?}/mqttmcp-check"
mkdir -m 700 "$run"
workspace=$(mktemp -d "$HOME/operations-check.XXXXXXXX")
printf 'Workspace %s\n' "$workspace"

jq '.mqttmcp.args = ["--allow-subscribe", "ops/check/in"]' \
  deployment.controller.json > "$run/deployment.json"

cat > "$run/controller.conf" <<EOF
[codex-controller]
json=true
event-topic="ops/check/in"
event-thread="new"
event-workspace="$workspace"
event-policy="display"
EOF

./bootstrap.sh certificates "$run/deployment.json" --tls-dir "$run/tls"
./bootstrap.sh controller "$run/deployment.json" \
  --tls-dir "$run/tls" --dry-run
```

Expect one certificate pair, `mqttbroker.crt` and `mqttbroker.key`. The certificate role creates seven-day self-signed credentials for selected TLS listeners on `localhost`, `127.0.0.1` or `::1`. It requires a new directory and refuses to replace one. Ordinary startup never renews these files. The preview should show the app-server registration for `mqtt` and a controller that launches its private bridge.

### Starting the broker and controller

In terminal 1, leave the foreground broker running.

```bash
./bootstrap.sh mqttbroker "$run/deployment.json" --tls-dir "$run/tls"
```

In terminal 2, check for one `LISTEN` entry at `127.0.0.1:8883`. Then start the controller with the same file and trust directory.

```bash
run="${XDG_RUNTIME_DIR:?}/mqttmcp-check"
ss -H -ltn 'sport = :8883'
./bootstrap.sh controller "$run/deployment.json" --tls-dir "$run/tls"
```

![A listener is the first checkpoint. Wait for the controller to report active reception before sending the non-retained sample.](figures/startup.svg)

Enter `events status` at the controller prompt. In `client.observations`, check that `connected`, `controller` and `providerReady` are true. Record `conversation`. Check `server` = `mqtt`, `topic` = `ops/check/in`, `policy` = `display` and `state` = `receiving`. If a check fails, keep the publisher idle and use chapter 13.

### Proving delivery and closing the test

In terminal 3, send one distinct reading after the controller is ready. This command creates an independent MQTT connection. It returns to the shell after publishing.

```bash
run="${XDG_RUNTIME_DIR:?}/mqttmcp-check"
mqttcli --config-file /dev/null in-mqtts --disabled=false \
  remote --host 127.0.0.1 --port 8883 \
  tls --ca-cert "$run/tls/mqttbroker.crt" \
      --ca-cert-accept-unknown=false --sni localhost \
  session --client-id ops-publisher-01 \
  pub --topic ops/check/in --message 'check-01 21.6 C' \
  socket --reconnect=false
```

In terminal 2, find the sample in the observation report. Enter `events status` again. Compare these fields with the baseline taken before publication.

| Evidence | Expected result for one fresh sample |
|---|---|
| Topic and payload | `ops/check/in` and `check-01 21.6 C` identify this test. |
| `accepted` | Increases by one. The controller received the observation through MCP. |
| `inserted` and `started` | Both remain unchanged. The application displayed the observation without adding it to history or initiating inference. |
| Subsequent status | Reception resumes. A quiet interval can end with an ordinary wait timeout. |

To finish, enter `events disable`, wait for `disabled` and enter `quit`. Confirm that the private children have exited, then interrupt the test broker in terminal 1 with Ctrl+C. Repeat the listener check. The port should be free. For the listening variant in the following section, retain the test directory and restart only the broker. Otherwise, retire the test key and run directory once the operating account no longer needs them. Preserve the workspace and profile if you intend to resume the conversation.

For an authorized test of model-selected replies, use the [Quickstart Guide](quickstart.md) in its own run directory. Its independent subscriber provides evidence for the return path.

### A · Keeping a local bridge available

Use a listening bridge when the controller must be replaceable while the app-server stays up. This local variant also supports the handover in chapter 11. Begin with the prepared files from A1, a running broker and no active private controller. The commands below assume the same account and runtime directory in every terminal.

In the bridge terminal, derive an alternative file. Leave the existing deployment intact. If `controller.conf` still specifies `new`, this test will create another conversation. To resume an existing application, first set its saved thread ID as described in chapter 11.

```bash
run="${XDG_RUNTIME_DIR:?}/mqttmcp-check"
jq --arg socket "$run/bridge.sock" \
  '.bridge = {transport:"unix", path:$socket}' \
  "$run/deployment.json" > "$run/listener.json"
./bootstrap.sh bridge "$run/listener.json" --tls-dir "$run/tls"
```

In a separate terminal, check the socket and start the controller. The bridge’s children received the broker trust settings when the bridge started. The controller now connects only to a local socket.

```bash
run="${XDG_RUNTIME_DIR:?}/mqttmcp-check"
ss -H -lx | grep -F "$run/bridge.sock"
./bootstrap.sh controller "$run/listener.json"
```

Confirm the conversation and `receiving` state. Send the test publication from another shell using a new sample value. Disable events, wait for the last request to settle, release control and quit the controller. Run the socket check again. The bridge should still be listening.

For a handover, leave it running. To finish the test, stop the dedicated bridge from its own terminal, verify the socket is no longer listening and stop the test broker last.

## 6. B and C · Reusing services

**B1 and B2.** Obtain the endpoint from the broker operator. Verify the supported protocol, port, authentication method, trusted issuer, assigned client ID and permitted topics. A remote broker changes the address and trust requirements. The owner of a local broker may equally well be another service.

![In either arrangement MQTTMCP makes the outbound connection. Leave the existing broker under its current owner throughout commissioning and shutdown.](figures/existing-broker.svg)

For B1, keep the loopback address if the existing broker accepts it. For B2, set `mqttbroker.host` to the supplied name. Its value must be usable by MQTTMCP on its own host. Omit the `mqttbroker` launch entirely and supply client credentials through `mqttmcp.config`. Keep `mqttbroker` in the description so the client can derive its peer.

Before connecting to a retained or busy topic, set `display` and record the initial counters. A new subscription may bring a retained publication immediately.

### B · Changing the broker connection

The following example derives a B2 description from the private template. Use a fresh directory for this variant. Replace the illustrative DNS name, trust path, client ID and test topic with the broker operator’s values. Supply a matching `controller.conf` as in chapter 5.

```bash
umask 077
site=$(mktemp -d "$HOME/mqtt-site.XXXXXXXX")
jq '.mqttbroker = {host:"meter.example.org", port:8883}
    | .mqttmcp.config = "mqttmcp.conf"' \
  deployment.controller.json > "$site/deployment.json"

cat > "$site/mqttmcp.conf" <<'EOF'
[session]
client-id="ops-meter-01"

[in-mqtts.tls]
ca-cert="/etc/mqtt/site-ca.pem"
ca-cert-accept-unknown=false
sni="meter.example.org"

[mcp]
allow-subscribe="ops/check/in"
EOF

./bootstrap.sh controller "$site/deployment.json" --dry-run
```

Where broker authentication requires it, provision `username` and `password` in the protected `session` section. Add any required client identity under the selected TLS instance. Inspect `mqttmcp in-mqtts tls --help` for the installed build. Keep credentials out of JSON, shell history and screenshots. Supply site certificates through native configuration and omit `--tls-dir`.

Once the preview, account and topic agree, run the controller and obtain a fresh sample from an authorized publisher.

```bash
./bootstrap.sh controller "$site/deployment.json"
```

If a previously stable MQTT connection begins cycling as soon as this one starts, compare client IDs with the broker operator. Two processes connecting under the same identity can displace each other. Stop the new process until the identities are distinct.

### C · Operating a separate MCP endpoint

![C1 uses HTTP on an isolated loopback interface. C2 uses HTTPS across hosts. Both services require a bearer token on requests to `/mcp`.](figures/mqttmcp-service.svg)

Select `mqttmcp.transport` = `http` and move any stdio `args` into the service’s native configuration. Set `security` to `legacy` explicitly for C1 or use the TLS default for C2. The operator starts the `mqttmcp` role once and verifies its MQTT connection separately from its HTTP endpoint.

On a Codex deployment the bootstrap supplies the URL and bearer environment variable name when it starts the app-server. For stdio it supplies the executable and arguments instead. These settings apply to that invocation. Do not register a second `mqtt` server with `codex mcp add`. Inspect the selected profile for conflicting entries.

If another operator supplies the app-server, confirm its active registration and environment with that operator. Changing the bridge’s copy of the JSON cannot reconfigure a running Codex process.

### C1 · Checking the service without inference

Continue from B with its broker trust and test grant in place. Stop the private B controller before reusing its MQTT identity. Use a new token file in the protected site directory. The addition below extends the final `[mcp]` section of the B example. For an existing file, put the option in that section explicitly.

```bash
umask 077
openssl rand -hex 32 > "$site/mcp.token"
printf 'token-file="%s"\n' "$site/mcp.token" >> "$site/mqttmcp.conf"

jq '.mqttmcp += {transport:"http", security:"legacy"}' \
  "$site/deployment.json" > "$site/service.json"
printf 'Site directory %s\n' "$site"
./bootstrap.sh mqttmcp "$site/service.json"
```

In a second terminal set `site` to the printed directory. With the matching SNode.C example client on `PATH`, inspect the service and its broker connection. The subshell limits the lifetime of the test environment variable.

```bash
(
  export MCP_BEARER_TOKEN="$(cat "$site/mcp.token")"
  snodec-mcp-client --config-file /dev/null --log-console stderr \
    mcp-client-http remote --port 3337 client --command tools
  snodec-mcp-client --config-file /dev/null --log-console stderr \
    mcp-client-http remote --port 3337 client \
    --command call --name mqtt_status
)
```

Expect the eight MQTT tools and `connected` true. The grant alone can leave the subscription list empty. For the controller check, supply the token to the parent of the app-server in that terminal.

```bash
(
  export MCP_BEARER_TOKEN="$(cat "$site/mcp.token")"
  ./bootstrap.sh controller "$site/service.json"
)
```

Verify an active subscription and send a fresh sample.

For C2, provision the `mcp-https` listener’s certificate and key and client trust for the gateway name. Verify the authenticated HTTPS endpoint from the app-server host. Restrict any browser access to the exact trusted origins using `mcp --allowed-origin`.

### Deciding whether a service may be shared

![The two sessions share one consumer. A peek leaves the oldest entry available. A receive removes it. Reading the latest-value resource leaves the queue untouched.](figures/shared-inbox.svg)

Allow multiple clients to share a process only when they can also share its permissions, subscriptions and consumption of messages. An additional diagnostic session can change application behavior merely by receiving the next reading. Monitoring with `mqtt_status` and `mqtt_subscriptions` leaves the inbox intact.

For a non-consuming inspection of queued data, use `mqtt_peek` with the appropriate filter. An empty inbox can also mean that an outstanding `mqtt_wait` took the matching publication directly. Compare the controller’s counters before investigating loss.

Where two applications must each receive every eligible sample, give each its own MQTTMCP process and broker identity. If either requires a service, allocate a separate endpoint and token. Chapter 8 describes the remaining isolation choices.

## 7. D · Distributing the services

**D1.** Put MQTTMCP on a gateway near the broker when the AI host should reach only an authenticated MCP endpoint. Give the gateway its own MQTT identity and topic grants. Keep the Codex account and workspace on the AI host.

![Four independently launched roles run on three hosts. The operator on host C starts a listening bridge and a controller. The bridge owns its app-server.](figures/distributed-mqttmcp.svg)

Use the same deployment description on the three hosts. Each role reads the files it needs on its own machine. Distribute public trust material to the corresponding clients and provision secret files only where they are used. The bootstrap launches processes locally. Run each command on its assigned host under the designated account.

The host names in the description serve both the listener and its clients. Use addresses that resolve appropriately on both sides. A wildcard bind address is unsuitable as a client destination. Check DNS and the route from the actual client host before commissioning.

### D1 · Preparing the three hosts

Save this example as `deployment.json` in the deployment directory on each host. Substitute the site’s names and the absolute socket path in a private runtime directory on host C. Set `site` in each shell to its local deployment directory.

```json
{
  "mqttbroker": {
    "host": "broker.example.org",
    "config": "broker.conf"
  },
  "mqttmcp": {
    "transport": "http",
    "host": "gateway.example.org",
    "config": "mqttmcp.conf"
  },
  "app-server": {"transport": "stdio"},
  "bridge": {"transport": "unix", "path": "/run/user/1000/energy.sock"},
  "controller": {"config": "controller.conf"}
}
```

| Host | Local preparation |
|---|---|
| A · Broker | In `broker.conf` configure the `in-mqtts` server certificate and key, broker authentication and subscription policy. Allow the gateway to subscribe to `building/energy/measurements`. |
| B · Gateway | In `mqttmcp.conf` set a distinct session ID, broker credentials, `in-mqtts` client trust and `mcp-https` server identity. Supply `mcp.token-file` and `mcp.allow-subscribe` for the exact meter topic. |
| C · AI host | Give the app-server trust for the gateway and the matching `MCP_BEARER_TOKEN` through the bridge’s launch environment. Supply a signed-in profile. Configure the controller for the exact meter topic, an authorized conversation ID and `display`. |

A private stdio bridge on C is another valid choice when handover is unnecessary. Replace the entire `bridge` object with `{"transport":"stdio"}`. Start only the controller on C. The gateway and broker remain unchanged.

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
allow-subscribe="building/energy/measurements"

[mcp-https.tls]
cert="/etc/mqtt/gateway-chain.pem"
cert-key="/etc/mqtt/gateway.key"
```

On C, keep the gateway’s server key off the AI host. Configure trust for `gateway.example.org` and provide the matching bearer value through the environment of the service that starts Codex. Put the following in `controller.conf` after substituting the assigned thread ID.

```ini
[codex-controller]
json=true
event-topic="building/energy/measurements"
event-thread="<assigned-thread-id>"
event-policy="display"
```

Preview the `mqttmcp` command on B and the `bridge` command on C with the D1 file. Look for an MQTT peer at `broker.example.org:8883` and an MCP URL of `https://gateway.example.org:3338/mcp`. The controller on C should name only the local bridge socket as its peer.

For D1 with an existing broker, run only the gateway, bridge and controller roles. Coordinate the test publication with the broker operator.

### D2 · Moving the app-server

![A separate app-server takes responsibility for the Codex profile and MCP registration with it. The bridge connects to the selected listener.](figures/app-server-ownership.svg)

For a separate local service, replace the D1 `app-server` object with a Unix endpoint. For a separate host use WS only on a trusted isolated path. The following commands produce alternatives from D1. Select one file for all affected roles.

```bash
jq '.["app-server"] = {
  transport:"unix", path:"/run/user/1000/provider.sock"
}' "$site/deployment.json" > "$site/unix.json"

jq '.["app-server"] = {
  transport:"ws", security:"legacy", host:"ai.example.org", port:4500
}' "$site/deployment.json" > "$site/ws.json"
```

Run the `app-server` role on its host before connecting the bridge. Move gateway trust and the token to that service’s launch environment. If MQTTMCP itself uses stdio, its executable and broker credentials must also be available on the app-server host.

### D3 · Operating from a remote workstation

Keep the app-server under the bridge on the AI host. Change the bridge frontend to WSS so the operator’s workstation can connect. The gateway and broker retain their D1 settings.

![The workstation knows the bridge and the assigned conversation. The gateway holds the building’s MQTT credentials. The model account stays on the AI host.](figures/remote-energy-desk.svg)

```bash
jq '.bridge = {transport:"ws", security:"tls", host:"ai.example.org",
               endpoint:"/codex", config:"bridge.conf"}' \
  "$site/deployment.json" > "$site/desk.json"
```

Configure server identity under `codex-bridge-wss-ipv4` on the AI host and client trust under `codex-controller-wss-ipv4` on the workstation. Restrict access to trusted frontends. Check port 4600, the server name and `/codex` at both ends. SNI selects a server name and by itself proves no certificate identity.

In `controller.conf` use the thread ID assigned on the AI host. Verify the workspace and account with its owner before enabling events. Closing the workstation controller leaves the AI host’s listening bridge available.

### Bringing a distributed installation into service

![The lanes show readiness dependencies. Independent services can start in parallel. Confirm the subscription even when it predates the controller.](figures/distributed-startup.svg)

For D1 use a separate terminal for each line. For D2 use the chosen D2 file throughout and add `./bootstrap.sh app-server` with that file on the provider host. For D3 use `desk.json` and run the last line on the workstation. Skip externally supplied roles.

```bash
./bootstrap.sh mqttbroker "$site/deployment.json"   # A
./bootstrap.sh mqttmcp "$site/deployment.json"      # B
./bootstrap.sh bridge "$site/deployment.json"       # C
./bootstrap.sh controller "$site/deployment.json"   # C
```

Verify broker acceptance from B and authenticated MCP discovery from the provider host. Confirm control, provider readiness, conversation ID and `receiving` at the controller. Have the meter operator publish one agreed sample. Match the payload and time at the source and controller. Reconcile any difference before changing policy.

## 8. E and F · Independent and managed operation

**E.** A building can run several AI applications through one MQTT broker. Give each independently controlled application a separate bridge and controller. A second controller connecting to the same bridge competes for the same authority.

![The grower, energy analyst and diagnostics technician share a broker. Their MQTT identities, conversations, processing policies and output grants differ.](figures/independent-ai-applications.svg)

Start from the smallest working description for each application. Assign a unique client ID, a private session store if used, and a distinct profile and workspace where histories or access must be separated. Allocate nonconflicting socket paths and listener ports. Private stdio children need no port reservation.

Test isolation before enabling automatic turns. Send one sample to each input in turn and check the change in each controller’s counters. For the arrangement shown, only the matching controller should advance. Stop one application and verify that the other two continue receiving.

### F · Adding Codex Manager and CodexUI

![These deployments use the same local transport. The difference is who starts the listening bridge and which frontend currently controls it.](figures/headless-and-managed.svg)

In Manager, select the profile’s Codex home, executables and ownership of the bridge and app-server separately. Use **Check installed transports** after a build or ownership change. Verify the profile’s MCP registration, trust and credentials under the app-server account. A registration passed to an earlier bootstrap invocation applies only to that invocation.

For a listener, use **Start & open** and check the account state. Manager’s `codex-controller` probe uses `--json --events=false`. It checks readiness and relinquishes control before the UI opens. A green readiness indication here does not establish that observations are running.

Use the UI to inspect the intended conversation. For MQTT-triggered inference, arrange a listening bridge and transfer control to a separately configured observation controller as described in chapter 11. Keep the broker and any independently operated MQTTMCP service running.

### Choosing the graphical owner

![F1 has one private frontend. F2 and F3 allow another authorized frontend to take control after the previous holder releases it.](figures/bridge-ownership.svg)

**F1 · Private.** Select **Stdio · owned child** for the bridge. Disable listening frontends in its native configuration. Sign in using the selected profile’s Codex setup instructions. Manager gives CodexUI the launch command. Use **Check readiness** on the existing window. Closing the UI stops its bridge and any owned app-server. Check the equivalent ownership selection with `./bootstrap.sh bridge deployment.codexui.json --dry-run`.

**F2 · Managed listener.** Let Manager start the local listener and open CodexUI. Use the profile’s **Account / Sign in** flow where needed. Close the window to end that frontend session. Stop the managed service through Manager when all clients have finished.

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
      "type": "stdio",
      "command": "mqttmcp",
      "args": ["--config-file", "/srv/pump/mqttmcp.conf"]
    }
  }
}
```

```bash
claude --strict-mcp-config --mcp-config "$PWD/tools.json"
```

Once the subscription is active, send a synthetic alarm. Ordinary tool access leaves the session idle. An authorized request for `mqtt_receive` can retrieve the queued alarm. A request to Claude may itself invoke the model. End this session before reusing its MQTT identity.

For G3, add `claude-channel="factory/pump-07/alarm"` to the same `[mcp]` section. Retain the startup subscription. The development example in the [User’s Guide](user-guide.md) uses Claude Code 2.1.331 with the MCP 2025-11-25 handshake. Use the following only for that approved development setup. The switch admits the named local server as a development channel.

```bash
MCP_PROTOCOL_NEGOTIATION=legacy claude --strict-mcp-config \
  --mcp-config "$PWD/tools.json" \
  --dangerously-load-development-channels server:mqtt
```

Confirm the channel notice, then publish a fresh alarm. Check for a channel event before looking for a model response. Review `claudeRejected` for local refusals. An ordinary tool connection can succeed while the channel remains unavailable. Close the session after the test and return the native file to the intended operating policy.

## 10. MQTT access and service limits

Inspect the authorization list and the active subscriptions separately. In the greenhouse example, one startup subscription collects four sensor reports. The observation controller requests the measurement topic when it begins receiving. Neither subscription grants permission to send a shade command.

![A subscription grant names the filter a client may request. A publication grant matches a concrete destination. Check both against the broker’s own policy.](figures/greenhouse-access.svg)

A grant for `greenhouse/sensors/+/status` allows that exact filter to be requested. A request for `greenhouse/sensors/air/status` needs its own grant even though matching air reports arrive through the wildcard subscription. The controller also needs an exact grant for its input topic.

The grant `greenhouse/shade/+/set` allows any shade name at that level. Where only two actuators are approved, grant `greenhouse/shade/east/set` and `greenhouse/shade/west/set` separately. Keep outputs outside the controller’s trigger topic.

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
| `--token-file` | Required for HTTP(S). One nonempty line containing only the token. Restart the service after rotation. |
| `--allow-subscribe` | Permit the exact requested filter. Default deny. |
| `--subscribe` | Authorize and request this filter at startup. |
| `--resource` | Provide the latest value of a concrete authorized topic. Establish matching subscription interest separately. |
| `--allow-publish` | Permit matching concrete names. Default deny. |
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

Keep controller waits within the service maximum. Check client, HTTP and proxy deadlines as well. A shorter outer deadline can end the request before MQTTMCP returns its timeout result. A timeout ends that wait. It leaves the subscription in place.

When `dropped` rises, compare payload and response sizes with these limits before enlarging the inbox. Admission can fail before buffering. Under inbox pressure the oldest entries are discarded first. A single oversized entry that cannot fit on its own can be dropped while smaller entries remain.

Use `mqttmcp --config-file FILE --show-config` to inspect native settings locally. To generate a fresh native file, use `-w FILE` with the desired configuration arguments. SNode.C reports a successful configuration write with exit status 2. Verify the destination and values before using that file. Keep configuration dumps private.

### Inspecting and changing subscription state

Use an authenticated MCP client connected to the application’s actual server. A new private server started for diagnostics would show its own inbox. For a commissioning identity, the following arguments illustrate a reversible check. Confirm the application owner has released any consuming wait before changing interest.

| Tool | Arguments and evidence |
|---|---|
| `mqtt_status` | `{}`. Check `connected`, `rejection`, `pending`, `buffered`, `bytes`, `dropped` and `waits`. |
| `mqtt_subscriptions` | `{}`. Find the exact filter, `desired` flag, requested `qos`, `state` and `grantedQos`. |
| `mqtt_subscribe` | `{"filter":"ops/check/in","qos":1}`. Wait for `acknowledged` and inspect the granted QoS. |
| `mqtt_peek` | `{"filter":"ops/check/in"}`. Inspect the oldest queued match without removing it. |
| `mqtt_receive` | Same filter. Consume one match now or get `empty`. |
| `mqtt_wait` | `{"filter":"ops/check/in","timeoutMs":5000}`. Consume one match or report `timeout`. |
| `mqtt_unsubscribe` | `{"filter":"ops/check/in"}`. Check the acknowledgement and resulting state. Previously queued samples can remain. |
| `mqtt_publish` | For an authorized output test only, supply a concrete `topic` and string `payload`. Optional `encoding`, `qos` and `retain` default to `utf8`, 0 and false. |

An `inactive` filter has no active subscription. While `pending`, allow the request to finish. Only a successful SUBACK establishes `active`. For `rejected`, resolve the broker policy before requesting the desired filter again. For `unavailable`, check connection and session recovery first.

To change active QoS, unsubscribe, wait for confirmation and subscribe at the requested level. Schedule the gap. A non-retained sample published during the change may be missed. Restore the original intent and verify it before returning the controller to service.

## 11. Controlling observations

Bind the source to the intended conversation before activating the application. Record the server name, exact input topic, Codex thread ID, policy and current controller. A listening bridge can have several connected frontends. Only one holds control at a time.

![Each policy gives a different expected outcome for the same accepted input. The publisher cannot choose the conversation or authorize a turn.](figures/observation-binding.svg)

Use **display** for delivery checks. Use **context** when an operator will ask a question later. Use **turn** only after approval for unattended model access, the data being sent and potential costs. Keep publication grants as narrow as the application permits.

At initial activation the controller checks the MQTT tools, connection and subscription. It can request the granted exact topic when needed. A later withdrawal of interest requires attention. Check for an outstanding consuming wait or a previous controller before attempting to restore reception.

### Controller configuration reference

Set these options under `[codex-controller]`. The bootstrap supplies `--events` and `--event-server mqtt`. A saved configuration should identify its intended policy explicitly.

| Option | Selection and limits |
|---|---|
| `--events` | Enable unattended observation handling and remain running at input EOF. False for an interactive-only client. |
| `--event-server` | MCP registration name. The bootstrap selects `mqtt`. |
| `--event-topic` | One exact authorized topic, up to 256 bytes, without `+` or `#`. |
| `--event-thread` | A saved ID or `new`. Record the resulting ID before replacing or restarting a controller. |
| `--event-workspace` | Existing absolute working directory for a new conversation. |
| `--instructions-file` | Local UTF-8 Markdown for creation only. Use a readable nonempty regular file without NUL bytes. |
| `--event-policy` | `display` by default, `context` or `turn`. |
| `--event-wait-ms` | Consuming wait, 5,000 ms. Range 250–10,000. |
| `--event-interval-ms` | Minimum processing interval, 1,000 ms. Range 100–3,600,000. |
| `--event-max-bytes` | Serialized observation limit, 8,192 bytes. Range 256–65,536. Codex insertion and turn input have a further 8,192-byte document limit. |
| `--event-max-age-ms` | Maximum age including deferral, 60,000 ms. Range 1,000–86,400,000. Check clock agreement across hosts. |
| `--event-retained` | Accept retained snapshots. Off by default. Consider the effect of a repeated snapshot after reconnect. |
| `--json` | Emit compact JSON records, one per line on stdout. Keep diagnostics on stderr. |
| `--event-ready-fd` | Command-line supervisor notification descriptor. Verify actual receiving state separately. |
| `--bridge-maximum-frame-bytes` | Encoded bridge envelope limit. Default 67,108,864 bytes. Account for instructions and escaping. |
| `--bridge-websocket-endpoint` | Bridge WS or WSS path, default `/codex`. |

### Preserving the conversation and procedure

When creating a conversation, put its procedure on the controller host. For example, an energy operator can create a context-only application with the following native settings.

```ini
[codex-controller]
event-topic="building/energy/measurements"
event-thread="new"
event-workspace="/srv/workspaces/energy"
event-policy="context"
instructions-file="/srv/procedures/energy.md"
```

Verify the reported `conversation`. A true `specialized` flag confirms procedure use at creation in the current binding history. A false value after attaching to an existing ID can mean that its provenance is unknown. The file contents travel through the bridge and may appear in provider history or raw traces. Keep secrets out of the procedure.

**For subsequent starts**, disable events, finish outstanding work and stop the controller. Replace `new` with the recorded ID in `event-thread`. Remove the creation-only workspace and procedure settings. Resume under the original provider profile. Editing the procedure file affects future creations. An existing conversation retains its own procedure.

Workspace `AGENTS.md` instructions and native skills have separate lifetimes. To check a skill on a listening deployment, use the following controller commands with the correct path and ID. The second command requests a potentially billable turn.

```text
skills --cwd /srv/workspaces/energy
turn <thread-id> --skill review-probe -- Check the last reading.
```

The skill must be installed, enabled and uniquely resolvable in the target workspace. Selection applies to that turn. Automatic MQTT turns carry the observation without a typed question or an explicit skill selection. Check the conversation procedure when automatic behavior differs from an interactive test.

**Acceptance check.** With `context` selected, send one distinct reading. Expect `inserted` to increase and `started` to remain unchanged. After authorization, ask about the last reading on that same ID without supplying its value. Use `watch on` to inspect the reply. A correct answer using the inserted reading without another receive confirms the operator has selected the right history.

### Transferring control without closing the bridge

![Handover transfers control of a listening bridge. The receiving frontend needs its own authority and observation settings.](figures/controller-handover.svg)

Pause the input source where possible. Record the conversation ID, current policy and last accepted sample. Enter `events disable` and check `events status`. Wait for the old consuming request to settle and inspect any active turn. Enter `release`, confirm the role change, then `quit`.

In CodexUI claim control and select the recorded conversation. When finished, release control there. Start the controller against the same listener with the recorded ID. Check `controller`, `providerReady`, topic, policy and `receiving` before resuming the input. Verify the first sample in the intended conversation.

A private bridge has no handover endpoint. Closing its owner closes the bridge. To resume later in another deployment, establish access to the saved provider history and verify that the thread can be resumed.

### Commands during operation

Enter commands in the running controller, one per line. Wait for the corresponding report before entering a dependent command. The controller’s `help` lists the complete interactive syntax for the installed version.

| Command | Operational use |
|---|---|
| `events status` | Read state, reason, active binding and counters. Save before and after a test. |
| `events disable`, `events enable` | Disarm and re-enable the configured observation binding. A resolved thread ID survives this cycle. |
| `events suspend`, `events resume` | Suspend reception and request resumption of the existing binding after resolving the cause. Check that authority is still valid. |
| `watch on`, `watch off` | Show or hide streamed provider notifications. Unattended startup normally hides them. |
| `snapshot` | Inspect bridge state. Compare control and provider status with observation status. |
| `threads`, `read ID` | Identify a conversation and check its saved history before resuming work. |
| `resume ID` | Attach interactively to a known conversation. Check the observation binding independently. |
| `acquire`, `release` | Request or relinquish control. Check the resulting role before acting. |
| `interrupt ID TURN` | Request interruption of a specific active turn. Inspect the resulting outcome and any tool calls already made. |
| `reconnect` | Reconnect to a listener. For private stdio the prior bridge must finish before replacement. Recheck the thread. |
| `quit` | End the client, including its private bridge if present. |

To change policy, disable events, allow the outstanding wait to finish and stop the controller. Change `event-policy` in the native file, retain the exact thread ID and restart under the same owner. Read back the effective policy before resuming traffic. Re-enabling a running controller does not reload an edited file.

## 12. Supervision and shutdown

A foreground process can handle observations unattended. It still needs an owner responsible for startup, logging, orderly termination and recovery. Closing an interactive terminal is an unreliable way to manage a backend.

![Choose one supervisor for each owned group. A broker or gateway supplied by another operator remains outside that group.](figures/process-supervision.svg)

For a service manager, supervise each independent foreground invocation of `bootstrap.sh`. In A1 that means one entry for the broker and one for the controller. Give each its working directory, absolute deployment path, account, executable search path, runtime directory and required environment. The controller’s children belong to its process tree.

The bootstrap requests foreground execution for SNode.C roles. Stdio protocol streams must remain available to their parent. Configure restart behavior in the supervisor. Before automating restart, verify how the application resumes its designated conversation and how an operator can stop repeated failures.

### Using the AISuite supervisor

`codex-mqtt-run PROFILE URL|external|stdio [external]` operates one AISuite profile. It reads native files in the profile directory. Prepare the MCP registration in the selected Codex environment. The supervisor uses a listening bridge even when the second argument is `stdio`.

| Argument | Responsibility |
|---|---|
| `PROFILE` | Owned directory, mode `0700`, with `client.conf` using current controller keys. The supervisor uses `PROFILE/run` for its lock, socket and control pipes. |
| `http://…/mcp` or `https://…/mcp` | Start MQTTMCP using `mqttmcp.conf`. The URL must agree with the configuration. The unauthenticated readiness probe expects HTTP 401. |
| `stdio` | Codex starts a private MQTTMCP under its own MCP registration. |
| `external` in second position | Reuse an independently supplied MQTTMCP service. |
| Optional final `external` | Reuse a bridge configured in `client.conf`. Otherwise provide `bridge.conf` for the owned Unix listener. |

```bash
codex-mqtt-run "$HOME/energy-profile" stdio
```

Use a Bash version with `wait -n -p`, plus `flock`, `stat`, `mkfifo` and `grep`. The URL variant also uses `curl`. The supervisor locks the runtime directory. A second owner or an occupied command path prevents startup. Check the client’s actual state after `controller ready`. The readiness descriptor can also signal deliberate disarming.

To prepare for handover, pause inputs and disable observations first. Send `SIGUSR1` to the verified supervisor process to stop the controller and `SIGUSR2` to request its return. A stopped controller can leave owned services running. Loss of an owned bridge or MQTTMCP ends the group. When all services are external, check that the supervisor still exists before requesting a restart. `SIGTERM`, `SIGINT` and `SIGHUP` end the group and clean up its owned children.

### Stopping without losing the last result

![Keep the independent monitor running until the disposition of the last accepted sample and any publications is known.](figures/controlled-shutdown.svg)

Pause test inputs. Enter `events disable` and wait for confirmation. Allow the last `mqtt_wait` to settle. A late result can consume an input and be discarded after disarming. Check the last turn, its tool results and the subscriber before releasing control. Disabling observations leaves any active turn in progress.

For a private chain, `quit` closes the owned bridge. For a listening deployment, release control, close the client and stop only the services assigned to you. Stop an owned bridge before its independent app-server and stop dependent clients before a dedicated gateway. Stop the test broker last.

For a managed group, use its owner’s stop procedure. Check for child exit, remaining listeners and the continued availability of shared services. Preserve session files, the intended thread ID and any unresolved outcome in the shift record.

## 13. Monitoring and diagnosis

Observe one identified publication from an independent MQTT client through the application. Record the time, topic, test value and expected policy. Take counter readings before and after the test. A busy broker may deliver unrelated messages during the same interval.

![Follow the individual reading as far as the selected policy requires. Only the return path needs a model turn, an authorized publication and an independent receiving client.](figures/operational-evidence.svg)

For regular monitoring, use a dedicated MQTT subscriber with a separate client ID and read access only to the required topics. Begin before publishing and confirm its SUBACK. A live dashboard can show the age of the latest report. An existing MQTTStore installation can supply historical evidence if it was already recording the relevant topics.

Keep operational logs separate from confidential payloads. Redact provider details, prompts and credentials before sharing traces. Capture status while the affected process still exists. Restarting it can erase the evidence needed to distinguish overload from a missing subscription.

### Reading status and counters

| Observation | Interpretation and next check |
|---|---|
| `connected=false` in `mqtt_status` | Check DNS, port, TLS, broker identity and the last CONNACK `rejection`. A listening MCP endpoint can answer while its MQTT connection is down. |
| `pending` rises | Inspect broker acknowledgements and connectivity. The count includes live sender transactions, including replay. It reads zero offline even when outcomes remain unresolved. |
| `buffered` or `bytes` rises | Compare the input rate with consumption. Check for queued topics that the selected controller never requests. |
| `dropped` rises at MQTTMCP | Compare decoded payload size, encoded response capacity and inbox limits. Check whether a latest-value resource advanced. |
| `waits` remains nonzero after disarming | Check for another consuming client or an outstanding request. Wait for its deadline. Up to 64 waits can coexist at the server. |
| `timeouts` rises at the controller | A quiet topic produces ordinary wait timeouts. Confirm active subscription and send one test sample before diagnosing a fault. |
| `accepted` rises | Reception succeeded. Compare `inserted` for context and `started` for an automatic turn with the selected policy. |
| `deferred` rises | Inspect an active turn and the minimum interval. One observation can be held pending processing. Its age continues to advance. |
| `stale` or `dropped` rises | Inspect `reason`, control changes, age, size and retained delivery. Compare gateway and controller clocks. |
| `refused` or `uncertain` rises | Check authority and outstanding provider requests. Resolve whether an operation already took effect before repeating it. |
| A turn ends | Compare `completed`, `failed` and `interrupted` with the turn ID. Then inspect each requested output separately. |

Counter values belong to the process or binding being observed. After a restart, establish a new baseline. A change of process identity can otherwise look like a sudden recovery.

### Locating a missing reading or response

![Begin at the last confirmed step. A missing output can be the correct result for the active policy or for an application instruction.](figures/missing-message.svg)

**No measurement.** Confirm the publisher and independent subscriber use the same broker. Check the concrete topic, spelling, case, subscription time and SUBACK. Then inspect MQTTMCP’s active filter, `dropped` and competing waits. A fresh, distinct non-retained sample distinguishes new reception from an older buffered entry.

**Measurement present, conversation unchanged.** Check the controller’s actual thread ID, policy and reason. A `display` observation ends locally. A `context` observation should increase `inserted` without increasing `started`. For `turn`, inspect any deferred sample and the provider’s disposition of the request.

**Turn completed, no reply.** Confirm the procedure belongs to this conversation and actually calls for a publication. Find the requested topic, tool authorization and result. If no call was made, changing broker permissions alone cannot produce the reply.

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
| Receiving never starts | Inspect `reason`. Check the exact topic grant, tool availability, broker connection, active subscription and previous wait. Verify the native section names after migration. |

### Interpreting publication outcomes

Record the turn ID, concrete destination, requested QoS and tool result for each publication. Where a single assessment is accompanied by two shade commands, there are three outcomes to reconcile. The first success establishes nothing about the remaining two.

| Result | What the operator can conclude |
|---|---|
| No `mqtt_publish` request | Inspect the selected conversation’s instructions and the model’s decision. The turn may have required only an explanation. |
| Refused or invalid | Check the host’s tool policy, permitted filter, retain flag and decoded byte limit. Correct the specific refusal before another attempt. |
| `Busy` | Local admission pressure prevented the request. Allow the sender to drain. The writer can refuse further sends at any QoS. The acknowledged-publish limit is 128 active transactions. |
| `submitted` | QoS 0 was submitted locally. Look for an independent receiving client. There is no MQTT publication acknowledgement at this level. |
| `acknowledged` | MQTTMCP received PUBACK at QoS 1 or PUBCOMP at QoS 2. Compare the subscriber’s actual topic and payload. |
| `timeout_unknown` or `disconnected_unknown` | The request may already have reached the broker. Keep the packet ID and time, inspect later evidence and reconcile the destination before approving a retry. |

A packet identifier can be reused. Correlate it with the connection, topic, time and payload. A subscriber’s copy establishes delivery to that subscriber. If a physical actuator is involved, verify its own feedback before claiming a change of position.

If one result is missing, avoid replaying the complete input to obtain it. Another model turn can repeat the successful publications or produce a different set of decisions. Record any unresolved result for the responsible application operator.

## 14. Recovery and return to service

Identify the first process that exited and include each child that ended with it. Establish what survived before issuing any start command. A replacement controller can reconnect to a listener still serving other users.

![Recovery follows ownership. Stored conversation history, MQTT session state and a running MQTTMCP inbox have different lifetimes.](figures/restart-recovery.svg)

Pause inputs where possible and keep the independent subscriber running. Note the last accepted sample, active turn, outstanding tool calls, process identities and endpoints. Disable automatic restart temporarily if repeated launches would create new threads or obscure an uncertain outcome.

Restore the smallest affected part of the deployment. Recheck its dependencies and their owners. Recover the original profile and thread before allowing automatic turns. A surviving gateway can still contain older entries. Check their age and the application’s treatment of retained messages before re-enabling observations.

### Restoring broker and application state

**Broker connection.** After a transient loss, check `connected` and the active subscriptions. A surviving MQTTMCP process can retain queued entries, desired filters and waits with their original deadlines. If you also operate MQTTBroker, preserve the configured `broker --mqtt-session-store` before startup when a recovery copy is needed. The broker reads and removes the store at startup and writes session state on clean shutdown. The client’s session file is separate. Distinguish a newly admitted sample from one that was already waiting.

**MQTTMCP restart.** Expect the inbox, latest values and pending waits to be empty. Check the configured startup subscriptions and re-establish required dynamic interest. An existing broker session does not reconstruct the process’s inbox. Verify the first new latest value by its receipt time.

**Retained MQTT session.** Use the original client ID and its matching private session store. A new session may begin without a file. Resuming a broker session requires valid local state. The framework consumes the accepted file and writes a new one on orderly disconnect. A file containing JSON `null` can represent empty state. A zero-byte file cannot.

If restore or save fails, preserve the available evidence. Check ownership, directory permissions, free space and the correspondence between broker, ID and file. Recover matching state or agree on a fresh identity and store with the broker operator. Do not copy another client’s file or silently discard pending transactions.

**Provider or controller restart.** Restore `CODEX_HOME` and use the recorded thread ID. A conversation with saved history can retain its original procedure after a cold restart. An empty thread may have no persisted rollout. Resolve a failed resume explicitly with the application owner before creating a replacement.

**Credential rotation.** Coordinate new server credentials and client trust on the affected link. For a bearer change, update the protected token file and the matching client environment. Restart MQTTMCP and the client that reads the environment. Plan for loss of the service’s buffered data. Check authenticated discovery, subscription and fresh reception before retirement of the old credentials.

### Planning an upgrade or rollback

Record the build identifiers, active deployment, native files, service definitions and profile references before replacing an executable. Preserve a matching set of components. A controller configuration written for an earlier binary may start with defaults under a newer one. Keep the last known working configuration with the executables that understood it.

| Change | Check before returning traffic |
|---|---|
| MQTTMCP build or limits | Discover the tools and compare grants, payload limits, subscriptions and latest values using a fresh sample. |
| Bridge or controller | Preview the selected transport. Inspect effective option and instance names. Verify control acquisition and the exact saved conversation. |
| Provider or profile | Verify sign-in, model availability, MCP registration, workspace access and continuity of the intended thread. |
| Broker address or identity | Check the TLS identity, MQTT session outcome, desired filters and any replayed transactions before enabling the controller. |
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
