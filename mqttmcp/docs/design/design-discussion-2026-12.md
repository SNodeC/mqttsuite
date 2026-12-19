# Design discussion, December 2026: from the mqttmcp review to a universal AI–IoT system

This file records a design conversation between Volker Christian and Claude (December 2026) so it can be resumed later. It was written on 2026-12-19 from the conversation itself. The parts before the Raspberry Pi question survive only as a summary of a longer conversation, so they are condensed; everything after that point is recorded in detail. Wording attributed to Volker is quoted as he wrote it.

Companion documents in this folder:

- `universal-ai-iot-system-proposal.md`: the current proposal (not yet approved)
- `architecture-d-tiered-plan.md`: the earlier, superseded tiered plan, kept for its reasoning and numbers

## 1. Context: independent review of mqttmcp

Claude reviewed mqttmcp end to end (harness to mqttbroker and back), covering AISuite PR #96 (dd9983f) and MQTTSuite PR #88 (8484bfb).

**F1 (High), now closed.** An MQTT publication with a long topic (0x01 bytes) plus a 64 KiB payload made a later `mqtt_peek` exceed the stdio output limit, and mqttmcp then exited with status 0. A probe reproduced it: the log showed "stdio output limit exceeded", exit status 0, 513,349 inbox bytes. The fix came in two steps:

- Step 1, mqttmcp admission, commit 262f5d3: a publication is admitted only if `Q + max(N, U) + 512 ≤ maximum-output-bytes`, where Q is the quoted content size, N the content size and U the resource URI size; otherwise it is counted as dropped.
- Step 2, SNode.C branch `fix/mcp-response-capacity` (460ab53, 820562f) and mqttsuite 6498b7d:
  - connection-owned `getDisconnectError()` and `closeWithError(int)`;
  - `Mcp::serialize` replaces an oversized response with a correlated -32603 error and reports `Completion::Rejected`;
  - ENOBUFS (queue congestion) is kept apart from EMSGSIZE (frame too large);
  - mqttmcp's stdio disconnect handling: 0, EPIPE and ECONNRESET stop normally, anything else calls `fail()`.
- Qualification: SNode.C CTest 472/472, MQTTSuite 17/17, AISuite 36/36, each in the standard and the sanitizer build; controller interoperability passed. Classification B (ABI), for v5.1.0.
- Non-blocking remark: readTimeout records 0 during shutdown, while writeTimeout always records ETIMEDOUT.

**Still open from the review (not acted on yet):**

- F2 (AISuite): clock skew, `Observations.cpp:336`, `receivedMs > now`.
- F3 (AISuite): a stale backlog is drained only one item per cooldown.
- D1: recovery from temporary problems, for unattended operation.
- D2: consumer tools that the model can see can steal events.
- D3: QoS 1 and a persistent session for unattended profiles.
- D4: a provider gate for context and turns.
- Low priority: the bearer-token comparison is not constant-time; codex-mqtt-run needs bash ≥ 5.1 and CURL_CA_BUNDLE for a private CA; codex-bridge-client calls `atNextTick` without a RUNNING guard (pre-existing).

**Pending release work:** a new PR for SNode.C `fix/mcp-response-capacity`; pushing PR #88 at 6498b7d; the coordinated rebuild for v5.1.0. None of this was requested yet.

## 2. Small language models on a Raspberry Pi for mqttmcp

Question: "Are there some llm modules capable to run on an raspberry pi and could be used for the mqttmcp?"

Findings:

- Runtimes: llama.cpp (llama-server) or Ollama, and LiteRT-LM.
- Candidate models: Qwen3 1.7B and 4B, xLAM-2, LFM2.5 2.6B, Gemma 4 E2B, Gemma 3 4B.
- The Raspberry Pi AI HAT+ 2 (Hailo-10H) is slower than the Pi 5's own CPU for language models.
- MCP hosts that drive a local model: ollmcp is maintained; mcphost is no longer maintained.
- Published Pi 5 speeds (Gemma 4 E2B): prompt reading at 24 tokens/s with llama.cpp and 99 tokens/s with LiteRT-LM; generation at 4 and 9 tokens/s.

Four architectures were proposed. As far as they can be reconstructed:

- A: a generic MCP harness (for example ollmcp) driving a small local model that calls mqttmcp's tools;
- B: a dedicated host program that reaches the broker through mqttmcp;
- C: the same host program speaking MQTT directly;
- D: a tiered design.

Claude rated D as the most conforming to established AI architectures, using the taxonomy of workflows, routing and agents from Anthropic's "Building effective agents". Asked for the best design "not because of simplicity but because of flexibility, throughput and capabilities", Claude recommended D with three tiers: rules (0), one small model (1), an agent (2).

- Volker: "Tier 0 is fine!"
- Volker: "Do now a more concrete planing of D" → the Claude Doc "Architecture D" (now `architecture-d-tiered-plan.md`).

## 3. Questions about D, and the answers given

**"Is the host program you proposed a harness?"**
Not in the usual sense. A harness (Codex CLI, Claude Code, ollmcp) runs a loop in which the model picks tool calls. The host program runs one call: code decides the control flow, and the model fills one slot whose output is fixed by a grammar. That makes it a routing workflow, not an agent. The harnesses in D are tier 2 and the M0 measurement setup. Cost argument: a harness sends mqttmcp's full tools/list (measured 7,651 bytes for 8 tools, about 1,900 tokens) on every request; the host program sends only the catalogue entries that matter. Claude suggested a clearer name than "host program", such as "tier dispatcher"; no decision yet.

**"Why not creating an iot harness?"**
A generic loop on the weakest model costs the most. Estimates for a 1.7B model on a Pi 5 (60 tokens/s reading, 10 tokens/s generating), for a three-action request:

