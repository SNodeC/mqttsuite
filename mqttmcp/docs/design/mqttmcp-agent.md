# MQTTMCP as an MQTT-driven agent

One `mqttmcp` process owns one MQTT connection. It serves ordinary MCP clients and can also drive one AISuite observation binding. The incoming path is a direct local call. The model reaches MQTT through authorized MCP tools on the existing HTTP(S) endpoint.

```text
Broker → Mqtt → MqttMcp::published
                    ├─ ordinary interest → latest values, waits and inbox
                    │                       Claude Channel in standalone stdio
                    └─ commission → AgentObserver → AISuite Observations
                                                      ↓
                                              bridge → app-server
Broker ← Mqtt ← MqttMcp tools ← HTTP(S) with agent credential ← app-server
```

## Receipt and delivery

[`Mqtt`](../../lib/Mqtt.cpp) owns protocol callbacks. [`MqttMcp`](../../lib/MqttMcp.cpp) constructs one immutable local `Publication` per PUBLISH callback with a process sequence, topic, payload bytes, QoS, retain and duplicate flags, Unix receive time and monotonic receive time. It determines ordinary interest before offering the publication to [`AgentObserver`](../../lib/AgentObserver.cpp). The SDK defers delivery and bridge work to the event loop.

* An ordinary match requires ordinary demand and active, pending or previously confirmed coverage. The ordinary path applies its own incoming payload and MCP output limits. An accepted publication updates any configured latest value. A live wait can consume the publication immediately. Otherwise the bounded inbox retains it subject to byte and count limits. An eligible standalone Claude Channel can also receive a live, non-retained notification.
* A commission can receive a publication before SUBACK, including offline backlog delivered on reconnect. A matching withdrawal without a current commission counts as ineligible. A current commission checks retained policy, raw size, encoding and serialized size in order. An ordinary wait, inbox overflow or MCP size refusal cannot consume or suppress the agent offer. Agent-only delivery leaves no ordinary history.
* The agent document contains `id`, `topic`, `payload`, `encoding`, `bytes`, `qos`, `retained`, `dup` and `receivedMs`. The agent document’s `id` is the receipt sequence. Ordinary MCP messages have their own IDs. Binary data uses Base64. The SDK offer also carries source ID and monotonic receipt time. The configured label is resolved at admission. Payloads are untrusted data and cannot supply authority, labels or standing instructions.

**Broker requirement.** For the SNode.C broker use the first release containing `bf8e22e48`, merged in `ff3b033ac`, or later. It delivers one copy per matching client. SNode.C 7.0.3 and earlier deliver duplicates for overlapping subscriptions. MQTT 3.1.1 section 3.3.5 permits extra copies. MQTTMCP preserves the requested wire filters and handles each copy independently. Equal publications can be genuine separate events. With other brokers duplicates are accepted and can start two turns. Avoid overlapping ordinary interest with commissions if that is unacceptable.

## Subscription ownership and broker state

The process has one [`SubscriptionRegistry`](../../lib/SubscriptionRegistry.h) keyed by exact filter. Each record separates ordinary and agent permissions, ordinary demand and QoS, an optional commission, withdrawal, intent revision, state, confirmed request and actual broker grant. Ordinary clients share one demand. A grant alone creates no demand. `--subscribe` grants ordinary access and sets initial demand. `--allow-subscribe` grants ordinary access without subscribing.

| Commission owner | Creation | Removal |
|---|---|---|
| Configuration | `--agent-commission` at startup | Change configuration and restart |
| Agent | Agent `mqtt_subscribe` with filter and optional QoS | Agent `mqtt_unsubscribe` or rejection handling |

Each commission must be an exact member of the agent grants. A grant of `plant/#` cannot commission `plant/room`. Commission filters must be pairwise disjoint and must not intersect any `--allow-publish` grant. The intersection check considers empty levels, the zero-level suffix of `#` and the MQTT root `$` exclusion. Ordinary filters may intersect commissions. Source IDs must be unique. For runtime creation MQTTMCP assigns the next source ID, the namespace `mqttmcp` and a filter-derived name. It skips retained data and uses the binding byte limit for both sizes. Absent tool QoS uses `session --qos`.

