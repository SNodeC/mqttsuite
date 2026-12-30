<!-- snodec:begin page-header -->
<a id="banner"></a><a id="page-overview"></a>
<p><picture><source media="(max-width: 640px)" srcset="../../../docs/media/nav/banner-mqttmcp-compact.svg"><img src="../../../docs/media/nav/banner-mqttmcp.svg" alt="MQTTSuite — MQTTMCP" width="100%"></picture></p>
<p><a href="../README.md#banner" title="Up to Guides"><picture><source media="(prefers-color-scheme: dark)" srcset="../../../docs/media/nav/up-guides-dark.svg"><img src="../../../docs/media/nav/up-guides-light.svg" alt="Up to Guides" title="Up to Guides" width="160" height="28"></picture></a><a href="https://github.com/VolkerChristian#banner" title="Volker Christian account"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../../docs/media/nav/account-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../../docs/media/nav/account-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../../docs/media/nav/account-dark.svg"><img align="right" src="../../../docs/media/nav/account-light.svg" alt="Volker Christian account" title="Volker Christian account"></picture></a><a href="https://github.com/SNodeC#banner" title="SNode.C organization"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../../docs/media/nav/organization-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../../docs/media/nav/organization-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../../docs/media/nav/organization-dark.svg"><img align="right" src="../../../docs/media/nav/organization-light.svg" alt="SNode.C organization" title="SNode.C organization"></picture></a><a href="../../../README.md#banner" title="MQTTSuite repository"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../../docs/media/nav/repository-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../../docs/media/nav/repository-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../../docs/media/nav/repository-dark.svg"><img align="right" src="../../../docs/media/nav/repository-light.svg" alt="MQTTSuite repository" title="MQTTSuite repository"></picture></a><br clear="all"></p>
<!-- snodec:end page-header -->

# MQTTMCP agent configuration reference

[MQTTMCP guides](../README.md) · [Tool reference](tools.md) · [Deployment profiles](../deployment.md)

