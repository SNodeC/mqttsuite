# Architecture D — tiered AI–IoT bridge for Linux

> Status: superseded by universal-ai-iot-system-proposal.md (kept for its reasoning and numbers). Exported on 2026-12-19 from the Claude Doc https://claude.ai/artifact/WFsigveH8x2Uv7Eu46VJqN; the drawn diagrams are redrawn here as Mermaid.

Dec 19, 2026 · Volker Christian

## Goal and scope

Architecture D connects AI and IoT over MQTT in both directions, on any Linux host. AI to IoT: requests become device actions. IoT to AI: device events reach the tiers that interpret them. Fixed rules and a small model decide on a local host near the broker, from a Raspberry Pi to an x86 server with a GPU. A large-model agent elsewhere handles everything open-ended. Most events stay on the local host; only escalations leave it.

The first application is the planned universal remote: IR devices controlled through an MQTT hub, with natural-language requests mapped to known commands.

In scope:

- Tier 0 rules, tier 1 small-model decision, tier 2 agent
- The device catalogue that bounds what tiers 0 and 1 may do
- The escalation and reply contract over the broker
- Decision rights per safety class, and a complete decision log
- A new host program on SNode.C for tiers 0 and 1
- Both directions: requests to device actions, and device events to interpretation
- Hardware profiles: the same programs on any Linux host; the Raspberry Pi 5 is the smallest profile, not the target

Out of scope: changes to mqttmcp, mqttbroker or AISuite (all reused as they are), voice input, model fine-tuning, and several hosts running tiers 0 and 1 for the same devices.

## Domain model

Six facts carry the whole design: devices, commands, events, decisions, actions and escalations. They are C++ classes in the host program; JSON appears only on the wire.

| Fact | Holds | Related to |
| --- | --- | --- |
| Device | ID, name, location | owns commands |
| Command | ID, typed and bounded parameters, safety class, target topic, payload template, idempotent or not | belongs to one device |
| Event | Host event ID, source topic, payload, receive time, catalogue version | produces exactly one decision |
| Decision | Tier, outcome (execute, escalate, ignore), command and parameters, reason, latency | refers to one event |
| Action | Publication (topic, payload, QoS) and its acknowledgement outcome | results from an execute decision |
| Escalation | Original event, tier 1 reason, deadline, tier 2 reply | correlates by event ID |

Invariants:

1. Every event ends in exactly one recorded decision: execute, escalate or ignore. Nothing is dropped silently.
2. Tiers 0 and 1 can only produce catalogue commands with parameters inside their bounds. The host validates model output before any publication; it never trusts it.
3. The host enforces each command’s safety class. Tiers 0 and 1 never execute a command reserved for tier 2.
4. Tier 2 acts only through its harness approvals and mqttmcp grants. It cannot widen the rights of tiers 0 and 1.
5. Event IDs are created by the host (instance plus sequence), because mqttmcp reception IDs are process-local. A reply for an unknown or expired ID is discarded and counted.
6. An uncertain publication (acknowledgement timeout or disconnect) is never resent automatically.
7. Every decision records all available facts, including the catalogue version, model, prompt hash and timings.

## Tiers and responsibilities

Tiers 0 and 1 run in one host program on a local Linux host near the broker; tier 2 is a large-model agent reached only through the broker.

*Two tiers decide on the local host; only escalations leave it.*

```mermaid
flowchart LR
  subgraph host["Local Linux host (Raspberry Pi to x86 with GPU)"]
    hp["Host program<br/>Tier 0: exact rules<br/>Tier 1: constrained choice"]
    ls["llama-server<br/>small model, grammar<br/>prompt start cached"]
    mh["mqttmcp, host<br/>stdio, own grants"]
    mt["mqttmcp, tier 2<br/>HTTPS, bearer token"]
    br["mqttbroker<br/>devices, sensors, IR hub: commands in, events out"]
    hp <--> ls
    hp <--> mh
    mh <--> br
    mt <--> br
  end
  subgraph remote["Desktop or cloud"]
    ag["Tier 2 agent<br/>Codex via AISuite<br/>or Claude Channels"]
  end
  ag <--> mt
```