Each namespace and name must be nonempty valid UTF-8 of at most 256 bytes. Configuration accepts distinct IDs from 0 through 18446744073709551614. Allocation starts at 1 or just above the highest configured or restored ID. It wraps to 1 before the reserved value 18446744073709551615 and skips occupied IDs. At most 64 grants can hold IDs. Even the largest configured ID leaves room for runtime creation.

The target is the maximum QoS requested by the owners. The first demand and each change of aggregate QoS issue SUBSCRIBE on the same filter. Only the last withdrawal calls for UNSUBSCRIBE. Ordinary withdrawal leaves earlier history intact. Changing intent during an outstanding operation can return `submitted`. MQTTMCP correlates the packet ID and connection generation with the submitted target and revision. It settles that operation before reconciling newer demand. A successful lower grant is accepted and reported separately. An ACK deadline marks the pending subscription `pending-timeout` and leaves late correlation intact.

A negative SUBACK marks the request rejected and preserves previously confirmed coverage. A configured commission stays registered. An agent commission is removed and counted when the rejected operation still matches current intent and the previously confirmed request cannot cover the commission’s QoS. Removal persists the new snapshot first. If that fails, the commission remains registered and the failure is logged and included in a pending tool reply. An immediate local rejection of a new agent subscription likewise attempts to undo the creation. Broker rejection does not revoke earlier offers. A caller timeout or disconnect can leave the outcome unknown.

On disconnect, pending coverage becomes unavailable. On CONNACK with the same retained session, unchanged confirmed filters are reused. Unknown intent is reconciled, including outstanding withdrawals. Without a broker session, confirmations are cleared and desired filters are reissued. A fresh process re-establishes configured and restored demand even when the broker retained its session.

Read `desired` and `qos` for the caller’s role, plus `owner` and `source` for an agent commission. `revision` identifies local intent. `effectiveQos` is the current aggregate target. `appliedQos` is the target of the last successful SUBACK and `grantedQos` is the actual grant. A lower grant satisfies that request. A rejected upgrade can therefore show `state: rejected` alongside earlier coverage. `pending` means a packet still awaits acknowledgement, including after a caller timeout. A completed operation’s `operationRevision` can precede the current revision.

A local send refusal rolls back an immediate ordinary change or attempts to undo a new agent commission. Failure to save the rollback retains the commission and reports the error. A persisted withdrawal stays committed. On refused wire cleanup the call and a repeat for the absent commission return `status: committed`, `committed: true`, `pending: false` and `reconciliationOutstanding: true`. Inspect the current view before issuing another command after a new commission. A filter-only unsubscribe always addresses the current role’s demand.

Refused restore or deferred reconciliation also leaves reconciliation outstanding. Divergence can persist for an uninterrupted connection. At every CONNACK MQTTMCP reconciles unknown coverage and any difference between the current target and the last applied target without duplicating an outstanding operation. A newer revision by either owner supersedes an earlier withdrawal. Session Present preserves this process’s confirmations only. A lost session clears them. A new process establishes coverage afresh.

## Tool authority

The HTTP router maps different bearer credentials to `mqttmcp` and `agent`. Only the configured local stdio endpoint permits an ordinary caller without an HTTP principal. The Codex profile uses only the agent credential and the running HTTP(S) server. Registering a stdio MCP server there would create a second process.

| Operation | Ordinary subject | Agent subject |
|---|---|---|
| `mqtt_wait`, `mqtt_peek` | Consume or inspect the shared inbox. A zero wait is immediate. | Refused before access or wait registration |
| Latest-value resources | Access configured topics | No list, read, subscription or updates |
| `mqtt_status`, `mqtt_subscriptions` | Ordinary counters and authorized filters | No inbox counters. Agent grants, demand, ownership and coverage |
| `mqtt_subscribe`, `mqtt_unsubscribe` | Change ordinary demand | Create or remove agent-owned commissions only |
| `mqtt_publish` | Application publication grants | Same grants and checks |