- loop: 4 turns, about 26 s, chance that all decisions are right 0.9⁴ ≈ 0.66;
- one-shot plan: about 8.5 s, ≈ 0.9.

In IoT, code can take over the loop's jobs: device state injected into the prompt replaces the read turns, a plan of catalogue actions replaces the multi-step loop, code checks the effects afterwards, and tier 2 handles open-ended requests. Proposal: build the host program as an IoT harness whose turn limit defaults to 1. Question left open: should tier 1 output (a) a single choice, (b) a plan of up to n actions, or (c) a bounded loop?

**"Who is the mcp client?"**
Tiers 0 and 1: the host program, over stdio to its own mqttmcp. Tier 2: the harness (Codex CLI via AISuite, or Claude Code with Channels) over HTTPS. llama-server is not part of MCP, and a model never is the client. Naming clash: in MCP terms the "host" is the application that contains the clients. For tiers 0 and 1 the MCP hop might be removable (option C: direct MQTT); this is still an open decision.

**"Which simmilar projects already exist?"**

- Home Assistant Assist, with "prefer handling commands locally" and an LLM fallback;
- an embedding pipeline in C++ on a Pi 5 (pgvector match, then a ~1B model, then a larger model; the closest structurally);
- home-llm (fine-tuned 1B and 3B models plus a dataset);
- TinyAgent (one-shot function-calling plans, tool retrieval);
- EMQX's MCP server and MCP over MQTT (access control in the broker);
- Home Assistant's MCP server and client, and MCP Assist (prompt cut from about 12,000 to about 400 tokens);
- SAGE (an agent loop with a large model, 75% against 30% on 50 hard tasks);
- a 2026 paper on two-stage intent analysis (direct execution makes the model invent devices).

**"Is D more versatile than others? Where is the value of D?"**
D is more versatile in how its tiers compose (separate processes joined by broker topics), in who can make a request (any MQTT publisher), in per-command safety classes and in event-driven agents. It is less versatile in device coverage, voice, model-free fuzzy matching and broker access control. A "Related work and the value of D" section was added to the D document.

**"So worth working on d? Size? Snode.c? Self control?"**

- Worth it: as the brain of the universal remote and as a SNode.C application, not as a replacement for Home Assistant. M0 is cheap and decides with measurements.
- Size of the host program: about 2,350 lines plus tests. The broker's topic access control would add about 600–1,000 lines.
- SNode.C: only existing MQTT, HTTP, timer and TLS facilities are needed, so no core change is expected.
- Self-control: tiers 0 and 1 stay local. The system must never be able to change its own rights (`assist/catalogue`), which needs access control in the broker.

## 4. Scope changes by Volker

These are requirements Volker stated, in order:

1. "This must not be a pi only app. It must be a general linux solution for ai to iot and vice versa"
   → D was changed to "tiered AI–IoT bridge for Linux", with hardware profiles, both directions and two new open decisions.
2. "This must not only restricted to home automation. It must be a generic system capable of doing all iot ai scenarios."
   → Claude proposed a generic model (things, capabilities, observations, history, situations, deciders, decisions, derived facts, policy), with two numbers deciding where AI may sit:
   - deadline: a 10 Hz loop has 100 ms, and a small model on a Pi takes 4–11 s;
   - rate: 1,000 signals at 1 Hz are 86.4 million observations a day, against 7,200–21,600 model decisions a day.

   Also suggested: reuse W3C WoT Thing Descriptions and Sparkplug B instead of inventing a format.
3. "So it must be "turing complete" of course in quotes but in an iot-ai sense."
   → Eight primitives were proposed: Observe, Remember, Detect, Decide, Emit, Act, Describe, Reconfigure. Composition is closed (everything emitted can be observed), and every scenario class has a composition. Tiers become a deployment pattern. Because safety of arbitrary compositions is undecidable (Rice's theorem), it is enforced at every effect at run time: policy, causal depth, rate limits, budgets, approval, dry run.
4. "Do a investigation of that ideas in much more details and do a proposal for such a system. Universal in function and universal in deployment."
   → The Claude Doc "Universal AI–IoT system — investigation and proposal" (now `universal-ai-iot-system-proposal.md`).

## 5. Decisions still open

From the universal proposal (the full list is in its "Open decisions" section):

1. The eight primitives, and tiers as a deployment pattern.
2. Description format: WoT Thing Descriptions plus a Sparkplug B adapter, or an own format.
3. History: built in, an external time-series database, or both.
4. Reconfigure in scope from the start.
5. One binary with roles, or one binary per role.
6. Topic access control in mqttbroker, or isolated networks only.
7. Relation to the parked process-orchestration framework (generalised core-ci), which shares the same principles: append-only facts, deciders free of effects, effects after the record, one binary from an OpenWrt router upward.
8. Name of the system and of its topic root.
9. Hardware profiles to qualify first.
10. Federation bridge: an existing MQTTSuite tool or a new one.
11. Causal depth limit and default rate limits.
12. Hard real-time control out of scope.
13. Reference scenarios for the last milestone.

Earlier questions that are still unanswered:

- The tier-1 output contract: single choice, plan, or bounded loop.
- Whether to rename the D document.

## 6. Notes found while saving this record

- MQTTSuite already contains `mqttbridge` and `mqttstore`. They are candidates for the federation bridge (decision 10) and possibly for history (decision 3), and should be checked before anything new is planned.
- When these files were added, the working tree of this checkout already had uncommitted changes in other files. They were left untouched.

## 7. Links

- Universal proposal (Claude Doc): https://claude.ai/artifact/YBYFjQ4bJQ97LL6hzwGFb9
- Architecture D plan (Claude Doc): https://claude.ai/artifact/WFsigveH8x2Uv7Eu46VJqN
