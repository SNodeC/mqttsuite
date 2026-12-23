# MQTTMCP revision 4 qualification

The original revision 4 checks on 23 December 2026 used GCC 16.2.0, C++20, Ninja and Codex 0.162.1 with private loopback profiles. The implementation revisions are MQTTSuite `7799daa`, AISuite `1d19433` and CodexUI `34d52a2`. The accompanying qualification changes add test assertions and this record. No release was published.

## Scope and dependencies

The baseline checkouts were MQTTSuite `a5857bb`, AISuite `1d200ac` and CodexUI `16032c2`. The original MQTTMCP tests passed 9/9 and the original controller, frontend SDK and observation tests passed 3/3. Baseline checks used the installed SNode.C 7.0.3. We made no change to SNode.C.

**Agent broker requirement.** With the SNode.C broker, use the first release containing `bf8e22e48` (merged in `ff3b033ac`) or later. It delivers one copy per matching client. SNode.C 7.0.3 and earlier deliver duplicates for overlapping subscriptions. MQTT 3.1.1 §3.3.5 permits extra copies for overlapping subscriptions. MQTTMCP keeps the wire subscriptions and processes every copy because it cannot distinguish copies from separate events. On other brokers duplicate delivery is accepted and one publication can start two agent turns. Avoid overlapping ordinary interest with commissions to prevent this.

The integrated overlap test uses `broker-stage/lib/snode.c/iot/mqtt/libsnodec-mqtt-server.so.7.0.3` built from `ff3b033ac` (SHA-256 `05bf4df7bf3bd2d565d41f0c17e4e9737b0a4a17cc01965379f00de428ddfc68`). Check the resolved path with `ldd "$m/mqttbroker/mqttbroker"` after setting the library path below. The filename alone cannot distinguish the fixed component from the older installed library which produced an extra callback.

The installed AISuite 4 SDK supplies a generic push scheduler and the unattended controller. The standalone executable and controller baseline provided transitional comparison. No intermediate pull adapter was shipped or maintained after migration. The old controller reception options and supervisor are gone. CodexUI was rebuilt with the changed by-value bridge layout. [The operator guide](../../docs/guides/mqttmcp-aisuite.md) covers installation, migration, grants, the agent credential, readiness and failure handling.

### Integrated agent settings

All `agent-*` bridge clients start disabled. With zero enabled, MQTTMCP runs standalone and rejects agent settings in `mcp`. Settings on disabled instances, including explicitly disabled ones, do not activate the agent. Enable exactly one, for example `agent-unix --disabled=false remote --sun-path /private/bridge.sock`. Multiple enabled clients are invalid. Use HTTP(S) with distinct ordinary and agent credentials. WebSocket instances take `--websocket-path`. Socket retry and reconnect belong to the instance. Only private stdio respawn uses `--agent-respawn-limit`. It caps the delay and sets the minimum child lifetime that resets the delay to one second.

