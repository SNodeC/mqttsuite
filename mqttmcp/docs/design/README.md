<!-- snodec:begin page-header -->
<a id="banner"></a><a id="page-overview"></a>
<p><picture><source media="(max-width: 640px)" srcset="../../../docs/media/nav/banner-mqttmcp-compact.svg"><img src="../../../docs/media/nav/banner-mqttmcp.svg" alt="MQTTSuite — MQTTMCP" width="100%"></picture></p>
<p><a href="../README.md#banner" title="Up to Guides"><picture><source media="(prefers-color-scheme: dark)" srcset="../../../docs/media/nav/up-guides-dark.svg"><img src="../../../docs/media/nav/up-guides-light.svg" alt="Up to Guides" title="Up to Guides" width="160" height="28"></picture></a><a href="https://github.com/VolkerChristian#banner" title="Volker Christian account"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../../docs/media/nav/account-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../../docs/media/nav/account-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../../docs/media/nav/account-dark.svg"><img align="right" src="../../../docs/media/nav/account-light.svg" alt="Volker Christian account" title="Volker Christian account"></picture></a><a href="https://github.com/SNodeC#banner" title="SNode.C organization"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../../docs/media/nav/organization-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../../docs/media/nav/organization-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../../docs/media/nav/organization-dark.svg"><img align="right" src="../../../docs/media/nav/organization-light.svg" alt="SNode.C organization" title="SNode.C organization"></picture></a><a href="../../../README.md#banner" title="MQTTSuite repository"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../../docs/media/nav/repository-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../../docs/media/nav/repository-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../../docs/media/nav/repository-dark.svg"><img align="right" src="../../../docs/media/nav/repository-light.svg" alt="MQTTSuite repository" title="MQTTSuite repository"></picture></a><br clear="all"></p>
<!-- snodec:end page-header -->

# MQTTMCP design boundaries

[System Guide](../system-guide.md) · [Qualification](../qualification-agent.md) · [Comparative study](../comparative-study/README.md)

## Which component decides

The broker routes a publication. MQTTMCP checks admission, subscriptions, commissions and output grants. The AISuite bridge manages access to the selected conversation. The app-server and its model interpret the instructions. A device controller owns physical limits and independent feedback. A model’s explanation cannot replace a safety interlock.

For a constrained host, measure arrival rate, serialized bytes, inference duration and tolerated age at the actual broker and provider. If readings arrive every two seconds and inference takes ten, five samples can arrive during one turn. A pending capacity of one cannot preserve all five for later turns. Use a storage subscriber for complete history and a deterministic controller for time-critical decisions.

## Choose a deployment boundary

Keep deterministic normalization near the source. Send selected observations to a local or remote model only where its interpretation is needed. Separate the ordinary inbox from autonomous work and distinguish interactive control from the observation grant. Review feedback across the full route, including any broker prefixes. Test interruption and restart with a simulated recipient before adding an actuator.

The [universal AI–IoT design proposal](universal-ai-iot-system-proposal.md) explores component placement, budgets, policy and open decisions. It describes a proposed system outside the MQTTSuite application interface.

## Compare local rules, small models and agents

The [comparative study](../comparative-study/README.md) examines MQTT and AI integration across systems. The comparison below asks a narrower question. Where should a deployment recognise an intent, decide whether to escalate it and check the requested action?

For comparison, consider a design with deterministic rules, a local small model and an agent for open-ended tasks. Each runs in a separate process and can exchange messages through MQTT. A publisher can be a person, a sensor or another service. A separate policy check could classify each operation as permitted, subject to confirmation or restricted. These are evaluation criteria. An MQTTMCP publication grant authorises a topic and cannot by itself enforce a device-specific action policy.

| Project or study | Approach | What to compare in an MQTT installation |
| --- | --- | --- |
| [Home Assistant Assist](https://home-assistant.io/blog/2025/02/13/voice-chapter-9-speech-to-phrase) | Tries built-in intent handling before a language model | Measure escalation separately from the local match. Reports of skipped local handling or 30–60 second waits motivate tests for each path. |
| [Embedding pipeline on a Raspberry Pi 5](https://community.home-assistant.io/t/embedding-based-voice-assistant-pipeline/991584) | A pgvector match, a small model to split compound commands and a stronger model for difficult requests | The author reports 95% of commands under 500 ms. The measurement method is unspecified. Compare with exact matches on the same request set and test command permissions separately. |
| [home-llm](https://github.com/acon96/home-llm) | Fine-tuned 1B and 3B models and a dataset for Home Assistant device control | Use the examples as candidates for a repeatable intent test. Check the coverage of MQTT devices, bridges and units. |
| [TinyAgent](https://arxiv.org/abs/2409.00608) | Retrieves relevant tools and emits a complete function-calling plan | Compare the cost of a single decision with an interactive loop. Test whether a small catalogue omits a valid action. The case study concerns desktop assistants. |
| [EMQX MCP over MQTT](https://docs.emqx.com/en/emqx/latest/emqx-ai/mcp-over-mqtt/overview.html) | Uses the broker’s authentication and access control for MCP traffic | Locate the enforcement point for ordinary topics as well as agent calls. MQTTBroker has no built-in topic ACL. Keep the simulation isolated. |
| [Home Assistant MCP](https://www.home-assistant.io/integrations/mcp%5Fserver/) and [MCP Assist](https://community.home-assistant.io/t/mcp-assist-95-token-reduction-for-voice-assistants-with-local-cloud-llms/977977) | Read state, operate exposed entities and reduce prompts through entity lookup | Compare per-entity exposure with per-command policies. Home Assistant supplies device integrations and voice capabilities. An MQTT deployment needs publishers or adapters for devices that lack MQTT support. |
| [SAGE](https://arxiv.org/abs/2311.00772) | Uses an action loop for multi-step tasks. The study reports 75% on 50 hard tasks against 30% for its baselines. | Separate open-ended tasks from requests that a local rule can settle. Record both success rate and number of model calls. |
| [Two-stage intent analysis](https://arxiv.org/pdf/2603.16207) | Examines invented devices and the trade-off between acting too soon and requesting clarification too often | Check each proposed operation against a known catalogue. Measure false actions and unnecessary questions separately. |

### Estimate the local cost

A nearest-neighbour search over 200 catalogue entries with 384-dimensional vectors needs 76,800 multiply-adds for one dot product per candidate. Account separately for the time to generate the query embedding, load the catalogue and validate a match.

The [Raspberry Pi edge inference example](https://raspberrypi.com/news/mastering-edge-ai-on-raspberry-pi-with-litert-and-gemma) supplies an illustrative budget for Gemma 4 E2B. At 24 prompt tokens per second and 4 generated tokens per second, 150 new input tokens and 20 output tokens take about 11.25 seconds. At 99 and 9 tokens per second they take about 3.74 seconds. A cold 1,500-token catalogue adds about 62.5 or 15.2 seconds respectively. These estimates assume a warm model and exclude transport, queueing and tool execution. They are independent of MQTTMCP throughput.

Measure first-response time, sustained throughput and pending work on the intended hardware. Check whether parallel requests contend for memory bandwidth. Test a burst with a delayed provider and compare eligible observations, submitted work, expired readings and actual broker deliveries. A model benchmark alone cannot predict those outcomes.

Additional reading includes [AI HAT and CPU measurements](https://jeffgeerling.com/blog/2026/raspberry-pi-ai-hat-2), [TinyLLM on edge devices](https://arxiv.org/pdf/2511.22138) and [Building effective agents](https://www.anthropic.com/engineering/building-effective-agents).