Publication checks include the retain switch, concrete topic, canonical Base64, decoded byte cap, connectivity, a 128-transaction ceiling for QoS 1 and 2, and writer backpressure. The unattended controller refuses server requests, including unknown requests. The operator configures tool approvals separately in the app-server profile.

The MCP output cap applies to both roles. A 1024-byte limit can make `mqtt_status` fail for either credential. Large authorized grant sets can overflow `mqtt_subscriptions` even at 16384 bytes. Both return `-32603 Output limit exceeded`. Size `--maximum-output-bytes` for the populated views and verify both credentials before relying on them for monitoring.

## Configuration and activation

A binary built without `MQTTMCP_AGENT` omits agent help and rejects agent options and `agent-*` sections on the command line and in files, including disabled instances. In an enabled build the four WebSocket clients exist only if the installed AISuite provides WebSocket support.

`MQTTMCP_AGENT` defaults to `OFF`. The enabled build links the installed AISuite 4 frontend privately. [`ConfigMcp`](../../lib/ConfigSections.cpp) registers the following options in `mcp` for both the command line and SNode.C files.

| Option | Value and default |
|---|---|
| `--agent-token-file` | Required agent credential. Its contents must differ from `--token-file`. |
| `--agent-conversation` | Required existing thread ID or `new` |
| `--agent-workspace` | Existing absolute directory required for `new` |
| `--agent-instructions-file` | Optional nonempty UTF-8 file up to 1 MiB for new conversations only |
| `--agent-policy` | `display` by default, `context` or `turn` |
| `--agent-capacity` | 0–1024 pending offers, default 1 |
| `--agent-interval-ms` | 100–3600000, default 1000 |
| `--agent-max-age-ms` | 1000–86400000, default 60000 |
| `--agent-max-bytes` | 256–65536 document bytes, default 8192 |
| `--agent-ready-fd` | Optional inherited writable pipe, FIFO or socket, descriptor ≥ 3. |
| `--agent-allow-subscribe` | Repeatable exact filter, up to 64 grants of at most 256 bytes each |
| `--agent-commission` | Repeatable group of eight required tokens |
| `--mqtt-wait-for-inference-ms` | Initial MQTT delay from −1 to 3600000, default 30000 |
| `--agent-respawn-limit` | Private child delay cap and stability threshold in seconds, 1–3600, default 60 |

```text
--agent-commission FILTER SOURCE_ID NAMESPACE NAME QOS RETAINED RAW_BYTES DOCUMENT_BYTES
--agent-commission plant/+/temperature 7 mqttmcp temperature 1 false 4096 8192
```

The filter is one MQTT filter token. Quote shell metacharacters. The source ID is a decimal integer from 0 to 18446744073709551614. Namespace and name are nonempty and each at most 256 bytes. QoS is 0, 1 or 2. Retained accepts `true` or `false`. Raw bytes range from 0 to 65536. Document bytes range from 1 to the binding limit and include escaping and Base64 expansion. File syntax groups the tokens in order in one array.

```ini
mcp.agent-allow-subscribe=["plant/+/temperature" "tank//level"]
mcp.agent-commission=["plant/+/temperature" 7 "mqttmcp" "temperature" 1 false 4096 8192 "tank//level" 8 "mqttmcp" "level" 0 true 256 1024]
agent-unix.disabled=false
agent-unix.remote.sun-path="/private/bridge.sock"
```

All `agent-*` clients default to disabled. An explicit `--disabled=true` has the same effect. Options belonging to a disabled client do not select a bridge. With zero enabled clients the application runs standalone and rejects agent-specific `mcp` options, even an explicitly supplied default. Multiple enabled clients are invalid. Exactly one enables integrated operation and requires HTTP or HTTPS, both credentials and a conversation.

