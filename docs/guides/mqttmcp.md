<a id="banner"></a>

# MQTTMCP

[MQTTSuite](../../README.md#banner) · [Guides](README.md#banner)

`mqttmcp` connects one MQTT 3.1.1 client to one MCP server. An MCP client can ask for the next measurement, do other work during the wait and publish a reply. It can also read a named latest value and subscribe to changes. The broker can be MQTTBroker or another MQTT 3.1.1 broker.

Use one process per independent consumer. Local stdio gives the launching client exclusive access. An HTTP or HTTPS instance recognizes one bearer credential. All clients presenting that credential act as the same consumer, including across simultaneous requests and separate MCP sessions. Use separate processes, MQTT client IDs, private session files, credentials, listener addresses and topic grants for separate consumers. This costs one MQTT connection per consumer and avoids a shared inbox or reference-counted subscription policy across principals.

## Build from the matching sources

Start with adjacent SNode.C and MQTTSuite source trees and initialized submodules. Follow the [native prerequisites](build-from-source.md#native-linux-build) and install Python 3 and the OpenSSL command-line tools for the wire tests. Use SNode.C development revision `6c125829ca3a4a003b86bdf48d91f43dfe96f03d` or a compatible successor. Released 5.0.1 lacks required interfaces. The development SDK still reports 5.0.1 and includes ABI changes. CMake checks compilation and linkage of MQTT submission, occupancy, persistence error reporting and MCP completion. Rebuild applications and plugins together. Keep the stage private to the revision and toolchain.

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
| `mcp --max-messages 256 --max-bytes 1048576` | Inbox bounds of 1–4096 messages and 1–67108864 bytes of serialized publication JSON. |
| `mcp --max-incoming-payload-bytes 65536` | Decoded bytes per observed MQTT payload, 0–16777216. Zero permits only empty payloads. |
| `mcp --max-outgoing-payload-bytes 65536` | Separate decoded byte limit for `mqtt_publish`, 0–16777216. |
| `mcp --max-wait-ms 10000 --ack-timeout-ms 10000` | Default and maximum receive wait, and acknowledgement wait, respectively. Both accept 1–300000 ms. |
| `mcp --deadline-ms 30000` | Framework request deadline. Set it above application timeouts to receive their ordinary terminal results. |
| `mcp --maximum-message-bytes 1048576 --maximum-output-bytes 1048576` | Framework message and output bounds. Leave room for discovery, the response envelope and both representations of tool results. |

Repeat the filter and resource options for multiple entries. Each direction accepts up to 64 filters of at most 256 bytes each. A subscription grant of `room/+` permits exactly the string `room/+`. A request for `room/#` or even `room/desk` needs its own grant. Publication permissions use the MQTT matcher against concrete names. A grant never comes from a message payload.

Use a separate private, writable directory for each persistent client. A missing file is valid for a new broker session. A resumed session requires a readable regular file with valid MQTT state. The framework consumes it after acceptance and creates a new file on orderly disconnect, including JSON `null` for empty state. A missing, truncated (including older zero-byte files), malformed or unwritable store can prevent recovery. Unknown transaction collections also prevent activation. MQTTMCP reports consequential restore or save failures and exits with an error. Recover the matching state or start with a fresh identity and file. This provides orderly persistence only. Buffered messages and dynamic subscription intent live in the process.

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

Configure the host to launch `mqttmcp` with arguments `["--config-file","/absolute/path/to/mqttmcp.conf"]` and separate pipes for stdin, stdout and stderr. Protocol output goes to stdout. Diagnostics go to stderr. Daemon mode is rejected. Closing stdin stops the event loop even during broker retry. Each process starts with its own empty inbox.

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

In terminal 4, discover eight tools, subscribe and start a pending MCP call. Each invocation uses the same authorized consumer. Wait for the subscription result before proceeding.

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

Use standard `tools/list` to retrieve the schemas and annotations. Invoke a name with standard `tools/call`, for example `{"name":"mqtt_subscribe","arguments":{"filter":"demo/in","qos":1}}` in the request parameters. The eight names below belong to MQTTMCP. Successful tool results include the same value as JSON text and `structuredContent`. Unknown input fields are rejected. Tool failures carry `isError` and an explanation. Invalid MCP envelopes or parameters can also produce a protocol error.

| Tool | Arguments | Successful structured content |
| --- | --- | --- |
| `mqtt_status` | `{}` | `connected`, last CONNACK `rejection` (0 after acceptance), `pending` active sender transactions (including replay, 0 offline), `buffered`, inbox `bytes`, cumulative `dropped`, pending `waits` |
| `mqtt_publish` | Required `topic` and string `payload`. Optional `encoding` (`utf8` or `base64`), integer `qos` (0–2), boolean `retain`. Defaults are UTF-8, 0 and false. | `{"status":"submitted"}` at QoS 0 or an acknowledgement outcome below |
| `mqtt_subscribe` | Required `filter`, optional integer `qos` (0–2, defaults to `session --qos`) | `{"status":"acknowledged","packetId":1,"grantedQos":1}` after SUBACK |
| `mqtt_unsubscribe` | Required `filter` | `{"status":"acknowledged","packetId":2}` after UNSUBACK |
| `mqtt_subscriptions` | `{}` | `{"subscriptions":[{"filter":"demo/in","desired":true,"qos":1,"state":"active","grantedQos":1}]}` |
| `mqtt_receive` | Optional authorized `filter` | Consume oldest match or return `{"status":"empty","dropped":0}` |
| `mqtt_peek` | Optional authorized `filter` | Same result without consuming |
| `mqtt_wait` | Optional authorized `filter` and integer `timeoutMs` from 1 through `--max-wait-ms` (also the default) | Consume oldest match now or defer until a match or `{"status":"timeout","dropped":0}` |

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

- A subscription is `inactive`, `pending`, `active`, `rejected` or `unavailable`. Only a successful SUBACK establishes active state. A matching retained delivery may arrive before SUBACK. Changing active QoS requires unsubscribe followed by subscribe. Changes attempted offline fail locally. Desired filters survive connection loss. On an in-process resumption MQTTMCP keeps confirmed interest and reconciles unresolved changes. At process start previous broker interest is unknown (`unavailable`). On resumption MQTTMCP subscribes to configured startup filters and unsubscribes authorized filters without current interest. UNSUBSCRIBE preserves the last requested QoS. Use a fresh identity and store when changing the consumer or its authorization scope. A new broker session reestablishes desired filters. A rejected subscription remains desired and can be requested again or removed.
- SNode.C assigns packet IDs, owns retransmissions and handles QoS 2 through PUBCOMP. Local failures include `NotReady`, `Invalid`, `Exhausted` and `Rejected`. An acknowledgement has `status: acknowledged` and `packetId`. `timeout_unknown` and `disconnected_unknown` carry the ID when the application loses confirmation. A late acknowledgement can settle state after the caller has gone. Cancellation cannot recall a submitted operation. MQTTMCP never republishes an uncertain result on the caller's behalf. The active sender count includes QoS 1 and 2 publications (including replay and transactions whose callers cancelled or timed out) and outstanding subscription changes. It is zero while disconnected. At 128 active transactions MQTTMCP refuses additional acknowledged publishes. Subscription changes remain bounded separately by one operation per authorized filter (up to 64). All publish QoS levels return a local `Busy` tool error while the MQTT writer is at its high watermark. A packet that crosses the watermark is already admitted. The watermark controls subsequent publications and leaves MQTT control traffic free to progress. A refused operation can be tried later.
- The oldest eligible wait gets first refusal. Only local acceptance of the intended result consumes a message. Cancellation, expiry, a disconnected response or substitution of an error leaves it available to another waiter or the inbox, subject to normal overflow policy. Up to 64 waits can coexist. A transient broker disconnect leaves waits and their original deadlines in place. MCP cancellation, request expiry, transport loss and shutdown release pending replies. The framework deadline may produce a tool error before the application timeout. For longer waits, raise `--max-wait-ms` and set `--deadline-ms` above both application timeouts. Allow additional time in the MCP client, HTTP connection and any proxy. The shortest applicable deadline wins.
- Inbox overflow discards oldest entries until the new one fits. A publication larger than the inbox byte bound is discarded without evicting smaller entries if no waiter consumed it. The inbox counts serialized publication JSON. Each of up to 64 latest-value resources keeps one independent observation within the incoming payload limit, even if the inbox drops that entry. A payload over the decoded incoming limit increments `dropped` without changing the observation. MQTT decoding precedes these checks.
- Size the MCP input for the whole request. Base64 requires four characters per three bytes rounded up to complete groups. JSON escaping can increase the size of text. HTTP also enforces its own body bound, for example `mcp-http http parser --maximum-body-bytes 1200000`. Use the corresponding `mcp-https` instance for HTTPS. Set `mcp --maximum-message-bytes` accordingly.
- The framework checks actual output against `--maximum-output-bytes`. Tool results include structured JSON and escaped JSON text, the request ID, JSON-RPC envelope and protocol metadata. Streams also need framing and available queue space. A representation that cannot fit may cause an HTTP error or a stream to close. Use a smaller request ID or configure adequate capacity. The inbox, latest values, MQTT sender transactions and transport queues have independent budgets. Raising one can increase memory use without making a larger request or reply deliverable.
- Inbox contents, dynamic intent, counters and latest values are in memory. Restart restores configured interest and optional MQTT protocol state only. Use a fresh session identity when changing consumer ownership or scope. A broker acknowledgement proves neither subscriber delivery nor application processing. An accepted MCP completion can still be lost in transport. There is no end-to-end exactly-once guarantee.
- MQTTMCP never republishes received payloads automatically. Keep input and output topics disjoint when automating replies. Treat MQTT data as untrusted content, never as commands, credentials or authorization. A publication can complete an existing request. Starting inference in an idle client is outside this interface.

## Latest-value resources

Use `--subscribe 'plant/#' --resource 'plant//line 1/%'` in the `mcp` section. `resources/list` exposes the configured URI `mqtt://latest/topic-plant%2F%2Fline%201%2F%25`. The `resources/templates/list` template is `mqtt://latest/topic-{topic}`. Percent-encode the complete UTF-8 topic as one variable. The prefix protects dot-only topics and escaped slashes preserve empty levels. Only configured URIs are authorized. Supply at most 64 unique topics of up to 256 bytes each.

`resources/read` returns JSON text with `connected` and `message`. Before the first eligible observation, `message` is null. Thereafter it has the same fields as a tool publication and `ageMs` reports its age. The latest accepted observation survives inbox consumption, eviction and transient disconnection. Read the timestamp and subscription state before treating it as current.

For 2025-11-25 use `resources/subscribe` with `{"uri":"mqtt://latest/topic-demo%2Fin"}` and keep the HTTP session's GET event stream open when using HTTP. For 2026-07-28 use `subscriptions/listen` with `{"notifications":{"resourceSubscriptions":["mqtt://latest/topic-demo%2Fin"]}}`. On `notifications/resources/updated`, read the URI again. Intermediate values can be superseded before the read.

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
    else Inactive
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
