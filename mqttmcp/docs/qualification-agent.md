# MQTTMCP revision 4 qualification

## Corrective qualification after the independent audit

On 23 December 2026 both canonical checkouts stayed on `feature/mqttmcp-agent`. The pre-fix executables were AISuite `1d19433` and mqttsuite `8ee3b64`. The line references in the regression map use the audit’s earlier comparison baselines `1d200ac` and `a5857bb`. The relevant local commits are AISuite `25f06e5` (SDK lifecycle, settlement and validation) and mqttsuite `2d7fa16` (subscriptions), `feb225a` (activation, storage and isolation), `9f8e623` (integration tests) `bedc3b2` (guides) and `73fc786` (T8 persistence and delivery assertions). The qualification record follows those commits. No wire messages, version numbers or remote refs changed.

### Model, owners and cost

A request belongs to one operation, binding and provider generation. Its disposition follows the available submission and settlement evidence. Admission and delivery are separate. At the audited revision the frontend synthesized `-32020` on disconnect and on ordinary send refusal (`frontend/CodexBridge.cpp` lines 137 and 280). The bridge generated `-32002` before forwarding and when failing forwarded requests (`bridge/CodexBridge.cpp` lines 318, 655 and 667). Lines 208–213 failed pending requests before announcing provider loss. The real bridge reproduced that ordering. The transport knows whether it locally refused a request. A forwarded error envelope alone cannot always establish where delivery stopped.

Bindings authorize future work. A submitted operation owns its eventual result even after the grant ends. A broker filter independently has owners, a revision, an aggregate target, its last applied target, a grant and at most one submitted broker operation. Files define committed commissions. The current registry defines the next wire operation. Credential isolation and readiness descriptor ownership are prerequisites for binding. Arithmetic alone cannot prove any of these relationships.

| Section and owner | Nonblank added | Removed | Net | Reason for the change |
|---|---:|---:|---:|---|
| A · AISuite frontend and observations | 133 | 105 | +28 | Settle from the sender, pending request or response. Derive recovery from authority and causes. Remove the controller’s duplicate binding, procedure and mutable recoverability flag. |
| B · SDK turn correlation | 31 | 22 | +9 | Retain a submitted turn through retirement. Use the existing bridge sequence at provider replacement to exclude delayed envelopes. Clear correlation on settlement or provider loss. |
| C · AgentObserver startup | 6 | 9 | −3 | Consume the SDK cause instead of inferring permanence from current connectivity. |
| D · Subscription registry and MQTT acknowledgement owner | 131 | 74 | +57 | Share one role projection across tools and list results. Preserve revisions and accepted coverage in completion, timeout, failure and reconnection paths. |
| E · Configuration, descriptor owner and source registration | 89 | 12 | +77 | Reject unsupported inputs at parse time. Record inherited writers before framework initialization. Validate, own and close readiness descriptors. Validate labels and skip occupied IDs after wraparound. |
| F · Committed-store reader | 11 | 3 | +8 | Check member events and actual end of input before accepting the decoded schema. The DOM alone hides duplicate members and the lexer can stop at NUL. |
| G · Workspace owner and SDK binding boundary | 132 | 39 | +93 | Resolve protected paths at configuration and verify the workspace before creation, cold resume or admission. A connect-time check missed a linked file removed before provider readiness. |
| **Production total** | **533** | **264** | **+269** | **31 below the approved cap of 300** |

Counts use nonblank changed lines against the two pre-fix revisions after formatting. Shared hunks are charged once to the responsibility above. AISuite production changed by +249/−166 and tests by +581/−0. mqttsuite production changed by +284/−98 and tests, including their CMake registration, by +929/−14. Tests total +1,496 net. Documentation and checkout instructions are excluded.

The SDK retained its public operations. Added status information describes causes, recoverability and uncertain operations. The existing bridge protocol supplies sequence, generation and request identity. MQTT reconciliation never queues an instruction to delete an old commission. It derives the target from current owners at the next opportunity. A repeated withdrawal of an absent commission is a read of committed state. A later explicit filter-only tool call after the same role creates fresh demand addresses that current demand. There is no client request identity for distinguishing a historical command from a new one. No such identity is needed for server reconciliation.

### Findings and evidence

