# Universal AI–IoT system — investigation and proposal

> This is a design proposal by Volker Christian. Its acceptance criteria and implementation choices are open for review.

The proposed runtime would connect eight primitives over MQTT. The design asks whether one policy gate could check every proposed physical effect. **That gate is a research proposal.** MQTTMCP currently checks a requested publication against its grants. Neither a grant nor an acknowledgement verifies plant safety.

## Requirements

Treat each row as a hypothesis about the scenario set below. A counterexample rejects the corresponding claim. Passing the set establishes coverage only for the tested combinations of device, capacity, placement and timing.

| Id | Requirement | Acceptance test |
| --- | --- | --- |
| F1 | Expressiveness: every scenario class is a composition of primitives | Each scenario class in the next section is built as configuration, with no new core code |
| F2 | Open world: new kinds of things and deciders join without core changes | A new device type and a new model kind are added through descriptions and adapters only |
| F3 | Both directions: AI to IoT and IoT to AI are symmetric | Requests become actions, and observations become derived facts, through the same primitives |
| F4 | Guarantees survive every composition | Policy, provenance, bounded feedback and deadlines hold in randomised compositions, checked at run time |
| D1 | Hardware: the same programs from an OpenWrt router to a cloud host | One build per architecture; profiles differ in configuration, not code |
| D2 | Placement: any component on any host | Moving a decider to another host changes only its placement entry |
| D3 | Scale: one host up to a federation of sites | Two sites exchange facts through bridged brokers by topic prefix |
| D4 | Autonomy: works offline, the cloud is optional | A site cut off for 24 h keeps deciding and acting within its local deciders |
| D5 | Packaging: delivered through the existing SNode.C package feeds | Debian and OpenWrt packages install and start with one configuration file |

### What would disprove the design?

| Trial and owner | Proposed bound and counterexample |
| --- | --- |
| F1–F3, integration developer | Replay the six greenhouse samples and one unfamiliar meter format through a new adapter. Verify each normalized observation and requested output. A change to the runtime to recognize the meter disproves configuration-only composition for this pair. |
| F4, controller owner | Give a simulated dose a unique identity and a five-second validity window. Duplicate it, delay a copy beyond the deadline and interrupt the acknowledgement. A second dose, a late dose or a restart that forgets the first invalidates the gate. |
| D1–D3, deployment engineer | Record models, ABI, memory ceilings and measured link latency on a router and a Linux host. Move the meter decision across two sites. A host-specific source patch, lost provenance or an exceeded budget fails this placement. |
| D4, site operator | Disconnect the uplink for 24 hours. Log local decisions, queue occupancy and storage use. On reconnection reject expired actions. A cloud dependency that blocks a required local decision fails autonomy. |
| D5, package maintainer | On clean target images install the proposed packages, start the same scenario and verify a single response after restart. A missing runtime dependency fails the packaging test. |

The five-second window is an experimental assumption. Record clock uncertainty, queue delay and transport time separately from inference. Repeat with a cold model. If the upper bound exceeds the allowed response time, keep the loop in device firmware or a PLC.

## Scenario space

Thirteen scenario classes span AI–IoT work across domains (home, building, factory, farm, fleet, energy). Their deadlines range from milliseconds to days, so no single kind of decider can serve them all.

| Scenario class | Direction | Trigger | AI role | Output | Deadline |
| --- | --- | --- | --- | --- | --- |
| Command in natural language | AI to IoT | human request | interpret | action on a thing | 1–10 s |
| Alarm triage | both | event | classify, explain | notification, ticket, action | seconds to minutes |
| Anomaly detection | IoT to AI | window of values | score | derived signal | seconds to minutes |
| Forecast, predictive maintenance | IoT to AI | schedule plus history | predict | forecast, work order | hours to days |
| Supervisory control, optimisation | both | history plus a goal | choose set points | bounded action | minutes |
| Perception (camera, audio) | IoT to AI | media reference | classify | event | under 1 s, at the edge |
| Report, summary | IoT to AI | schedule | summarise | text | hours |
| Question about the data | both | human question | query history, answer | answer | seconds to minutes |
| State mirror (digital twin) | IoT to AI | every change | none | current state per thing | milliseconds |
| Rule and policy authoring | AI to system | goal | propose | configuration change, approved | human time |
| Fleet rollout (configuration, firmware) | AI to IoT | a release | plan, stage | staged actions | minutes to hours |
| Coordination between agents | AI to AI | derived facts | negotiate | facts, actions | seconds to minutes |
| Human approval | human in the loop | proposed action | none | approval fact | minutes |