The host escalates on `assist/escalate`. Tier 2 reads it through its own mqttmcp instance and answers on `assist/result`.

| Tier | Decides | Model | Leaves the local host |
| --- | --- | --- | --- |
| 0 rules | exact topic and payload matches | none | no |
| 1 small model | requests within the catalogue, or escalate | 1–4B on a Pi or CPU host; larger with a GPU | no |
| 2 agent | everything open-ended; restricted commands with approval | large model | yes |

## Contracts

Four broker topics connect the tiers; the names below are proposals. Escalation and reply use QoS 1, and the tier 2 consumer uses a persistent session so nothing is lost while it reconnects.

| Topic | Direction | Content |
| --- | --- | --- |
| `assist/catalogue` (retained) | installation to host | Catalogue version, devices, commands, bounds, safety classes |
| `assist/request` | UI, voice or any other program to host | A natural-language request with its source |
| `assist/escalate` | host to tier 2 | Event ID, catalogue version, original event, tier 1 reason, deadline |
| `assist/result` | tier 2 to host | Event ID, outcome, executed actions, explanation |

Device state and command topics stay as they are, for example `home/<room>/<device>/set`.

Rules:

- `assist/escalate` is one exact topic. It fits the existing AISuite binding (exact topic) and a Claude channel grant (exact topic) without changes.
- A result arriving after the deadline, or for an unknown event ID, is discarded and counted (invariant 5).
- The host maps every wire document into its C++ objects at the boundary and rejects anything outside the schema.

Catalogue entry on the wire (example):

```json
{"version": 7,
 "devices": [{"id": "tv-living", "commands": [
   {"id": "volume", "topic": "home/living/tv/set",
    "params": {"level": {"type": "int", "min": 0, "max": 40}},
    "safety": "free", "idempotent": true}]}]}
```

## Decision rights and safety

Each command’s safety class decides which tier may run it; the host enforces this, not the model. The three classes are a proposal, and the class of each command is the owner’s decision.

| Safety class | Examples | Tier 0 rules | Tier 1 small model | Tier 2 agent |
| --- | --- | --- | --- | --- |
| free | TV volume, input, lights | executes | executes | executes |
| confirm | blinds, air conditioning power | executes exact rules only | escalates | executes with harness approval |
| restricted | door lock, heating limits, oven | never | never (escalates) | only with explicit human approval |

Trust boundaries:

- MQTT payloads are untrusted data, never instructions. A request can select a catalogue command; it cannot grant a right.
- mqttbroker enforces no topic ACLs. Any client on the network could publish to `assist/request` or a device topic. Run the broker on an isolated network, or add ACLs, before enabling confirm or restricted commands.
- Tier 2 keeps its own mqttmcp grants: an exact grant for `assist/escalate` as input, separate publish grants for its allowed outputs.

## Throughput and latency budget

Budgets depend on the hardware profile. The figures below are for the smallest profile, a Raspberry Pi 5: tier 1 decides in about 4–11 s per event, so it handles 5–15 model decisions per minute; tier 0 and tier 2 carry the rest. x86 and GPU hosts are faster. These are estimates from published Pi 5 speeds; M0 replaces them with measurements for each profile in use.

| Tier | Latency per event | Capacity | Bound that keeps it |
| --- | --- | --- | --- |
| 0 rules | under 10 ms | limited by the broker | exact topic and payload match only |
| 1 small model | 4–11 s with llama.cpp; less with LiteRT-LM | 5–15 decisions/min, one at a time | about 150 new prompt tokens and about 20 output tokens per event |
| 2 agent | depends on the service | parallel, limited by cost and rate limits | only escalated events |

How the tier 1 numbers arise:

- Gemma 4 E2B on a Pi 5 reads the prompt at 24 tokens/s with llama.cpp and 99 tokens/s with LiteRT-LM. It generates at 4 and 9 tokens/s respectively.
- 150 new tokens take 6 s or 1.5 s to read. 20 output tokens take 2–5 s.
- The catalogue sits in the fixed, cached prompt start. Keep it under about 1,500 tokens (around 5 KB): reading it once then takes 62 s or 15 s, and it stays cached afterwards.
- Generation on a Pi 5 or another CPU host is limited by memory bandwidth, so parallel model slots add no capacity; on a GPU host they do.