For a working example, open [the greenhouse agent template](../operator-guide.md#decide-which-message-can-start-a-turn) and compare it with [the bound agent file](../operator-guide.md#inspect-the-file-the-agent-actually-reads). Follow [the observation path](../system-guide.md#where-a-measurement-becomes-an-observation) to see why a received MQTT message can be skipped.

One `mqttmcp` process owns the MQTT session and the MCP endpoint. In the example below, HTTP(S) uses `--token-file` for ordinary tools and `--agent-token-file` for the agent, with distinct credentials. For private MCP stdio the app-server launches MQTTMCP with `--agent-config` and no token files. See [Bootstrap](../bootstrap/MQTTMCP-bootstrap.md#start-01-1) for the complete stdio launch. In either case, the agent’s connection to the bridge is a separate choice.

Incoming broker publications go directly to the configured observation binding. A separate ordinary interest can receive the same publication through a wait, the inbox and a latest-value resource. Only an authorized MCP call can publish an action. No agent reception requires discovery, an MCP call or an inbox entry.

## Build and stage

Use the [source installation procedure](../../../docs/guides/build-from-source.md#native-linux-build) with AISuite 4 and `agent=ON`. The optional integration tests need explicit executable paths. In the build shell, enable them only for a dedicated test installation with the intended Codex executable and an isolated profile.

```bash
cmake -S "$workspace/mqttsuite" -B "$suite" \
    -DBUILD_PACKAGING_TESTS=ON -DBUILD_DEVELOPMENT_TESTS=ON -DMQTTMCP_AGENT=ON \
    -DCONFIG_MQTTSUITE_BROKER_TCP_IPV4=ON \
    -DMQTTMCP_TEST_BRIDGE="$prefix/bin/codex-bridge" \
    -DMQTTMCP_TEST_CODEX="$(command -v codex)"
cmake --build "$suite" --parallel 4
ctest --test-dir "$suite" -N -R mqttmcp
```

Use the [qualification checklist](../qualification-agent.md) to select fixtures. MQTTBroker combines overlapping matches for one client. MQTTMCP treats each callback as an independent event. Equal payloads on the same topic are valid separate events.

`MQTTMCP_AGENT` defaults to `OFF`. The standalone build skips AISuite discovery, headers, sources and linkage. When enabled it links `AISuite::OpenAICodex` privately. WebSocket support follows the installed SDK. Omit both agent options at runtime for ordinary service. Standalone stdio still supports Claude Channels. The optional loopback tests use a private Codex home, real local executables and synthetic model replies. The full model matrix requires the WebSocket and model provider features of AISuite and Codex 0.162.1 compatible protocol behavior.

## Prepare a profile

Use a private profile directory outside an empty, dedicated workspace. Keep the two bearer files, model credentials and provider state inaccessible to untrusted workspace processes. Use a fresh MQTT client ID. This example assumes a local broker on port 18883, a configured Codex provider, and an owned private runtime directory. Open Bash in a new private `mqtt-work` directory. The following commands create separate directories for the profile, socket and workspace.

```sh
umask 077
profile="$PWD/greenhouse-profile"
mkdir -m 700 "$profile" "$profile/codex" "$profile/run" "$PWD/greenhouse-work"
openssl rand -hex 32 > "$profile/ordinary.token"
openssl rand -hex 32 > "$profile/agent.token"
export CODEX_HOME="$profile/codex"
export GREENHOUSE_MCP_TOKEN="$(cat "$profile/agent.token")"
```

Use a separate terminal at the repository root to start the [private broker](../../../mqttbroker/docs/examples/private.conf) with `mqttbroker --config-file mqttbroker/docs/examples/private.conf`. Use an isolated host and check that 18883 and 3337 are free first. Return to the preparation shell. Check that `printf '%s\n' "$CODEX_HOME"` points inside the newly created profile. For an authorised provider exercise, set `cli_auth_credentials_store = "file"` at the top of the new TOML file before any section heading. After saving, run `codex login --device-auth` with a dedicated test account and verify `codex login status` in that shell. Protect the directory. Creating a conversation contacts the provider and a turn can incur charges.

For this HTTP example, register only the existing endpoint in the Codex profile. Supply the agent credential only to the app-server environment. Stdio MCP registration launches a second server with an independent MQTT connection. Restrict other tools and the workspace separately. Here the unattended bridge has no interactive approver and refuses requests. With shared control an interactive owner can receive prompts raised by the agent. A source label identifies a configured input. It cannot authenticate the sender. Treat every payload as untrusted. By default a turn can fail to publish while its input has been delivered successfully.

In the same preparation shell, save the following as `$CODEX_HOME/config.toml` in the new dedicated profile. Keep this shell for the bridge so it inherits both exported variables. Leave the token out of the file.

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

Save the following as `$profile/template.json`. Start with `display`, which sends the document to the local information log. Protect that log. With `context` the document is inserted without starting a turn. With `turn` the model receives an external output with the selected namespace and name, empty input and no call ID. Treat payloads as untrusted. Keep standing instructions in a separate file.

```json
{
    "allowSubscribe": [
        "test/in",
        "test/pump"
    ],
    "capacity": 1,
    "commissions": [
        {
            "documentBytes": 8192,
            "filter": "test/in",
            "name": "greenhouse",
            "namespace": "mqttmcp",
            "qos": 1,
            "rawBytes": 4096,
            "retained": false,
            "source": 7
        }
    ],
    "conversation": "new",
    "intervalMs": 1000,
    "maxAgeMs": 60000,
    "maxBytes": 8192,
    "policy": "display",
    "transport": "unix",
    "workspace": "greenhouse-work"
}
```

The agent requires the full name of an existing workspace. Turn the template into the file it will read. The shell supplies the current location, so the file refers to the same directory in both terminals.

```bash
jq -S --indent 4 --arg root "$PWD" \
    '.workspace = ($root + "/" + .workspace)' \
    "$profile/template.json" > "$profile/agent.json"
```

## Start and verify

Run MQTTMCP in a second terminal and the listening bridge in the original preparation shell. This bridge uses exclusive control. Use the same socket path. Start both in `mqtt-work` with `profile="$PWD/greenhouse-profile"` and the same PATH. The bridge needs the Codex environment from the profile setup. The first command deliberately requests ordinary interest on the same input so an operator can check both paths.

```sh
mqttmcp \
    --config-file "" \
    mcp \
        --transport http \
        --token-file "$profile/ordinary.token" \
        --agent-config "$profile/agent.json" \
        --agent-token-file "$profile/agent.token" \
        --allow-publish test/out \
        --subscribe test/in \
        --resource test/in \
    session \
        --client-id greenhouse-agent \
    in-mqtt \
        remote \
            --host 127.0.0.1 \
            --port 18883 \
    mcp-http \
        local \
            --host 127.0.0.1 \
            --port 3337 \
    agent-unix \
        remote \
            --sun-path "$profile/run/greenhouse.sock"
```

```sh
codex-bridge \
    --config-file "" \
    --daemonize=false \
    codex \
        --app-server-executable codex \
        --app-server-transport stdio \
    codex-bridge \
        local \
            --sun-path "$profile/run/greenhouse.sock"
```

With the ordinary credential call `mqtt_status`. Check `mcpReady`, `connected`, `agent.controller`, `agent.providerReady` and `agent.bindingReady` independently. Use `mqtt_subscriptions` with each credential to check confirmed coverage. `agent.toolReachability` remains `unknown` until a separate application check is implemented. An optional `readyFd` of 3 or higher receives `ready` followed by a newline once the binding is ready. This signal does not assert broker coverage.

Open an ordinary `mqtt_wait` with these arguments.

```json
{
    "filter": "test/in",
    "timeoutMs": 10000
}
```

Send `hihi` once to `test/in`. Expect one ordinary message, an empty inbox and one agent offer. Read `mqtt://latest/topic-test%2Fin` to check the latest value. Stop the bridge and repeat. Ordinary tools continue and agent offers are rejected. Restore the bridge. Confirm the same conversation ID. A provider restart can lose a new display-only thread with no saved history. If the ID is unavailable, inspect the provider profile and the creation record before authorising a replacement. Do not retry a possibly successful creation. Wait for `bindingReady` and active coverage, then record the counters and send one new non-retained marker. With this profile `displayed` increases by one. Look for the marker in the protected information log. Both `started` and `inserted` stay unchanged.

To try `context`, stop the gateway, save the confirmed conversation ID as described below, change only the policy and restart. A fresh marker should increase `inserted` by one and appear in history without a turn. Only with permission to send data and incur provider charges, try `turn` the same way. Expect `started` to advance and check completion separately. For agent-only operation remove `--subscribe` and `--resource`. Ordinary clients then see no history for this filter.

Save the confirmed `agent.conversation` before restarting. Replace `new` with that ID for a persistent thread. Only new creation accepts `instructionsFile`, a nonempty UTF-8 regular file up to 1 MiB. A thread without persisted history may be unavailable to a fresh provider. Reconcile `creationUnresolved` before attempting another creation. The bridge defaults to exclusive control. To share the conversation, set `codex --bridge-shared-control=true` on a trusted bridge and use a matching AISuite SDK. The agent requests its own thread grant. One interactive frontend can claim control independently and answer prompts, including those triggered by automated input. Without an interactive owner the bridge refuses new prompts. `agent.controller` indicates observation authority in both modes. Supervisors should keep MQTTMCP running across bridge outages.

### Transport and startup settings

The first successful HTTP(S) listen or stdio attachment starts the agent once. `startupMs` defaults to 30000 and delays the first MQTT connection until the binding is ready or the deadline passes. Zero connects immediately. Minus one waits indefinitely for readiness and treats permanent initial binding failure as fatal. Positive values extend to 3600000. Once connected, MQTT and MCP survive loss of controller, bridge or provider. Restoring authority checks the same conversation. No ambiguous request is replayed.

| `transport` | Native connection settings |
|---|---|
| `unix` (default) | `agent-unix remote --sun-path PATH` |
| `stdio` | `agent-stdio remote --exec 'codex-bridge --config-file "" --daemonize=false codex --app-server-transport stdio --app-server-executable codex codex-bridge --disabled=true codex-bridge-stdio --disabled=false'` |
| `tcp4`, `tcp6` | `agent-tcp4 remote --host 127.0.0.1 --port PORT` or the IPv6 instance |
| `tls4`, `tls6` | `agent-tls4 remote --host HOST --port PORT tls --ca-cert CA.pem` or the IPv6 instance |
| `ws4`, `ws6`, `wss4`, `wss6` | Corresponding `agent-` instance, with `endpoint` defaulting to `/codex` and TLS settings for WSS |

Use HTTPS with a trusted certificate for remote tools and TLS or WSS for remote bridges. The shared socket clients use SNode.C retry and reconnect with exponential delays and `socket --retry-limit` defaulting to 60 seconds. A private child retries after exit with `maxBackoffSeconds` from 1 to 3600, default 60. The child ends with the parent. The bridge can itself manage a private app-server or connect to a separately managed one.

## Authority and recovery

| Operation | Ordinary subject | Agent subject |
|---|---|---|
| `mqtt_wait`, `mqtt_peek`, resources | Shared ordinary inbox and configured latest values | Denied before reception or resource access |
| `mqtt_subscribe` | Add or update ordinary demand | Create a commission within `allowSubscribe` |
| `mqtt_unsubscribe` | Withdraw ordinary demand while keeping history | Remove an agent-owned commission only |
| `mqtt_status`, `mqtt_subscriptions` | Ordinary inbox statistics and authorized filters | No inbox statistics, agent filters and ownership |
| `mqtt_publish` | Explicit publication grants, size, retain, QoS and writer limits | Same checks |

Each subscription grant is an exact filter. `plant/#` alone does not permit `plant/room`. Each list permits up to 64 filters of at most 256 bytes. Commissions need disjoint filters and distinct unsigned 64-bit source IDs. The maximum value (`18446744073709551615`) is reserved. Names and namespaces each occupy 1 to 256 bytes. For a new conversation, `workspace` must name an existing directory using its full path. The namespace defaults to `mqttmcp`. No commission can intersect a publication grant. Wildcards obey the MQTT root dollar rule, empty levels and the zero-level suffix of `#`. External topic remapping can still create feedback. Ordinary filters may overlap commissions.

The agent supplies a filter and optional QoS. MQTTMCP assigns a source ID and filter-derived label, skips retained messages and applies the binding limits. Removing a source discards unsent work for that source. Configured commissions survive negative SUBACK as rejected and can recover on reconnect. A rejected agent creation is removed and counted. Delayed acknowledgements remain correlated after a caller timeout. Changes during an outstanding operation can return `submitted`. Check the final role view. Effective QoS is the maximum requested by both owners. A change issues another SUBSCRIBE. A lower successful grant is accepted and reported separately. Only the last withdrawal needs UNSUBSCRIBE.

An immediate `Exhausted` result means that the MQTT sender had no free packet identifier. If an agent asked to add a commission, inspect `agent.rejectedCommissions` and the agent inventory. The refused addition must leave no new source or saved intent. A refused wire withdrawal has a different result. Local revocation stands, unsent observations are discarded and the broker can still deliver until reconciliation. An `unavailable` entry without a desired source cannot authorise those deliveries. Check the inventory again after reconnecting.

For persistent intent add `--retain-session --session-store "$profile/greenhouse.session"` in the `session` section. MQTTMCP keeps a 256 KiB mapped JSON file with suffix `.commissions` beside the protocol store. It updates that file on agent changes, validates it before CONNECT and re-establishes the saved commissions on process restart even when the broker retained the session. Preserve both files together with the grants. Updates use asynchronous writeback and have no atomic power-loss guarantee. A malformed store fails startup. When changing authorization scope use a fresh client ID and store. An in-process resume reuses unchanged confirmed coverage, reconciles pending work and reissues current demand if the broker lost the session.

## Limits and accounting

Receipts carry `id`, `topic`, `payload`, `encoding`, `bytes`, `qos`, `retained`, `dup` and `receivedMs`. The agent ID is the local publication sequence. MCP has independent IDs and drops. Eligibility begins at delivery, including before SUBACK. Only confirmed coverage reports active. Agent admission checks retained policy, raw size (0–65536), then compact JSON size (1 through `maxBytes`) including escaping and Base64 expansion. Both limits default to `maxBytes`. MCP size, envelope and resource limits apply independently.

The binding holds one reserved offer plus `capacity` pending documents (0–1024). Zero drops incoming offers while busy. One keeps the newest pending item across sources. A full larger FIFO evicts its oldest pending item. A burst can displace an infrequent source. The document bound is `(capacity + 1) × maxBytes` before metadata and transient encoding. `maxBytes` ranges from 256 to 65536. Context and turn have an additional 8192-byte ceiling. `maxAgeMs` (1000–86400000) uses local monotonic time through the last pre-dispatch check. `intervalMs` (100–3600000) spaces submissions. A running turn blocks the next turn.

At settled status boundaries, check the following cumulative identities.

```text
eligible = consumed + dropped + buffered
matched = ineligible + retainedSkipped + tooLarge + encodingFailed + offered
offered = rejected + displaced + expired + discarded + displayed + inserted
        + started + refused + uncertain + queued + inFlight
started = completed + failed + interrupted + unresolved + running
```

On suspension, rejected counts new offers and discarded counts unsent work already admitted. Uncertain means a lost handoff result. Unresolved means a confirmed turn whose outcome became unknowable. Neither is permission to replay.