SDK test names below are functions of `tests/codex/ObservationTest.cpp`. Python classes are in mqttsuite’s `tests/mqttmcp_*.py`. The role, acknowledgement, publication and provider checks use the executable’s HTTP, MQTT and bridge interfaces. Loopback providers used synthetic responses. The comparison used the preserved pre-fix installations before exercising the changed binaries. The original fixture source was unavailable for several audit probes. The replacement fixtures use the recorded methods, orderings, seeds and action counts.

| Finding | Commit | Test or evidence | Before → after and responsible boundary |
|---|---|---|---|
| F1 | `25f06e5`, `9f8e623` | `Recovery.test_loss`, SDK `dispositions` | Disconnect during read, start or inject left generation 2 initialized without a new read. All three now check the same ID after recovery. One uncertain operation is counted and a new publication succeeds. The SDK owns the decision. |
| F2 | `25f06e5`, `feb225a`, `9f8e623` | `Recovery.test_wait`, `Distribution.test_permanent_initial_error`, `test_startup_deadline` | Both indefinite-wait probes timed out. A lost initial read now reaches MQTT CONNECT. A lost creation exits 1 with “creation unresolved” after one start. The initial gate consumes derived lifecycle state. |
| F3 | `25f06e5`, `9f8e623` | `outcomes`, `Recovery.test_retirement` | With A for acknowledgement, C for closure or archival and T for terminal, ACT and CAT gave failed 0, unresolved 1. CTA gave 1, 0. All six permutations with either C now give 1, 0 through the bridge, including duplicate terminals. Correlation survives retirement. |
| F4 | `feb225a` | `Boundary.test_store`, `Distribution.test_malformed_store`, `test_store_revalidation` | A NUL after an array and a second qos member were accepted. Both, truncation and trailing data now fail before CONNECT with the file named and unchanged. Incompatible valid entries still drop and rewrite. |
| F5 | `2d7fa16` | `Reconcile.test_withdrawal`, `test_newer_demand`, `test_recovery` | A refused UNSUBSCRIBE yielded Rejected and retry denial with the file already empty. Both calls now show committed withdrawal, outstanding reconciliation and no pending packet. Either owner’s newer demand survives reconnect. |
| F6 | `feb225a` | `Boundary.test_standalone` | File settings were ignored and CLI errors were generic. All five unsupported file and CLI cases now identify missing agent support. Standalone help omits the options. |
| F7 | `25f06e5`, `feb225a` | `Boundary.test_descriptor`, `Distribution.test_native_config` | Framework reuse of FD 3 and a read-only pipe passed. Both and explicit 0–2 now fail. An inherited writable pipe receives one readiness line in the file and CLI controls. |
| F8 | `25f06e5`, `feb225a` | `Boundary.test_workspace`, `test_aliases`, `test_workspace_at_binding`, `Distribution.test_native_config` | The profile and unsafe resumed workspaces were accepted. Canonical intersections, token and configuration aliases, runtime, Codex home, stores and missing configuration now fail. No thread/start on a removed target and no thread/resume on a known unsafe cwd. Separate paths succeed. |
| F9 | `25f06e5` | SDK functions in the regression map | The push suite lacked ordering and lifetime combinations. Deterministic fixtures now exercise them, including private replies, nested callbacks, reentrant replacement and stale identities. |
| F10 | `9f8e623` | `Integration.test_responses`, `Procedures.test_shared_bridge`, `test_controller_owned` | The missing multi-client and restart checks now prove transfer, denial, deferred delivery, absence of withdrawn queued content in later inputs and logs, and display-only cold reuse with specialized false. |
| F11 | `2d7fa16` | `Reconcile.test_sufficient`, `test_configured`, `test_insufficient` | Rejected upgrades obscured existing grants. The two role views and the error result expose the rejected request and preserved applied and granted QoS. |
| F12 | `2d7fa16`, `bedc3b2` | `Reconcile.test_deferred`, `test_recovery`, `Distribution.test_operations` | Unavailable intent had no distinct reconciliation indication. It now shows outstanding reconciliation until new demand or CONNACK. No automatic retry occurs during an uninterrupted connection. |
| F13 | Out of scope | SNode.C `core/socket/stream/stdio/Client.h` lines 75–98 and `Launcher.cpp` lines 176–200, 250–255 | Known framework limitation tracked separately. A failed pidfd_open can lead to blocking waitpid on the event loop. No downstream workaround. |
| F14 | `feb225a` | `Boundary.test_short`, `test_commission` | An incomplete CLI group swallowed an instance. Groups with zero through seven fields now identify the numbered commission and require eight fields. The file diagnostic remains the positive control. |
| F15 | `25f06e5`, `feb225a` | `Boundary.test_source`, `test_commission`, `Distribution.test_configuration` | The highest valid ID blocked commissioning. The next allocation now uses free ID 1. Invalid UTF-8 in either label component is refused before activation. |
| F16 | `9f8e623` | `Distribution.test_socket_retry_settings` and no-WebSocket agent suites | The pre-fix no-WebSocket build produced 200 missing-setting errors. The test now uses the installed SDK capability, checking five socket clients there and nine when enabled. |
| F17 | `25f06e5`, `feb225a` | `boundaries`, `creation`, `Boundary` | The lost tests now cover 18 policy/size pairs, exact document integrity, invalid instructions, late creation, cold and warm reconciliation, workspace changes and authority loss. No size policy change. |
| F18 | `bedc3b2` | Output-limit probes with both credentials | Both binaries returned −32603 Output limit exceeded for mqtt_status at 1024 bytes and mqtt_subscriptions with 60 long grants per role at 16384. The operator and tool guides now describe both failures. |

