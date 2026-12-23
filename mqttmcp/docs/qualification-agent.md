# MQTTMCP revision 4 qualification

Local checks on 23 December 2026 used GCC 16.2.0, C++20, Ninja and Codex 0.162.1 with private loopback profiles. The implementation revisions are MQTTSuite `7799daa`, AISuite `1d19433` and CodexUI `34d52a2`. The accompanying qualification changes add test assertions and this record. No release was published.

## Scope and dependencies

The baseline checkouts were MQTTSuite `a5857bb`, AISuite `1d200ac` and CodexUI `16032c2`. The original MQTTMCP tests passed 9/9 and the original controller, frontend SDK and observation tests passed 3/3. Baseline checks used the installed SNode.C 7.0.3. We made no change to SNode.C.

**Agent broker requirement.** With the SNode.C broker, use the first release containing `bf8e22e48` (merged in `ff3b033ac`) or later. It delivers one copy per matching client. SNode.C 7.0.3 and earlier deliver duplicates for overlapping subscriptions. MQTT 3.1.1 §3.3.5 permits extra copies for overlapping subscriptions. MQTTMCP keeps the wire subscriptions and processes every copy because it cannot distinguish copies from separate events. On other brokers duplicate delivery is accepted and one publication can start two agent turns. Avoid overlapping ordinary interest with commissions to prevent this.

The integrated overlap test uses `broker-stage/lib/snode.c/iot/mqtt/libsnodec-mqtt-server.so.7.0.3` built from `ff3b033ac` (SHA-256 `05bf4df7bf3bd2d565d41f0c17e4e9737b0a4a17cc01965379f00de428ddfc68`). Check the resolved path with `ldd "$m/mqttbroker/mqttbroker"` after setting the library path below. The filename alone cannot distinguish the fixed component from the older installed library which produced an extra callback.

The installed AISuite 4 SDK supplies a generic push scheduler and the unattended controller. The standalone executable and controller baseline provided transitional comparison. No intermediate pull adapter was shipped or maintained after migration. The old controller reception options and supervisor are gone. CodexUI was rebuilt with the changed by-value bridge layout. [The operator guide](../../docs/guides/mqttmcp-aisuite.md) covers installation, migration, grants, the agent credential, readiness and failure handling.

### Integrated agent settings

All `agent-*` bridge clients start disabled. With zero enabled, MQTTMCP runs standalone and rejects agent settings. Enable exactly one, for example `agent-unix --disabled=false remote --sun-path /private/bridge.sock`. Multiple enabled clients are invalid. Use HTTP(S) with distinct ordinary and agent credentials. WebSocket instances take `--websocket-path`. Socket retry and reconnect belong to the instance. Only private stdio respawn uses `--agent-respawn-limit`.