Overload: the tier 1 queue is bounded. What happens to an event beyond the bound (drop with a log entry, or escalate) is an open decision.

## Components and repositories

Only the host program is new; every other part exists and runs unchanged. The plan keeps mqttmcp between the host and the broker (option B), so its grants and admission limits stay a second barrier.

| Component | Runs on | Status | Repository |
| --- | --- | --- | --- |
| Host program (tiers 0 and 1) | local Linux host | new | MQTTSuite, name open |
| mqttmcp, host instance | local host, stdio launched by the host program | exists | MQTTSuite |
| mqttmcp, tier 2 instance | local host, HTTPS with a bearer token | exists | MQTTSuite |
| mqttbroker | any Linux host | exists | MQTTSuite |
| llama-server or LiteRT-LM | local host, or a GPU machine on the network | external | chosen after M0 |
| Tier 2 harness | desktop or cloud | exists | AISuite binding on `assist/escalate`, or Claude Channels |
| Catalogue | broker or file | data | owned by the installation |

The host is built on SNode.C: its MCP client talks to mqttmcp over stdio, and its HTTP client talks to the model server. Each mqttmcp instance is a separate consumer with its own client ID, session store and grants, as the mqttmcp guide requires.

## Milestones and gates

Five milestones run in order, and devices are switched only after a dry run proves the decisions on recorded events.

*Nothing acts on devices before the dry run passes.*

```mermaid
flowchart LR
  M0["M0 Measure<br/>candidate models per hardware profile"] -->|"gate: speed, accuracy measured per profile"| M1["M1 Dry run<br/>host, catalogue, log; no device actions"]
  M1 -->|"gate: decisions match the test set"| M2["M2 Act locally<br/>tier 0 rules and free commands live"]
  M2 -->|"gate: no unsafe action in the decision log"| M3["M3 Escalate<br/>tier 2 through assist/escalate"]
  M3 -->|"gate: replies correlate, deadlines hold"| M4["M4 Remote<br/>IR hub and the remote catalogue"]
```

M0 replaces the estimates in the throughput budget with measurements on each hardware profile in use, and picks runtime and model per profile. Each gate’s thresholds (latency, accuracy, size of the test set) are the owner’s to set before the milestone starts.

## Related work and the value of D

D is not more versatile across the board. It is more versatile in how the tiers are composed and in how commands are authorised, and less versatile in device coverage and user-facing features.