The SDK matrix includes failed reply before loss, loss before late reply, duplicated loss, authority return in either order, owner suspension before and after loss, explicit disablement, definite sender refusal and provider refusal. A provider-originated −32020 refusal stays permanent. The synthetic disconnect path is uncertain. An ambiguous −32002 is uncertain even if the provider event arrives later. A pending creation may share its late ID only with the same workspace and procedure. Loss while a different creation is queued blocks automatic creation. A selected existing ID must be confirmed before clearing the unresolved cause.

### T8 and negative acknowledgements

The controlled peer withholds or sends the precise ACK. For local refusal the test stops the process at SNode.C’s send boundary with GDB, returns the library’s Rejected disposition and checks absence of a packet and zero outstanding transactions. This injection used Linux x86-64 and an attachable test child.

| Original operation | Current public check | Observed result |
|---|---|---|
| Ordinary SUBSCRIBE and ordinary UNSUBSCRIBE | `test_rollback` | Tool error, committed false. Prior absent or active demand is restored. |
| Configured startup and forbidden removal | `test_recovery` | Source 7 stays commissioned, publication offered, removal denied. Restore succeeds on reconnect. |
| Ordinary removal requiring a downshift | `test_configured` | Prior ordinary and configured demands and QoS 1 coverage survive local refusal. |
| New commission and retry | `test_rollback` | Rollback empties the file. Retry activates source 2. |
| Active agent withdrawal and repeat | `test_withdrawal` | Committed, no demand, no packet pending. Reconnect sends cleanup once. |
| Retained startup and restored withdrawal | `test_recovery` | Second process restores source 1 with Session Present. Refused wire submission preserves the offer path. Refused withdrawal stays committed. |
| Deferred upgrade | `test_deferred` | First ACK applies 1. Target 2 remains outstanding after a local refusal and is reconciled on the next retained CONNACK. |
| New commission and failed rollback write | `test_retained_after_error` | Explicit retention error, file and local demand retained, one new publication offered once, subsequent removal clears the file. |
| Newer demand by either owner | `test_newer_demand` | No stale cleanup on retained reconnect. The new owner can still withdraw. |
| Lower grant, retained and fresh sessions | `test_recovery`, `test_insufficient`, `Distribution.test_operations` | Applied target 2 with grant 0 produces no loop. Session loss invalidates confirmations and re-establishes demand. |
| Negative SUBACK | `test_configured`, `test_sufficient`, `test_insufficient`, `test_retained_after_error`, `Distribution.test_operations` | Configured or sufficiently covered commissions remain. Current insufficient coverage permits persisted removal. Failed removal keeps the entry and reports the error. Prior confirmed delivery survives rejected upgrades. |

### Regression map for audit section 6

`ObservationTest.cpp` refers to AISuite’s `tests/codex`. In the destination column the SDK names are functions in the current `CodexObservationTest`. The file names for `Distribution`, `Boundary`, `Recovery`, `Reconcile`, `Integration` and `Procedures` are respectively `mqttmcp_agent.py`, `mqttmcp_boundary.py`, `mqttmcp_recovery.py`, `mqttmcp_reconcile.py`, `mqttmcp_controllers.py` and `mqttmcp_specialization.py`. Rows classified as covered or obsolete in the audit are included for continuity. Mapping an existing test does not imply it was rerun in this round.