The classes differ in only four dimensions: what triggers a decision, how much history it needs, how fast it must be, and whether it changes the physical world. The primitives below are chosen along exactly these dimensions.

## Cost model

Two numbers decide where AI may sit: a decider’s latency against the situation’s deadline, and the observation rate against what language models can read. The reference load is 1,000 signals at 1 Hz; latency figures marked as estimates are replaced by measurements per hardware profile.

Decider latency classes:

| Decider kind | Latency per decision | Source |
| --- | --- | --- |
| Rule (condition over values or a window) | under 10 ms | estimate |
| Classical model (anomaly detector, classifier, forecaster) | 0.1–10 ms on a CPU | estimate |
| Small language model, Raspberry Pi 5 | 4–11 s | published Pi 5 speeds |
| Small language model, GPU host | 0.3–1 s | estimate |
| Remote agent (large model) | 5–60 s | estimate |
| Human | minutes | — |

Load and resources:

| Quantity | Value | Consequence |
| --- | --- | --- |
| Observations | 1,000 /s = 86.4 million a day | Language models never see raw observations |
| Language-model capacity on a Pi 5 | 7,200–21,600 decisions a day | Rules and classical models must reduce the input 4,000–12,000 times; models see situations |
| Rule evaluation, 10 conditions per observation at about 2 µs each | 20 ms CPU per second, 2% of one core | Rules run even on a router |
| Raw history, 16 bytes per observation | 1.4 GB a day, 505 GB a year | Raw history lives on big hosts only, or for a bounded window |
| One-minute aggregates, 32 bytes each | 46 MB a day, 16.8 GB a year | A Pi keeps a year of aggregates |
| Bus traffic, about 60 bytes per message | 60 KB/s, 5.2 GB a day | Raw observations stay on the site |
| Aggregates sent upstream | about 1.3 KB/s, 109 MB a day | Sites share aggregates and situations, about 47 times less |
| Provenance envelope, about 100 bytes | only on derived facts | At 1% derived facts: 1 KB/s, negligible |
| Escalations queued during a 24 h outage, 100 an hour at 1 KB | 2.4 MB | A cut-off site loses nothing it needs to send later |

The deadline rule follows directly: a situation may only go to deciders whose measured 99th-percentile latency is below its deadline. A 10 Hz loop has 100 ms, so only rules and classical models qualify; a language model on a Pi is 40–110 times too slow and can only set the loop’s parameters.

## Domain model

Twelve facts describe every scenario; at run time they are C++ classes, and JSON appears only on the wire. Observations are append-only, and all state is derived from them.

| Fact | Holds | Related to |
| --- | --- | --- |
| Thing | identity, description, site; physical (sensor, machine, vehicle, gateway) or virtual (a model, a human interface, another site) | offers capabilities |
| Capability | a property (readable value), an action (invocable) or an event (emitted); type, unit, bounds | belongs to one thing |
| Observation | value, time, quality, source topic | of one property or event |
| History | observations kept per signal: a raw window and aggregates, each with a retention | covers one signal |
| Situation | a condition that needs a decision: threshold, window, pattern, schedule, request; with a deadline | raised from observations or derived facts |
| Decider | a rule, a classical model, a language model, a remote agent or a human; with measured latency and cost | decides situations |
| Decision | act, derive, escalate or ignore; reason, inputs, timings | exactly one per situation |
| Derived fact | a new observation produced by a decider: score, class, forecast, summary, answer | carries provenance and causal depth |
| Action invocation | the action, its parameters, its outcome | results from an act decision, passed by the effect gate |
| Policy | per action: allowed deciders, bounds, rate limit, approval rule | governs action invocations |
| Approval | who approved which proposed invocation, when | required by a policy |
| Placement | which component runs on which host, and which broker it uses | one entry per component |

Invariants:

1. Every situation ends in exactly one recorded decision; nothing is dropped silently.
2. Only the effect gate invokes actions. Every invocation, including a reconfiguration, passes its policy at the moment of execution.
3. Deciders are free of effects: they read facts and return decisions. All input and output on things happens in the gate after the decision is recorded.
4. Every derived fact names its decider, version, inputs and causal depth; a fact beyond the depth limit is discarded and counted.
5. A situation goes only to deciders whose measured 99th-percentile latency fits its deadline.
6. Every invocation respects its bounds and rate limit.
7. Components address each other only by thing and topic, never by host, so any placement is valid.
8. An uncertain invocation (acknowledgement timeout, disconnect) is never resent automatically.
9. Every fact is kept for as long as its profile’s retention allows; anything shed is counted, never silently lost.

## Primitives and composition

Eight primitives form the basis. Every scenario class is a composition of them, and the composition is closed: whatever one primitive emits, another can observe.

| Primitive | Does | Counterpart in computation |
| --- | --- | --- |
| Observe | subscribe to a signal | input |
| Remember | keep history and state, with retention | memory |
| Detect | turn a condition over observations or history into a situation | branching |
| Decide | map a situation to a decision, by rule, model, agent or human | computation |
| Emit | publish a derived fact on the bus | composition |
| Act | invoke an action through the effect gate | effect |
| Describe | announce a thing’s capabilities | open world |
| Reconfigure | change situations, rules, deciders or placement, as data on the bus | reflection |

Coverage, one composition per scenario class:

| Scenario class | Composition |
| --- | --- |
| Command in natural language | Observe(human) → Detect(request) → Decide(language model) → Act |
| Alarm triage | Observe → Detect(threshold) → Decide(classifier) → Emit(severity) → Detect → Decide(agent) → Act(ticket) |
| Anomaly detection | Observe → Remember(window) → Detect(window full) → Decide(detector) → Emit(score) |
| Forecast, predictive maintenance | Detect(schedule) → Remember → Decide(forecaster) → Emit(forecast) → Detect(threshold) → Act(work order) |
| Supervisory control | Remember + Emit(forecast) → Detect(goal deviation) → Decide(agent) → Act(set point within bounds) |
| Perception | Observe(media reference) → Decide(edge classifier) → Emit(event) |
| Report, summary | Detect(schedule) → Remember → Decide(language model) → Emit(text) |
| Question about the data | Observe(human) → Detect(request) → Decide(agent, reads Remember) → Emit(answer) |
| State mirror | Observe → Remember(last value) |
| Rule and policy authoring | Decide(agent) → Act(Reconfigure), with approval |
| Fleet rollout | Detect(release) → Decide(planner) → Act(staged, per thing) → Observe(outcome) |
| Coordination between agents | Emit(fact) → Detect at another decider → Decide → Emit |
| Human approval | Act proposed → Detect(approval needed) → Decide(human) → Emit(approval) → Act |

Strict Turing completeness comes cheaply and is not the point: Remember holds counters, Detect tests a counter for zero, and Emit loops back, which is a Minsky counter machine. What matters is that every scenario is expressible *and* the invariants hold in every composition.

Escalation is Emit(situation) followed by Detect at a slower, stronger decider. Rules, small models and agents become a deployment pattern, deciders ordered by latency and cost, so the tier contract and the escalation and result topics of the earlier plan are no longer needed.

## Safety under universality