Use an existing absolute workspace for a new conversation. For an existing thread MQTTMCP checks the workspace when supplied or learned from the provider, including a cold resume. Keep it disjoint in both directions from the ordinary and agent token files, Codex home (`CODEX_HOME` or `$HOME/.codex`), configuration and its directory, the directory of a linked configuration target, runtime directory and local socket, session store and commission store. MQTTMCP resolves relative private paths, `..` and symbolic links. Multiple hard links to private files prevent establishing separation.

Separation is necessary but insufficient. Use owner-only directories (0700) and files (0600), including replacement files, owned by the service account that needs them. Deny model-executed processes read access using a separate OS user and permissions or an enforced sandbox read restriction. Same-user file modes alone cannot enforce that boundary. With a remote bridge or app-server MQTTMCP can enforce only local paths. The operator must enforce isolation on the remote side.

Omit `--agent-ready-fd` to disable notification. Pass a writable pipe, FIFO or socket inherited at process entry with a descriptor number of at least 3. MQTTMCP rejects framework-created descriptors. AISuite takes ownership, sets close-on-exec and nonblocking mode, and closes the descriptor after the single notification attempt or on shutdown.

## Startup and recovery

1. [`mqttmcp.cpp`](../../mqttmcp.cpp) validates the session, endpoint credentials, grants and commissions. It configures AISuite and restores retained commissions before MQTT CONNECT.
2. The first successful HTTP(S) listen callback attaches the observer, starts its initial wait and launches the chosen bridge. Additional bound addresses serve the same process without repeating startup.
3. `--mqtt-wait-for-inference-ms 0` starts MQTT immediately at observer startup. Positive values wait for binding readiness or the deadline, whichever comes first. On expiry MQTT connects while inference remains unavailable. Offers while the binding is unready count as rejected. With `-1` a nonrecoverable initial binding failure is fatal. A missing bridge can leave this mode waiting indefinitely. The initial connect callback is consumed once.
4. AISuite’s `AutonomousController` claims control and creates or verifies the conversation. The readiness descriptor receives `ready` followed by a newline once the binding is ready. This signal is independent of MQTT coverage. After CONNACK, each subscription reports its own state.
5. Loss of bridge, provider or controller suspends inference and discards unsent work. MQTT and MCP continue. Recoverable authority changes allow AISuite to re-enable the binding. The initial MQTT delay never runs again.

The SDK records the disposition of each request at settlement. A local refusal before submission and a definite provider refusal are permanent. A confirmed result belongs to its original operation. A disconnect or ambiguous forwarding failure is uncertain. `uncertainOperations` counts these across observation requests including checks and creation. `uncertain` counts only uncertain offers. Never replay a possibly submitted observation. A fresh read checks the existing ID after controller and provider authority return.

Disablement takes precedence over owner suspension, unresolved creation, permanent failure and recoverable loss, in that order. Only an explicit resume can lift owner suspension. Duplicate losses and stale generations cannot authorize recovery. With `--mqtt-wait-for-inference-ms -1`, recoverable loss during the first read waits for that fresh check. Permanent failure or `creationUnresolved` stops startup with the cause. Reconcile the actual thread ID before starting again. A confirmed turn remains correlated by provider generation, conversation and turn through suspension, closure and archival. Its terminal counts once, including a terminal before the start reply. Loss of the provider without a terminal leaves a confirmed start unresolved.

The nine socket clients are `agent-unix`, `agent-tcp4`, `agent-tcp6`, `agent-tls4`, `agent-tls6`, `agent-ws4`, `agent-ws6`, `agent-wss4` and `agent-wss6`. WebSocket availability follows AISuite. The selected WebSocket instance supplies `--websocket-path`, default `/codex`. SNode.C owns socket retry and reconnect. Instance `socket` defaults are `--retry=true`, `--retry-tries 0` (unlimited), `--retry-timeout 1` second, `--retry-base 1.8`, `--retry-jitter 0` percent, `--retry-limit 60` seconds, `--reconnect=true` and `--reconnect-time 1` second. Operators can override these per client.

