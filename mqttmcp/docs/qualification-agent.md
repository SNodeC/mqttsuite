<!-- snodec:begin page-header -->
<a id="banner"></a><a id="page-overview"></a>
<p><picture><source media="(max-width: 640px)" srcset="../../docs/media/nav/banner-mqttmcp-compact.svg"><img src="../../docs/media/nav/banner-mqttmcp.svg" alt="MQTTSuite — MQTTMCP" width="100%"></picture></p>
<p><a href="README.md#banner" title="Up to Guides"><picture><source media="(prefers-color-scheme: dark)" srcset="../../docs/media/nav/up-guides-dark.svg"><img src="../../docs/media/nav/up-guides-light.svg" alt="Up to Guides" title="Up to Guides" width="160" height="28"></picture></a><a href="https://github.com/VolkerChristian#banner" title="Volker Christian account"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../docs/media/nav/account-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../docs/media/nav/account-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../docs/media/nav/account-dark.svg"><img align="right" src="../../docs/media/nav/account-light.svg" alt="Volker Christian account" title="Volker Christian account"></picture></a><a href="https://github.com/SNodeC#banner" title="SNode.C organization"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../docs/media/nav/organization-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../docs/media/nav/organization-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../docs/media/nav/organization-dark.svg"><img align="right" src="../../docs/media/nav/organization-light.svg" alt="SNode.C organization" title="SNode.C organization"></picture></a><a href="../../README.md#banner" title="MQTTSuite repository"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../docs/media/nav/repository-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../docs/media/nav/repository-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../docs/media/nav/repository-dark.svg"><img align="right" src="../../docs/media/nav/repository-light.svg" alt="MQTTSuite repository" title="MQTTSuite repository"></picture></a><br clear="all"></p>
<!-- snodec:end page-header -->

# Qualify an MQTTMCP installation

Use [separate builds](../../docs/guides/build-from-source.md#native-linux-build) for ordinary and agent-enabled MQTTMCP. Start with disposable loopback endpoints, a synthetic broker peer where you need to delay an acknowledgement, and separate private profiles. Use no personal credentials or actuator connections. Run each check against the intended executable and record the paths and effective flags privately.

## Automated checks

From the repository root, with `suite` pointing to the appropriate build tree, inspect test discovery and run the relevant checks. The scenario script exercises launch plans without authentication. The [wire tests](../../tests/mqttmcp_test.py) check the ordinary interface. The [agent fixture](../../tests/mqttmcp_agent.py) exercises independent observation handling.

```bash
ctest --test-dir "$suite" -N -R mqttmcp
ctest --test-dir "$suite" -R mqttmcp --no-tests=error --output-on-failure
python3 -B tests/mqttmcp_scenarios.py
```

Configure with `-DBUILD_PACKAGING_TESTS=ON -DBUILD_DEVELOPMENT_TESTS=ON`. Keep the MQTTMCP and broker targets and `CONFIG_MQTTSUITE_BROKER_TCP_IPV4=ON`. Look for `mqttmcp_stdio_2025-11-25`, the HTTP and HTTPS pairs and `mqttmcp_acknowledgements`. With `-DMQTTMCP_AGENT=ON` also require `mqttmcp_agent`. For `mqttmcp_controllers` and `mqttmcp_specialization` set both `MQTTMCP_TEST_BRIDGE` and `MQTTMCP_TEST_CODEX` to the executable paths as in [Build and stage](reference/agent.md#build-and-stage). Check each expected name before counting a pass. A nonempty subset can still omit the intended fixture.

### Watch a busy conversation

Use a disposable binding with capacity one and a controlled provider. Set the deadline longer than the burst, for example `maxAgeMs` of 60000 for a ten-second exercise. Hold a confirmed turn open. Use one commission and an ordinary subscription to the same topic. Empty the inbox first, leave room for six messages and start no waits. Record the counters, send six distinct numbered non-retained readings and confirm six admissions before allowing the turn to finish.

Expect one pending reading and five displacements. Release the turn. Only reading six should start the next one. If an earlier reading runs, check whether the first turn ended during the burst or a second conversation subscribed. Repeat the experiment and remove the commission before releasing the held turn. The waiting reading should be discarded. Ordinary history is independent. With room and no consumer it contains all six deliveries in each fresh run.

During recovery use the [policy-specific checks](reference/agent.md#start-and-verify). A display-only binding passes with one additional local display and no turn. Check the [agent contract](reference/agent.md) alongside the tool results. The following acceptance cases distinguish a tool call, a broker delivery, a submitted observation and a completed model turn.

## Acceptance cases

For immediate local refusal, run `test_local_refusal` in [the agent fixture](../../tests/mqttmcp_agent.py) through `mqttmcp_agent`. Pending QoS 2 records occupy the sender IDs. The same operation must return `Exhausted` over private stdio and HTTP. Check the refused addition and revoked withdrawal in the agent inventory, persisted commissions and after a restart. No removed observation should start a turn. A later negative SUBACK for another filter tests a separate path.

| Exercise | Evidence to collect |
| --- | --- |
| Share one input between the two consumers | One ordinary item and one external document carry the same publication. |
| Cancel a wait or force output substitution | An unaccepted item remains available within inbox limits. |
| Offer six observations behind a busy turn at capacity one | Expect five displacements and reading six pending. Compare the six ordinary deliveries. |
| Compare binary payloads at capacities 0, 1 and 4 | Ordinary delivery is independent of the selected agent capacity. |
| Exercise escaping, long topics and byte limits | A refused item cannot replace an admitted latest value. |
| Remove and recreate a commission during delayed input | Pending work retains the identity of the source that admitted it. |
| Interrupt the bridge and change the interactive owner | Check ordinary MQTT access, provider readiness and the observation grant separately. |
| Withhold, lower or reject SUBACK | Compare desired, effective and granted QoS after settlement. |
| Swap ordinary and agent credentials | Verify denied inbox access and permitted tools in each role. |
| Overlap two demands, then remove one | Keep coverage until the last owner withdraws. |
| Try an intersecting output and a root dollar topic | Check the grant boundary and MQTT filter rules. |
| Change display policy and binding repeatedly | Inspect counts after each settled transition. |
| Send retained and fresh samples during resubscription | Compare the commission’s retained policy with ordinary delivery. |
| Cross the age and minimum interval boundaries | Observe expiry and spacing without treating arrival time as sample time. |
| Run each build with no agent configuration | Confirm the ordinary interface functions independently. |
| Submit distinct source labels and untrusted text | Verify procedure authority remains in instructions. |
| Exercise refusal, interruption and rebinding | Check unresolved outcomes before starting new work. |

## Observe the complete path

For an authorized live exercise use the [greenhouse](quickstart.md). Check the saved ID against CodexUI, start the independent MQTTCLI subscriber, then publish all eight sensor readings together. Record broker coverage, the new observation on the selected conversation, tool results and each of the nine publications. The simulated requests establish no physical action. After an uncertain handoff inspect the actual thread and subscriber log before deciding how to proceed. Never automatically repeat a dose.