| Earlier test and lines | Surviving invariant and current destination or reason for obsolescence |
|---|---|
| AISuite ObservationTest.cpp 92–327 | Pull discovery, consuming waits, topic selection, decode, timeout and stale consumption are obsolete. Push admission, context and turn shape, disable and busy behavior remain in `main` from 641, `Distribution.test_modern`, `test_legacy`, `test_retained_resubscribe`, `test_independent_limits` and `Integration`. |
| ObservationTest.cpp 328–358 | `boundaries` 451–477 checks 8191, 8192, 8193, 65535, 65536 and 65537 for display, context and turn. Accepted compact documents reach the intended output intact. `Integration` retains model-side boundaries. |
| ObservationTest.cpp 361–406 | `authorization` 478–543 and `CodexFrontendSdkTest` cover reserved IDs, late private replies, raw callback provider replacement and generic collisions. Wait impersonation is obsolete. |
| ObservationTest.cpp 410–529, 699–766 | `authorization`, `dispositions` 102–189, `outcomes` 190–253 and `main` cover replacement, nested suspension/resume/disable, release denial versus confirmed transfer, throwing receivers and senders, teardown and late settlement. |
| ObservationTest.cpp 530–699, 738–745 | `creation` 254–402 and `dispositions` cover same and changed workspace or instructions, revoked and replaced grants, repeated decisions, late identity, unresolved creation, missing or mismatched IDs, warm and cold recovery, lost and malformed responses and new during reconciliation. Discovery is obsolete. |
| ObservationTest.cpp 767–1000 | `snapshots` 403–450, `creation` and `main` cover initial and eligibility checks overtaken by activity, stale idle, active and unloaded snapshots, retired or wrong conversations, duplicate replies and terminals. |
| ObservationTest.cpp 1001–1360, 1442–1676, 1827–1960 | `interrupts` 544–639 and `main` exercise typed and raw requests, seen and unseen IDs, early and late terminals, refusal, overlap, pre-binding, handover, suspension, disablement, retirement, reentrancy and a foreign conversation reusing an ID. |
| ObservationTest.cpp 1361–1441, 1677–1826, 1961–2112 | `outcomes`, `interrupts`, `main` and `Recovery.test_retirement` cover absent IDs, bounded early-outcome overflow, stale generations, cross-thread and policy changes, closure, archive, duplicate settlement and preservation of the actual failed outcome required by 2096–2112. |
| ObservationTest.cpp 2114–2268 | Source preparation callbacks, consuming cooldown and pull rearm are obsolete. Monotonic expiry and spacing remain in `main` and `mqttmcp_accounting.py`. |
| controller.py 26–199, 289–391 | Current interactive cases include `test_json_probe`, `test_instructions_at_creation_only`, `test_saved_controller_names` and `test_raw_envelope_admission`. The event override of the interactive probe was removed. |
| controller.py 200–288 | `Boundary.test_commission` covers empty, whitespace, NUL and non-UTF-8 instructions. `creation`, `Distribution.test_native_config`, `Recovery.test_wait` and `Procedures.test_controller_owned` verify procedure scope, established IDs and interrupted creation. |
| controller.py 392–514, 990–1041 | Interactive event commands and the launcher are obsolete. `dispositions`, `creation`, `Distribution.test_startup_deadline`, `test_permanent_initial_error`, `test_listen_all` and `test_native_config` cover the surviving grant and readiness contract. |
| controller.py 515–842 | `interrupts`, `outcomes`, `snapshots`, `Distribution.test_revoke_during_read` and `Recovery.test_retirement` exercise pre-binding and existing interrupts, authority permutations, stale eligibility and retirement. |
| controller.py 843–989 | `creation`, `Boundary.test_workspace`, `test_aliases`, `test_workspace_at_binding` and `Distribution.test_native_config` cover creation decisions, linked config parents, disappearance before start, runtime, default and explicit homes, absolute and missing directories, private files and resume cwd. Resume uses the selected ID alone. The old controller’s acceptance of an unused nonexistent event-workspace path is obsolete under the existing-directory option. |
| ClientRuntimePathTest.cmake 62–94 | `CodexClientRuntimePathTest` retains private and explicit path selection. Event option expansion is obsolete. |
| tests/consumer/main.cpp 19–43 | The installed consumer checks binding defaults, source registration and push documents. Pull-source decoding is obsolete. |
| tests/model/ResponsesAdapterTest.cpp 141–156 | `ResponsesAdapterTest` retains external-document identity, byte integrity and native Anthropic form. |
| mqttsuite mqttmcp_test.py 402, 537, 556–570, 706, 751–826, 866–954 | `incoming_session`, `result_capacity`, `result_acceptance`, `resources`, `channels` and `exercise` preserve immediate consumption and independent acceptance through zero-timeout mqtt_wait. The old eighth tool was removed. |
| mqttmcp_test.py subscription schema and ACK cases, no range in audit | `exercise`, `controlled`, `Distribution.test_operations` and `Reconcile` cover discovery, pending timeout, late ACK and current coverage. |
| mqttmcp_aisuite.py 20–38 | Existing hosted Responses exercise retains ordinary access. |
| mqttmcp_bootstrap.py 52 | Event-option assertion obsolete after removal from interactive controller. |
| mqttmcp_controllers.py 70–124, 125–281 | Consuming receiver, stale wait and supervisor command protocol obsolete. `Integration` covers binary delivery, labels, history and context. `Distribution.test_modern`, `test_legacy`, `test_revoke_during_read` cover independent admission and loss of authority. |
| mqttmcp_controllers.py 125–281, lost multi-client cases | `Procedures.test_shared_bridge` contests control on two actual frontends and verifies transfer and denial. `Integration.test_responses` holds a real provider request open, withdraws a queued source, verifies its marker is absent from later history and logs, and checks delivery of a valid deferred item. |
| mqttmcp_controllers.py 308–398 | `Integration.test_responses`, `test_anthropic`, `test_tls` and `test_websocket` preserve ordered input equality, native documents and size thresholds. |
| mqttmcp_controllers.py 399–446, 447–501 | Launcher locks, FIFOs, duplicate launcher, signals and failed supervisor startup obsolete. Integrated child behavior remains in `Distribution.test_private_respawn` and `test_private_respawn_stability`. |
| mqttmcp_controllers.py 473–497 | `Procedures.test_controller_owned` restarts a private app-server on the exact thread. One display, zero inserts, zero turns, no inference and no display marker in subsequent history. |
| mqttmcp_specialization.py 91–198 | `Procedures.test_controller_owned`, `test_external_provider` and `test_shared_bridge` retain procedure application, context without inference, skill use and external ownership. |
| mqttmcp_specialization.py 130–139 | `Procedures.test_controller_owned` changes the procedure before autonomous cold reuse and verifies the same ID, specialized false and original procedure in the subsequent developer input. |
| CodexUI assertions noted after section 6 | Removal of the event override remains intentional. Read-only consumer build only. |

