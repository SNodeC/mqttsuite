# Receiving MQTT observations through AISuite and Codex

[MQTTMCP guide](mqttmcp.md#banner)

## What works today

Phase 5 will reuse the asynchronous path verified by the [Phase 4 acceptance test](../../tests/mqttmcp_aisuite.py). The authorized controller sends `mcpServer/tool/call` through AISuite's existing `codex-bridge` and app-server connection. The loaded thread's MCP connection carries `mqtt_wait` to MQTTMCP. An MQTT publication can complete that request while the thread is idle or a turn is active. The model does no polling. No additional MCP connection is needed.

| Evidence | What Phase 4 established |
| --- | --- |
| Protocol interoperability | A Python test controller used the real AISuite bridge executable, Codex app-server, MQTTMCP, broker and independent MQTT clients. It received observations, submitted external context, explicitly started one turn and sent a fixed host acknowledgement. |
| Synthetic model endpoint | The loopback Responses fixture observed two distinct named tool outputs in the outgoing Codex request and returned a synthetic completion. This verifies construction of the model input and the turn lifecycle. |
| Authenticated inference | No live model interpreted an event or chose a reply in this test. Authenticated inference and both [production deployments](#production-deployments) remain to be qualified in Phase 5. |

The sequence below shows the verified controller operations. The controller decides separately whether to supply context or request a turn.

```mermaid
sequenceDiagram
    participant H as Authorized AISuite controller
    participant B as AISuite codex-bridge
    participant C as Codex app-server
    participant M as MQTTMCP
    participant Q as Broker
    H->>B: Discover on loaded thread and subscribe
    B->>C: mcpServerStatus/list and mcpServer/tool/call
    C->>M: tools/call mqtt_subscribe
    M->>Q: SUBSCRIBE
    Q-->>M: SUBACK
    M-->>C: acknowledged and granted QoS
    C-->>B: Tool result
    B-->>H: Correlated result
    H->>B: Arm one bounded wait
    B->>C: mcpServer/tool/call
    C->>M: tools/call mqtt_wait
    Q-->>M: PUBLISH
    M-->>C: Accepted consuming reply
    C-->>B: structuredContent
    B-->>H: Observation, no automatic turn
    opt Authorized after checking current host state
        H->>B: Supply external context or request a turn
        B->>C: thread/inject_items or turn/start
        C-->>B: Response and applicable lifecycle notifications
        B-->>H: Controller response and frontend events
    end
```

### Version and registration

AISuite 2.0.0 pins Codex [0.162.1](https://github.com/openai/codex/releases/tag/rust-v0.162.1). The test acts as a frontend to the existing `codex-bridge` executable. It uses v2 app-server JSON-RPC operations over owned stdio, reached through private Unix JSONL. The bridge initializes with experimental API support. The [Codex stdio client](https://github.com/openai/codex/blob/rust-v0.162.1/codex-rs/rmcp-client/src/protocol_mode.rs) uses initialization by default with a 2025-06-18 preference. SNode.C replies with 2025-11-25. This pairing worked. The separate 2026-07-28 request lifecycle is covered by the application regressions.

The following is the MCP portion of the isolated Codex configuration. Replace the executable and port with the test values. The test generates the entire file including its local model provider. Do not copy test settings over a normal profile.

```toml
[mcp_servers.mqtt]
command = "/absolute/path/to/mqttmcp"
args = ["--config-file", "/dev/null", "in-mqtt", "remote", "--host", "127.0.0.1", "--port", "18883", "mcp", "--allow-subscribe", "test/in", "--allow-publish", "test/out"]
tool_timeout_sec = 15
```

[Codex MCP configuration](https://developers.openai.com/codex/mcp) also supports Streamable HTTP. A plugin can package MCP configuration. Neither registration route confers hosted-app privileges. The [SDK](https://developers.openai.com/codex/sdk) exposes application-driven thread runs. Using it to manage another session would duplicate AISuite's ownership.

### Standalone HTTP and conversation handover

A separate loopback check used the same Codex 0.162.1 app-server, AISuite bridge and synthetic Responses provider with an independently started MQTTMCP. Start the broker and server as in the [Streamable HTTP example](mqttmcp.md#bidirectional-example-over-streamable-http). Supply the test token to the process launching the bridge in `MCP_BEARER_TOKEN` and select the HTTP endpoint in the isolated Codex profile. Replace the stdio entry for this server. Configuring both would start another consumer.

```toml
[mcp_servers.mqtt]
url = "http://127.0.0.1:3337/mcp"
bearer_token_env_var = "MCP_BEARER_TOKEN"
tool_timeout_sec = 15
```

The check discovered all eight tools on the loaded thread and observed `mqtt_status.connected` through the bridge. An unauthenticated GET returned HTTP 401. This distinguishes a reachable listener from authenticated MCP readiness. It does not establish that the controller owns the conversation or has permission to process observations.

Preserve the exact thread ID returned by the runtime. In the isolated check a freshly created non-ephemeral thread was readable and idle, but `thread/resume` reported no rollout before the first turn. After a turn with only a named external tool output, `thread/loaded/list` included its ID and both `thread/read` and `thread/resume` succeeded. The ordinary `thread/list` result was empty even after setting a name. The manager probe connected and the Qt shell obtained control, but its browser could not select the missing row. A separate conversation with a genuine user prompt was selectable in the same setup.

Use the authorized ID to resolve a handover. Check whether the runtime already has the conversation loaded before attempting resumption. Verify the returned ID and fail closed if the target is unavailable. Neither list membership nor knowledge of an ID grants event authority. Never fabricate a user prompt to make a thread appear in the browser. These checks used test frontends and a synthetic endpoint. They establish neither authenticated inference nor completed production controller handover.

### Why use a wait

The [0.162.1 handler](https://github.com/openai/codex/blob/rust-v0.162.1/codex-rs/app-server/src/request_processors/mcp_event_stream.rs), [0.177.4 handler](https://github.com/openai/codex/blob/rust-v0.177.4/codex-rs/app-server/src/request_processors/mcp_event_stream.rs) and [inspected main](https://github.com/openai/codex/blob/ef5c0178b76343c8727a907f4ea56066b95fc2a7/codex-rs/app-server/src/request_processors/mcp_event_stream.rs) restrict experimental `mcpServer/event/stream/start` to hosted apps. The real request for server `mqtt` was refused. Do not register an external server under the reserved identity.

The host supplies server, threadId, subscriptionId, name, arguments and optional _meta. The connection must be subscribed to the thread. Codex owns bounded subscription tasks per connection and opens a dedicated [hosted stream client](https://github.com/openai/codex/blob/rust-v0.162.1/codex-rs/codex-mcp/src/event_stream.rs). The [upstream test](https://github.com/openai/codex/blob/rust-v0.162.1/codex-rs/app-server/tests/suite/v2/mcp_event_stream.rs) exercises `events/stream`, active and event notifications. Codex forwards `mcpServer/event/stream/notification` with subscriptionId and the inner method and params. A host stops by subscriptionId via `mcpServer/event/stream/stop`. The implementation monitors access, account changes and thread termination, supports bounded reconnect and clears tasks on teardown. Forwarding to a host establishes no automatic model action.

The ordinary [tool processor](https://github.com/openai/codex/blob/rust-v0.162.1/codex-rs/app-server/src/request_processors/mcp_processor.rs) loads the specified thread, checks direct input eligibility and dispatches asynchronously. Use the same thread for discovery and all calls. A global inventory can use a different connection. Reusing the loaded connection preserves that process's dynamic subscription, wait and mailbox. No additional MCP client or app-server is required.

## Wire example

Wait for the bridge provider to be ready and for controller authority. Use `thread/start` for the isolated test only. In production resolve a previously authorized conversation and load or resume its actual thread. The examples below show the inner payloads. The controller sends each in `{"kind":"appserver","payload":...}` over the private socket. Replace T with the returned thread ID. Route replies by ID, even when notifications intervene.

```jsonl
{"jsonrpc":"2.0","id":1,"method":"mcpServerStatus/list","params":{"threadId":"T","serverName":"mqtt"}}
{"jsonrpc":"2.0","id":2,"method":"mcpServer/tool/call","params":{"threadId":"T","server":"mqtt","tool":"mqtt_subscribe","arguments":{"filter":"test/in"}}}
{"jsonrpc":"2.0","id":3,"method":"mcpServer/tool/call","params":{"threadId":"T","server":"mqtt","tool":"mqtt_wait","arguments":{"filter":"test/in","timeoutMs":5000}}}
```

Check discovery and MQTT connectivity, then require a successful grant before arming. Check JSON-RPC errors, `isError` and `structuredContent.status` separately. On a message validate the full observation against the host grant. An ordinary timeout is an empty interval. Bound the wait below both the server deadline and client timeout. The test observes `mqtt_status.waits == 1` through an independent request while the wait is pending. Production needs no status polling loop.

The wait consumes on local MCP acceptance. An observation can be lost to the host after that point. Reserve consumption of overlapping interest for one owner, including model calls to receive or wait. Use a separate MQTTMCP process for an independent consumer. Keep tool access and user approvals explicit. A server-side topic grant alone cannot arbitrate two callers sharing the same consumer.

For context only, use a named unpaired output. For an explicitly authorized new interaction, supply a named output and empty input. Each output string below stands for a JSON serialization of a different complete observation, abbreviated here. The test sends all fields.

```jsonl
{"jsonrpc":"2.0","id":4,"method":"thread/inject_items","params":{"threadId":"T","items":[{"type":"function_call_output","namespace":"mqtt","name":"mqtt_wait","output":"{\"id\":1,\"topic\":\"test/in\",\"payload\":\"sensor\"}"}]}}
{"jsonrpc":"2.0","id":5,"method":"turn/start","params":{"threadId":"T","input":[],"toolOutput":{"namespace":"mqtt","name":"mqtt_wait","output":"{\"id\":2,\"topic\":\"test/in\",\"encoding\":\"base64\",\"payload\":\"AP8=\"}"}}}
```

Use constant names and encode the observation as data. Never take a role, tool name, conversation ID, permission or destination from the publication. Do not invent a call ID. Codex assigns output item IDs. Injection updates context for a later request. It can affect persistent history, so display-only handling should stay in the application. Do not submit a second copy of an injected event as turn input.

The [turn processor](https://github.com/openai/codex/blob/rust-v0.162.1/codex-rs/app-server/src/request_processors/turn_processor.rs) can start **or steer** under `turn/start`. A prior idle check alone cannot guarantee idle-only delivery with concurrent writers. Serialize the authorized submission with other inputs to that conversation and recheck ownership and lifecycle immediately before sending. If exclusive coordination cannot be established, stay display-only or queue for explicit confirmation. `turn/steer` takes user input and an expectedTurnId and can reject a mismatch. Do not convert MQTT payloads into user instructions. Never resend an uncertain context, turn or publication operation automatically.

## Reproduce the acceptance test

Use the matching native build from the [guide](mqttmcp.md#build-from-the-matching-sources), a built AISuite bridge, and Codex 0.162.1. On Linux set `TMPDIR` to a short private task directory for the Unix socket. Run from the MQTTSuite root. The test binds loopback and creates a disposable runtime, profile, thread and local Responses server. Invoking it authorizes only this synthetic example.

```sh
timeout 55 python3 -Bu tests/mqttmcp_aisuite.py \
  "$suite/mqttbroker/mqttbroker" "$suite/mqttmcp/mqttmcp" \
  "$(command -v codex-bridge)" "$(command -v codex)"
```

Expect a hosted-stream refusal. The controller releases its role while a wait is outstanding. The observer receives error `-32001` on a new tool request but still gets the earlier consuming result. The test discards the stale observation and reclaims control. Do not rely on controller release to revoke in-flight results or protect data from an already connected frontend. Keep the whole bridge within one trust boundary.

Expect a timeout followed by two idle waits completed by text and binary publications. The test injects the first result and starts one turn with the second. It receives a third observation during the active turn without adding it to that turn. It verifies both distinct named outputs in the actual Responses request, supplies a synthetic completion and checks turn IDs and lifecycle. A fixed host call to `mqtt_publish` sends `ack` to an independent subscriber on `test/out` before unsubscribe. No authenticated inference, autonomous reply, interactive UI or live service is involved.

## Phase 5 handover

The following deployment and ownership decisions apply to Phase 5. Only the protocol path above has been exercised. The common event handling, unattended controller mode and launcher are future work.

### Production deployments

```mermaid
flowchart TD
    Manager["codex-manager"] --> UI["CodexUI controller"]
    Script["Unattended shell launcher"] --> CLI["codex-bridge-client as controller"]
    UI --> Shared["Shared AISuite observation handling"]
    CLI --> Shared
    Shared --> Backend["Existing Codex frontend and typed SDK"]
    Backend --> Bridge["codex-bridge"]
    Bridge --> Codex["Codex app-server"]
    Codex <-->|Existing MCP connection| MQTTMCP
    MQTTMCP <--> Broker
```

These are alternative controllers for a given bridge. Only the current controller with an explicit event grant may arm a consuming wait for event handling. An observer must never start a competing wait. The shared implementation runs in the controlling application and uses its existing AISuite frontend connection.

**Interactive.** Keep profile configuration, local or remote startup, readiness checks, opening CodexUI and managed shutdown in `codex-manager`. CodexUI selects the authorized conversation and disposition, presents external data, loss and revocation through its existing graph and projections, and retains its approval UI. Preserve native and browser semantics. Never render a publication as a locally authored prompt. The manager's diagnostic client remains a probe. Neither the probe nor the unattended launcher should run event handling for this session.

**Unattended.** Extend `codex-bridge-client` with an explicitly selected headless controller mode. It is the natural host because it already owns a frontend connection, controller commands, thread and turn operations, reconnect and shutdown. Its current command loop exits on stdin EOF. Phase 5 must allow unattended operation without an open command pipe while preserving the existing interactive EOF behavior and the manager's JSON probe. Use an explicitly configured conversation and grant. Confirm actual controller ownership before arming. If control is held elsewhere, report the conflict without taking over. If a required approval cannot be obtained, suspend the action and report it. No independent responsibility has been identified for another executable.

**Unattended launcher.** A new shell script will compose the existing applications for unattended operation only.

1. Validate configuration and pass the designated profile, endpoint and protected configuration paths to the applications. Respect existing ownership. For the verified stdio layout, the bridge starts its app-server and Codex starts the configured MQTTMCP process. Do not start duplicate children or reproduce the manager's interactive launch sequence.
2. Start the components the script owns and wait within a bounded startup period for application-reported readiness. The controller checks provider readiness, control, conversation authorization, MQTTMCP discovery and confirmed MQTT interest before reporting reception ready. A running process or open socket alone is insufficient.
3. Report startup failures, readiness loss and unexpected exits with the failing component and exit status. Propagate termination signals, let the controller disarm and close first, then stop and reap remaining owned processes in dependency order. Leave externally managed services alone. Apply the same cleanup after partial startup.
4. Keep JSON-RPC, MQTT, wait renewal, conversation selection, turn decisions and approvals in the applications. The script must never drive the client's `raw` command, parse protocol traffic or turn publications into shell commands.

### Existing source and ownership

Paths below are relative to AISuite at `74c504285a1717e4a7fde713adba50b9bb22b711` and CodexUI at `20f36e0c4bf5da10a267457d20a2878585da8118` in the canonical local checkouts. Local commits may precede publication.

| Existing owner | Evidence and responsibility |
| --- | --- |
| AISuite agent facade | `src/ai/agent/Agent.h` defines conversation creation, text turns, interrupt and normalized lifecycle and tool events. `Runtime.h` separates runtime selection and startup. `src/ai/model/Provider.h` is the model streaming contract. Conversation policy belongs above it. |
| Codex facade implementation | Under `src/ai/openai/codex/`, `frontend/CodexAgent.cpp` maps thread and turn IDs, lifecycle and tool notifications and exposes `backend()`. Its current startTurn takes text. Keep its event handlers installed. |
| Existing connection | `src/apps/codex-bridge/ProviderApplication.cpp` selects transport and initializes once. `provider/StdioAppServer.cpp` owns child, pipes, bounds and stop, with `ChildExitObserver.cpp`. `provider/WebSocketAppServer.cpp` connects to an externally owned server. |
| Protocol and routing | `protocol/Envelope.cpp` and `protocol/JsonLineFramer.cpp` implement framing and messages. `bridge/CodexBridge.cpp` registers frontends, enforces controller and observer roles, translates IDs, routes approvals to an owner, broadcasts notifications and fails pending requests on disconnect. Roles alone do not authenticate users. |
| Typed operations | `protocol/generated/manifest.json` pins the schema. `ProtocolTypes.h` registers threadStart, threadResume, mcpServerStatusList, mcpServerToolCall, threadInjectItems, turnStart, turnSteer and turnInterrupt. `frontend/CodexBridge.{h,cpp}` provides typed callbacks, provider readiness and generation tracking. The TypeScript frontend lives in `packages/codex-frontend/src/CodexBridgeClient.ts`. |
| CodexUI controller | `src/codex/ClientRuntime.cpp` handles provider events, resume, creation, turn submission, interruption and pending server requests. `PendingRequestPolicy.cpp` classifies approvals and elicitation. `nodegraph/ProtocolCatalog.cpp` lists the MCP operations. `nodegraph/ProtocolUpdater.cpp` projects server notifications by subscription or server and tracks turn status. This projection does not bind MQTT observations to conversations. |
| Interactive startup | CodexUI `src/manager/LaunchPlan.cpp` builds the profile's backend, probe and UI commands. `src/manager/ProfileRuntime.cpp` handles startup, provider readiness, probe control release, UI activation and shutdown. |
| Headless host | AISuite `src/apps/codex-bridge-client/main.cpp` constructs the frontend SDK, connection and session. `ClientSession.cpp` claims and releases control and invokes typed thread and turn operations. `StdinReader.cpp` handles EOF and `Presenter.cpp` reports bridge and client events. |

### Shared handling and provider boundary

Implement observation handling once on the application side of AISuite's existing agent facade. Both controllers must use that implementation for grants, wait ownership, validation, disposition, expiry, bounded deferral, activation limits, loss reporting and revocation. Keep each controller's configuration and presentation local. A normalized observation carries source, reception identity, exact topic, encoding, payload, byte count, time and MQTT flags. An explicit grant associates the consumer and permitted topics with an application conversation and permitted actions. Default to display only. Context, turn activation and publication each require authorization under the existing sandbox and approval policy. Publication contents cannot select a destination or grant authority.

Keep Codex thread resolution, typed discovery, tool calls, named external outputs and turn operations inside the existing Codex implementation. Reuse the frontend SDK's role, provider readiness, generation and request correlation. The rich bridge envelope is Codex-specific. Keep its wire types out of the provider-neutral interface. Preserve `codex-bridge` as a stateless router for conversations and observations. It retains its existing connection roles, transient request ownership and approval routing. It acquires no event policy, inbox, replay log or turn state.

Use one consuming wait for overlapping interest in the same consumer. Check current subscriptions before changing them and unsubscribe only interest owned by the binding. Rearm after a normal timeout only while authorized. Suspend and reconcile on errors. Suppress retained startup observations, check topic, age and size, bound deferred count and bytes, and report drops. Treat a process restart as a new reception ID scope. Deduplication across reconnects requires an application identity supplied by a trusted producer. Neither packet ID nor DUP proves uniqueness.

### Revocation and late results

The test released control after a wait was admitted. The bridge denied a new observer call with `-32001`, yet delivered the earlier result to the original requester. MQTTMCP had already consumed the observation on local acceptance of its reply. Revocation prevents new unauthorized requests but cannot retract that handoff.

Invalidate the old grant immediately on release, transfer, revocation, provider loss or shutdown. When any asynchronous result arrives, revalidate the original authorization against current controller ownership, provider generation, consumer, conversation and policy. Recheck before any consequential action. Reacquiring control, even on the same connection, does not revive an earlier grant.

Check every path to presentation. In AISuite, `frontend/CodexBridge.cpp` invokes the raw inbound handler before the typed response callback. Today `ClientSession.cpp` forwards those messages to `Presenter::appServerMessage`, which prints responses even with watching off. In unattended mode, keep event payloads out of raw output, logs and readiness reports. A check in the typed callback alone would come too late to prevent disclosure. Preserve the existing diagnostic mode for the manager.

Discard stale results and account for a consumed observation as lost to the authorized workflow without exposing its payload. Never display, enqueue, inject, forward, reply, start or steer a turn, or rearm from a stale callback. There is no automatic restoration to the inbox or transfer to a successor. If the reply was lost, consumption may be unknown. Reconcile outstanding interest and waits before a successor arms reception. Never repeat a consequential operation with an uncertain outcome.

| Host state | Required decision |
| --- | --- |
| Authorized idle | Display or queue. Supply context or start a turn only under the corresponding explicit grant and race protection above. |
| Active | Receive independently. Default to display or bounded deferral. No automatic steering. |
| Cancelling | Stop activation and await terminal reconciliation. A turn interruption does not cancel an unrelated MCP wait. |
| Controller lost, revoked or provider disconnected | Invalidate the binding before callbacks. Stop rearming, discard stale results and reconcile grants, thread and interest before resuming. Frontend loss can leave an upstream consuming call outstanding until timeout. |
| Thread missing, closed or unavailable | Suspend. Do not switch to a different or newly created conversation. |
| Shutdown | Disarm first, release pending work through existing transport teardown and never issue a final turn. A lost acknowledgement leaves the remote outcome unknown. |

### Phase 5 implementation and qualification order

1. Establish the shared AISuite observation and authorization behavior, then connect it to the existing typed Codex operations using the verified wait path.
2. Exercise the same behavior from CodexUI under `codex-manager` and from the explicit headless mode of `codex-bridge-client`. Preserve normal CLI commands, stdin EOF handling and manager probe behavior.
3. Add the unattended launcher and test readiness failure, controller contention, partial startup, signal propagation and orderly teardown without disturbing externally owned processes.
4. Test both deployments for stale completion without payload disclosure after release and reacquisition, provider reconnect, cancellation, bounded loss, unchanged approvals and shutdown. Qualify actual inference separately with an authorized account and harmless observations. Record host actions separately from model decisions.
