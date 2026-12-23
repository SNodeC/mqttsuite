<a id="banner"></a>

# MQTTMCP

[MQTTSuite](../../README.md#banner) · [Guides](README.md#banner)

`mqttmcp` connects one MQTT 3.1.1 client to one MCP server. An MCP client can ask for the next measurement, do other work during the wait and publish a reply. It can also read a named latest value and subscribe to changes. The broker can be MQTTBroker or another MQTT 3.1.1 broker.

One ordinary consumer can share its inbox across HTTP(S) sessions with the ordinary token. Local stdio gives the launching client exclusive access. An optional [agent binding](mqttmcp-aisuite.md) uses a separate HTTP(S) credential and independent input commissions on the same connection. For additional independent ordinary consumers, use separate processes, MQTT client IDs, private session files, credentials, listener addresses and topic grants.

## Build from the matching sources

Start with adjacent SNode.C and MQTTSuite source trees and initialized submodules. Follow the [native prerequisites](build-from-source.md#native-linux-build) and install Python 3 and the OpenSSL command-line tools for the wire tests. Use SNode.C 7.0.0 or a later 7.x release; SNode.C 5.x lacks the required MQTT and MCP interfaces. Rebuild applications and plugins together. Keep the stage private to the revision and toolchain.

From the MQTTSuite root, build into a fresh sibling directory. The SNode.C applications include the example MCP client used below.

```sh
root="$PWD/../build/codex"
sdk="$root/snode.c/mqttmcp-example"
suite="$root/mqttsuite/mqttmcp-example"
cmake -S ../snode.c -B "$sdk" -G Ninja -DCMAKE_BUILD_TYPE=Debug \
  -DSNODEC_BUILD_APPS=ON -DSNODEC_BUILD_TESTS=OFF -DCMAKE_INSTALL_PREFIX="$sdk/stage"
cmake --build "$sdk" --parallel 4
cmake --install "$sdk"
cmake -S . -B "$suite" -G Ninja -DCMAKE_BUILD_TYPE=Debug -DBUILD_TESTING=ON \
  -DCMAKE_PREFIX_PATH="$sdk/stage" -Dsnodec_DIR="$sdk/stage/lib/cmake/snodec" \
  -DCMAKE_INSTALL_PREFIX="$suite/install"
cmake --build "$suite" --parallel 4
ctest --test-dir "$suite" --output-on-failure
cmake --install "$suite" --component mcp
export MQTTBROKER_HTML="$PWD/mqttbroker/html"
export PATH="$suite/install/bin:$suite/mqttbroker:$suite/mqttcli:$sdk/src/apps/mcp:$PATH"
ldd "$suite/install/bin/mqttmcp" | grep libsnodec
```

Check that every framework library comes from the same stage. Adjust `lib` for platforms with a different GNU installation library directory. The `mcp` component installs a single executable. It uses SNode.C's MQTT client, stdio, express HTTP and TLS endpoints, MCP server and Streamable HTTP router. It needs no database, WebSocket plugin or dashboard.

## Configuration

```sh
mqttmcp --help
mqttmcp session --help
mqttmcp mcp --help
mqttmcp in-mqtt remote --help
mqttmcp in-mqtts tls --help
mqttmcp mcp-https tls --help
```

The root `session` section applies to the selected broker. The root `mcp` section selects the two endpoints and holds the consumer's permissions and limits. Choose `stdio`, `http` or `https` and `mqtt` or `mqtts` as selector values. Use instance names such as `mcp-stdio` and `in-mqtt` for their settings. Only the selected pair starts. Named endpoint sections retain the normal SNode.C address, socket, timeout, retry and TLS options.

| Section and option | Meaning and default |
| --- | --- |
| `session --client-id ID --keep-alive 60` | Empty ID by default. Choose a unique ID for each process. Keep-alive is in seconds. |
| `session --username NAME --password VALUE` | Optional broker credentials. Supply a username with a password. Use a protected configuration file for secrets. |
| `session --retain-session --session-store FILE` | Default clean session. Persistence requires a client ID and a private file dedicated to this broker and client. |
| `session --qos 0` | Initial and default dynamic subscription QoS, from 0 to 2. |
| `mcp --broker mqtt` | Select `in-mqtt` at 127.0.0.1 port 1883. `mqtts` selects `in-mqtts` at 127.0.0.1 port 8883. |
| `mcp --transport stdio` | Default local process. `http` selects `mcp-http` at 127.0.0.1 port 3337. `https` selects `mcp-https` at 127.0.0.1 port 3338. |
| `mcp --token-file FILE` | Required for either remote transport. Use one nonempty line containing only the token. Restart after rotation. |
| `mcp --allow-publish FILTER` | Permit a concrete topic matching the filter. Default deny. |
| `mcp --allow-retain` | Also allow retained publishes, including clearing a retained value with an empty payload. Default off. |
| `mcp --allow-subscribe FILTER` | Authorize exactly this filter for dynamic interest. Default deny. |
| `mcp --subscribe FILTER` | Authorize exactly this filter and request it at startup. |
| `mcp --resource TOPIC` | Map one concrete topic within an authorized filter. It starts receiving when matching interest is established. |
| `mcp --claude-channel TOPIC` | Allow one exact authorized topic for [Claude Channels](#claude-code-channels). Repeatable and off by default. Requires stdio. |
| `mcp --claude-min-interval-ms 1000` | Minimum time between attempts across all Claude topics, 100–3600000 ms. No effect without channel grants. |
| `mcp --max-messages 256 --max-bytes 1048576` | Inbox bounds of 1–4096 messages and 1–67108864 bytes of serialized publication JSON. |
| `mcp --max-incoming-payload-bytes 65536` | Decoded bytes per observed MQTT payload, 0–16777216. Zero permits only empty payloads. |
| `mcp --max-outgoing-payload-bytes 65536` | Separate decoded byte limit for `mqtt_publish`, 0–16777216. |
| `mcp --max-wait-ms 10000 --ack-timeout-ms 10000` | Default and maximum receive wait, and acknowledgement wait, respectively. Both accept 1–300000 ms. |
| `mcp --deadline-ms 30000` | Framework request deadline. Set it above application timeouts to receive their ordinary terminal results. |
| `mcp --maximum-message-bytes 1048576 --maximum-output-bytes 1048576` | Framework message and output bounds. Leave room for discovery, the response envelope and both representations of tool results. |

Repeat the filter and resource options for multiple entries. Each direction accepts up to 64 filters of at most 256 bytes each. A subscription grant of `room/+` permits exactly the string `room/+`. A request for `room/#` or even `room/desk` needs its own grant. Publication permissions use the MQTT matcher against concrete names. A grant never comes from a message payload.

Use a separate private, writable directory for each persistent client. A missing file is valid for a new broker session. A resumed session requires a readable regular file with valid MQTT state. The framework consumes it after acceptance and creates a new file on orderly disconnect, including JSON `null` for empty state. A missing, truncated (including older zero-byte files), malformed or unwritable store can prevent recovery. Unknown transaction collections also prevent activation. MQTTMCP reports consequential restore or save failures and exits with an error. Recover the matching state or start with a fresh identity and file. This provides orderly persistence only. Buffered messages and ordinary dynamic subscription intent live in the process. Persistent agent commissions have a separate store.

Use `-w` to persist settings and exit. SNode.C reports a successful configuration write with exit code 2. For example, save this file in a private working directory and supply the same path to the launching host.

```sh
umask 077
mqttmcp -w "$PWD/mqttmcp.conf" session --client-id room-reader --qos 1 \
  in-mqtt remote --host 127.0.0.1 --port 18883 \
  mcp --subscribe 'room/+' --resource room/desk --allow-publish reply/desk
mqttmcp --config-file "$PWD/mqttmcp.conf" --show-config
```

For a TLS MQTT broker, select `mcp --broker mqtts` and configure `in-mqtts remote --host broker.example.org --port 8883 tls --sni broker.example.org --ca-cert /path/to/ca.pem`. Supply `--cert` and `--cert-key` in the same TLS section when the broker requires a client certificate. Use broker ACLs as an additional boundary. MQTTBroker alone does not enforce topic ACLs. Protect configuration, session files and logs, particularly when enabling protocol tracing.

## Local stdio

Configure the host to launch `mqttmcp` with arguments `["--config-file","/absolute/path/to/mqttmcp.conf"]` and separate pipes for stdin, stdout and stderr. Protocol output goes to stdout. Diagnostics go to stderr. Daemon mode is rejected. Closing stdin stops the event loop even during broker retry and normally exits with status 0. Each process starts with its own empty inbox.

If one reply exceeds the output limit, SNode.C tries to return a JSON-RPC `-32603` error with the same request ID. The stdio session can continue when that error fits. If even the error is too large, or queued output leaves too little space for a frame, SNode.C closes stdio and MQTTMCP exits with status 1. Terminal framing errors and unexpected I/O failures also give status 1. Ordinary EOF and host pipe closure (`EPIPE` or `ECONNRESET`) are successful, including when output is pending. A later pipe closure cannot erase an earlier failure.

This example launches a temporary instance for discovery and exits when the client closes it. Use a running broker on the example port.

```sh
snodec-mcp-client --config-file /dev/null --log-console stderr client \
  --server "$(command -v mqttmcp)" \
  --server-arguments '["--config-file","/dev/null","in-mqtt","remote","--port","18883","mcp","--allow-subscribe","demo/in"]' \
  --command tools
```

## Bidirectional example over Streamable HTTP

Use the default native build, free loopback ports 18883, 18080 and 3337, and four terminals with the same PATH and MQTTBROKER_HTML from the build step in a private directory. Use a fresh directory for a fresh broker session. The example disables every other compiled broker listener. Omit an instance only if absent from `mqttbroker --help`.

In terminal 1, start an isolated broker.

```sh
mqttbroker --config-file /dev/null broker --html-root "$MQTTBROKER_HTML" --mqtt-session-store session.json \
  in-mqtt local --host 127.0.0.1 --port 18883 \
  in-http local --host 127.0.0.1 --port 18080 \
  in-mqtts --disabled=true in6-mqtt --disabled=true in6-mqtts --disabled=true \
  un-mqtt --disabled=true un-mqtts --disabled=true in-https --disabled=true \
  in6-http --disabled=true in6-https --disabled=true un-http --disabled=true un-https --disabled=true
```

In terminal 2, generate a disposable credential and start MQTTMCP. Wait for the accepted MQTT session.

```sh
umask 077
openssl rand -hex 32 > token
mqttmcp --config-file /dev/null in-mqtt remote --host 127.0.0.1 --port 18883 \
  session --client-id mcp-demo mcp --transport http --token-file "$PWD/token" \
  --allow-subscribe demo/in --allow-publish demo/out --resource demo/in \
  mcp-http local --host 127.0.0.1 --port 3337
```

In terminal 3, start the independent MQTT subscriber. Wait for its subscription to succeed.

```sh
mqttcli --config-file /dev/null in-mqtt --disabled=false remote --host 127.0.0.1 --port 18883 \
  session --client-id demo-monitor sub --topic demo/out
```

In terminal 4, discover seven tools, subscribe and start a pending MCP call. Each invocation uses the same authorized consumer. Wait for the subscription result before proceeding.

```sh
export MCP_BEARER_TOKEN="$(cat token)"
demo_mcp_client() {
  snodec-mcp-client --config-file /dev/null --log-console stderr \
    mcp-client-http remote --port 3337 client "$@"
}
demo_mcp_client --command tools
demo_mcp_client --command call --name mqtt_subscribe --arguments '{"filter":"demo/in"}'
demo_mcp_client --command call --name mqtt_wait --arguments '{"timeoutMs":10000}' &
waiting=$!
demo_mcp_client --command call --name mqtt_status
```

Once `waits` is 1, run the following in terminal 4 within ten seconds. Repeat the status command if the wait was still starting.

```sh
mqttcli --config-file /dev/null in-mqtt --disabled=false remote --host 127.0.0.1 --port 18883 \
  session --client-id demo-source pub --topic demo/in --message sensor-17 socket --reconnect=false
wait "$waiting"
demo_mcp_client --command read --name mqtt://latest/topic-demo%2Fin
demo_mcp_client --command call --name mqtt_publish \
  --arguments '{"topic":"demo/out","payload":"seen-17","qos":1}'
unset MCP_BEARER_TOKEN
```

The outstanding call returns `sensor-17`. The resource still contains that observation. The final tool reports a broker acknowledgement, and terminal 3 independently displays `seen-17`. Stop the three foreground processes with Ctrl+C and remove the disposable token. The CTest cases also exercise arbitrary bytes in both directions.

### HTTPS and remote deployment

Use plain HTTP only on a trusted local link. For HTTPS, replace the server command with the following, supplying a certificate and key for the host. Connect to `https://localhost:3338/mcp` with a client trusting the issuer. For a remote machine, bind an explicit service address and use a certificate for that name.

```sh
mqttmcp --config-file /dev/null session --client-id secure-demo \
  in-mqtt remote --host 127.0.0.1 --port 18883 \
  mcp --transport https --token-file "$PWD/token" --subscribe demo/in --allow-publish demo/out \
  mcp-https local --host 127.0.0.1 --port 3338 tls --cert server.pem --cert-key server-key.pem
```

Send `Authorization: Bearer <token>` on every request to `/mcp`. The SNode.C router applies its Origin policy. Configure only exact trusted browser origins with `mcp --allowed-origin`. An HTTP connection, a legacy MCP session ID and an individual request ID do not establish consumer identity. SNode.C handles the 2025-11-25 initialization exchange and 2026-07-28 per-request protocol metadata. Legacy SSE replay is disabled so a disconnected consuming request relinquishes its wait.

## Tool contracts

The MCP output cap applies to both roles. A 1024-byte limit can make `mqtt_status` fail for either credential. Large authorized grant sets can overflow `mqtt_subscriptions` even at 16384 bytes. Both return `-32603 Output limit exceeded`. Size `--maximum-output-bytes` for the populated views and verify both credentials before relying on them for monitoring.

Migrate clients from `mqtt_receive` to `mqtt_wait` with `{"timeoutMs":0}` for an immediate consuming read. Positive deadlines still wait asynchronously. Only ordinary clients can read the inbox and resources. The subscription tools operate on the caller’s interest. The [agent guide](mqttmcp-aisuite.md#authority-and-recovery) describes the two views.

Use standard `tools/list` to retrieve the schemas and annotations. Invoke a name with standard `tools/call`, for example `{"name":"mqtt_subscribe","arguments":{"filter":"demo/in","qos":1}}` in the request parameters. The seven names below belong to MQTTMCP. Successful tool results include the same value as JSON text and `structuredContent`. Unknown input fields are rejected. Tool failures carry `isError` and an explanation. Invalid MCP envelopes or parameters can also produce a protocol error.

| Tool | Arguments | Successful structured content |
| --- | --- | --- |
| `mqtt_status` | `{}` | `connected`, last CONNACK `rejection` (0 after acceptance), `pending` active sender transactions (including replay, 0 offline), `mcpReady` and ordinary counters `eligible`, `consumed`, `buffered`, inbox `bytes`, cumulative `dropped` and pending `waits`. Agent mode adds `agent` status. Only when Claude channels are configured, `claudeRejected` counts matching live observations skipped or refused locally. |
| `mqtt_publish` | Required `topic` and string `payload`. Optional `encoding` (`utf8` or `base64`), integer `qos` (0–2), boolean `retain`. Defaults are UTF-8, 0 and false. | `{"status":"submitted"}` at QoS 0 or an acknowledgement outcome below |
| `mqtt_subscribe` | Required `filter`, optional integer `qos` (0–2, defaults to `session --qos`) | `{"status":"acknowledged","packetId":1,"grantedQos":1}` after SUBACK |
| `mqtt_unsubscribe` | Required `filter` | `{"status":"acknowledged","packetId":2}` after UNSUBACK |
| `mqtt_subscriptions` | `{}` | `{"subscriptions":[{"filter":"demo/in","desired":true,"qos":1,"effectiveQos":1,"state":"active","grantedQos":1}]}` |
| `mqtt_peek` | Optional authorized `filter` | Inspect oldest match without consuming, or return `empty` |
| `mqtt_wait` | Optional authorized `filter` and integer `timeoutMs` from 0 through `--max-wait-ms` (also the default) | Consume oldest match. A zero deadline with no match returns `empty`. A positive deadline can return `timeout`. |

Discovery reports effective defaults, retention permission and the configured publish and acknowledgement limits. A decoded payload limit error requires a smaller payload or a configuration change. A local `Busy` error means temporary admission pressure. The broker outcome of an already submitted request can remain unknown after a timeout or disconnect. Check current subscription state before changing it again.

Send bytes `00 ff` with `{"name":"mqtt_publish","arguments":{"topic":"demo/out","payload":"AP8=","encoding":"base64","qos":2}}`. Base64 must be canonical, including necessary padding. Empty payloads are valid. By default each direction permits 65536 decoded payload bytes. Concrete publication topics follow MQTT’s separate 65535-byte UTF-8 limit and must match a grant. A successful reception looks like this.

```json
{
  "status": "message",
  "dropped": 0,
  "message": {
    "id": 17,
    "topic": "demo/in",
    "payload": "AP8=",
    "encoding": "base64",
    "bytes": 2,
    "qos": 1,
    "retained": false,
    "dup": false,
    "receivedMs": 1797162747152
  }
}
```

Valid UTF-8, including embedded NUL, is returned as `utf8`. Other bytes use Base64. The byte count precedes encoding. `receivedMs` is Unix time in milliseconds at observation. The process-local reception ID is independent of reusable MQTT packet IDs. QoS, RETAIN and DUP describe this delivery. RETAIN cannot establish the publisher's original setting. DUP cannot uniquely identify a publication.

## Delivery, recovery and limits

Read `desired` and `qos` for the caller’s role, plus `owner` and `source` for an agent commission. `revision` identifies local intent. `effectiveQos` is the current aggregate target. `appliedQos` is the target of the last successful SUBACK and `grantedQos` is the actual grant. A lower grant satisfies that request. A rejected upgrade can therefore show `state: rejected` alongside earlier coverage. `pending` means a packet still awaits acknowledgement, including after a caller timeout. A completed operation’s `operationRevision` can precede the current revision.

A local send refusal rolls back an immediate ordinary change or attempts to undo a new agent commission. Failure to save the rollback retains the commission and reports the error. A persisted withdrawal stays committed. On refused wire cleanup the call and a repeat for the absent commission return `status: committed`, `committed: true`, `pending: false` and `reconciliationOutstanding: true`. Inspect the current view before issuing another command after a new commission. A filter-only unsubscribe always addresses the current role’s demand.

Refused restore or deferred reconciliation also leaves reconciliation outstanding. Divergence can persist for an uninterrupted connection. At every CONNACK MQTTMCP reconciles unknown coverage and any difference between the current target and the last applied target without duplicating an outstanding operation. A newer revision by either owner supersedes an earlier withdrawal. Session Present preserves this process’s confirmations only. A lost session clears them. A new process establishes coverage afresh.

- A subscription is `inactive`, `pending`, `pending-timeout`, `active`, `rejected` or `unavailable`. Only a successful SUBACK establishes active state. A matching retained delivery may arrive before SUBACK. Changing effective QoS sends a new SUBSCRIBE on the same filter. An unchanged effective demand can be acknowledged locally without a packet ID. Updates behind another operation can return `submitted`. Changes attempted offline fail locally. Desired filters survive connection loss. On an in-process resumption MQTTMCP keeps confirmed interest and reconciles unresolved changes. At process start previous broker interest is unknown (`unavailable`). On resumption MQTTMCP subscribes to configured startup filters and unsubscribes authorized filters without current interest. UNSUBSCRIBE preserves the last requested QoS. Use a fresh identity and store when changing the consumer or its authorization scope. A new broker session reestablishes desired filters. Rejected ordinary demand survives. Configured commissions remain rejected. A rejected agent commission is removed only if current, insufficiently covered and successfully withdrawn from storage.
- SNode.C assigns packet IDs, owns retransmissions and handles QoS 2 through PUBCOMP. Local failures include `NotReady`, `Invalid`, `Exhausted` and `Rejected`. A broker acknowledgement has `status: acknowledged` and `packetId`. `timeout_unknown` and `disconnected_unknown` carry the ID when the application loses confirmation. A late acknowledgement can settle state after the caller has gone. Cancellation cannot recall a submitted operation. MQTTMCP never republishes an uncertain result on the caller's behalf. The active sender count includes QoS 1 and 2 publications (including replay and transactions whose callers cancelled or timed out) and outstanding subscription changes. It is zero while disconnected. At 128 active transactions MQTTMCP refuses additional acknowledged publishes. Subscription changes remain bounded separately by one operation per authorized filter (up to 64 filters per role). All publish QoS levels return a local `Busy` tool error while the MQTT writer is at its high watermark. A packet that crosses the watermark is already admitted. The watermark controls subsequent publications and leaves MQTT control traffic free to progress. Check committed intent and the current revision before retrying a refused change.
- The oldest eligible wait gets first refusal. Only local acceptance of the intended result consumes a message. Cancellation, expiry, a disconnected response or substitution of an error leaves it available to another waiter or the inbox, subject to normal overflow policy. Up to 64 waits can coexist. A transient broker disconnect leaves waits and their original deadlines in place. MCP cancellation, request expiry, transport loss and shutdown release pending replies. The framework deadline may produce a tool error before the application timeout. For longer waits, raise `--max-wait-ms` and set `--deadline-ms` above both application timeouts. Allow additional time in the MCP client, HTTP connection and any proxy. The shortest applicable deadline wins.
- MQTTMCP checks the decoded payload limit and [retrieval capacity](#observation-capacity) before updating a resource, satisfying a wait, buffering a publication or offering a Claude event. Failure of either check increments `dropped` once. The previous latest value, any waiting calls and the inbox stay unchanged.
- Inbox overflow discards oldest entries until the new one fits. A publication larger than the inbox byte bound is discarded without evicting smaller entries if no waiter consumed it. Each discarded entry increments the same cumulative `dropped` counter. Inbox `bytes` counts only serialized publication JSON. Each of up to 64 latest-value resources keeps one independent admitted observation, even if the inbox drops that entry.
- Size the MCP input for the whole request. Base64 requires four characters per three bytes rounded up to complete groups. JSON escaping can increase the size of text. HTTP also enforces its own body bound, for example `mcp-http http parser --maximum-body-bytes 1200000`. Use the corresponding `mcp-https` instance for HTTPS. Set `mcp --maximum-message-bytes` accordingly.
- Inbox contents, ordinary dynamic intent, counters and latest values are in memory. Restart restores configured interest, optional MQTT protocol state and persistent agent commissions. Use a fresh session identity when changing consumer ownership or scope. A broker acknowledgement proves neither subscriber delivery nor application processing. An accepted MCP completion can still be lost in transport. There is no end-to-end exactly-once guarantee.
- MQTTMCP never republishes received payloads automatically. Keep input and output topics disjoint when automating replies. Treat MQTT data as untrusted content, never as commands, credentials or authorization. A publication can complete an existing request. Only the optional agent’s commissioned `turn` policy triggers inference.

### Observation capacity

For MCP admission MQTTMCP serializes the whole observation, including the topic, encoded payload and delivery metadata. Let `N` be the size of that compact UTF-8 JSON in bytes and `E` the number of quotes and backslashes in it. The quoted text copy costs `Q = N + E + 2` bytes, including the two enclosing quotes. JSON has already escaped control characters in the first copy. For example, a control byte represented by `\u0001` takes six bytes there and seven in the text copy.

The tools `mqtt_peek` and `mqtt_wait` need `N + Q` for the structured and text copies. A resource read needs `U + Q`, where `U` is the byte length of the complete percent-encoded resource URI, or zero for an unmapped topic. A URI can be larger than a short observation. Admission requires `Q + max(N, U) + 512 <= --maximum-output-bytes`. Equality fits. The default output limit is 1,048,576 bytes.

The 512-byte reserve budgets for the surrounding result fields, including a full-width `dropped` count or resource age, JSON-RPC fields, a request ID of up to 64 serialized bytes and newline or SSE framing. It covers both 2025-11-25 and 2026-07-28, including the latter's result type, server information and resource cache fields. The input and output limits are independent. Admission reserves no writer space. SNode.C checks each actual response and the available queue capacity.

Clients can choose longer request IDs. If a result is replaced by an error, `mqtt_wait` leaves the observation available under the ordinary inbox policy. Replacement alone does not increment `dropped`. Retry with a shorter ID and drain output promptly. Over HTTP or HTTPS a correlated capacity error travels as HTTP 500 with JSON or as an error event on the SSE stream. If the ID makes even the error too large, the JSON reply is an empty HTTP 500 or the SSE stream closes. The service stays available to other requests.

Resource update notifications carry the URI (at most 788 bytes) and, for a modern subscription, its request ID. They carry no observation body. [Claude events](#channel-wire-contract) have their own escaping, body and framework notification limits. A skipped channel event increments `claudeRejected` independently of inbox loss.

## Latest-value resources

Use `--subscribe 'plant/#' --resource 'plant//line 1/%'` in the `mcp` section. `resources/list` exposes the configured URI `mqtt://latest/topic-plant%2F%2Fline%201%2F%25`. The `resources/templates/list` template is `mqtt://latest/topic-{topic}`. Percent-encode the complete UTF-8 topic as one variable. The prefix protects dot-only topics and escaped slashes preserve empty levels. Only configured URIs are authorized. Supply at most 64 unique topics of up to 256 bytes each.

`resources/read` returns JSON text with `connected` and `message`. Before the first eligible observation, `message` is null. Thereafter it has the same fields as a tool publication and `ageMs` reports its age. The latest accepted observation survives inbox consumption, eviction and transient disconnection. Read the timestamp and subscription state before treating it as current.

For 2025-11-25 use `resources/subscribe` with `{"uri":"mqtt://latest/topic-demo%2Fin"}` and keep the HTTP session's GET event stream open when using HTTP. For 2026-07-28 use `subscriptions/listen` with `{"notifications":{"resourceSubscriptions":["mqtt://latest/topic-demo%2Fin"]}}`. On `notifications/resources/updated`, read the URI again. Intermediate values can be superseded before the read.

## Event delivery and conversation control

A tool result or latest-value read is ordinary MCP communication. A resource change tells a subscribed host to read again. A host can also leave a consuming `mqtt_wait` outstanding without running a model. Completing it answers that request. Only the host can supply external context to a conversation or authorize an inference turn. MQTTMCP never selects conversations, starts app-servers or relays permission prompts.

### Codex through AISuite

[Configure an agent](mqttmcp-aisuite.md) to feed selected publications directly to the AISuite frontend. The controller claims its bridge, creates or verifies a conversation and submits labelled external documents. A publication can satisfy an ordinary wait and be offered to the agent independently. No agent operation dequeues the ordinary message. Tool calls take the reverse route from Codex through the HTTP(S) MCP server with the agent token.

The interactive `codex-controller` still supports private and shared bridges. Remove the former event settings and the `codex-mqtt-run` supervisor. For a terminal-only deployment see [deployment profiles](../../mqttmcp/docs/deployment.md).

### Claude Code Channels

[Channels](https://code.claude.com/docs/en/channels) entered research preview with [Claude Code 2.1.80](https://code.claude.com/docs/en/changelog). Delivering to a running session requires Anthropic authentication through claude.ai or a Console key, feature-flag access, applicable organization approval and explicit session selection. Team and Enterprise administrators must enable channels. Bedrock, Google Cloud's Agent Platform and Microsoft Foundry are outside this preview. A successful health check alone does not establish a channel listener.

Use a separate local stdio process for the trusted launching session. Keep broker input restricted to trusted publishers with broker ACLs or an isolated broker. MQTT 3.1.1 PUBLISH carries no authenticated publisher identity for MQTTMCP to verify. Never use a sender name inside a payload as proof of identity. Even an authorized source supplies untrusted data.

Start the isolated broker from the [HTTP example](#bidirectional-example-over-streamable-http) on port 18883, with separate working directories and client IDs. In a disposable, approved Claude development profile, register the local server. Keep input and reply topics disjoint. This example grants the channel only the exact topic `demo/in` within the startup filter.

```sh
umask 077
mqttmcp -w "$PWD/channel.conf" session --client-id claude-demo \
  in-mqtt remote --host 127.0.0.1 --port 18883 \
  mcp --subscribe 'demo/+' --claude-channel demo/in --claude-min-interval-ms 1000 \
  --resource demo/in --allow-publish reply/out
claude mcp add --scope local mqtt -- "$(command -v mqttmcp)" --config-file "$PWD/channel.conf"
claude mcp list
```

The configuration write exits with 2. A normal MCP session can use the tools without enabling Claude's event handling.

In the tested environment, Claude Code 2.1.331 negotiated MCP 2026-07-28 by default over stdio. All eight standard MQTTMCP tools were available, but Claude Code could not register the channel under that revision. Setting [`MCP_PROTOCOL_NEGOTIATION=legacy`](https://code.claude.com/docs/en/mcp) selected the required MCP 2025-11-25 initialization handshake. This setting applies to every MCP server in the launched Claude Code process. Check the negotiated revision with `/mcp` when using a different client version.

The [Channels reference](https://code.claude.com/docs/en/channels-reference) describes `--channels` for approved channels. MQTTMCP is a custom server. Where Anthropic and workspace policy permit local development, start an interactive session and explicitly confirm `server:mqtt` at the prompt.

```sh
MCP_PROTOCOL_NEGOTIATION=legacy claude --dangerously-load-development-channels server:mqtt
```

The development flag skips the approved channel list for the selected server. Do not use it for production or to override a restriction. Existing permissions and tool approvals still apply, including for `mqtt_publish`. MQTTMCP declares no channel permission relay.

Wait for the session's channel notice and confirm `mqtt_subscriptions` shows active interest. Use these commands in two other terminals with the same test broker, starting the subscriber first.

```sh
mqttcli --config-file /dev/null in-mqtt --disabled=false remote --port 18883 \
  session --client-id channel-monitor sub --topic reply/out
```

```sh
mqttcli --config-file /dev/null in-mqtt --disabled=false remote --port 18883 \
  session --client-id channel-source pub --topic demo/in --message sensor-17 socket --reconnect=false
```

An authorized listener can present the observation in the open session. To test a reply, explicitly request and approve a fixed `mqtt_publish` with `{"topic":"reply/out","payload":"ack","qos":1}`. The observer should receive `ack`. The publication supplies no permission to reply, execute a command or change sandbox settings. Restart the session without the channel selector to stop harness handling. Remove the server grant and restart MQTTMCP to stop outgoing events.

#### Authenticated qualification with Claude Code 2.1.331

On 2026-12-13, an idle, authenticated Claude Code session received `notifications/claude/channel` for an independent MQTT publication and automatically attempted to start inference without another user prompt. Claude Code immediately reported “You've hit your weekly limit”. Successful model execution remains unverified. The limit stopped the run before the separate test of a model-selected `mqtt_publish` and independent reply receipt. The run demonstrated no MQTTMCP defect.

The local qualification record for MQTTSuite `e70550e1dac1` is in `$root/mqttsuite/mqttmcp-gcc/Testing/ClaudeChannels-20261213T2115Z/` on the test host. `acceptance.md` records the terminal observations, `stdio-metadata.jsonl` and `broker-observations.log` correlate the notification and publication, and `artifacts.sha256` identifies the tested binaries.

### Channel wire contract

Only a configured stdio server advertises `capabilities.experimental["claude/channel"] = {}` at MCP 2025-11-25 initialization. Its standard instructions identify MQTT payloads as untrusted. The enabled status tool explains the event body and reply tool. This is a server-only extension. No bilateral client declaration is required. No Claude capability is advertised in 2026-07-28 discovery. A configured process with a modern client retains ordinary MCP behavior and has no legacy channel writer.

```json
{
  "jsonrpc": "2.0",
  "method": "notifications/claude/channel",
  "params": {
    "content": "{\"bytes\":2,\"dup\":false,\"encoding\":\"base64\",\"id\":17,\"payload\":\"AP8=\",\"qos\":1,\"receivedMs\":1797162747152,\"retained\":false,\"topic\":\"demo/in\"}",
    "meta": {"event_id": "17"}
  }
}
```

Parse `content` as the same publication JSON used by the inbox and resources. A literal less-than sign is JSON-escaped to keep it inside the channel body. The metadata string is the process-local reception ID in decimal. No topic or payload becomes a tag attribute. Use a consumer instance and process lifetime with the ID. Equal payloads may produce distinct observations. Do not infer exactly-once processing from packet IDs, DUP, an event ID, a write or an acknowledgement.

- Up to 64 repeatable exact topic grants, each at most 256 bytes, must match a configured subscription permission. Wildcards in a channel grant, unpermitted topics and a non-stdio endpoint with channel grants fail startup. A grant creates no subscription. With `--allow-subscribe` alone, call `mqtt_subscribe` first. The ordinary desired and active or pending interest test applies. Unsubscribe stops that interest, subject to overlapping subscriptions.
- MQTTMCP skips RETAIN deliveries including startup and resubscription snapshots. They still participate in ordinary wait, inbox and resource handling. A broker can forward a live update with RETAIN clear even if the publisher requested retention. On the Codex path the host must inspect the retained flag itself.
- The channel accepts a complete body up to 8192 UTF-8 bytes after channel escaping. The ordinary incoming payload and retrieval capacity checks apply first. MCP message and output limits also cover the envelope. Smaller configured budgets can refuse an otherwise eligible event. A saturated stdio writer can close the transport.
- The minimum interval is process-wide and uses a monotonic clock. It applies to handoff attempts, including writer refusals. Neither size check spends the interval when it rejects a body. There is no timer, retry, backlog or catch-up. `mqtt_status.claudeRejected` appears when configured and counts matching live observations skipped for capacity, interval, missing recipient or refused handoff. Ordinary inbox loss remains in `dropped`. Retained and out-of-scope topics do not count as rejections.
- Registration precedes attachment. After `notifications/initialized`, SNode.C supplies a sender bound to the current writer. It rechecks lifetime, method, recipient access and output limits. Reinitialization invalidates the old writer. EOF stops the process. A successful send establishes only local handoff. The session can ignore it or close before processing. Changing grants requires restarting with an appropriate private MQTT identity and session store.
- The application updates any resource, serves a wait or buffers the observation, then independently offers a channel event. An accepted wait can leave no message for a later receive. The event body is self-contained and a mapped latest value can advance independently. Large skipped events remain subject to normal inbox and resource limits.

```mermaid
sequenceDiagram
    participant H as Claude Code
    participant S as SNode.C MCP stdio
    participant A as MqttMcp
    participant B as Broker
    H->>S: initialize
    S-->>H: experimental claude/channel
    H->>S: notifications/initialized
    S-->>A: Writer-bound sender
    B->>A: MQTT publication via Mqtt
    A->>A: Accept once, update resource and serve wait or inbox
    opt Granted live topic and available budget
        A->>S: Offer serialized observation
        S-->>H: notifications/claude/channel
    end
    opt Separately approved reply
        H->>S: tools/call mqtt_publish
        S->>A: Validated tool request
        A->>B: Authorized publication
    end
```

Run `ctest --test-dir "$suite" -R '^mqttmcp_claude_channels$' --output-on-failure` for the verified protocol equivalent with a real isolated broker, independent MQTT peer and controlled session recovery. The test verifies both directions, including binary data, a stale writer and a fixed reply. It does not authenticate Claude or run inference.

### Other event mechanisms

| Surface checked on 2026-12-13 | Deployment and host participation | MQTTMCP decision |
| --- | --- | --- |
| [Standard subscriptions](https://modelcontextprotocol.io/specification/2026-07-28/basic/patterns/subscriptions) | Legacy resource subscription or modern request-bound listen on stdio or HTTP. The caller owns the stream, cancellation and reread. | Existing latest-value policy. Intermediate publications can be superseded. No standard idle turn. |
| [MCP Events SEP-3415](https://github.com/modelcontextprotocol/ext-events/blob/main/docs/design-sketch-proposal.md) and [reference server](https://github.com/modelcontextprotocol/servers/blob/main/src/everything/docs/features.md) | Beta event discovery, cursor polling or request-scoped streaming with activation, heartbeats, cancellation and replay semantics. Webhooks have a different lifetime. | SNode.C extension declarations and exact notification names alone do not add event RPC handlers or cursor history. Neither priority harness uses this stream for ordinary configured servers. Defer a generic extension until a concrete consumer and replay policy exist. |
| [OpenAI MCP Events](https://developers.openai.com/plugins/build/mcp-events) | Work chats on web, desktop Work with Cloud selected, and dots. Streamable HTTP initialization or MCP 2026-07-28 HTTP, plugin and workspace policy, user-selected monitoring. Webhooks only. | Requires authenticated persistent `events/list`, `events/subscribe` and `events/unsubscribe` support, verified HTTPS callbacks, signing, expiry and delivery recovery. Separate scope. No webhook service or Codex activation implied. |
| [Gemini CLI](https://geminicli.com/docs/tools/mcp-server/) | Local stdio or remote MCP. Resource references read content when the user submits a message. | Existing tools and resources fit. No independent session activation established. |
| [VS Code Copilot](https://code.visualstudio.com/docs/agent-customization/mcp-servers) | User-trusted configured servers and plugin tools. The agent host controls tool calls. | Existing tools fit. No supported MQTT-driven idle activation established. |
| [OpenCode MCP](https://opencode.ai/docs/mcp-servers/) and [session API](https://opencode.ai/docs/server/) | Local stdio or Streamable HTTP tools. Prompt submission belongs to a separate host API. | No direct session control from MQTTMCP. A host could own a wait. No extra server contract established. |

The additional harness rows reflect documentation review only. No account, plugin or production callback endpoint was configured for these surfaces.

## Ownership and message flow

```mermaid
flowchart LR
    Broker <--> MQTT["SNode.C MQTT client via IPv4 TCP or TLS"]
    MQTT <--> App["MqttMcp · one consumer"]
    App <--> Registry["SNode.C MCP Server"]
    Registry <--> Stdio["stdio"]
    Registry <--> Router["Streamable HTTP router"]
    Router <--> Web["HTTP or HTTPS"]
```

`main` constructs the registry, application and named endpoints around one SNode.C loop. The configuration tree owns `ConfigSession` and `ConfigMcp`. The MQTT socket context owns each `Mqtt` made by `SocketContextFactory`. `MqttMcp` borrows that client only between accepted CONNACK and disconnect. It owns filter intent, correlation entries, replies, wait deadlines, copied publications and snapshots. The registry owns tool and resource handlers. Only one MCP transport runs.

```mermaid
sequenceDiagram
    participant C as MCP client
    participant S as MCP Server
    participant A as MqttMcp
    participant M as Mqtt
    participant B as Broker
    C->>S: tools/call mqtt_wait
    S->>A: ToolCall and ToolReply
    A->>A: Check inbox, register cancellation and deadline
    B->>M: PUBLISH
    M->>A: Borrowed callback
    A->>A: Match interest and own data
    opt Mapped topic
        A->>S: resourceUpdated(uri)
    end
    A->>S: Complete first eligible reply
    alt Accepted
        S-->>C: Publication
    else Rejected or Inactive
        A->>A: Try next waiter or buffer
    end
```

```mermaid
sequenceDiagram
    participant C as MCP client
    participant S as MCP Server
    participant A as MqttMcp
    participant M as Mqtt
    participant B as Broker
    C->>S: tools/call mqtt_publish
    S->>A: Validated arguments
    A->>M: Authorized sendPublish
    M->>B: PUBLISH
    M-->>A: Submission
    alt QoS 0
        A-->>S: submitted
    else QoS 1 or 2
        A->>A: Associate reply with returned packet ID
        B-->>M: PUBACK or QoS 2 exchange ending in PUBCOMP
        M-->>A: Terminal acknowledgement
        A-->>S: acknowledged
    end
    S-->>C: Tool result
```