### Integrated T12

The two audit logs retained per-seed action totals. The original ordering was unavailable. The reconstructed driver uses those volumes with seeded shuffles, explicit settlement barriers and additional semantic checks. The audit counted 3,707 steps. Both reconstructed runs counted 3,735. Each uses actual MQTTMCP and the linked SDK, HTTP credentials for both roles, a controlled MQTT peer with QoS 1 acknowledgement barriers and a scripted frontend bridge. Run `tests/mqttmcp_accounting.py unused PATH_TO_MQTTMCP` for all seeds, optionally followed by individual seed numbers.

| Policy | Capacity 0, seed / steps | Capacity 1, seed / steps | Capacity 4, seed / steps | Result for each seed |
|---|---|---|---|---|
| Turn | 12000 / 216 | 12001 / 203 | 12002 / 212 | 2 completed, 2 failed, 2 interrupted, 2 uncertain, ready |
| Context | 12010 / 229 | 12011 / 221 | 12012 / 213 | 6 inserted, 2 uncertain, ready |
| Display | 12020 / 175 | 12021 / 181 | 12022 / 196 | 13, 18 and 25 displayed respectively, all ready |
| Turn | 12030 / 232 | 12031 / 218 | 12032 / 207 | 2 completed, 2 failed, 2 interrupted, 2 uncertain, ready |
| Turn plus refusal | 12040 / 237 | 12041 / 203 | 12042 / 196 | Same six terminals and two uncertainties, one refusal, suspended |
| Context plus refusal | 12050 / 182 | 12051 / 186 | 12052 / 228 | 6 inserted, 2 uncertain, one refusal, suspended |

Every checked snapshot satisfied all four identities and queue, in-flight and running bounds. The final run included 2,052 publications, 602 immediate consuming calls, 343 peeks, 54 additions, 36 removals, 36 bridge losses, 36 controller handovers and 36 aging intervals. Independent receipt expectations matched throughout.

