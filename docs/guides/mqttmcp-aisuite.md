# Receiving MQTT observations through AISuite and Codex

[MQTTMCP guide](mqttmcp.md#banner)

## What works today

AISuite’s `codex-controller` uses the asynchronous path verified by the [Phase 4 acceptance test](../../tests/mqttmcp_aisuite.py). The authorized controller sends `mcpServer/tool/call` through AISuite's existing `codex-bridge` and app-server connection. The loaded thread's MCP connection carries `mqtt_wait` to MQTTMCP. An MQTT publication can complete that request while the thread is idle or a turn is active. The model does no polling. No additional MCP connection is needed.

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

Use the authorized ID to resolve a handover. Check whether the runtime already has the conversation loaded before attempting resumption. Verify the returned ID and fail closed if the target is unavailable. Neither list membership nor knowledge of an ID grants event authority. Never fabricate a user prompt to make a thread appear in the browser. The [native client test](#reproduce-production-controller-acceptance) resolves the exact ID in the CLI. This does not add a lookup operation to CodexUI.

### Why use a wait

The [0.162.1 handler](https://github.com/openai/codex/blob/rust-v0.162.1/codex-rs/app-server/src/request_processors/mcp_event_stream.rs), [0.177.4 handler](https://github.com/openai/codex/blob/rust-v0.177.4/codex-rs/app-server/src/request_processors/mcp_event_stream.rs) and [inspected main](https://github.com/openai/codex/blob/ef5c0178b76343c8727a907f4ea56066b95fc2a7/codex-rs/app-server/src/request_processors/mcp_event_stream.rs) restrict experimental `mcpServer/event/stream/start` to hosted apps. The real request for server `mqtt` was refused. Do not register an external server under the reserved identity.

The host supplies server, threadId, subscriptionId, name, arguments and optional _meta. The connection must be subscribed to the thread. Codex owns bounded subscription tasks per connection and opens a dedicated [hosted stream client](https://github.com/openai/codex/blob/rust-v0.162.1/codex-rs/codex-mcp/src/event_stream.rs). The [upstream test](https://github.com/openai/codex/blob/rust-v0.162.1/codex-rs/app-server/tests/suite/v2/mcp_event_stream.rs) exercises `events/stream`, active and event notifications. Codex forwards `mcpServer/event/stream/notification` with subscriptionId and the inner method and params. A host stops by subscriptionId via `mcpServer/event/stream/stop`. The implementation monitors access, account changes and thread termination, supports bounded reconnect and clears tasks on teardown. Forwarding to a host establishes no automatic model action.

The ordinary [tool processor](https://github.com/openai/codex/blob/rust-v0.162.1/codex-rs/app-server/src/request_processors/mcp_processor.rs) loads the specified thread, checks direct input eligibility and dispatches asynchronously. Use the same thread for discovery and all calls. A global inventory can use a different connection. Reusing the loaded connection preserves that process's dynamic subscription, wait and mailbox. No additional MCP client or app-server is required.

## Wire example

Wait for the bridge provider to be ready and for controller authority. In this test use `thread/start` for an isolated conversation. In production resolve a previously authorized conversation and load or resume its actual thread. The examples below show the inner payloads. The controller sends each in `{"kind":"appserver","payload":...}` over the private socket. Replace T with the returned thread ID. Route replies by ID, even when notifications intervene.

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

The [production acceptance test](../../tests/mqttmcp_controllers.py) exercises AISuite observation handling through the existing CLI and tests optional handover to generic CodexUI. The [protocol fixture](#reproduce-the-acceptance-test) remains an independent way to inspect the underlying contract. Both use a synthetic model endpoint.

### Production deployments

For a self-contained headless deployment use the [private controller profile](../../mqttmcp/docs/deployment.md#private-terminal-session). The following supervised arrangement uses a listening bridge. For the distinction between an independently running bridge and private stdio profiles owned by the terminal or CodexUI, see [Who starts the Codex bridge?](../../mqttmcp/docs/deployment.md).

```mermaid
flowchart TD
    Manager["codex-manager"] --> UI["CodexUI"]
    Script["codex-mqtt-run"] --> CLI["codex-controller"]
    CLI --> Observations["AISuite observations and MQTTMCP source"]
    Observations --> Bridge["codex-bridge"]
    UI -->|Generic observer or controller| Bridge
    Script -. supervises .-> Bridge
    Script -. supervises .-> MQTTMCP
    Bridge --> Codex["Codex app-server"]
    Codex <-->|Existing MCP connection over HTTP or HTTPS| MQTTMCP
    MQTTMCP <--> Broker
```

**Supervised deployment with handover.** Use an independently configured MQTTMCP over Streamable HTTP or HTTPS, an existing broker, `codex-bridge` and `codex-controller`. The bridge starts or connects to its configured Codex app-server. The CLI runs the authorized observation policy. The installed AISuite script `codex-mqtt-run` handles startup, readiness, failure reporting and shutdown. It starts no broker or parallel app-server. Use AISuite’s `docs/guides/agent-providers.md` under **External observations** for a complete private profile example.

Set the same endpoint in the [Codex profile](#standalone-http-and-conversation-handover) and launcher. Supply the bearer token through the configured environment variable. Use a private 0700 directory with `mqttmcp.conf`, `bridge.conf` and `client.conf`. A 401 response establishes listener readiness. The client normally signals controller readiness after authorized discovery, source checks and local admission of the first wait. An explicit disable or suspension during startup takes precedence, including before provider readiness, during conversation resolution and during source preparation. In this case the controller reports readiness when it has authority and the provider is ready. It stays disarmed until explicit enable or resume. Check the effective state and broker connection too. A terminal unattended startup failure returns a nonzero client status after applicable transport retries. Explicit quit and ordinary interactive EOF remain normal exits.

For a new conversation set `--event-thread new --event-workspace "$workspace"` in the AISuite client configuration command. Choose an existing absolute project directory separate from the service profile, its private runtime and Codex home. The client checks canonical paths against the configuration directory, runtime and client-visible Codex home. Keep any separately configured bridge home outside the project too. The new thread receives this working directory with unchanged sandbox and approval policy. Reading or resuming an exact thread ID preserves its workspace.

```bash
codex-mqtt-run "$profile" http://127.0.0.1:3337/mcp &
supervisor=$!
# Once the client reports readiness, send individual commands as needed.
printf 'events status\n' > "$profile/run/commands"
```

Use `external` in place of the URL for an existing MQTTMCP or `stdio` when Codex owns the subprocess. Both skip standalone startup. Never configure a second consumer for the same inbox. An optional final `external` keeps an independently managed bridge under its existing owner.

**Interactive handover.** Keep `codex-manager` and CodexUI generic. Register the existing listening bridge as external. Manager checks readiness with `codex-controller` and `--events=false`. A private stdio bridge has no endpoint for that probe or a second frontend. The UI can observe or explicitly claim available control for ordinary conversation work. It has no automatic observation controls and receives no event grant. A thread containing only tool outputs can be absent from the UI browser despite being loaded or readable. There is no added lookup by ID in CodexUI. Keep the exact conversation ID for the CLI.

To run just the controller against an existing bridge listening on a user-owned Unix socket, set `XDG_RUNTIME_DIR` to its private runtime directory. Use the exact authorized thread ID and configure MQTTMCP with `mcp --allow-subscribe test/in`.

```sh
codex-controller --config-file /dev/null codex-controller --json --events \
  --event-server mqtt --event-topic test/in --event-thread "$thread" \
  --event-policy display --event-wait-ms 2000 --event-interval-ms 1000
```

The unattended client stays running with stdin at EOF. The following supervisor commands apply to `codex-mqtt-run` with a listening bridge. Quitting a private controller also stops its owned bridge. Use commands in the CLI or write one line at a time to the private `run/commands` FIFO only while the client is running. Inspect `events status` after transitions.

| Action | Scope |
| --- | --- |
| `events enable` | Explicitly validate the configured binding, current authority, provider and conversation. |
| `events suspend` / `events resume` | Pause reception and invalidate pending event authority. Resume rechecks the suspended binding and source. |
| `events disable` | Disarm completely until another enable. The client, bridge, active inference and MQTT subscriptions continue. |
| `release` / `acquire` | Release or explicitly request available control. Release invalidates event authority. Acquisition alone does not rearm the binding. |
| `quit` or `kill -USR1 "$supervisor"` | Stop only the client. USR1 also applies during initial startup and restart. Owned services stay available for handover until full shutdown. |
| `kill -USR2 "$supervisor"` | Start a stopped client using its trusted configuration. A refused restart leaves the current controller in place. |
| `kill -TERM "$supervisor"` and `wait "$supervisor"` | Shut down the installation in ownership order. The launcher stops only children it started. |

Before handing off, disable, wait for the pending consume to drain and release control. Release control in CodexUI or close its connection before returning to unattended operation. Replace `event-thread="new"` in the stopped client's configuration with the exact ID for a restart on the same thread. A new controller always needs its own grant. If both services are external the launcher exits with the last client. Run it again for a new controller.

### Existing source and ownership

AISuite paths refer to `feature/external-observations` based on `14b884b1658721c27aa15e4fe13181b9946fabb2`. CodexUI paths refer to the unchanged source tree of `20f36e0c4bf5da10a267457d20a2878585da8118`.

| Existing owner | Evidence and responsibility |
| --- | --- |
| AISuite agent facade | `src/ai/agent/Agent.h` defines conversation creation, text turns, interrupt and normalized lifecycle and tool events. `Runtime.h` separates runtime selection and startup. `src/ai/model/Provider.h` is the model streaming contract. Conversation policy belongs above it. |
| Codex facade implementation | Under `src/ai/openai/codex/`, `frontend/CodexAgent.cpp` maps thread and turn IDs, lifecycle and tool notifications and exposes `backend()`. Its current startTurn takes text. Keep its event handlers installed. |
| Existing connection | `src/apps/codex-bridge/ProviderApplication.cpp` selects transport and initializes once. `provider/StdioAppServer.cpp` owns child, pipes, bounds and stop, with `ChildExitObserver.cpp`. `provider/WebSocketAppServer.cpp` connects to an externally owned server. |
| Protocol and routing | `protocol/Envelope.cpp` and `protocol/JsonLineFramer.cpp` implement framing and messages. `bridge/CodexBridge.cpp` registers frontends, enforces controller and observer roles, translates IDs, routes approvals to an owner, broadcasts notifications and fails pending requests on disconnect. Roles alone do not authenticate users. |
| Typed operations | `protocol/generated/manifest.json` pins the schema. `ProtocolTypes.h` registers threadStart, threadResume, mcpServerStatusList, mcpServerToolCall, threadInjectItems, turnStart, turnSteer and turnInterrupt. `frontend/CodexBridge.{h,cpp}` provides typed callbacks, provider readiness and generation tracking. The TypeScript frontend lives in `packages/codex-frontend/src/CodexBridgeClient.ts`. |
| CodexUI controller | `src/codex/ClientRuntime.cpp` handles provider events, resume, creation, turn submission, interruption and pending server requests. `PendingRequestPolicy.cpp` classifies approvals and elicitation. `nodegraph/ProtocolCatalog.cpp` lists the MCP operations. `nodegraph/ProtocolUpdater.cpp` projects server notifications by subscription or server and tracks turn status. This projection does not bind MQTT observations to conversations. |
| Interactive startup | CodexUI `src/manager/LaunchPlan.cpp` builds the profile's backend, probe and UI commands. `src/manager/ProfileRuntime.cpp` handles startup, provider readiness, probe control release, UI activation and shutdown. |
| Headless host | AISuite `src/apps/codex-controller/main.cpp` constructs the frontend SDK, connection and session. `ClientSession.cpp` claims and releases control and invokes typed thread and turn operations. `StdinReader.cpp` handles EOF and `Presenter.cpp` reports bridge and client events. |

### Shared handling and provider boundary

AISuite `src/ai/agent/Observation.h` holds the conversation, disposition, limits, status and source-independent observation. The CLI combines this policy with `frontend::MqttSource::reception()` via `frontend::CodexBridge::observations()`. Under `src/ai/openai/codex/frontend/`, `MqttSource.cpp` owns the MQTTMCP operation, interest checks, exact topic, wait arguments, message validation and retained policy. `Observations.cpp` owns the authorized MCP request, stale classification using the original source, bounded processing and conversation disposition. There is one binding, one outstanding operation and at most one consumed observation awaiting disposition. The bridge retains only its established routing and authority responsibilities.

1. Validate controller, provider and explicit conversation. Reuse an already loaded thread or resume an unloaded one by ID. Only an explicit `new` authorizes creation in the CLI.
2. Discover `mqtt_wait` through the same thread, check `mqtt_status` and `mqtt_subscriptions` and obtain acknowledged exact interest if missing on enable. Never remove shared interest on disable. A competing waiter or lost interest suspends reception. Keep an exclusive consumer even across different HTTP sessions.
3. Issue a finite consuming wait. Normal timeout rechecks and rearms without inference. Validate the received topic, reception identity, representation, age, size and retained policy. The defaults are 5000 ms per wait, 8192 serialized bytes, 60 seconds maximum age and 1000 ms cooldown. Retained startup observations are discarded unless explicitly enabled. Repeated deliveries remain separate receptions.
4. `display` presents the data. `context` uses `thread/inject_items`. `turn` explicitly authorizes an idle `turn/start` with external `toolOutput`. Hold one observation during active work or cancellation, stop rearming, expire it at its age limit and recheck idleness before submitting. Pending ordinary submissions and interrupts for the same conversation also block automatic submission. Use one writer because the app-server has no atomic idle-only start.
5. Keep independent response grants such as `--allow-publish test/out`. The existing `mqtt_publish` tool remains subject to ordinary host approvals. An observation supplies neither execution rights nor conversation routing. A model provider used by Codex is independent of the Claude Code harness.

### Provider qualification

Qualify the selected runtime, provider and model for named external outputs before using `context` or `turn`. Verify injected and turn-supplied documents, source and binary metadata, ordering and separation from instructions and paired tool results. Use `display` when the required representation is unsupported or unverified. Do not recover by fabricating a prompt, call ID or originating tool call.

Count the complete compact UTF-8 JSON document, including MQTT metadata, JSON escapes and Base64 expansion. `--event-max-bytes` accepts 256–65,536 bytes for display. The Codex frontend also caps context and turn submissions at 8,192 bytes. Larger consumed documents increment `dropped` before conversation processing. Codex 0.162.1 can truncate tool outputs in [history](https://github.com/openai/codex/blob/rust-v0.162.1/codex-rs/core/src/context_manager/history.rs). The observed change between 12,000 and 12,001 bytes in review depends on model policy and configuration. Use a smaller qualified limit where required. Recheck the selected runtime, provider, model and overrides before authorizing a conversation policy.

- Codex 0.162.1 sent named external outputs without call IDs or duplicate role messages to a loopback Responses endpoint. Its completions were synthetic.
- AISuite’s `model/ResponsesAdapter.cpp` maps an unpaired named output to `model::Document`. The Anthropic provider emits a plain-text document block in the Messages input envelope. Paired results still require a matching pending tool call. `ResponsesAdapterTest` verifies this translation locally. Neither path establishes authenticated inference or a model-generated publication.

### Revocation and late results

The application can consume a publication before the old controller loses authority to use it. The frontend SDK invalidates the grant on suspension, disable, rebinding, role loss, conversation closure, provider change or disconnect. It excludes observation traffic from raw diagnostics before dispatch and revalidates the live grant on correlated completion. A stale consuming result increments `stale` and cannot reach presentation, context or a new turn. A lost connection can leave consumption or submission uncertain. Do not automatically publish a replacement or retry a turn. Already authorized history and active inference are unaffected by disarming.

Only the SDK observation path can allocate `observation:` request IDs. Ordinary requests cannot reuse outstanding IDs. A turn acknowledgement increments `started`. The client correlates the identified event turn through disarming and thread errors to count `completed`, `failed` or `interrupted` once. `refused` covers rejected operations. Loss of a known turn outcome, including on disconnect or provider replacement, increments `uncertain`. No outcome grants new event authority.

Wait for the previous finite wait to complete before handing off an inbox. A new binding in the same process drains prior admitted work. Across processes the source reports outstanding waiters. If checking fails, inspect the reported reason, resolve it and explicitly authorize reception again. The bridge role governs mutation in a trusted deployment. It cannot revoke data already accepted or ensure secrecy from a malicious connected peer.

### Reproduce production controller acceptance

Use the same `suite` and a short private `TMPDIR` as above. Specify an AISuite build with the installed commands in `stage/bin`. The optional last argument selects the unchanged native CodexUI executable for an offscreen bridge transfer. Omit it for headless-only verification.

```sh
timeout -k 15 100 python3 -Bu tests/mqttmcp_controllers.py \
  "$suite/mqttbroker/mqttbroker" "$suite/mqttmcp/mqttmcp" \
  "$aisuite/stage/bin/codex-mqtt-run" "$(command -v codex)" "$ui/codex-ui"
```

The fixture uses the real broker, an independent publisher, bearer-authenticated HTTP MQTTMCP, the launcher, CLI, bridge and Codex 0.162.1. Direct MCP queries inspect status, resources and inbox availability without competing consumes. The synthetic Responses server checks distinct idle and deferred turns with text and binary data. A separately authorized client inserts context by exact ID and releases control with a wait outstanding. The optional test peer explicitly transfers bridge control to generic CodexUI, checks refusal of a competing controller and observes release on disconnect. It exercises no UI observation or thread lookup feature.

The restarted CLI’s next request contains the context once and excludes revoked content. A subsequent restart resolves the exact thread ID using Codex-owned stdio. The fixture also checks the actual creation workspace, duplicate supervision, independent lifecycle commands, terminal-free operation, stop and termination during initial and restarted readiness, startup failure and cleanup.

For each of direct Responses and AISuite’s native Anthropic Messages path the fixture compares every document with the original MQTTMCP resource. Two context insertions and three turn submissions at 8,192 bytes include multibyte UTF-8, escaped text and Base64. The three outgoing requests retain three, four and five complete documents respectively. Both policies drop 8,193 bytes before submission. This verifies the tested pre-compaction requests with synthetic endpoints. No authenticated model inference, autonomous MQTT acknowledgement, personal desktop session or live service activation is part of this test.


### Verify controller specialization

Use the same isolated broker, MQTTMCP, launcher and pinned Codex executables as for controller acceptance. Run `tests/mqttmcp_specialization.py` with those four arguments. The test uses a loopback model endpoint, a temporary workspace and a test-only grant. It exercises private stdio with owned and external providers, a shared Unix bridge, independent instructions, explicit native skill input, exact document equality and the number of model requests. Run `tests/mqttmcp_bootstrap.py` with Python jsonschema and jq for the schema, normalized endpoint and dry-run matrix.
