# Receiving MQTT observations through AISuite and Codex

[MQTTMCP guide](mqttmcp.md#banner)

## What works today

Both native AISuite controllers reuse the asynchronous path verified by the [Phase 4 acceptance test](../../tests/mqttmcp_aisuite.py). The authorized controller sends `mcpServer/tool/call` through AISuite's existing `codex-bridge` and app-server connection. The loaded thread's MCP connection carries `mqtt_wait` to MQTTMCP. An MQTT publication can complete that request while the thread is idle or a turn is active. The model does no polling. No additional MCP connection is needed.

| Evidence | What Phase 4 established |
| --- | --- |
| Protocol interoperability | A Python test controller used the real AISuite bridge executable, Codex app-server, MQTTMCP, broker and independent MQTT clients. It received observations, submitted external context, explicitly started one turn and sent a fixed host acknowledgement. |
| Synthetic model endpoint | The loopback Responses fixture observed two distinct named tool outputs in the outgoing Codex request and returned a synthetic completion. This verifies construction of the model input and the turn lifecycle. |
| Authenticated inference | No live model interpreted an event or chose a reply in this test. The [production deployments](#production-deployments) have a separate isolated acceptance test. Authenticated inference remains unverified. |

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

Use the authorized ID to resolve a handover. Check whether the runtime already has the conversation loaded before attempting resumption. Verify the returned ID and fail closed if the target is unavailable. Neither list membership nor knowledge of an ID grants event authority. Never fabricate a user prompt to make a thread appear in the browser. The [native controller test](#reproduce-production-controller-acceptance) now exercises this case using explicit ID lookup.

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

The [production acceptance test](../../tests/mqttmcp_controllers.py) exercises the shared AISuite implementation through both native controllers. The [protocol fixture](#reproduce-the-acceptance-test) remains an independent way to inspect the underlying contract. Both use a synthetic model endpoint.

### Production deployments

```mermaid
flowchart TD
    Manager["codex-manager"] --> UI["CodexUI"]
    Script["codex-mqtt-run"] --> CLI["codex-bridge-client"]
    UI --> Shared["Shared AISuite frontend code in each process"]
    CLI --> Shared
    Shared --> Bridge["codex-bridge"]
    Bridge --> Codex["Codex app-server"]
    Codex <-->|Existing MCP connection| MQTTMCP
    MQTTMCP <--> Broker
```

**Interactive.** Use the existing manager profile and native CodexUI. Set up one [stdio server](#version-and-registration) or [HTTP endpoint](#standalone-http-and-conversation-handover). Select the intended thread and claim control. On the transport menu choose **External observations…** and verify the conversation ID, server `mqtt` and exact topic `test/in`. Start with **Display only**. **Load by ID** obtains a readable conversation through the existing graph even when it is absent from the browser. Closing the dialog preserves a binding. Disable before changing the grant. The manager's readiness probe stays an observer.

**Unattended.** The installed AISuite command `codex-mqtt-run PROFILE http://127.0.0.1:3337/mcp` uses a private directory with `mqttmcp.conf`, `bridge.conf` and `client.conf`. Use the complete working example in AISuite `docs/guides/agent-providers.md` under **External observations**. The bridge owns or connects to its app-server. The shell checks process ownership and readiness and starts the existing client. Use `stdio` or `external` instead of the URL to skip standalone MQTTMCP. Do not configure both a local subprocess and a separate consumer. No MQTT broker is launched by the script.

To run just the controller against an existing private Unix bridge, set `XDG_RUNTIME_DIR` to its private runtime directory. Use the exact authorized thread ID and configure MQTTMCP with `mcp --allow-subscribe test/in`.

```sh
codex-bridge-client --config-file /dev/null codex-client --json --events \
  --event-server mqtt --event-topic test/in --event-thread "$thread" \
  --event-policy display --event-wait-ms 2000 --event-interval-ms 1000
```

The client can stay running with stdin at EOF. Use `events status`, `events suspend`, `events resume`, `events disable` and `events enable` interactively or via the launcher's private `run/commands` FIFO while the client is running. Use `release` for controller handover and `quit` to close only this frontend. With supervised services, USR1 stops the client, USR2 requests an explicit restart and TERM stops the owned deployment. A refused restart leaves the other controller in place. Every subsequent controller must have a fresh grant.

### Existing source and ownership

Paths are relative to the AISuite and CodexUI development branches `feature/external-observations` based on `14b884b1658721c27aa15e4fe13181b9946fabb2` and `20f36e0c4bf5da10a267457d20a2878585da8118` respectively.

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

AISuite `src/ai/agent/Observation.h` describes external data, disposition and limits. Both frontends use `frontend::CodexBridge::observations()` in `src/ai/openai/codex/frontend/Observations.cpp`. There is one binding, one outstanding operation and at most one consumed observation awaiting disposition. The bridge retains only its established routing and authority responsibilities.

1. Validate controller, provider and explicit conversation. Reuse an already loaded thread or resume an unloaded one by ID. Only an explicit `new` authorizes creation in the CLI.
2. Discover `mqtt_wait` through the same thread, check `mqtt_status` and `mqtt_subscriptions` and obtain acknowledged exact interest if missing on enable. Never remove shared interest on disable. A competing waiter or lost interest suspends reception. Keep an exclusive consumer even across different HTTP sessions.
3. Issue a finite consuming wait. Normal timeout rechecks and rearms without inference. Validate the received topic, reception identity, representation, age, size and retained policy. The defaults are 5000 ms per wait, 8192 serialized bytes, 60 seconds maximum age and 1000 ms cooldown. Retained startup observations are discarded unless explicitly enabled. Repeated deliveries remain separate receptions.
4. `display` presents the data. `context` uses `thread/inject_items`. `turn` explicitly authorizes an idle `turn/start` with external `toolOutput`. Hold one observation during active work or cancellation, stop rearming, expire it at its age limit and recheck idleness before submitting. Use one writer because the app-server has no atomic idle-only start.
5. Keep independent response grants such as `--allow-publish test/out`. The existing `mqtt_publish` tool remains subject to ordinary host approvals. An observation supplies neither execution rights nor conversation routing. A model provider used by Codex is independent of the Claude Code harness.

### Revocation and late results

The application can consume a publication before the old controller loses authority to use it. The frontend SDK invalidates the grant on suspension, disable, rebinding, role loss, conversation closure, provider change or disconnect. It excludes observation traffic from raw diagnostics before dispatch and revalidates the live grant on correlated completion. A stale consuming result increments `stale` and cannot reach the preview, context or a new turn. A lost connection can leave consumption or submission uncertain. Do not automatically publish a replacement or retry a turn. Already authorized history and active inference are unaffected by disarming.

Wait for the previous finite wait to complete before handing off an inbox. A new binding in the same process drains prior admitted work. Across processes the source reports outstanding waiters. If checking fails, inspect the reported reason, resolve it and explicitly authorize reception again. The bridge role governs mutation in a trusted deployment. It cannot revoke data already accepted or ensure secrecy from a malicious connected peer.

### Reproduce production controller acceptance

Use the same `suite` and a short private `TMPDIR` as above. Specify an AISuite install stage containing the three commands in `bin` and a native CodexUI build with tests enabled. The last two arguments select manager and Qt qualification. Omit both and run without Xvfb for headless-only verification.

```sh
timeout -k 15 80 xvfb-run -a env QT_QPA_PLATFORM=offscreen python3 -Bu \
  tests/mqttmcp_controllers.py "$suite/mqttbroker/mqttbroker" "$suite/mqttmcp/mqttmcp" \
  "$aisuite/stage/bin/codex-mqtt-run" "$(command -v codex)" \
  "$ui/src/manager/tests/codexmanager-test" "$ui/codexui-shell-integration-test"
```

The fixture uses the real broker, independent MQTT publisher, standalone bearer-authenticated HTTP MQTTMCP, native controllers, bridge and Codex 0.162.1. The test's direct MCP queries inspect status, resources and inbox availability without competing consumes. The synthetic Responses server confirms distinct idle and deferred turns with text and binary data. The manager's external-profile runtime and launch plan open the native test shell. It claims the same thread, inserts external context and releases control with a wait outstanding. The next controller's outgoing request contains that context and excludes revoked content. A subsequent restart resolves the exact thread ID using Codex-owned stdio. The test also checks duplicate supervision, denied claims, terminal-free operation, startup failure and cleanup.

This verifies actual protocol delivery and locally generated model responses. No authenticated model inference, autonomous MQTT acknowledgement, personal desktop session or live service activation is part of the test.
