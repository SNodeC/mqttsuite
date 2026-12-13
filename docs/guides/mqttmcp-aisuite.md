# Receiving MQTT observations through AISuite and Codex

[MQTTMCP guide](mqttmcp.md#banner)

## What works today

One controller of the existing AISuite Codex bridge can wait on an idle thread's configured MQTTMCP server. The model does no polling. The controller can supply the result as external tool output for later context, or explicitly start a turn with it. These are separate operations. The opt-in [acceptance test](../../tests/mqttmcp_aisuite.py) exercises them through AISuite, the installed Codex app-server and a loopback Responses fixture. The test controls the conversation and reply. A user-configurable policy and its UI remain Phase 5 work.

```text
CodexUI        → AISuite agent operations → Codex backend → app-server
                                                              ↕ stdio MCP
broker         ↔                  MQTTMCP (one consumer per process)
```

The upper line shows the intended application boundary. Today's rich CodexUI connection uses the Codex-specific bridge envelope. The agent facade is provider-neutral. There is no separate provider-neutral event protocol on that socket.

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

Paths below are relative to AISuite at `74c504285a1717e4a7fde713adba50b9bb22b711` and CodexUI at `20f36e0c4bf5da10a267457d20a2878585da8118` in the canonical local checkouts. Local commits may precede publication.

| Existing owner | Evidence and responsibility |
| --- | --- |
| AISuite agent facade | `src/ai/agent/Agent.h` defines conversation creation, text turns, interrupt and normalized lifecycle and tool events. `Runtime.h` separates runtime selection and startup. `src/ai/model/Provider.h` is the model streaming contract. Conversation policy belongs above it. |
| Codex facade implementation | Under `src/ai/openai/codex/`, `frontend/CodexAgent.cpp` maps thread and turn IDs, lifecycle and tool notifications and exposes `backend()`. Its current startTurn takes text. Keep its event handlers installed. |
| Existing connection | `src/apps/codex-bridge/ProviderApplication.cpp` selects transport and initializes once. `provider/StdioAppServer.cpp` owns child, pipes, bounds and stop, with `ChildExitObserver.cpp`. `provider/WebSocketAppServer.cpp` connects to an externally owned server. |
| Protocol and routing | `protocol/Envelope.cpp` and `protocol/JsonLineFramer.cpp` implement framing and messages. `bridge/CodexBridge.cpp` registers frontends, enforces controller and observer roles, translates IDs, routes approvals to an owner, broadcasts notifications and fails pending requests on disconnect. Roles alone do not authenticate users. |
| Typed operations | `protocol/generated/manifest.json` pins the schema. `ProtocolTypes.h` registers threadStart, threadResume, mcpServerStatusList, mcpServerToolCall, threadInjectItems, turnStart, turnSteer and turnInterrupt. `frontend/CodexBridge.{h,cpp}` provides typed callbacks, provider readiness and generation tracking. The TypeScript frontend lives in `packages/codex-frontend/src/CodexBridgeClient.ts`. |
| CodexUI controller | `src/codex/ClientRuntime.cpp` handles provider events, resume, creation, turn submission, interruption and pending server requests. `PendingRequestPolicy.cpp` classifies approvals and elicitation. `nodegraph/ProtocolCatalog.cpp` lists the MCP operations. `nodegraph/ProtocolUpdater.cpp` projects server notifications by subscription or server and tracks turn status. This projection does not bind MQTT observations to conversations. |

### Implementation order

1. On AISuite's application side of the agent facade establish opt-in per consumer and conversation. Include allowed topic, disposition, expiry and bounds. Associate with the selected provider generation and authorized controller. A normalized observation carries source, reception identity, exact topic, encoding, payload, byte count, time and MQTT flags. Keep request, thread and turn IDs internal to the backend. The existing text and tool-activity events cannot carry this meaning.
2. In the existing Codex frontend backend, use its typed bridge callbacks for discovery and one outstanding consuming wait per assigned interest. Keep the bridge router free of conversation state. On timeout rearm only while authorized. On errors suspend and reconcile, avoiding an immediate retry loop. Treat process restart as a new reception ID scope. Check current subscriptions before changing them and unsubscribe only interest owned by this binding.
3. In AISuite check recipient, topic, size, age, retention and current authorization before dispatch. Suppress retained startup data. Bound queue count, bytes and activation rate, and report drops. Use display-only by default. Deduplication across reconnects requires an application identity supplied by a trusted producer. Neither packet ID nor DUP proves uniqueness.
4. In CodexUI present the source, external-data label, policy state, loss and revocation through the existing graph and projections. Select the conversation explicitly and keep existing controller, sandbox and approval flows. Use the same semantics in native and web clients. Do not render an incoming publication as a locally authored prompt.
5. Qualify against a controlled account after testing reconnect, revocation, contention, cancellation and shutdown. Test every enabled provider's handling of external outputs independently. The local Responses fixture establishes the Codex wire request only.

| Host state | Required decision |
| --- | --- |
| Authorized idle | Display or queue. Supply context or start a turn only under the corresponding explicit grant and race protection above. |
| Active | Receive independently. Default to display or bounded deferral. No automatic steering. |
| Cancelling | Stop activation and await terminal reconciliation. A turn interruption does not cancel an unrelated MCP wait. |
| Controller lost, revoked or provider disconnected | Invalidate the binding before callbacks. Stop rearming, discard stale results and reconcile grants, thread and interest before resuming. Frontend loss can leave an upstream consuming call outstanding until timeout. |
| Thread missing, closed or unavailable | Suspend. Do not switch to a different or newly created conversation. |
| Shutdown | Disarm first, release pending work through existing transport teardown and never issue a final turn. A lost acknowledgement leaves the remote outcome unknown. |