In the `mcp` section use `--agent-token-file`, `--agent-conversation`, `--agent-workspace`, `--agent-instructions-file`, `--agent-policy`, `--agent-capacity`, `--agent-interval-ms`, `--agent-max-age-ms`, `--agent-max-bytes` and `--agent-ready-fd` as described in the [native configuration guide](../../docs/guides/mqttmcp-aisuite.md#native-configuration). Repeat `--agent-allow-subscribe FILTER` for grants and `--agent-commission FILTER SOURCE_ID NAMESPACE NAME QOS RETAINED RAW_BYTES DOCUMENT_BYTES` for configured inputs. Use eight separate tokens per commission. The same settings work in SNode.C configuration files.

`--mqtt-wait-for-inference-ms` affects initial startup only. Zero connects immediately. A positive value waits up to that many milliseconds (default 30000), then connects with inference suspended. Minus one waits until ready and treats a permanent failure as fatal.

## Build and verification record

The working root was `/home/voc/projects/snodec`. The following commands show the configurations used with private stages. The MQTT server component was built from the unmodified checkout. For subsequent local checks the same component is staged under the enabled build. Set the library path for the test process only.

```sh
root="$PWD/build/codex"
a="$root/AISuite/agent-v4"
o="$root/mqttsuite/standalone-v4"
m="$root/mqttsuite/agent-v4"
u="$root/CodexUI/agent-v4"
b=/tmp/codex/build/snode.c/agent-v4
cmake -S snode.c -B "$b" -G Ninja -DSNODEC_BUILD_APPS=OFF -DCMAKE_CXX_FLAGS="-g0 -O0"
cmake --build "$b" --target mqtt-server -j12
cmake --install "$b" --component mqtt-server --prefix "$m/broker-stage"
export LD_LIBRARY_PATH="$m/broker-stage/lib/snode.c/iot/mqtt"
cmake -S AISuite -B "$a" -G Ninja -DAISUITE_BUILD_CODEX_TESTS=ON -DCMAKE_INSTALL_PREFIX="$a/sdk" -DCMAKE_CXX_FLAGS="-O0 -g0"
cmake --build "$a" -j9
cmake --install "$a"
cmake -S AISuite/tests/consumer -B "$a/consumer" -G Ninja -DCMAKE_PREFIX_PATH="$a/sdk"
cmake --build "$a/consumer" -j3
ctest --test-dir "$a/consumer" --output-on-failure
ctest --test-dir "$a" -j6 --output-on-failure -R 'Controller|FrontendSdk|Observation|ClientRuntime|ResponsesAdapter|AnthropicProtocol|BridgeStdio|BridgeRouting'
cmake -S mqttsuite -B "$o" -G Ninja -DBUILD_TESTING=ON -DMQTTMCP_AGENT=OFF -DCMAKE_CXX_FLAGS="-O0 -g0"
cmake -S mqttsuite -B "$m" -G Ninja -DBUILD_TESTING=ON -DMQTTMCP_AGENT=ON -DCMAKE_CXX_FLAGS="-O0 -g0" -DCMAKE_PREFIX_PATH="$a/sdk" -DAISuite_DIR="$a/sdk/lib/cmake/AISuite" -DMQTTMCP_TEST_BRIDGE="$a/sdk/bin/codex-bridge" -DMQTTMCP_TEST_CODEX="$(command -v codex)"
for out in "$o" "$m"
do
    cmake --build "$out" --target mqttbroker mqttmcp -j4
    cmake --install "$out" --component mcp --prefix "$out/install"
    ctest --test-dir "$out" -R mqttmcp -j4 --output-on-failure
done
python3 -B mqttsuite/tests/mqttmcp_bootstrap.py
python3 -B mqttsuite/tests/mqttmcp_aisuite.py "$o/mqttbroker/mqttbroker" "$o/install/bin/mqttmcp" "$a/sdk/bin/codex-bridge" "$(command -v codex)"
cmake -S CodexUI -B "$u" -G Ninja -DCMAKE_PREFIX_PATH="$a/sdk" -DAISuite_DIR="$a/sdk/lib/cmake/AISuite" -DCODEXUI_INSTALL_WEB=OFF -DBUILD_TESTING=ON -DCMAKE_CXX_FLAGS="-O0 -g0"
cmake --build "$u" -j6
PATH="$a/sdk/bin:$PATH" QT_QPA_PLATFORM=offscreen xvfb-run -a ctest --test-dir "$u" -j14 --output-on-failure -R 'codexmanager$|codexmanager-web|codexui-(client-runtime-dispatch|protocol-bindings|stdio-|shell-integration)'
```

Tests ran in private temporary directories with umask 0002. The sanitizer and downstream tests used isolated home and XDG directories. The two GCC AddressSanitizer builds used `-g0 -O0 -fsanitize=address -fno-omit-frame-pointer`, a separate AISuite stage and MQTTMCP Debug with `-DCMAKE_CXX_FLAGS_DEBUG=-g0`. They instrument the changed applications and SDK. System dependencies and the external Codex binary were outside that instrumentation.

| Check | Result |
|---|---|
| AISuite focused native CTest and installed CMake consumer | 8/8 and 1/1 |
| AISuite full GCC AddressSanitizer CTest | 37/37, including app-server transports |
| Standalone MQTTMCP native | 9/9, with no AISuite references in the target compilation or link commands |
| Agent-enabled MQTTMCP native and GCC AddressSanitizer | 12/12 in each configuration, including runtime-off operation |
| Bootstrap, staged ordinary interoperability and installed agent | 3/3 bootstrap, ordinary host path passed, Unix and WSS agent paths passed |
| CodexUI selected Xvfb native and Manager checks | 12/12 |
| Final additional role, retained resubscription, reconnect and model assertions | Targeted runs passed on native and AddressSanitizer builds |
| Format checks | Scoped clang-format and cmake-format checks passed. The canonical AISuite .clang-tidy copy has an extra blank line at EOF reported by git diff --check. |

A Clang sanitizer build stopped on existing weak-vtable diagnostics promoted to errors. GCC’s optimized sanitizer build of MQTTMCP encountered an existing standard-library diagnostic. The successful GCC configurations retained warnings as errors. No hosted CI job, distro package build, OpenWrt build, authenticated external inference, full CodexUI visual matrix or production endpoint was exercised.

## Acceptance evidence

`Pass` describes the observed scenarios. The broker tests use local MQTTBroker or a controlled MQTT wire peer where the test must withhold or reject an acknowledgement. The model tests use a real bridge and app-server with scripted local Responses and Anthropic endpoints. The wire and model fixtures are [distribution](../../tests/mqttmcp_agent.py), [ordinary MCP](../../tests/mqttmcp_test.py), [controllers](../../tests/mqttmcp_controllers.py) and [procedure handover](../../tests/mqttmcp_specialization.py).

| Gate | Result | Observation |
|---|---|---|
| T1 | Pass | A single shared input produced one external document and one ordinary message with identical publication data. The ordinary-only, agent-only and broad ordinary filter cases were also exercised. |
| T2 | Pass | An accepted wait consumed once. A long request ID forced result substitution and the item remained available. Both paths offered once. |
| T3 | Pass | Six arrivals behind a running turn displaced five pending items and independently dropped five ordinary messages in a one-entry inbox. |
| T4 | Pass | Twenty binary publications at each of capacities 0, 1 and 4 matched the agent-off ordinary sequence and bytes after removing receive time. |
| T5 | Pass | Raw limits, JSON escaping, binary expansion, long topics, MCP output budget and retained latest values were checked independently. |
| T6 | Pass | Wait cancellation and source removal in both orders during a delayed read discarded the old reservation. Immediate re-creation used a fresh identity. |
| T7 | Pass | A scripted bridge exit, provider replacement and controller transfer preserved MQTT and ordinary calls. A separate private-child exit probe confirmed automatic restart, startup mode −1, one readiness signal and no replay. |
| T8 | Pass with scope limit | Withheld, late, lower and negative SUBACK, a lost UNSUBACK, retained and fresh sessions, and process restart were exercised. An immediate local rejection of the initial SUBSCRIBE was inspected in code without a separate fault injection. |
| T9 | Pass | Distinct tokens, duplicate or incomplete settings, denied waits and peeks, list, templates, reads, legacy subscriptions and modern resource filters were tested. The agent got no modern update. Stdio ran separately. |
| T10 | Pass | Both owner orders, QoS increases and decreases, rejected upgrades preserving ordinary coverage, removal during pending subscribe and dynamic restart were checked. |
| T11 | Pass | Concrete filter pairs covered root dollar exclusion, empty levels, suffix wildcards, conflicts, exact membership and named startup diagnostics. |
| T12 | Pass with scope limit | The C++ test ran 90,000 randomized display transitions and 1,000 randomized preflight and turn cases. It checked the two SDK identities. Recipient accounting used deterministic integration cases. The original independent Python reference model was not rerun. |
| T13 | Pass | Both retained policies were checked on initial subscribe and a QoS resubscription. Pre-SUBACK delivery, including a retained skip, left ordinary processing intact. |
| T14 | Pass | Injected monotonic instants, extreme wall timestamps, spacing boundaries, busy queues, expiry on a delayed read and displacement were checked. |
| T15 | Pass | Both compile modes, enabled binary with runtime mode off and on, private component installs and downstream CMake consumption passed. |
| T16 | Pass | Both model paths received separate labels and exact documents. The procedure stayed in the developer or system input. A permitted Responses tool call reached an independent subscriber. An approval request was refused without output. |
| T17 | Pass | Stack sentinels, burst coalescing, immediate refusal, typed and raw interruption, rebind, disable, destruction and shutdown were exercised. |

## Boundaries of this result

The direct SDK input path replaces the old consuming pull loop and launcher. MQTTMCP owns the additional commissioning, credential, persistence and QoS logic. AISuite owns the bounded queue and authority transitions. One binding shares the default single pending slot across all sources. A burst can displace an infrequent source. The direct output-intersection check cannot detect an external remapping. The agent reports tool reachability as unknown. Retained commissions use synchronous atomic replacement. Stale temporary files are ignored and removed. An error before rename preserves the previous intent. After rename a directory sync failure leaves durability uncertain until a subsequent successful write. The tests cover interrupted replacement, partial writes, failed creation and removal, malformed files, revalidation and restart. Availability still depends on the bridge, provider and operator-granted tool permissions.

The evidence qualifies the exercised local configurations. No end-to-end speedup, live model decision quality, power-loss durability or general release certification is claimed.