In the `mcp` section use `--agent-token-file`, `--agent-conversation`, `--agent-workspace`, `--agent-instructions-file`, `--agent-policy`, `--agent-capacity`, `--agent-interval-ms`, `--agent-max-age-ms`, `--agent-max-bytes` and `--agent-ready-fd` as described in the [native configuration guide](../../docs/guides/mqttmcp-aisuite.md#native-configuration). Repeat `--agent-allow-subscribe FILTER` for grants and `--agent-commission FILTER SOURCE_ID NAMESPACE NAME QOS RETAINED RAW_BYTES DOCUMENT_BYTES` for configured inputs. Use eight separate tokens per commission. The same settings work in SNode.C configuration files.

`--mqtt-wait-for-inference-ms` affects initial startup only. Zero connects immediately. A positive value waits up to that many milliseconds (default 30000), then connects with inference suspended. Minus one waits until ready and treats a permanent failure as fatal.

## Commission failure and bridge recovery

The [implemented design](design/mqttmcp-agent.md) describes the ordering under test. Creation reserves the SDK label before persistence and activates the registry last. A refused source leaves no saved intent. An error before rename releases the provisional label. Removal persists first. An error syncing the directory after rename keeps the new intent and reports uncertain durability. Each replacement removes stale temporary data even if the previous cleanup failed during this process.

The regression cases in [mqttmcp_agent.py](../../tests/mqttmcp_agent.py) run against local processes. The failure cases use GDB to force one `Observations::addSource` refusal and `strace` to inject filesystem errors. They require Linux tracing permission for the fixture processes, an unstripped executable with the SDK symbol, GDB and strace. No production fault switch is present.

Starting from `3e5a6d4`, the code and tests through `f23013b` were built with GCC 16.2.0. All three builds resolved the staged broker component above. The agent builds consumed the existing installed native AISuite `1d19433` SDK. The AddressSanitizer flags below instrument MQTTSuite only. The command for each build was `ctest --test-dir "$out" -R mqttmcp -j4 --output-on-failure`.

Standalone native passed 9/9. Agent-enabled native and GCC AddressSanitizer each passed 12/12, including 26 distribution cases, 4 controller cases and 3 specialization cases. Each enabled run bound both loopback addresses in the listener test. No sanitizer errors were reported. The checks exercised local filesystem errors and process restarts. They did not simulate power loss.

| Test | Observed behavior |
|---|---|
| Failed creation | SDK refusal, file sync failure and rename failure each returned a tool error. The registry and committed bytes stayed unchanged. An ordinary subscriber received the probe while the agent offered nothing. Restart restored no failed commission. |
| Source rollback and cleanup | A partial write failed. The next creation reused the original source ID. In a separate case a write error followed by a failed cleanup unlink left a temporary file. The next creation removed it and succeeded without restarting. |
| Committed intent | Injecting an error on the directory sync logged the store path and operation. The agent received a turn, restarted with the same source ID and replaced the full snapshot on the next change. The normal restart and removal case also passed. |
| Private bridge | At a two-second cap, three short-lived children produced delays of approximately one, two and two seconds. After a child lived for 2.2 seconds and crashed, the next launch took approximately one second. |
| Activation and socket settings | An explicitly disabled Unix instance with socket settings served ordinary requests in both CLI and file runs. The SNode.C configuration writer exposed the eight expected defaults for all nine sockets and honored every override from each source. These checks cover effective configuration. They do not measure nine network retry schedules. |

## Native configuration and store qualification

The follow-up started from MQTTSuite `7ef16d3`. Local checks through `8e95c8b` used the same staged broker component identified above, verified with `ldd` for all three builds. AISuite `1d19433` and SNode.C `ff3b033ac` were read-only. The enabled builds used the installed AISuite SDK from the private `agent-v4/sdk` prefix. The standalone build contained no AISuite references or agent options. No package version changed.

| Check | Result |
|---|---|
| Standalone native | 9/9 MQTTMCP CTest cases |
| Agent-enabled native | 12/12 after correcting a label diagnostic and giving the isolated listener fixture its own `/dev`. The affected suite passed 20/20 and the listener test passed again after improving child cleanup. |
| Agent-enabled GCC 16.2 AddressSanitizer | 12/12 in one run, including 20 distribution, 4 controller and 3 specialization cases |
| Privately installed programs | Ordinary AISuite host loopback passed. All 4 agent controller cases passed, including a nondefault WSS path. |
| Listener startup | `--listen-all` bound 127.0.0.1 and 127.0.0.2 with a private hosts file in a Bubblewrap mount namespace. Both addresses accepted connections. One observer start, one deadline expiry, one initial bridge connection and one MQTT CONNECT were observed. A subsequent bridge reconnect succeeded. |
| Native options | CLI and SNode.C file runs produced identical subscription views and documents after excluding receive time. Both exercised workspace, developer instructions, ready descriptor, two commissions, byte limits and indefinite initial wait. Separate checks covered ten filters including wildcards and quoted punctuation, six invalid file configurations and eight socket defaults on all nine socket clients. |
| Retained commissions | A one-byte file-size limit forced a partial write and failure on both creation and removal. The previous store and subscriptions survived. Tests also covered stale temporary data, malformed committed data, restart, grant withdrawal, new overlap and output conflicts. |

For each configuration build `mqttbroker` and `mqttmcp`, export the staged broker path shown below and run `ctest --test-dir "$out" -R mqttmcp -j4 --output-on-failure`. The sanitizer configuration added `-DCMAKE_BUILD_TYPE=Debug -DCMAKE_CXX_FLAGS_DEBUG=-g0 -DCMAKE_CXX_FLAGS="-g0 -O0 -fsanitize=address -fno-omit-frame-pointer"` to the enabled build. It instrumented MQTTSuite with the existing native AISuite SDK and framework libraries. Staging used `cmake --install "$out" --component mcp --prefix "$out/install"` and the ordinary and controller scripts with `"$out/install/bin/mqttmcp"`. The earlier SDK, CodexUI, bootstrap and non-MQTTMCP suite results below are historical. Their code and configuration were unchanged in this follow-up.

Four additional local `strace` fault injections targeted the native MQTTMCP process with a fresh retained store. On creation, `write` returning `EINTR` was retried. File `fsync` and `rename` returning `EIO` separately refused creation and preserved the original intent. Directory `fsync` returning `EIO` after rename logged uncertain durability, retained the new commission and allowed a full synchronized rewrite on removal. These were syscall failures injected into a running process. Physical power loss was outside the test.

## Original build and verification record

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