| Project | What it does | What D takes from it | Where D differs |
| --- | --- | --- | --- |
| [Home Assistant Assist, “prefer handling commands locally”](https://home-assistant.io/blog/2025/02/13/voice-chapter-9-speech-to-phrase) | Tries the built-in, non-AI intent agent before the LLM | Rules first, model second | Users report the fallback taking 30–60 s or skipping local handling; D makes escalation an explicit, tested contract |
| [Embedding pipeline on a Pi 5](https://community.home-assistant.io/t/embedding-based-voice-assistant-pipeline/991584) | pgvector match without a model, then a \~1B model that splits compound commands, then a stronger model; C++ binary | Nearly D’s tier structure; one-shot plans for compound commands | Inside Home Assistant; no safety classes; author reports 95% of commands under 500 ms, method not given |
| [home-llm](https://github.com/acon96/home-llm) | Fine-tuned 1B and 3B models plus a dataset for HA device control | Candidate models and seed data for the M1 test set | A model and an HA integration, not an architecture |
| [TinyAgent](https://arxiv.org/abs/2409.00608) | Small models fine-tuned to emit a whole function-calling plan; tool retrieval to shorten the prompt | Plan in one decision; only the relevant catalogue entries in the prompt | Desktop assistant, no IoT |
| [EMQX MCP server, MCP over MQTT](https://docs.emqx.com/en/emqx/latest/emqx-ai/mcp-over-mqtt/overview.html) | Lets MCP agents reach MQTT; MCP over MQTT uses the broker’s authentication and access control | The broker as the place where rights are enforced | D keeps MCP for the agent only; tiers 0–1 use plain topics |
| [Home Assistant MCP server and client](https://www.home-assistant.io/integrations/mcp%5Fserver/), [MCP Assist](https://community.home-assistant.io/t/mcp-assist-95-token-reduction-for-voice-assistants-with-local-cloud-llms/977977) | Agents control devices and read state; MCP Assist cuts the prompt by letting the model look entities up | Small prompts: the catalogue subset instead of every device | Exposure is set per entity; D classifies each command |
| [SAGE](https://arxiv.org/abs/2311.00772) | A large model runs a loop of actions; 75% on 50 hard tasks against 30% for earlier baselines | Tier 2 as the place for open-ended, multi-step work | D keeps the loop out of the local tiers |
| [Two-stage intent analysis, 2026](https://arxiv.org/pdf/2603.16207) | Argues that direct execution of model commands invents devices, and that iterative agents act too rashly or ask too often | Check every decision against the catalogue before acting | Supports D’s design |

Where D adds value:

- **Tiers are separate processes joined only by broker topics.** Each tier can be replaced, written in any language, and run on any machine; several local hosts or several tier-2 agents can take part. In the compared systems, tiers are stages of one pipeline in one program.
- **Requests are not only speech.** Any MQTT publisher (a sensor, an automation, another agent) can post on `assist/request`.
- **Rights are graded per command** (free, confirm, restricted) and enforced in code, not in the prompt. Home Assistant decides per entity, exposed or not.
- **The tier-2 agent sees events as they arrive** through mqttmcp (subscribe, wait, Claude Channels), so it can act unattended, not only answer a question.
- **Nothing acts before it is measured:** model choice, decision accuracy and safety each pass a gate.

Where others are ahead:

- **Devices:** Home Assistant brings thousands of integrations; D reaches only devices that speak MQTT, through a bridge or the IR hub.
- **Voice:** D has no speech pipeline.
- **Matching without a model:** the embedding pipeline matches requests in milliseconds; D’s tier 0 needs exact matches, and everything else costs a tier-1 call, estimated at about 5 s.
- **Trained models and data:** home-llm ships both.
- **Broker access control:** EMQX has it; mqttbroker does not.

Proposed, not decided: a nearest-neighbour match between tier 0 and tier 1 would close the latency gap. The search itself is negligible on a Pi: 200 catalogue entries with 384-dimensional vectors are 76,800 multiply-adds per request. The embedding model’s run time dominates and would be measured in M0.

## Open decisions

Ten decisions remain with the owner; the plan assumes the first option where one is named.

- [ ] Keep mqttmcp between host and broker (B), or let the host speak MQTT directly with its own allowlist (C)
- [ ] Catalogue location: retained topic `assist/catalogue`, or a file
- [ ] Safety class of each command, and who may confirm
- [ ] Tier 1 overload: drop with a log entry, or escalate
- [ ] Model runtime and model for each hardware profile, after the M0 measurements
- [ ] Name of the host program
- [ ] Broker trust: isolated network, or topic ACLs
- [ ] Tier 2 harness: Codex through AISuite, Claude Channels, or both
- [ ] Hardware profiles to qualify first, for example Pi 5, x86 without GPU, x86 with GPU
- [ ] IoT to AI: which device topics the host watches, and whether tier 1 may interpret events or only tiers 0 and 2

## Sources

- [Mastering edge AI on Raspberry Pi with LiteRT and Gemma](https://raspberrypi.com/news/mastering-edge-ai-on-raspberry-pi-with-litert-and-gemma) — Pi 5 prompt and generation speeds
- [Raspberry Pi’s new AI HAT adds 8GB of RAM for local LLMs](https://jeffgeerling.com/blog/2026/raspberry-pi-ai-hat-2) — CPU compared with the Hailo-10H
- [TinyLLM: small language models for agentic tasks on edge devices](https://arxiv.org/pdf/2511.22138) — tool-calling accuracy of small models
- [Building effective agents](https://www.anthropic.com/engineering/building-effective-agents) — workflows, routing and agents