`agent-stdio` launches `remote --exec` as a private child. Its only respawn timer starts with a one-second delay, doubling after each scheduled attempt up to `--agent-respawn-limit`. Failed launches and short lifetimes keep this progression. A successful launch records a steady-clock timestamp. If the child lives for at least the configured limit, completion resets the next delay to one second. Shutdown cancels respawn, stops the controller and closes the frontend flow.

**Known framework limitation (F13).** In SNode.C a private-child launch can block the event loop in `waitpid` after `pidfd_open` fails. This is tracked separately in the framework.

## Retained intent and failure boundaries

The committed store must contain exactly one JSON array with only whitespace following it. Each object has exactly five distinct members, string `filter`, `namespace` and `name`, unsigned integer `source` and unsigned integer `qos` from 0 through 2. A raw NUL, duplicate member, extra data or truncation is a fatal malformed-store error naming the path. Valid entries incompatible with current grants or commission rules are diagnosed, dropped and the surviving set rewritten.

Only `session --retain-session` uses `<session-store>.commissions`. The process exclusively owns both files. The MQTT session store holds protocol state. The sibling file contains a JSON array of agent-created filters, QoS values, source IDs, namespaces and names. Startup removes stale temporary data and treats malformed committed data as fatal. It checks restored entries against current grants, configured and already restored commissions, source identities and publication grants. It logs and drops incompatible entries, then rewrites the surviving set.

Creation validates the request, reserves the label in AISuite, saves the prospective snapshot and then activates the registry entry. The event loop is single-threaded. Label insertion invokes no callback and removal defers notification. No offer can see an intermediate commission. A refused label leaves the store untouched. Removal saves first, then removes the SDK label and registry entry. This preserves queued work if the removal fails. Successful removal discards that source’s unsent offers while a running turn can finish. Wire reconciliation follows the local change.

Each write removes any stale `.tmp` sibling, creates a new private file exclusively with mode 0600 and no symlink following, handles partial writes and interrupted writes, syncs and closes the file, renames it over the committed file and syncs the directory.

| Failure | Result |
|---|---|
| Before successful rename | Report file and operation, attempt temporary cleanup and refuse the tool change. Undo any newly reserved label. Registry and committed store retain the previous intent. A failed cleanup is logged and the next replacement tries the unlink again. |
| Directory open or sync after rename | Report uncertain durability. Keep the newly committed file, the corresponding labels and the registry change. The next change writes the entire snapshot. |

## Scheduling, accounting and limits

AISuite admits synchronously, stores one reserved offer plus a binding-wide bounded FIFO and dispatches on a later tick. Capacity zero drops incoming work when busy. Capacity one keeps the most recent pending offer. A full larger FIFO displaces its oldest pending offer. Monotonic age is checked again before dispatch. The interval sets minimum spacing between submissions. `display` logs locally. `context` injects a labeled external output. `turn` starts a turn with empty input and a labeled tool output. Neither external representation has a call ID. Context and turn have an additional 8192-byte document ceiling.

Once each callback settles, the ordinary caller’s `mqtt_status` reports the inbox counters and the nested `agent` counters. The following equalities hold across the two recipients.

```text
eligible = consumed + dropped + buffered
matched = ineligible + retainedSkipped + tooLarge + encodingFailed + offered
offered = rejected + displaced + expired + discarded + displayed + inserted
        + started + refused + uncertain + queued + inFlight
started = completed + failed + interrupted + unresolved + running
```

Peeks and cancelled waits do not consume messages. A lost submission reply is uncertain. A confirmed turn whose outcome becomes unknowable remains started and counts as unresolved. Uncertain conversation creation is reported separately as `creationUnresolved`. Ambiguous submissions are never replayed by the application.

All sources share one queue. A frequent source can displace a rare one, and reconnect backlog can exceed capacity. Synchronous file and directory syncs can stall the event loop. Direct filter checks cannot prevent feedback through external topic remapping. The agent has no independent publication grants or daily turn budget. Tool reachability is reported as `unknown`. A ready binding does not guarantee that the app-server can call a tool.

See the [deployment example](../../../docs/guides/mqttmcp-aisuite.md) and [qualification record](../qualification-agent.md).