Safety is enforced at every effect, at run time, because it cannot be proven from the compositions. By Rice’s theorem, whether an arbitrary composition of state, branching and loops ever reaches a dangerous action is undecidable. The same answer exists in safe reinforcement learning: a [shield](https://arxiv.org/abs/1708.08611) monitors the actions a learning agent proposes and blocks the unsafe ones before they reach the environment. The effect gate is that shield, placed after every decider.

Guards in the effect gate:

| Guard | Rule | Number |
| --- | --- | --- |
| Policy | the action’s allowed deciders, bounds and approval rule are checked at execution | every invocation |
| Rate limit | per action and per thing | two deciders reacting to each other every 5 s make 720 actions an hour; a limit of 1 per 10 min caps it at 6 |
| Causal depth | each Emit adds 1; beyond the limit the fact is discarded and counted | proposed limit 8 |
| Budget | each decider has a call budget per hour, so a loop cannot exhaust a model or a paid agent | per decider |
| Approval | restricted actions wait for an approval fact from a human | per policy |
| Dry run | a whole site or one decider can run with decisions recorded but not executed | used at every milestone gate |

Trust boundaries:

- Payloads are data, never instructions. A language model’s output is parsed into a typed decision; text cannot grant a right.
- The gate is only a guarantee if nothing else can publish to action topics. mqttbroker has no topic access control today, so either topic ACLs are added to mqttbroker or each site runs its broker on an isolated network. Topic ACLs are the only option that also holds for federated sites.
- Reconfiguration is itself an action and passes the gate: an agent may propose a new rule, but a policy decides whether it needs approval. No decider can change its own policy.

## Deployment universality

A deployment is a list of placement entries, one per component, plus a broker per site; because components address only things and topics (invariant 7), every placement is valid. The proposal is one binary whose roles are switched on by configuration, so the smallest host runs a subset of the same code as the largest.

| Profile | Typical resources | Roles it runs |
| --- | --- | --- |
| OpenWrt router or gateway | 128–512 MB RAM, tens of MB flash | broker, registry, rules, effect gate, bridge; journal forwarded |
| Raspberry Pi class | 4–16 GB RAM, SSD | + history with a year of aggregates, classical models, a small language model |
| x86 server | 16–128 GB RAM, optional GPU | + raw history, faster language models, more sites’ aggregates |
| Data centre or cloud | elastic | + remote agents, history across the fleet, deciders that span sites |

Federation: each site has its own broker, and a bridge forwards topics by prefix. Upward go aggregates, situations, derived facts and the journal; downward go decisions and reconfigurations. Raw observations stay on the site unless a placement asks for them, which keeps upstream traffic about 47 times lower (cost model).

Partitions: a site cut off from the others keeps its own gate, rules and local models. A situation that needs a remote decider is queued with QoS 1 and a persistent session while its deadline allows; when the deadline passes, the situation’s declared fallback applies: ignore, a default action, or hold. A day of queued escalations is about 2.4 MB.

Time: deadlines are judged on the deciding host’s monotonic clock. Every fact carries both its producer’s time and its receive time, because hosts’ clocks drift apart; the receive time decides, the producer time is recorded.

## Architecture

One runtime, the same on every host, holds seven components; the only way from a decision to the physical world runs through the effect gate.

*Every effect passes the gate; everything else is a fact on the bus.*

```mermaid
flowchart TB
  subgraph runtime["Runtime: the same binary on every host"]
    direction LR
    se["Situation engine<br/>Detect: windows, schedules, requests"] --> dh["Decider host<br/>rules, models, agents, humans"]
    dh --> eg["Effect gate<br/>policy, rate, depth, approval"]
    eg --> dj["Decision journal<br/>append-only, every fact kept"]
    hi["History<br/>Remember: windows and aggregates"] --> se
    dh <--> ms["Model servers (separate process)<br/>llama-server, ML; same or other host"]
    rg["Registry<br/>descriptions, policies, placement"] -->|policies| eg
  end
  bus[["MQTT bus: one mqttbroker per site, bridged by topic prefix"]]
  bus --> hi
  bus --> rg
  eg --> bus
  bus <--> th["Things<br/>devices, gateways"]
  bus <--> ra["Remote agents<br/>via mqttmcp, HTTPS"]
  bus <--> hu["Humans<br/>approvals, questions"]
  bus <--> os["Other sites<br/>bridged brokers"]
```

Observations arrive from the bus into history, situations are detected over them, deciders decide, and the gate either executes on the bus or rejects; every decision lands in the journal. Remote agents, humans and other sites are things on the same bus.

| Component | Responsibility | Reuses | New lines (estimate) |
| --- | --- | --- | --- |
| Bus and registry | subscriptions, descriptions, policies, placement | SNode.C MQTT client | 1,200 |
| History | windows, aggregates, retention | — | 1,200 |
| Situation engine | conditions, windows, schedules, deadlines, fallbacks | — | 1,500 |
| Decider host | rule evaluation; adapters to model servers, agents and humans | SNode.C HTTP client, mqttmcp | 1,500 |
| Effect gate | policy, bounds, rate, depth, budget, approval, dry run | — | 800 |
| Decision journal | append-only record of every decision | — | 400 |
| Roles and configuration | which components run on this host | SNode.C configuration | 400 |
| **Runtime total** |  |  | **about 7,000**, plus a similar amount of tests |
| Outside the runtime | topic ACLs in mqttbroker; history queries in mqttmcp; Sparkplug B adapter | MQTTSuite | 600–1,000; about 300; about 800 |

## Wire contracts

Device topics stay as they are; the system adds its own topics under one root and describes devices with an existing standard instead of a new format. The root name `aiot` below is a placeholder.

| Topic | Retained | QoS | Content |
| --- | --- | --- | --- |
| `aiot/<site>/thing/<thing>/description` | yes | 1 | the thing’s description |
| `aiot/<site>/fact/<decider>/<kind>` | per kind | 1 | derived facts with their envelope |
| `aiot/<site>/situation/<kind>` | no | 1 | situations, with deadline and fallback |
| `aiot/<site>/decision` | no | 1 | the journal stream |
| `aiot/<site>/approval/<invocation>` | no | 1 | approval facts |
| `aiot/<site>/config/<component>` | yes | 1 | situations, rules, policies, placement; written only through the gate |
| device topics, e.g. `plant/line3/press/temp` | as today | as declared | observations and actions, untouched |

Descriptions: [W3C WoT Thing Descriptions](https://www.w3.org/TR/wot-thing-description/) are the native format. They model a thing as properties, actions and events, which is the capability model above, and their [MQTT binding](https://w3c.github.io/wot-binding-templates/bindings/protocols/mqtt) describes MQTT endpoints and payloads. [Sparkplug B](https://www.eclipse.org/tahu/spec/sparkplug_spec.pdf) devices are mapped by an adapter: their birth certificates declare all metrics with names, types and initial values, from which the adapter writes a Thing Description. Devices with plain topics get a hand-written description.

Envelope: mqttbroker speaks MQTT 3.1.1, which has no user properties, so provenance travels in the payload, and only on derived facts, situations and decisions. It holds the fact’s id, the decider and its version, the input ids, the causal depth, the producer time and the value, about 100 bytes. Raw observations carry no envelope; their topic and receive time are their provenance.

QoS: observations use QoS 0 unless their description declares otherwise; everything the system itself produces uses QoS 1 with persistent sessions.

Media: images and audio never travel on the bus. The bus carries a reference and a hash; the media lives in a file or object store on the site.

## Related work

Each existing system is universal along one axis; none combines composition, AI deciders with deadlines, an effect gate and a deployment range from router to cloud in one small runtime.

| System | Universal in function | Universal in deployment | What the proposal takes | Gap |
| --- | --- | --- | --- | --- |
| [Node-RED](https://nodered.org/about) | yes: flow-based programming, nodes wired into flows | Node.js runtime on a Raspberry Pi or in the cloud | composition as configuration | no effect gate, provenance, deadlines or federation |
| [EdgeX Foundry](https://www.edgexfoundry.org/software) with [eKuiper](https://docs.edgexfoundry.org/4.0/microservices/support/eKuiper/Ch-eKuiper) | rules in SQL over streams; eKuiper reports about 12k events/s on edge hardware | platform-agnostic microservices | stream rules as the Detect primitive | many services per host; AI deciders not first-class |
| [Eclipse Ditto](https://eclipse.dev/ditto/) | digital twins with fine-grained policy per API call; domain-agnostic | scales out in clusters | policy per thing and per part of a thing | a twin store, not a decision runtime; too large for routers |
| [AWS IoT Greengrass](https://docs.aws.amazon.com/greengrass/v2/developerguide/how-it-works.html) | components extend edge devices | local MQTT broker plus a bridge to the cloud | deployment as components, bridge by topic mapping | tied to one cloud vendor |
| [W3C WoT Thing Description](https://www.w3.org/TR/wot-thing-description/) | describes any thing as properties, actions, events | standard, transport bindings incl. MQTT | the native description format | a description, not a runtime |
| [Sparkplug B](https://www.eclipse.org/tahu/spec/sparkplug_spec.pdf) | industrial state management over MQTT | standard | adapter for industrial devices | no decisions |
| [Shielded learning](https://arxiv.org/abs/1708.08611) | blocks unsafe actions at run time | — | the effect gate | theory, not a system |
| Home Assistant with LLM agents | home control, rules first, LLM fallback | one home server | rules before models | one domain, per-entity exposure only |
| The parked process-orchestration framework (own) | facts, availability, priorities; deciding hooks free of effects, effects in adapters after commit | one binary from OpenWrt router to Pi | the same principles: append-only facts, pure deciders, effects after the record | its IoT application is this system; the relation is an open decision |

## Build plan

Six milestones run in order, each ending at a measured gate; nothing acts on a thing before M1 shows that no effect can bypass the gate.

*Effects go live only after the gate is proven.*

```mermaid
flowchart LR
  M0["M0 Kernel<br/>bus, registry, history, journal"] -->|"gate: replay rebuilds every state"| M1["M1 Gate<br/>situations, rules, effect gate, dry run"]
  M1 -->|"gate: no effect bypasses the gate"| M2["M2 Models<br/>classical and language models"]
  M2 -->|"gate: deadlines hold at p99"| M3["M3 Agents<br/>agents via mqttmcp, approvals"]
  M3 -->|"gate: approvals enforced"| M4["M4 Federate<br/>bridges, profiles, partitions"]
  M4 -->|"gate: site runs 24 h cut off"| M5["M5 Prove<br/>reference scenarios, configuration only"]
```

What each milestone reuses:

- **M0** builds on the SNode.C MQTT client and mqttbroker; its gate replays the journal and must rebuild every derived state.
- **M1** needs topic ACLs in mqttbroker, or isolated site networks, before any effect goes live outside a dry run.
- **M2** uses llama-server and a classical-model runtime as external model servers, measured on each hardware profile; the measurements replace the estimates in the cost model.
- **M3** reuses mqttmcp for remote agents and adds history queries to it.
- **M4** ships through the existing SNode.C package feeds, Debian and OpenWrt.
- **M5** proves universality by building reference scenarios as configuration only; the universal remote is one candidate, next to an industrial and a fleet scenario (open decision).

## Open decisions

Thirteen decisions are the owner’s; the proposal assumes the first option where one is named.

- [ ] The eight primitives, and tiers as a deployment pattern instead of a mechanism
- [ ] Description format: WoT Thing Descriptions natively with a Sparkplug B adapter, or an own format
- [ ] History: built into the runtime (aggregates plus a raw window), behind an interface for an external time-series database, or both
- [ ] Reconfigure in scope from the start, as an action that needs approval
- [ ] One binary with roles switched on by configuration, or one binary per role
- [ ] Broker authorization: topic ACLs in mqttbroker, or isolated site networks only
- [ ] Relation to the parked process-orchestration framework: standalone, an application of it, or a shared kernel
- [ ] Name of the system and of its topic root
- [ ] Hardware profiles to qualify first
- [ ] Federation bridge: an existing MQTTSuite tool, if one fits, or a new one
- [ ] Causal depth limit and default rate limits
- [ ] Hard real-time control confirmed out of scope; the system supervises loops by their parameters
- [ ] Reference scenarios that prove universality at the last milestone

## Sources

- [Web of Things (WoT) Thing Description](https://www.w3.org/TR/wot-thing-description/) and its [MQTT binding](https://w3c.github.io/wot-binding-templates/bindings/protocols/mqtt)
- [Web of Things Binding Templates, 2020](https://www.w3.org/TR/2020/NOTE-wot-binding-templates-20200130) — property, action and event affordances
- [Sparkplug specification 3.0.0](https://www.eclipse.org/tahu/spec/sparkplug_spec.pdf) and [MQTT Sparkplug B with Node-RED](https://flowfuse.com/blog/2024/08/using-mqtt-sparkplugb-with-node-red/) — birth certificates
- [Safe Reinforcement Learning via Shielding](https://arxiv.org/abs/1708.08611) and [Shields for Safe Reinforcement Learning](https://cacm.acm.org/research/shields-for-safe-reinforcement-learning)
- [Node-RED, about](https://nodered.org/about)
- [EdgeX Foundry platform](https://www.edgexfoundry.org/software) and [eKuiper rules engine](https://docs.edgexfoundry.org/4.0/microservices/support/eKuiper/Ch-eKuiper)
- [Eclipse Ditto](https://eclipse.dev/ditto/)
- [How AWS IoT Greengrass works](https://docs.aws.amazon.com/greengrass/v2/developerguide/how-it-works.html) and its [MQTT bridge](https://docs.aws.amazon.com/greengrass/v2/developerguide/mqtt-bridge-component.html)
- [Mastering edge AI on Raspberry Pi with LiteRT and Gemma](https://raspberrypi.com/news/mastering-edge-ai-on-raspberry-pi-with-litert-and-gemma) — Pi 5 language-model speeds