| Identity | Final aggregate |
|---|---|
| matched = ineligible + retainedSkipped + tooLarge + encodingFailed + offered | 1337 = 36 + 206 + 371 + 0 + 724 |
| offered = rejected + displaced + expired + discarded + displayed + inserted + started + refused + uncertain + queued + inFlight | 724 = 129 + 226 + 69 + 118 + 56 + 36 + 54 + 6 + 30 + 0 + 0 |
| started = completed + failed + interrupted + unresolved + running | 54 = 18 + 18 + 18 + 0 + 0 |
| eligible = consumed + dropped + buffered | 1306 eligible, equality checked in every snapshot. The final individual right-hand totals were not exported. |

The driver checked input sequence uniqueness across reconnection, including 30 late replies after uncertain submissions. All 54 known terminal statuses were counted correctly. Recoverable losses returned to the existing ID. Six provider refusals stayed suspended when the provider generation changed. Explicit owner suspension and disablement are SDK operations with no MQTT tool equivalent. The deterministic SDK `dispositions` matrix exercises both across recovery, including explicit resume and no auto-enable after disable. Provider-loss reply ordering and archival permutations were tested separately through the actual bridge. The accounting workload alone also passed against the pre-fix executables.

### Suite record and limits

| Local check | Result |
|---|---|
| AISuite GCC native and GCC AddressSanitizer | 9/9 each. CodexControllerTest, CodexBridgeStdioTest, CodexClientRuntimePathTest, CodexFrontendSdkTest, CodexObservationTest, CodexBridgeRoutingTest, CodexProvider_stdio, AnthropicProtocolTest and ResponsesAdapterTest. |
| Installed native SDK consumer | 1/1 against the private package. |
| mqttsuite standalone native | 10/10 including unsupported configuration, acknowledgements, help, channels and ordinary transports. |
| mqttsuite agent native and integrated GCC AddressSanitizer | 15/15 each across the full run and affected-suite reruns. Both MQTTMCP and AISuite were instrumented. External SNode.C libraries were uninstrumented. |
| AISuite frontend WebSocket disabled and matching MQTTMCP | 6/6 CTest entries across the run and targeted reruns. Five Python cases skipped by capability, the WebSocket controller, external WebSocket provider and three bridge recovery tests. They ran with WebSocket support. |
| CodexUI `34d52a2` | Read-only native build linked against the new private SDK. No UI runtime exercise. |
| Formatting | Changed C++ formatted and checked with clang-format, changed test CMake formatted and checked with cmake-format. Both revision diffs passed git diff --check. |

The last workspace regression removed the linked configuration after controller acquisition and before provider readiness. It exposed a thread/start issued ahead of the deferred observer. The binding now checks the owner before issuing the request. The final targeted runs passed CodexObservationTest in both configurations and all five affected agent suite entries in each of native, sanitizer and no-WebSocket builds. The installed consumer, UI build and accounting campaign were refreshed. Three T8 tests also checked owner, persisted QoS, continued offers and cleanup after rollback failure in all three integrated configurations. Earlier successes on the unchanged paths are retained in the suite totals.

Qualification used GCC 16.2.0, C++20 and Ninja. Sanitizer flags were `-fsanitize=address -fno-omit-frame-pointer`, with leak detection and halt-on-error enabled. The integrated sanitizer build used `-O0 -g0` including the bundled validator after a GCC warning at its Release optimization level. Warnings remained errors. The host installation was unchanged.

The runtime loader selected `libsnodec-mqtt-server.so.7.0.3` built from canonical SNode.C `ff3b033ac`, including `bf8e22e48`, for all four broker configurations. The staged library SHA-256 was `cce2254ffcd76aed5d93571f8cfe486039bc8305cb3861326dbbc72e35ed5411`. The independent audit recorded `2b5d4007eeda0943d8ad0c6ca4e14a0f78ab70aa4248c95042b7843d4c8e4baa`. The rebuilt binary differs. The reason for the byte difference was not established.

The tests cover isolated local processes and synthetic model replies. They establish no production deployment, live model access, remote host permissions, or immunity to hostile filesystem races. Workspace separation requires runtime denial of model read access to private files, as specified in the [operator guide](operator-guide.md). The framework waitpid limitation remains open. See the [design](design/mqttmcp-agent.md) and [commissioning guide](../../docs/guides/mqttmcp-aisuite.md) for the current contract.

## Earlier revision 4 record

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
