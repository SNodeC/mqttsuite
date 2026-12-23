# Commissioning MQTTMCP as an agent

[Standalone MCP reference](mqttmcp.md#banner) · [Deployment profiles](../../mqttmcp/docs/deployment.md) · [Agent architecture](../../mqttmcp/docs/design/mqttmcp-agent.md)

One `mqttmcp` process owns the MQTT session and the MCP HTTP(S) listener. Incoming broker publications go directly to the configured observation binding. A separate ordinary interest can receive the same publication through a wait, the inbox and a latest-value resource. Only an authorized MCP call can publish an action. No agent reception requires discovery, an MCP call or an inbox entry.

**Agent broker requirement.** With the SNode.C broker, use the first release containing `bf8e22e48` (merged in `ff3b033ac`) or later. It delivers one copy per matching client. SNode.C 7.0.3 and earlier deliver duplicates for overlapping subscriptions. MQTT 3.1.1 §3.3.5 permits extra copies for overlapping subscriptions. MQTTMCP keeps the wire subscriptions and processes every copy because it cannot distinguish copies from separate events. On other brokers duplicate delivery is accepted and one publication can start two agent turns. Avoid overlapping ordinary interest with commissions to prevent this.

## Build and stage

Start in the MQTTSuite checkout with a matching SNode.C 7 installation and the dependencies in the [native guide](mqttmcp.md#build-from-the-matching-sources).

```sh
root="$PWD/../build/codex"
ai="$root/AISuite/agent-v4"
suite="$root/mqttsuite/agent-v4"
cmake -S ../AISuite -B "$ai" -G Ninja -DAISUITE_BUILD_CODEX_TESTS=ON \
  -DCMAKE_INSTALL_PREFIX="$ai/sdk"
cmake --build "$ai" --parallel 4
cmake --install "$ai" --prefix "$ai/sdk"
cmake -S . -B "$suite" -G Ninja -DMQTTMCP_AGENT=ON -DBUILD_TESTING=ON \
  -DCMAKE_PREFIX_PATH="$ai/sdk" -DMQTTMCP_TEST_BRIDGE="$ai/sdk/bin/codex-bridge" \
  -DMQTTMCP_TEST_CODEX="$(command -v codex)"
cmake --build "$suite" --target mqttbroker mqttmcp --parallel 4
ctest --test-dir "$suite" -R mqttmcp --output-on-failure
cmake --install "$suite" --component mcp --prefix "$suite/install"
export PATH="$suite/install/bin:$ai/sdk/bin:$PATH"
```

`MQTTMCP_AGENT` defaults to `OFF`. The standalone build skips AISuite discovery, headers, sources and linkage. When enabled it links `AISuite::OpenAICodex` privately. WebSocket support follows the installed SDK. All `agent-*` clients are disabled by default. With none enabled, MQTTMCP runs standalone. Explicitly disabled instances (`--disabled=true`) and their settings have the same effect as omitted instances. An agent-specific option in `mcp`, even an explicit default, still requires an enabled client. Enable exactly one client for integrated operation. Multiple enabled clients are an error. Agent mode requires HTTP(S), two distinct bearer tokens and a conversation. Standalone stdio still supports Claude Channels. The optional loopback tests use a private Codex home, real local executables and synthetic model replies. The full model matrix requires the WebSocket and model provider features of AISuite and Codex 0.162.1 compatible protocol behavior.

A binary built without `MQTTMCP_AGENT` omits agent help and rejects agent options and `agent-*` sections on the command line and in files, including disabled instances. In an enabled build the four WebSocket clients exist only if the installed AISuite provides WebSocket support.

## Prepare a profile

Use an existing absolute workspace for a new conversation. For an existing thread MQTTMCP checks the workspace when supplied or learned from the provider, including a cold resume. Keep it disjoint in both directions from the ordinary and agent token files, Codex home (`CODEX_HOME` or `$HOME/.codex`), configuration and its directory, the directory of a linked configuration target, runtime directory and local socket, session store and commission store. MQTTMCP resolves relative private paths, `..` and symbolic links. Multiple hard links to private files prevent establishing separation.

Separation is necessary but insufficient. Use owner-only directories (0700) and files (0600), including replacement files, owned by the service account that needs them. Deny model-executed processes read access using a separate OS user and permissions or an enforced sandbox read restriction. Same-user file modes alone cannot enforce that boundary. With a remote bridge or app-server MQTTMCP can enforce only local paths. The operator must enforce isolation on the remote side.

Use a private profile directory outside an empty, dedicated workspace. Keep the two bearer files, model credentials and provider state inaccessible to untrusted workspace processes. Use a fresh MQTT client ID. This example assumes a local broker on port 18883, a configured Codex provider, and an owned private runtime directory. Set `profile` to an absolute directory and substitute an existing absolute workspace below.

```sh
umask 077
profile="$PWD/greenhouse-profile"
mkdir -m 700 "$profile" "$profile/codex"
openssl rand -hex 32 > "$profile/ordinary.token"
openssl rand -hex 32 > "$profile/agent.token"
export CODEX_HOME="$profile/codex"
export GREENHOUSE_MCP_TOKEN="$(cat "$profile/agent.token")"
```

Register only the existing HTTP endpoint in this Codex profile. Supply the agent credential only to the app-server environment. Stdio MCP registration launches a second server with an independent MQTT connection. Restrict other tools and the workspace separately. Every interactive approval request is refused, including unknown methods. By default a turn can fail to publish while its input has been delivered successfully.

```toml
[mcp_servers.mqtt]
url = "http://127.0.0.1:3337/mcp"
bearer_token_env_var = "GREENHOUSE_MCP_TOKEN"
```

If the operator authorizes automatic publication, grant that specific tool in the isolated profile. This example permits every action within the server's publication grants. Keep the grant narrow and leave this setting out for observation-only operation.

```toml
[mcp_servers.mqtt.tools.mqtt_publish]
approval_mode = "approve"
```

### Native configuration

Use the `mcp` section for agent policy and grants. The SNode.C command line and configuration file use the same options. The old agent JSON file is no longer read. Here are the agent settings for the command below in file form. Substitute absolute paths. When using the file, omit the corresponding command-line settings and select it with `--config-file`.

```ini
mcp.agent-token-file="/private/agent.token"
mcp.agent-conversation="new"
mcp.agent-workspace="/work/greenhouse"
mcp.agent-policy="display"
mcp.agent-allow-subscribe=["test/in" "test/pump"]
mcp.agent-commission=["test/in" 7 "mqttmcp" "greenhouse" 1 false 4096 8192]
agent-unix.disabled=false
agent-unix.remote.sun-path="/run/user/1000/greenhouse.sock"
```

Repeat `--agent-allow-subscribe FILTER` for up to 64 exact grants of at most 256 bytes each. A grant alone creates no subscription. Repeat `--agent-commission FILTER SOURCE_ID NAMESPACE NAME QOS RETAINED RAW_BYTES DOCUMENT_BYTES` once per configured commission. Each field is a separate argument. In a file, append each group of eight fields inside the same space-separated array. Quote filters as single strings, including wildcards, punctuation, spaces or empty levels. There is no delimiter inside the filter.

Each namespace and name must be nonempty valid UTF-8 of at most 256 bytes. Configuration accepts distinct IDs from 0 through 18446744073709551614. Allocation starts at 1 or just above the highest configured or restored ID. It wraps to 1 before the reserved value 18446744073709551615 and skips occupied IDs. At most 64 grants can hold IDs. Even the largest configured ID leaves room for runtime creation.

Supply QoS 0–2, `true` to accept retained messages or `false` to skip them, and both byte limits. Each filter must be granted exactly. Commissions may overlap ordinary interest but must be disjoint from each other and from `--allow-publish` grants. Configuration errors identify the commission by its one-based position.

Start with `--agent-policy display` (the default), which sends the document to the local information log. Protect that log. With `context` the document is inserted without starting a turn. With `turn` the model receives an external output with the selected namespace and name, empty input and no call ID. Treat payloads as untrusted. Keep standing instructions in a separate file.

## Start and verify

Run MQTTMCP and the shared bridge in separate terminals. Use the same socket path. Set `profile` and `PATH` in each terminal. The bridge needs the Codex environment from the profile setup. The first command deliberately requests ordinary interest on the same input so an operator can check both paths.

```sh
mqttmcp --config-file /dev/null session --client-id greenhouse-agent \
  in-mqtt remote --host 127.0.0.1 --port 18883 \
  mcp --transport http --token-file "$profile/ordinary.token" \
  --agent-token-file "$profile/agent.token" --agent-conversation new --agent-workspace /work/greenhouse \
  --agent-policy display --agent-allow-subscribe test/in --agent-allow-subscribe test/pump \
  --agent-commission test/in 7 mqttmcp greenhouse 1 false 4096 8192 \
  --subscribe test/in --resource test/in --allow-publish test/out \
  mcp-http local --host 127.0.0.1 --port 3337 \
  agent-unix --disabled=false remote --sun-path "$XDG_RUNTIME_DIR/greenhouse.sock"
```

```sh
codex-bridge --config-file /dev/null --daemonize=false \
  codex --app-server-transport stdio --app-server-executable codex \
  codex-bridge local --sun-path "$XDG_RUNTIME_DIR/greenhouse.sock"
```

With the ordinary credential call `mqtt_status`. Check `mcpReady`, `connected`, `agent.controller`, `agent.providerReady` and `agent.bindingReady` independently. Use `mqtt_subscriptions` with each credential to check confirmed coverage. `agent.toolReachability` remains `unknown` until a separate application check is implemented. The optional readiness descriptor receives `ready` followed by a newline once the binding is ready. This signal does not assert broker coverage.

Omit `--agent-ready-fd` to disable notification. Pass a writable pipe, FIFO or socket inherited at process entry with a descriptor number of at least 3. MQTTMCP rejects framework-created descriptors. AISuite takes ownership, sets close-on-exec and nonblocking mode, and closes the descriptor after the single notification attempt or on shutdown.

The MCP output cap applies to both roles. A 1024-byte limit can make `mqtt_status` fail for either credential. Large authorized grant sets can overflow `mqtt_subscriptions` even at 16384 bytes. Both return `-32603 Output limit exceeded`. Size `--maximum-output-bytes` for the populated views and verify both credentials before relying on them for monitoring.

Open an ordinary `mqtt_wait` with `{"filter":"test/in","timeoutMs":10000}`, then send `hihi` once to `test/in`. Expect one ordinary message, an empty inbox and one agent offer. Read `mqtt://latest/topic-test%2Fin` to check the latest value. Stop the bridge and repeat. Ordinary tools continue and agent offers are rejected. Restore the bridge and check that a new publication alone advances inference. For agent-only operation remove `--subscribe` and `--resource`. Ordinary clients then see no history for this filter.

Save the confirmed `agent.conversation` before restarting. Replace `new` with that ID for a persistent thread. Only new creation accepts `--agent-instructions-file`, a nonempty UTF-8 regular file up to 1 MiB. A thread without persisted history may be unavailable to a fresh provider. Reconcile `creationUnresolved` before attempting another creation. Each bridge has one controller. For concurrent interactive control use another bridge. Supervisors should keep MQTTMCP running across bridge outages.

### Transport and startup settings

The listener must report success before the agent connects to the bridge. `--mqtt-wait-for-inference-ms` defaults to 30000 and delays the first MQTT connection until the binding is ready or the deadline passes. On timeout MQTT connects with inference suspended. Zero connects immediately. Minus one waits indefinitely for readiness and treats permanent initial binding failure as fatal. Positive values extend to 3600000. Once connected, MQTT and MCP survive loss of controller, bridge or provider. Restoring authority checks the same conversation. No ambiguous request is replayed.

| Bridge | Native connection settings |
|---|---|
| `unix` | `agent-unix --disabled=false remote --sun-path PATH` |
| `stdio` | `agent-stdio --disabled=false remote --exec 'codex-bridge --config-file /dev/null --daemonize=false codex --app-server-transport stdio --app-server-executable codex codex-bridge --disabled=true codex-bridge-stdio --disabled=false'` |
| `tcp4`, `tcp6` | `agent-tcp4 --disabled=false remote --host 127.0.0.1 --port PORT` or the IPv6 instance |
| `tls4`, `tls6` | `agent-tls4 --disabled=false remote --host HOST --port PORT tls --ca-cert CA.pem` or the IPv6 instance |
| `ws4`, `ws6`, `wss4`, `wss6` | Corresponding `agent-` instance, with per-instance `--websocket-path` defaulting to `/codex` and TLS settings for WSS |

Use HTTPS with a trusted certificate for remote tools and TLS or WSS for remote bridges. Socket clients use SNode.C retry and reconnect. Both are enabled by default with unlimited tries, a 1 s initial delay, base 1.8, zero jitter, a 60 s retry limit and 1 s reconnect time. Adjust these in the selected instance, for example `agent-unix --disabled=false socket --retry-limit 90 --retry-tries 5`. A private child retries after one second. Repeated short lifetimes or failed launches double the delay up to `--agent-respawn-limit` (1–3600 seconds, default 60). A child that runs for at least that many seconds resets the next delay to one second. The child ends with the parent. The bridge can itself manage a private app-server or connect to a separately managed one.

**Known framework limitation (F13).** In SNode.C a private-child launch can block the event loop in `waitpid` after `pidfd_open` fails. This is tracked separately in the framework.

## Authority and recovery

The SDK records the disposition of each request at settlement. A local refusal before submission and a definite provider refusal are permanent. A confirmed result belongs to its original operation. A disconnect or ambiguous forwarding failure is uncertain. `uncertainOperations` counts these across observation requests including checks and creation. `uncertain` counts only uncertain offers. Never replay a possibly submitted observation. A fresh read checks the existing ID after controller and provider authority return.

Disablement takes precedence over owner suspension, unresolved creation, permanent failure and recoverable loss, in that order. Only an explicit resume can lift owner suspension. Duplicate losses and stale generations cannot authorize recovery. With `--mqtt-wait-for-inference-ms -1`, recoverable loss during the first read waits for that fresh check. Permanent failure or `creationUnresolved` stops startup with the cause. Reconcile the actual thread ID before starting again. A confirmed turn remains correlated by provider generation, conversation and turn through suspension, closure and archival. Its terminal counts once, including a terminal before the start reply. Loss of the provider without a terminal leaves a confirmed start unresolved.

| Operation | Ordinary subject | Agent subject |
|---|---|---|
| `mqtt_wait`, `mqtt_peek`, resources | Shared ordinary inbox and configured latest values | Denied before reception or resource access |
| `mqtt_subscribe` | Add or update ordinary demand | Create a commission within `--agent-allow-subscribe` |
| `mqtt_unsubscribe` | Withdraw ordinary demand while keeping history | Remove an agent-owned commission only |
| `mqtt_status`, `mqtt_subscriptions` | Ordinary inbox statistics and authorized filters | No inbox statistics, agent filters and ownership |
| `mqtt_publish` | Explicit publication grants, size, retain, QoS and writer limits | Same checks |

Each subscription grant is an exact filter. `plant/#` alone does not permit `plant/room`. Each list permits up to 64 filters of at most 256 bytes. Commissions require unique unsigned source IDs, nonempty labels and disjoint filters. Agent-created commissions use the namespace `mqttmcp`. No commission can intersect a publication grant. Wildcards obey the MQTT root dollar rule, empty levels and the zero-level suffix of `#`. External topic remapping can still create feedback. Ordinary filters may overlap commissions.

The agent supplies a filter and optional QoS. MQTTMCP assigns a source ID and filter-derived label, skips retained messages and applies the binding limits. Removing a source discards unsent work for that source. Configured commissions survive negative SUBACK as rejected and can recover on reconnect. A negative SUBACK triggers removal of an agent commission when the operation still matches current intent and the earlier confirmed request cannot cover the commission’s QoS. MQTTMCP counts that rejection even if saving the removal fails. Delayed acknowledgements remain correlated after a caller timeout. Changes during an outstanding operation can return `submitted`. Check the final role view. Effective QoS is the maximum requested by both owners. A change issues another SUBSCRIBE. A lower successful grant is accepted and reported separately. Only the last withdrawal needs UNSUBSCRIBE.

Read `desired` and `qos` for the caller’s role, plus `owner` and `source` for an agent commission. `revision` identifies local intent. `effectiveQos` is the current aggregate target. `appliedQos` is the target of the last successful SUBACK and `grantedQos` is the actual grant. A lower grant satisfies that request. A rejected upgrade can therefore show `state: rejected` alongside earlier coverage. `pending` means a packet still awaits acknowledgement, including after a caller timeout. A completed operation’s `operationRevision` can precede the current revision.

A local send refusal rolls back an immediate ordinary change or attempts to undo a new agent commission. Failure to save the rollback retains the commission and reports the error. A persisted withdrawal stays committed. On refused wire cleanup the call and a repeat for the absent commission return `status: committed`, `committed: true`, `pending: false` and `reconciliationOutstanding: true`. Inspect the current view before issuing another command after a new commission. A filter-only unsubscribe always addresses the current role’s demand.

Refused restore or deferred reconciliation also leaves reconciliation outstanding. Divergence can persist for an uninterrupted connection. At every CONNACK MQTTMCP reconciles unknown coverage and any difference between the current target and the last applied target without duplicating an outstanding operation. A newer revision by either owner supersedes an earlier withdrawal. Session Present preserves this process’s confirmations only. A lost session clears them. A new process establishes coverage afresh.

For persistent intent add `--retain-session --session-store /private/greenhouse.session` in the `session` section. MQTTMCP keeps agent-created commissions in `<session-store>.commissions` only for retained sessions. Preserve both files together in a private writable directory. Before CONNECT the application removes stale `.tmp` files, validates the committed file and restores intent even if the broker retained its session. A malformed store stops startup. Commissions that no longer meet current grants, identity or overlap rules are logged and dropped, and the remaining set is rewritten.

The committed store must contain exactly one JSON array with only whitespace following it. Each object has exactly five distinct members, string `filter`, `namespace` and `name`, unsigned integer `source` and unsigned integer `qos` from 0 through 2. A raw NUL, duplicate member, extra data or truncation is a fatal malformed-store error naming the path. Valid entries incompatible with current grants or commission rules are diagnosed, dropped and the surviving set rewritten.

Creation validates the commission and reserves the SDK label before writing. A refused label leaves no saved commission. A failure before rename releases the new label. For retained sessions, activation follows the successful rename. Removal persists the change before removing the label, so queued observations survive a refused removal.

Each retained-session change removes any stale `.tmp` sibling, writes a complete private replacement, syncs and closes it, renames it over the store and syncs the directory before sending the broker request. These synchronous operations can delay the event loop, so use reliable local storage. A failure before rename refuses the tool change and preserves the previous intent. If cleanup also fails, the next change retries the unlink without a restart. A directory sync failure after rename reports uncertain durability in the log. The running process keeps the new intent and writes the full snapshot again on the next change. If a rejected commission cannot be removed, it remains recorded and the failure is reported.

When changing authorization scope use a fresh client ID and store. An in-process resume reuses unchanged confirmed coverage, reconciles pending work and reissues current demand if the broker lost the session.

## Limits and accounting

Receipts carry `id`, `topic`, `payload`, `encoding`, `bytes`, `qos`, `retained`, `dup` and `receivedMs`. The agent ID is the local publication sequence. MCP has independent IDs and drops. Eligibility begins at delivery, including before SUBACK. Only confirmed coverage reports active. Agent admission checks retained policy, raw size (0–65536), then compact JSON size (1 through `--agent-max-bytes`) including escaping and Base64 expansion. Agent-created commissions use `--agent-max-bytes` for both limits. MCP size, envelope and resource limits apply independently.

Defaults are one pending document, 8192 bytes, 60000 ms maximum age and 1000 ms spacing. The binding holds one reserved offer plus `--agent-capacity` pending documents (0–1024). Zero drops incoming offers while busy. One keeps the newest pending item across sources. A full larger FIFO evicts its oldest pending item. A burst can displace an infrequent source. The document bound is `(capacity + 1) × maxBytes` before metadata and transient encoding. `--agent-max-bytes` ranges from 256 to 65536. Context and turn have an additional 8192-byte ceiling. `--agent-max-age-ms` (1000–86400000) uses local monotonic time through the last pre-dispatch check. `--agent-interval-ms` (100–3600000) spaces submissions. A running turn blocks the next turn.

At settled status boundaries, check the following cumulative identities.

```text
eligible = consumed + dropped + buffered
matched = ineligible + retainedSkipped + tooLarge + encodingFailed + offered
offered = rejected + displaced + expired + discarded + displayed + inserted
        + started + refused + uncertain + queued + inFlight
started = completed + failed + interrupted + unresolved + running
```

On suspension, rejected counts new offers and discarded counts unsent work already admitted. Uncertain means a lost handoff result. Unresolved means a confirmed turn whose outcome became unknowable. Neither is permission to replay. Interactive consumers migrating from the previous release should use `mqtt_wait` with `timeoutMs` zero in place of `mqtt_receive`. Remove the old controller event options and supervisor from service definitions.
