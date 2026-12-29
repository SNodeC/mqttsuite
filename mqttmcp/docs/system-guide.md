# MQTTMCP — System Guide

*Architecture and behavior of interactive and event-driven AI applications*

Copyright © 2026 Volker Christian · [me@vchrist.at](mailto:me@vchrist.at)

An MQTT subscriber has seen a measurement. The AI application has finished a turn. A second subscriber, listening for the answer, has received nothing. All three reports can be accurate.

To explain this outcome we need to follow two journeys. On the way in, a publication becomes available to an application and may reach a particular conversation. On the way out, a decision in that conversation may cause one or more new publications. Different components initiate the two journeys. Each has its own evidence of success.

This guide follows the state that connects them. It begins at the broker, looks inside MQTTMCP and then follows an observation through the AI application. The same account explains what changes when the processes move to different machines, a person takes control or a connection fails.

Keep the [Quickstart](quickstart.md) alongside this guide if you want to follow a real exchange. Chapter 9 there shows where to send the measurement and where to listen. Here we follow the two roof shades in detail. The [Bootstrap Guide](bootstrap/MQTTMCP-bootstrap.md) shows how the same programs can start in different arrangements.

## 1. Why connect MQTT and AI?

A greenhouse has two independently adjustable shades. The grower wants to limit heat while admitting useful light. An air temperature of 34.8 °C tells us why the grower is concerned. It tells us very little about which shade to move. The irradiance above the east shade is 180 W/m². Above the west shade it is 820 W/m².

A useful answer has two audiences. The grower wants the reasoning. Each shade controller needs a target for its own section of the roof. A large language model (LLM) can interpret the readings in the light of a changing brief, explain a trade-off and request different outputs for those audiences.

![This example controls only the shades. Each percentage shows how far to lower a shade from the ridge. The west bed gets more afternoon sun.](figures/greenhouse-monitoring.svg)

The percentages are illustrative decisions. A different brief, such as protecting newly transplanted seedlings, can change both targets without changing a sensor or its MQTT client. A prescribed control law, by contrast, belongs in a controller that can enforce it consistently.

**MQTTMCP** lets the application participate in this existing exchange. It receives ordinary MQTT publications and makes selected operations available through the Model Context Protocol (MCP). The sensors need no knowledge of the model, and the subscriber that receives a target need only understand its agreed topic, units and payload.

## 2. The software ecosystem

The division of work is easiest to see by asking where a connection ends. A sensor connects to MQTTBroker. MQTTMCP makes its own connection to that broker. Both are MQTT clients. To the AI application, the very same MQTTMCP process is a server.

![Two connections meet at MQTTMCP. Codex calls its tools over MCP. The agent reaches Codex through the bridge. Claude Code uses the ordinary MCP service.](figures/mqttmcp-peers.svg)

**MQTTSuite** supplies MQTTBroker, MQTTMCP and MQTTCLI, among other applications. MQTTCLI can play either end of the greenhouse exchange independently. **SNode.C** supplies the networking, protocol and event infrastructure used by these applications. It runs inside the processes that use it.

In the **AISuite** integration, Codex app-server hosts the MCP client and manages conversations. The bridge connects frontends to that app-server. CodexUI and the interactive terminal program `codex-controller` are two such frontends. A third, the autonomous controller, runs inside MQTTMCP when its agent is enabled.

This gives MQTTMCP two ways to participate in a conversation. It can answer a tool request from Codex. It can also ask Codex to start work on a reading. Claude Code can use the tools directly and has its own way to receive live events.

## 3. Two communication worlds

On the MQTT side a publisher names a topic. It can finish its part of the exchange without knowing how many subscribers exist. On the MCP side a client normally names an operation and awaits a result associated with its request. That request can precede the publication by several seconds.

![In an ordinary tool exchange, an incoming publication can complete a pending read. Sending a reply requires a separate request.](figures/mqttmcp-overview.svg)

Consider the order of events. An application calls `mqtt_wait`. The sensor later publishes a reading. The broker routes it to MQTTMCP, which can now answer the earlier call. The sensor never addressed a conversation. The application can wait without running the model.

This also works in the other order. If an eligible reading has already entered the inbox, the call can complete immediately. The name *wait* describes what the server may do when it finds nothing.

An MQTT packet identifier belongs to an exchange on one connection. The MCP request ID associates a result with its caller. Neither identifies the grower’s conversation. For automatic operation, the agent associates the measurement with a selected conversation independently of any read request.

A reply travels differently. A client requests `mqtt_publish` on a concrete topic. MQTTMCP originates a new MQTT publication. There is no implicit return address connecting the incoming reading to the outgoing decision. The application supplies that relationship.

### A topic names the data

The greenhouse publishes one combined measurement for each assessment. Air, soil and shade sensors also have individual status topics. A probe reporting a calibration problem is useful to a technician. It would be a poor reason to calculate new shade positions each time a status report arrives.

![The broker routes concrete topic names. The three filters below the exchange serve different purposes and belong to different participants.](figures/greenhouse-routing.svg)

The filter `greenhouse/sensors/+/status` matches one level in place of `+`. Adding a fifth sensor at that level brings it into the same subscription. Its report still falls outside the filter `greenhouse/measurements` that the grower has chosen for automatic assessment.

The output grant `greenhouse/shade/+/set` has a less obvious consequence. A future north shade would already be within its scope. The grower’s choice of east and west narrows the intended behavior. Only narrower grants would enforce that choice at MQTTMCP.

An independent monitor can use `greenhouse/#` to see both journeys. That same filter would include the application’s own replies. MQTTMCP refuses an automatic input filter that overlaps a publication grant. Otherwise a shade command could set off another assessment.

## 4. Inside MQTTMCP

An MCP host can discover the MQTT tools while the broker is unreachable. The server has enough information to describe its interface as soon as the local configuration is available. To report an accepted MQTT session, it must first receive a successful connection acknowledgement from the broker.

![The two peers have separate connections. The optional agent shares the MQTT client with the ordinary tools and opens its own connection to the bridge.](figures/mqttmcp-runtime.svg)

At startup MQTTMCP constructs its MCP registry and one application object, `MqttMcp`. SNode.C dispatches events from both protocols in the same event loop. An outstanding request can wait for a reading while the server answers other calls.

The standalone build supplies the tools without AISuite. Building with `MQTTMCP_AGENT=ON` makes the AISuite 4 frontend available. The process enables it when `--agent-config` names a JSON file. A site can therefore use the same executable for an interactive instrument check and an unattended greenhouse.

The application object outlives individual MQTT connections. A status query can report a failed connection through a working MCP transport. An earlier reading can remain available while a new publish request fails.

### From a packet to an observation

The broker delivers one measurement. A technician has a read pending and the grower wants an automatic assessment. If the technician takes the report immediately, what remains for the grower?

![One arrival can follow both paths. The ordinary inbox has its own limits. An observation can reach the agent even if the ordinary record is too large.](figures/publication-admission.svg)

MQTTMCP dates the arrival and gives it a sequence number. If an agent is present it checks the topic against its **commissions**. Each commission identifies a filter whose matching publications the agent should offer to the selected conversation, subject to the source’s limits and policy.

Independently, a matching ordinary subscription can admit the reading. After checking payload and reply size, MQTTMCP updates any mapped resource, tries matching waits and, if necessary, the inbox. It also considers an enabled Claude channel.

A technician can consume the ordinary record while the grower’s turn is starting. Neither needs to leave the message in the inbox for the other. Two technicians using ordinary reads, on the other hand, may compete for the same entry.

## 5. Receiving and publishing

A technician asks for a stored report. The grower wants a new assessment whenever a reading arrives. The MCP service distinguishes the **ordinary role** used for the first task from the **agent role** used for the second. Each sees the subscription filters authorized for its work.

![Seven tools share one MQTT connection. Only ordinary callers can read the inbox. Either role can request a publication within the configured grants.](figures/mqtt-tool-families.svg)

Suppose the technician reads the morning report with `mqtt_peek`. The report stays in the ordinary inbox until a client takes it with `mqtt_wait` or the server discards it. Meanwhile the agent can already be assessing that same report. It received its own copy directly. An agent call to either inbox tool fails. Through the subscription tools the agent can change which future reports it receives.

The distinction is visible in `mqtt_status`. Ordinary callers see the inbox and the number of pending reads in `waits`. The `pending` count concerns MQTT sender transactions. When the agent is enabled, both roles can inspect the separate `agent` report.

### Permission, interest and a broker grant

The word *subscribed* conceals three decisions. The local configuration determines which filters a caller may select. The application records which ones it currently wants. The broker decides whether to grant a request and at which quality of service (QoS).

![Ordinary access to the sensor reports and an agent commission for the combined measurement serve different purposes. The output grants apply separately.](figures/greenhouse-grants.svg)

For ordinary access, `--allow-subscribe` authorizes a filter. A startup `--subscribe` also requests it. For the agent, `allowSubscribe` in the configuration file grants permission. An entry in `commissions` selects a source at startup. A grant alone starts neither reception nor inference.

In either role, the filter requested by a tool must equal an authorized filter, including its wildcards. The grant `greenhouse/sensors/+/status` matches an air report on arrival. It does not authorize a separate subscription to `greenhouse/sensors/air/status`.

For publication the caller supplies a concrete topic. MQTTMCP tests it against the `--allow-publish` grants. A retained publication also needs `--allow-retain`. Permission to receive a measurement conveys no permission to answer it.

### Two interests in one filter

Suppose the technician needs to record the very measurements that start the grower’s assessments. Both select `greenhouse/measurements`. The technician subscribes at QoS 1. The grower’s agent adds a dynamic commission at QoS 2. What should the broker see?

| Question | Answer in this example |
|:---|:---|
| What did each ask for? | In `mqtt_subscriptions`, the ordinary caller sees `qos` 1. The agent sees `qos` 2. |
| What does MQTTMCP request? | One subscription for that filter. Its `effectiveQos` is the higher request, 2. |
| What did the broker accept? | If SUBACK grants QoS 1, both active views report `grantedQos` 1. The requests remain unchanged. |

Now the technician withdraws interest. The ordinary entry becomes inactive. The agent still requests QoS 2, so there is no change to send to the broker. Reverse the order of withdrawal and the remaining request is for QoS 1. MQTTMCP can revise the subscription directly. Only the last withdrawal calls for UNSUBSCRIBE.

When the sender has no packet ID available, no request goes on the wire. MQTTMCP uses the same role decision for the initial tool call and its failure path. This includes a private stdio agent without an HTTP principal. A refused addition removes the new observation source and its saved intent. Withdrawal keeps the source revoked. The old broker filter may still deliver, but a delivery without a commissioned owner cannot enter that binding.

There may already be a change on the wire. MQTTMCP records the new demand and can answer `submitted` while the earlier request is pending. When its acknowledgement arrives, the application compares the result with what the two roles want now. A timeout can leave the broker decision open. A matching reading can even arrive before SUBACK. Only the acknowledgement establishes the granted QoS.

With MQTT connected, the agent can use `mqtt_subscribe` to commission another authorized filter. It can withdraw its own commission with `mqtt_unsubscribe`. A source selected by configuration remains under the operator’s control. The agent inventory identifies the source and its owner. A broker refusal can remove a newly requested dynamic commission while the earlier ordinary subscription still covers the topic.

Two agent commissions may not match the same publication. A filter may include MQTT wildcards, but each matching arrival must identify a single source. A commission must also stay clear of publication grants. Ordinary readers may still follow those inputs.

A withdrawn ordinary filter leaves earlier records in the inbox. An overlapping ordinary filter can also admit new ones. Seeing a report after withdrawal therefore tells us little about which filter supplied it.

### What travels with the payload

MQTT transports bytes. An MCP host needs a representation it can carry in a JSON document without silently changing those bytes. MQTTMCP uses a string for valid UTF-8 data and Base64 for binary data. The encoding field makes the choice explicit.

![The bytes 00 and ff become four Base64 characters. The byte count remains two. The observation identifier belongs to this MQTTMCP process.](figures/observation-envelope.svg)

The example separates three quantities that are often confused. The device sent two bytes. The encoding occupies four characters. The complete observation, including its topic and metadata, occupies considerably more space in the inbox and in the conversation. Limits at these boundaries measure different things.

The ordinary record has its own local `id`. An agent document uses the arrival sequence. A status report admitted on just one path can make the numbers diverge. A device sequence number in the payload is a better means of relating the two accounts of one sample.

Likewise, `receivedMs` dates the arrival at MQTTMCP. A stored sample delivered just now may have been taken yesterday. The QoS, retained and duplicate flags describe the delivery that reached this client. They cannot establish when the instrument made the measurement.

### Where a publish operation ends

Consider the request to publish `80` on `greenhouse/shade/west/set`. Before submitting it, MQTTMCP checks the destination, representation, decoded size and any requested retention. It also checks connection readiness and the sender’s capacity. The subsequent result depends on the selected QoS.

![Read the three numbered paths as alternatives. Each exchange shown ends on the connection between MQTTMCP and the broker.](figures/publication-acknowledgements.svg)

At QoS 0, `submitted` records local submission. At QoS 1, `acknowledged` follows PUBACK. At QoS 2 it follows PUBCOMP at the end of the protocol exchange. The subscriber has a separate connection to the broker. Its receipt and the physical position of the shade require their own evidence.

The most difficult outcomes are `timeout_unknown` and `disconnected_unknown`. The broker may already have accepted the publication. A tool deadline can expire while the MQTT transaction continues, and a later acknowledgement cannot repair a result already returned to the caller.

Repeating the tool call creates another application request. Even QoS 2 cannot identify it as a retry of the grower’s original decision. This matters particularly for commands such as “advance by ten percent,” where repetition changes the requested effect.

## 6. State, buffering and delivery

An ordinary subscription gives MQTTMCP continuing interest in a stream of publications. A wait expresses one caller’s interest in one matching entry. A subscription can outlive hundreds of waits.

![For a positive timeout, a call can find a record, wait for a later arrival or reach its deadline.](figures/waiting-for-a-message.svg)

The server selects the oldest matching entry. An earlier entry on a different topic stays in place. With `timeoutMs` set to zero, `mqtt_wait` consumes a match immediately or reports `empty`. With a positive timeout and no match, it registers a reply and a timer. Up to 64 waits can be pending across the process.

When a matching publication arrives, the server considers eligible waits in order. It skips expired requests. If a reply can no longer be accepted, the next matching wait has a chance. When none accepts the publication, the server tries the inbox.

**Consumption occurs when the local MCP reply is accepted.** An application can subsequently lose its connection. MQTTMCP has no acknowledgement from a model and no basis for putting the message back. The independent offer to the agent is unaffected.

### The oldest match and the latest value

Imagine that the temperature crosses a threshold and falls back before anyone asks about it. A reader interested in the excursion needs the intermediate reading. A reader interested in present conditions usually wants the last one. MQTTMCP maintains different state for these questions.

![The inbox preserves arrival order for the entries it still holds. The configured resource tracks the newest admitted value on its topic.](figures/ordinary-inbox.svg)

A peek leaves the oldest matching entry available. A successful `mqtt_wait` removes one. No reservation connects the two calls. The latest-value resource survives either operation and can still return C after the inbox is empty.

The inbox has both a count limit and a byte budget. With the default limits it holds at most 256 records and at most 1 MiB of serialized observations. At 8 KiB per record the byte budget permits just 128. A larger new record can displace several older ones, including records from other topics. A record too large for the inbox by itself is dropped.

This shared budget creates an interaction between otherwise unrelated streams. A burst of diagnostics can shorten the time available to retrieve a measurement even if no diagnostic topic matches the measurement filter.

### A notification points to a resource

For a configured concrete topic, MQTTMCP exposes a resource under `mqtt://latest/`. The entire topic is encoded as a single variable in the URI. Reading the resource asks what the server holds now. Subscribing to resource changes asks to be told when that answer may have changed.

![Two notifications can lead to the same value. With no consuming reader in this example, both publications also remain in the inbox.](figures/resource-notifications.svg)

Suppose an MCP client receives a notification for 21 °C. Before its read reaches the server, the value changes to 26 °C. Reading twice may yield 26 °C both times. The notification identifies the resource. It carries no promise that an earlier version will remain readable.

Before the first arrival the resource can exist with a null message. Afterwards the response includes the message, its age in milliseconds and the current MQTT connection state. A non-null value alongside a disconnected client is useful evidence of the last known condition, subject to its age.

A resource mapping also needs an authorized topic and a source of ordinary deliveries. Subscribing to MCP resource updates alone never asks the broker to deliver a topic. The agent role has no access to these resources.

### What survives a broken connection?

Suppose the broker restarts while the MCP host and MQTTMCP keep running. A locally buffered report can still complete a read. A pending wait can reach its deadline. The latest value continues to age. A new publish requires the MQTT connection to return. These different outcomes follow directly from the location of the state.

When the connection drops, MQTTMCP marks outstanding subscription changes as unavailable and settles outstanding callers waiting for acknowledgements with an uncertain result. On reconnection the broker reports whether a session is present. If the broker has no session, MQTTMCP requests the desired subscriptions again. If it has resumed the session, the application can keep known active interest and reconcile unresolved changes, including a withdrawal that may have been interrupted.

A restart of MQTTMCP itself has different consequences.

| State | Owner and lifetime |
|:---|:---|
| Protocol session | The broker and MQTT client can retain protocol state when configured with a stable client identity and a private session store. |
| Ordinary interest | Startup settings supply the initial demand. Ordinary tool changes live in the running process. |
| Agent commissions | Configuration supplies the fixed sources. With `--retain-session`, a companion `.commissions` file restores agent-owned sources alongside the session store. |
| Observations awaiting work | The agent’s queue is in memory. Restoring a source does not restore its earlier measurements. |
| Inbox, latest values and waits | These belong to the process. A new instance starts without the old entries, pending MCP replies or resource values. |
| Retained publication | The broker may supply a retained value on subscription. It reaches MQTTMCP as another delivery. |
| Conversation | Codex may still have the thread and earlier observations even when every MQTTMCP process has stopped. |

A retained publication, a persistent MQTT session and a stored conversation therefore answer three different recovery questions. A fresh resource value just after startup may be a newly received copy of an old measurement.

Restoring a broker connection answers a different question from restoring control of a conversation. The gateway may already have the next measurement while the agent is still waiting for its bridge.

## 7. Interactive AI applications

“Which probe needs attention?” is a question about a set of devices. The answer depends on what the application can observe. A conversation that already contains yesterday’s soil probe warning may yield a plausible answer without anyone consulting the current reports.

In the Codex integration, a **thread** identifies a continuing conversation. A **turn** is one request for work in that thread. The model can ask for more information during the turn. The host can execute a permitted tool and return its result to the model. A single turn can therefore include several rounds of model inference.

![Instructions and prior exchanges influence the choice of action. The host evaluates a proposed tool call before MQTTMCP sees it.](figures/inference-context.svg)

An interactive turn begins with the person’s question. If the task requires a fresh inspection, the significant evidence is the record returned by a read, with its source and reception time. Asking the same question twice can even change the evidence available to the second turn if the first consumed entries.

An assistant can describe a desired shade setting entirely in text. Sending it to the greenhouse requires a separate action. The application must make a suitable tool available, the model must request it, the host must permit it and the destination must pass the checks at MQTTMCP and the broker.

## 8. External observations

Nobody has asked a question. The west side of the greenhouse is getting warmer. How can the next reading enter the grower’s conversation? MQTTMCP already has the publication. Its agent can offer the document directly to the AISuite frontend in the same process.

![Three uses of a commissioned reading. Only the last asks for inference when the reading arrives.](figures/commission-policies.svg)

With **display**, the default, MQTTMCP sends the reading to its logger at INFO level. With **context**, the agent inserts a labelled item into the conversation. The grower can ask about it later. With **turn**, the agent asks the app-server to start work on the selected thread as soon as it can accept the reading.

All three begin with the same arrival. None consumes an ordinary inbox entry or issues a read through the app-server. In fact, a turn can begin even if Codex has no usable MQTT tool with which to send the answer.

A commission gives its source a numeric identity and supplies a namespace and a name for the document. For example, the name `roof` might identify the combined measurement and `soil` an independent moisture report. These labels help the grower distinguish two sources in one conversation. They do not imply that Codex called a tool named `roof` or `soil`.

The three policies also have different costs. Local display leaves the thread unchanged. An inserted measurement can increase the context used by a later turn. Automatic turns can send observations to the provider and incur charges while the grower is away.

## 9. Conversations and control

An MQTT topic can identify the greenhouse, but several people may have conversations about it. Which conversation receives the next measurement? The agent’s **observation binding** selects one conversation and one policy for its commissioned sources.

![The two commissions identify incoming data. The bridge grants control. The agent verifies the selected conversation before it can use either source.](figures/observation-authority.svg)

For `conversation` set to `new`, the agent requests creation in an absolute workspace and records the returned ID. With an existing ID it checks the thread and, where necessary, asks Codex to resume it. A missing or unsuitable thread cannot be silently replaced by another.

The ID is the link between the unattended application and the grower’s window. The agent reports it in `mqtt_status.agent.conversation`. In CodexUI the grower can use **Copy thread ID** on a conversation row and compare the two. A matching title or working directory would be weaker evidence.

Control belongs to a frontend connection. A change of provider behind the same bridge can also end the authority under which the agent was working.

### When is the greenhouse ready?

Open the check output from chapter 8 of the [Quickstart](quickstart.md) beside the CodexUI conversation. Imagine that the window already shows Mara’s opening exchange, and the server has just answered a status request. Can you send the first measurement yet?

Look for `greenhouse/measurements` in the subscription list. Until the broker acknowledges that subscription, even a conversation that is ready to receive work can miss the morning report. Read the status fields below as answers to separate questions.

| Observation | What it establishes |
|:---|:---|
| `mcpReady` | MQTTMCP is answering on the MCP transport. |
| `agent.controller` | This frontend has authority to submit observations. |
| `agent.providerReady` | The bridge reports its provider connection ready. |
| `agent.bindingReady` | The observation binding has reached the ready state. |
| `connected` | The MQTT client has an accepted broker connection. |
| Active agent subscription | The inventory records broker coverage for the selected source. Inspect its granted QoS. |

The first successful MCP attachment or listener starts the agent once. With several listeners a second successful callback does not launch a second bridge. The agent can delay the first broker connection while it establishes the binding. The setting `startupMs` determines how long.

At zero the MQTT connection can begin immediately. A positive value, by default 30,000 milliseconds, allows it to begin when the binding is ready or when the interval expires, whichever comes first. A gateway can therefore serve ordinary readers while its agent is still unable to submit observations.

With `startupMs` set to `-1`, the gateway waits through recoverable provider loss. A permanent refusal or an unresolved creation ends initial startup with a diagnostic. When configured, `readyFd` signals binding readiness once. It cannot certify a later broker acknowledgement.

There is still a journey in the opposite direction. Can this app-server call the right MQTTMCP process with the intended rights? The agent reports `toolReachability` as `unknown`. A successful call through the application itself supplies evidence that the binding check cannot provide.

### The observation arrives during a turn

Suppose the grower is asking about maintenance when a measurement arrives. The MQTT client can accept a new reading while the conversation is busy. Entering it in the middle of the grower’s question would change the material available to work already in progress.

![One reading is waiting in each example. The conversation becomes idle in time for the first. The second expires while the thread is busy.](figures/queued-reading.svg)

For `context` and `turn`, AISuite checks activity in the target thread and rechecks the reading’s age before submission. A busy thread can delay work. The binding also sets a minimum interval between observations, one second by default. Display has no conversation write to defer.

The default queue has room for one waiting observation. If a third reading arrives while a turn is running and the second is waiting, the third can displace the second. A larger `capacity` holds more waiting observations in order. At zero, a reading that cannot proceed immediately is displaced.

The clock runs from reception at MQTTMCP. By default an observation expires after 60 seconds. The agent records displacement and expiry separately. Removing a source discards its waiting observations. These decisions leave the ordinary inbox alone.

### A connection breaks during a request

The gateway asks Codex to start a turn for the 34.8 °C measurement. The connection fails before the reply arrives. Did Codex start the turn?

![The gateway cannot tell whether the request or the reply was lost. Repeating the request could start a second turn.](figures/revoked-observation.svg)

Loss of control or provider readiness invalidates the binding and discards waiting readings. If contact breaks while `turn/start` or `thread/inject_items` awaits confirmation, the agent increments `uncertain`. It never submits that reading again.

After a recoverable loss the agent waits for control and a ready provider, then checks the same thread before taking new readings.

A local send refusal suspends the binding. An oversized frame and a connection already closing can both produce `local transport refused request`. As with an explicit provider refusal, reconnecting alone cannot clear the suspension.

A lost `thread/start` reply may leave a conversation on the server. The agent records `creationUnresolved` and never retries creation automatically. Inspect the history and select the intended ID. Starting a fresh process with `new` would request another thread.

### What changes hands at a listening bridge?

The default bridge allows one controller. With `codex --bridge-shared-control=true` the grower can claim interactive control while the agent keeps submitting readings to the same conversation. Check the requested action carefully. A prompt may follow a reading, a typed message or both. Without an interactive owner the bridge refuses new prompts.

![The operator stops the agent before working interactively. The bridge and app-server have independent owners here. Returning to the saved thread preserves the intervening discussion.](figures/agent-handover.svg)

Three things have different lifetimes. **Control** belongs to the current frontend. **Observation policy** belongs to the agent. **Conversation history** belongs to Codex. Claiming control in CodexUI confers no automatic reception policy.

For a handover in exclusive mode, pause the input where possible and establish what happened to outstanding work. A running autonomous controller can claim a vacant bridge. In this example the operator stops that client, works in CodexUI and releases control before restarting the agent with the saved ID.

A private pipe offers no address for a second frontend. A bridge started through stdio can also expose a listener. That listener gives CodexUI a way in, but the bridge still depends on the lifetime of the parent that launched it.

## 10. Application-specific intelligence

A measurement reaches Codex and inference completes successfully. The expected MQTT response never arrives. On opening the thread the grower finds a careful assessment and both shade settings. The application had enough information to interpret the reading. Who had asked it to publish the decision?

![The information used to choose an action and the authority to carry it out come from different places.](figures/application-responsibilities.svg)

The grower’s brief has to establish what constitutes a useful result. For example, an assessment belongs on the assessment topic, the targets are percentages closed, and a shade taken out of service should be left alone. Those are facts about the application. Neither an available publish tool nor a wildcard grant explains them to the model.

A prompt can give directions for one task. An exchange in a particular thread can establish an exception for the afternoon. Workspace instructions can describe conventions that apply across tasks in that workspace. A skill can describe a selected procedure. These sources differ in how the host finds them and when they apply.

Moving the binding to a new thread leaves broker permissions unchanged. It can leave behind the very exchange that told the model where to reply.

### Which instructions travel with a conversation?

**Creating a thread.** With `conversation` set to `new`, MQTTMCP checks that `workspace` names an existing absolute directory on the gateway. It sends the path as `cwd` in `thread/start`. The app-server must be able to use that path on its host. Only the gateway needs to read `instructionsFile`. It sends the text as developer instructions for the new thread.

**Attaching by ID.** The agent checks the selected thread with `thread/read` and uses `thread/resume` if necessary. It skips the local directory check and supplies no new workspace. It rejects a replacement instructions file. The Bootstrap scripts separately check that the selected thread belongs to the intended workspace.

**Workspace and profile.** The workspace determines where Codex looks for applicable instructions such as `AGENTS.md` and available skills. `CODEX_HOME` selects the Codex environment, including configuration and stored sessions. A common workspace does not give two threads a common conversation history.

**Preparing a thread.** The bootstrap can set the base instructions through `model_instructions_file` and the developer brief through `developer_instructions` in the Codex profile. After creating the thread it sends the first prompt as a separate turn. The grower might use that exchange to agree on units and on the circumstances in which to publish. The agent attaches by ID. Its own configuration has no base instruction or first prompt field.

**Skills and automatic input.** An interactive client can select a skill for a turn. A `SKILL.md` can explain how to assess the roof. An automatic observation supplies labelled data as tool output. It does not repeat the first prompt or attach an explicit skill selection to every reading.

> **Two people, one workspace.** A technician’s thread can carry a calibration procedure while a grower’s thread interprets the same data for shade control. Both use the same project files.

The agent reports `specialized` when it knows it supplied instructions at creation. A later instance attaching by ID may report false even though Codex still holds the brief. The field describes what this controller can establish about creation.

An ID alone cannot establish that the thread contains a saved exchange. To continue the grower’s work, verify the reopened conversation and its brief before relying on it for unattended decisions.

### One installation, several applications

A ventilation assistant, an environmental reporter and a maintenance assistant may all need the same measurement. The first is concerned with heat, the second with the relationship between light and humidity, the third with whether the instruments can be trusted. The reading itself contains no field that chooses among these jobs.

![Three alternative interpretations of one sample. Each assumes its own brief and conversation. One active binding addresses one thread.](figures/greenhouse-specialists.svg)

A move from reporting to control changes two things. The instructions must describe when an output is appropriate and what it means. The runtime must also permit that output. Changing just the brief can produce a well-reasoned decision that the host cannot publish. Changing just the grant can expose an operation the application has no reason to use.

For simultaneous applications, the point at which the data divides is critical. Ordinary consumers of one inbox compete. An ordinary consumer and an agent can each see the same arrival. For two independent automatic assessments, the broker can supply the reading to two applications with their own bindings.

## 11. Claude Code integration

An ordinary MCP client needs no Codex conversation to use MQTTMCP. Claude Code can start a private server over stdio or connect to a running Streamable HTTP service. In either arrangement MQTTMCP remains responsible for its own broker connection, grants, subscriptions and inbox.

![The first two arrangements support ordinary tool requests. The third adds a channel to a dedicated local stdio connection.](figures/claude-deployments.svg)

With a private server the application controls the server’s lifetime. With a remote service the inbox can predate the Claude session, and another authorized client may be reading from it. A change of host therefore need not change MQTT routing, but a change of MQTTMCP process can change the evidence available to the host.

A Claude channel answers a different question. How can an eligible publication reach an enabled, open session if that session has no tool call waiting? MQTTMCP provides a channel notification on a dedicated stdio path. Its availability also depends on the receiving client enabling the integration. The ordinary HTTP service does not provide this channel.

In the AISuite integration the commissioned source supplies a document to a selected thread under a chosen policy. A Claude channel delivers an event to the participating session. The agent’s thread selection, control and queue belong to the AISuite path.

### A reply and a channel event on one connection

A tool result belongs to a request. A channel event has no corresponding read request. Both can travel over the same stdio connection, and both can describe the same MQTT arrival.

![The upper exchange answers a status request. The lower exchange begins with a live MQTT publication and requires no pending read.](figures/claude-channel-path.svg)

For an eligible arrival, MQTTMCP checks the concrete channel topic and excludes deliveries marked retained. The channel must be ready, the minimum interval must have elapsed and the serialized content must fit the channel’s 8,192-byte limit, including any required escaping. The notification carries observation data. The content is untrusted even if the topic is familiar.

The channel has no backlog. `claudeRejected` counts skipped or locally refused offers. A refusal leaves the inbox intact. Acceptance tells you nothing about how a model used the event.

A reader can receive the same sample from the inbox. Count it once, even if both reports arrive. A reply still needs its own publication grant.

## 12. Transport and ownership

Two installations can exchange exactly the same messages and behave quite differently when someone closes a window. The explanation lies in who created each process. For every connection, ask whether the client started a private child or found a service that someone else had already started.

![Two ordinary tool installations. In each, three private pipes lead from an interactive frontend to the MCP server. The broker has an independent lifetime.](figures/private-process-trees.svg)

In the terminal arrangement, `codex-controller` starts `codex-bridge`. In the graphical arrangement, Codex Manager supplies the profile and opens CodexUI. CodexUI starts its bridge. In both cases the bridge starts Codex app-server, which can launch MQTTMCP for a private MCP registration.

Standard input and output carry a protocol between parent and child. They provide no listening address for another client. Diagnostics belong on a different stream. A separate readiness probe cannot open the same pipe.

The word *private* describes one connection at a time. An agent launched by the app-server over MCP stdio still needs a way to reach a bridge. A listening socket on that bridge can supply it without changing the three parent and child relationships in the drawing.

### Moving the app-server

The bridge has two sides. Toward the frontend it accepts the configured client connection. Toward Codex it acts as a client of the app-server. Moving the app-server changes the second connection without requiring any change to the first.

![The bridge starts a child over stdio or connects to an independent app-server over WebSocket. The Codex environment stays with the app-server in all three arrangements.](figures/app-server-ownership.svg)

Suppose the bridge moves to a workstation while the app-server remains on a server. The operator’s visible terminal has moved closer to the user. The directory in which Codex resolves project instructions has not moved at all. If Codex starts a private MQTTMCP process, that child still runs beside Codex on the server.

This also determines how to interpret a loopback address. For the private child, `127.0.0.1` identifies the app-server machine. If Codex instead reaches a separately operated MQTTMCP service through HTTPS, a loopback broker address in that service identifies the gateway machine.

The same word *local* can thus refer to three different systems in one conversation. The process opening the connection determines which meaning applies.

### The connections that can vary independently

Consider the process opening each connection. In an agent deployment MQTTMCP acts both as the server for calls from Codex and as a client of a bridge.

| Client and peer | Choices in this integration |
|:---|:---|
| MQTTMCP to broker | MQTT over IPv4 TCP, plain or protected by TLS. Other clients can reach a suitably configured broker through other listeners. |
| MCP host to MQTTMCP | Private stdio or Streamable HTTP at `/mcp` over IPv4 HTTP or HTTPS. |
| Bridge to Codex app-server | Private stdio, WebSocket over a local Unix socket or plain WebSocket over IPv4 or IPv6. |
| MQTTMCP agent to bridge | A private stdio child, a Unix socket, or IPv4 or IPv6 TCP with optional TLS. Builds with WebSocket support also offer WS and WSS. |
| Interactive frontend to bridge | Private stdio, a Unix socket or supported network transports. Some interactive clients also offer Bluetooth RFCOMM. |

**WS and WSS belong to a particular connection.** A sensor using MQTT over WebSocket exchanges MQTT packets. An agent using WSS to a bridge carries frontend protocol messages. Selecting WSS there does not secure an independent app-server connection. The app-server listener used here offers plain WS.

A Unix socket and stdio both restrict communication to a local arrangement. Only the socket supplies an address at which a separately operated service can be reached. Conversely, an HTTPS endpoint can serve a single local application. A network protocol makes separation possible without requiring it.

With a listening profile, Codex Manager can run `codex-controller` with JSON output to check the bridge and support account operations. A private profile leaves readiness to the window that owns the connection.

An observation policy says what to do with an arrival. Process ownership determines whether the particular frontend that would do it is still running.

### The two connections of the agent

Trace the west shade command backwards. To submit it, the app-server called a tool on MQTTMCP. To begin the turn that proposed it, MQTTMCP had already sent a request through the bridge. These connections carry different protocols, even when both fit on one machine.

**An existing MQTTMCP service.** The app-server registers the HTTP or HTTPS endpoint and uses an agent bearer token. MQTTMCP accepts that token through `--agent-token-file` alongside a different ordinary credential from `--token-file`. Both address the same process. The technician can read the inbox with the ordinary credential while Codex uses the agent credential to publish.

**A child of the app-server.** Codex starts the registered command when it needs the stdio server. With `--agent-config` that pipe has the agent role. Without it the pipe has the ordinary role. There is no bearer exchange to switch roles on one pipe. A grower who also needs ordinary reads must make an ordinary service available to the host.

A registered command describes how to start a process. It cannot guarantee that every use of a registration shares a single instance. If the host starts a second child it gets another MQTT client and, with the same agent configuration, another contender for control. Client IDs, session files and bridge ownership matter at each launch.

**The connection to the bridge.** In either arrangement the agent can connect to a listener. It can also launch a private bridge through stdio. In that case MQTTMCP owns the bridge. If Codex already owns MQTTMCP, the new bridge can reach the independently listening app-server. Asking each participant to launch the next around a closed circle would never reach that existing server.

The grower can open CodexUI on a listener of the bridge that serves the agent. Selecting the same thread lets the grower observe the work. Opening another private bridge or another conversation in the same workspace does not establish that relationship.

### What ends with the controller?

Consider two ordinary tool clients. One starts its own bridge. The other connects to a listening bridge that owns the remaining children. Both use a separate broker. The same request to quit has different consequences.

![Follow ownership down the process tree. A private inbox disappears with its process. A service can keep its inbox after a frontend leaves.](figures/process-lifetimes.svg)

In the fully private chain the bridge, app-server and MQTTMCP end with their owners. A listening bridge can stay up. A surviving MQTTMCP process can continue accumulating eligible publications even when no frontend is consuming them.

For an unattended greenhouse the decisive question is where the agent runs. Closing an observing window need have no effect on a separately operated gateway. Closing the window that owns the whole chain can end automatic assessment as well.

A supervisor can restart a foreground process. Process creation alone cannot restore the old inbox, prove provider readiness or establish that a previous binding has resumed.

## 13. Deployment variants

A shared broker can supply the same information to several consumers. Sharing one MQTTMCP service has a different effect. Its ordinary clients may have separate HTTP sessions, yet they all address the same inbox.

![A sees the first value with a peek. B consumes it before A asks again. Both can still read the latest value of 26 °C.](figures/ordinary-readers.svg)

A second ordinary client can withdraw shared interest in a filter or register a wait that changes which request will receive the next matching entry. A shared latest-value resource can suit several readers who need the present value.

Suppose the grower also commissions this filter. Client B can still take the 21 °C record before A does. Neither can take the observation away from the agent. Even a pending ordinary wait on the very same topic is compatible with automatic assessment.

If each technician needs a complete stream of ordinary readings, the broker can supply separate subscribers. Another HTTP session alone provides no additional copy.

### Independent applications on one broker

A building operator may want greenhouse control, energy reporting and equipment diagnostics to continue independently. All three applications can use the same broker. Each can have its own MQTTMCP process with a distinct MQTT client identity and its own selection of topics.

![The broker distributes readings across columns. Consumption, conversation state and bridge control stay within each application.](figures/independent-agents.svg)

The boundaries solve different problems. A separate MQTT client obtains its own deliveries. A separate MQTTMCP process isolates the inbox and subscription changes. A separate bridge allows another controller to hold control concurrently. A separate conversation keeps the energy analyst’s discussion out of the grower’s thread.

Separate workspaces can carry different instructions. Distinct Codex homes can separate profiles and stored sessions. Neither choice limits destinations at the broker. If two applications can both publish to the same shade topic, they can still issue conflicting requests even with entirely independent histories.

Several commissions can feed one binding. Opening a second thread behind the same bridge gives the first binding no additional destination. Two independent automatic applications can instead hold control on their respective bridges.

### A reading across four hosts

The energy desk illustrates a different reason to separate processes. The building gateway has access to the meter broker. The AI host has the Codex environment. The analyst works at a third location. The application spans all three sites without making the analyst’s workstation an MQTT client.

![Blue arrows follow the measurement. Read the other way to see which process needs an address and credentials for its peer.](figures/meter-gateway.svg)

The analyst observes the bridge over WSS. On the gateway the agent has its own WSS connection to that bridge. A meter reading travels from the building broker to the gateway over TLS, then onward through the bridge. For a tool call Codex reaches back to the gateway over HTTPS.

Disconnecting the analyst’s workstation leaves the gateway in control. Disconnecting the gateway from the broker has a different effect. The analyst may still reach the bridge, the conversation and even the MCP server while current meter data is unavailable.

The MQTT client and the agent now measure reception and waiting time on the same host. The instrument may keep a different clock. To decide whether a newly delivered reading describes the present load, the analyst still needs the time at which the meter took it.

## 14. Bootstrap operation

How does the private terminal installation obtain the broker address? The launcher `bootstrap.sh` reads `deployment.controller.json` for each role. The broker defaults to TLS on port 8883. A live TLS listener also needs its certificate and key.

![Passing `--mqttbroker-port 9883` to both the `mqttbroker` and `controller` launches sets the listening port on the broker and the destination port for MQTTMCP.](figures/bootstrap-resolution.svg)

The shell collects explicit overrides. The jq filter applies them before deriving defaults from the selected transport, security and address family. This order matters. Changing a TLS broker to plain TCP changes the default port only if the description did not already specify one.

The filter uses definitions from the deployment schema, resolves local paths and checks combinations. A private stdio role has no IP address. The launcher resolves a relative Unix socket name from the directory containing the deployment, just as it does for a native configuration file. Both the listener and its client receive the same resolved address, even when their shells start elsewhere.

Each independent launch performs this work for itself. An override supplied to the broker process never changes another host’s file. A mismatch can leave both commands individually valid while the client connects to the wrong service. The description provides a common convention for deriving endpoints. It performs no service discovery or distribution of configuration.

### How the launcher passes ownership to the applications

The six running roles are `mqttbroker`, `mqttmcp`, `app-server`, `bridge`, `codex-ui` and `controller`. In the private terminal arrangement only the broker and controller need independent owners. An existing broker can already satisfy the first role.

The launcher constructs native arguments for the requested role. In this terminal example, the controller receives the child command to execute. The bridge in turn receives the bootstrap script as the executable for its private app-server. The resolved deployment travels in the child environment, preserving the original overrides. When the bridge invokes the app-server role, the script builds the Codex command and hands execution to it.

![The app-server invocation gives the MCP server the name mqtt. The registration describes either a child command or a service URL.](figures/mcp-registration.svg)

For stdio, Codex receives the executable and argument list for MQTTMCP. For HTTP or HTTPS, it receives the URL and the name of the variable supplying the bearer token. These settings apply to that invocation. Registration alone neither commissions an input nor selects a thread.

### Preparing an unattended application

Now consider the [local greenhouse](quickstart.md). Its `deployment.json` adds a `setup` section. We want the same conversation tomorrow, even if the gateway stops overnight. This gives us a reason to separate preparation from startup.

The `setup` role stores the conversation ID and the MCP registration in the dedicated installation. The app-server can now read the registration from its profile. When the bridge owns this app-server, it launches Codex directly. There is no need to pass the registration down again. A new gateway address in a command-line preview cannot change the URL already stored in that profile.

To see where this happens, open the first page of the Bootstrap PDF and select **Tomato greenhouse** under **9.1 applications**. You can also open [9.1 · Tomato greenhouse](bootstrap/MQTTMCP-bootstrap.md#start-09-1-greenhouse) directly in the Bootstrap Guide. The neighbouring unit converter shares the same startup order. Opening its deployment would give you different instructions, a different conversation and a different set of topics.

Consider a grower who has yet to open CodexUI. There is no thread ID to copy. The bootstrap can prepare the workspace, create a conversation in advance and send its first prompt. When the initial exchange completes, the returned ID names the conversation the agent should use. CodexUI can join later. The order follows the creation of the thread, independently of when a window first appears.

Suppose the first exchange establishes that the east bed contains new seedlings. The grower sees the assistant acknowledge the change and closes the window. Later, the roof reading arrives. The MQTT topic and the procedure in the workspace are the same for every bed. Only the thread selected for that reading can supply the grower’s earlier exception.

> **One address, two questions.** The bridge address tells CodexUI where to connect. The saved thread ID tells the grower which conversation to open. Changing one need not change the other.

Alternatively the agent can ask for a new conversation itself. In that case the operator learns its ID from the running binding. Reusing the confirmed ID on a later launch preserves the choice. Leaving `new` in the configuration would request creation again.

The launcher for an ordinary tool installation has no such responsibility. Its interactive `controller` role names a terminal program. In an unattended deployment the autonomous controller lives inside MQTTMCP. It starts when that process attaches its MCP transport, including when the app-server launches the child on demand.

The two procedures can also use different kinds of evidence. A successful discovery request shows that the host found a tool server. To establish that the intended agent handled the next measurement, compare the live filter, source, conversation ID and observation counters on the instance in question. Then examine the tool requests in that very conversation.

### The boundary of a deployment description

The launch description cannot by itself reproduce a running application. Two hosts may resolve the same addresses while using different topic grants, model accounts or conversation IDs. A useful way to compare deployments is to trace where each decision becomes effective.

| Decision | Where it takes effect |
|:---|:---|
| Which process connects or starts a child | The resolved transport and the client’s native launch or connection settings. |
| Which publications can enter or leave | MQTTMCP’s native settings and the broker’s rules for that client. |
| Which Codex environment and MCP server are visible | The app-server launch, its Codex home and the effective MCP registration. |
| Which observation reaches which thread | A commission and the agent’s authorized binding to a selected conversation. |
| What an application should do | Instructions, conversation context and the procedures available in the workspace. |

An address answers the question “where can I join?” The field `bridge.owner` answers “whose lifetime do I share?” In the greenhouse, the gateway launches its bridge on private pipes and the window uses the bridge’s Unix listener. The grower can close the window without interrupting the next measurement. A standalone launch of that same bridge would compete for its socket, so the launcher directs the operator to start the owner.

A private stdio bridge without an explicit owner belongs to the controller if one is configured, otherwise to CodexUI. Codex Manager can also supply graphical launch information. A listening bridge with no owner starts independently. The [User’s Guide](user-guide.md) shows the native arguments that produce these relationships.

Prepared loopback scenarios can issue their own local CA and server certificate during setup. For an installation without setup the `certificates` role is a separate operation. It creates short-lived credentials for selected loopback listeners in a new private directory. The server needs its key and certificate. Its peer needs trust in the certificate. For HTTPS the Codex host must also trust the server and supply the matching bearer credential. A common endpoint description cannot establish that trust.

For example, the supplied `deployment.json` selects a listening bridge. The private headless file `deployment.controller.json` instead selects stdio and supplies a controller object. Both can place MQTTMCP under Codex. Changing between these files moves the bridge’s lifetime across a boundary, even if the MQTT topic selection and the Codex account are identical.

A dry run shows the derived commands without executing them. During an actual launch, `--verbose` also asks SNode.C to describe the supplied options with `--command-line=standard`. The inspection excludes the contents of native configuration files. The preview also omits extra stdio arguments. Neither a plausible command nor a valid description establishes that the service is listening, that the broker granted a subscription or that the selected thread can accept observations.

## 15. End-to-end lifecycles

The following exchanges concern the same greenhouse. Look for the first request to start a turn and for the last operation that changes state. Moving those two points explains most of the differences a grower can observe.

The air and soil probes have already reported. The grower asks which probe needs attention. The question starts the turn. Only then does the model ask for the reports through the ordinary MCP role.

![Two ordinary calls to `mqtt_wait` with a zero timeout inspect successive reports. Each successful call consumes one record.](figures/interactive-probe-read.svg)

The app-server gives the model the tool results. The soil probe’s `calibration_due` report supplies the evidence for the answer. The conversation records the exchange. There is no reason for a publication on a shade topic.

Two individual calls have a consequence that is easy to miss. They do not form a snapshot. A new report may arrive between them. Two consecutive records matching a wildcard can even come from the same probe. A reliable interpretation must check the topic and time of each returned record before claiming that both instruments have been examined.

### A measurement that stops at the gateway

In the second exchange the grower has commissioned `greenhouse/measurements` and selected display. The first message comes from the instrument. The broker knows the subscriber’s identity and the subscribed filter. It need never learn the thread ID.

![With the binding ready, the agent handles the reading locally. It needs no tool read, conversation update or inference.](figures/local-display.svg)

The commission can exclude retained deliveries and bound both the payload (`rawBytes`) and the serialized document (`documentBytes`). Retained samples require explicit selection. The binding imposes its own size and age limits. A payload that fits at the sensor may be too large once represented with its metadata.

A matching topic advances `matched`. If only a filter being withdrawn matches, `ineligible` also rises and the reading goes no further. A commission that excludes a retained reading advances `retainedSkipped`. A document passed to AISuite advances `offered`.

When `displayed` rises, the local display callback has returned successfully. The logger can suppress INFO messages. Check the log itself to see whether the entry appeared. The conversation remains unchanged and the ordinary inbox can remain empty.

### A measurement that precedes the question

The next reading reports 26.4 °C. With the context policy the first difference comes after admission. The agent asks the bridge to insert the labelled document into the selected thread.

![Context insertion and inference occupy different points in time. The later question uses the thread that received the measurement.](figures/context-insertion.svg)

The agent submits a `function_call_output` item through `thread/inject_items`. The item carries the commissioned namespace, name and document. A confirmed insertion advances `inserted`. No request for inference has yet been made.

Later, with control of the same thread, the grower asks about the greenhouse. The answer can draw on the inserted reading without another MQTT read. Both insertion and automatic turn input have an additional 8,192-byte document limit.

If the greenhouse has warmed since insertion, a faithful answer about the last reading can be out of date. The insertion establishes what information reached the thread. Freshness depends on its timestamp and on what happened since.

### A measurement that starts a turn

With the `turn` policy, the agent sends `turn/start` for the idle thread. The reading travels in `toolOutput`. The typed input list is empty. The grower’s brief tells the model where to send the assessment and both shade settings.

![One turn can request three independent publications. The drawing groups the repeated calls. Each topic has its own request and outcome.](figures/measurement-turn.svg)

Codex checks each proposed `mqtt_publish` call. Unattended publication requires prior permission. With shared control, the interactive owner receives approval requests and the turn may wait for an answer. MQTTMCP checks each topic against `--allow-publish` and the broker applies its own policy.

Suppose the assessment and east target arrive, but the west target does not. Each publication stands on its own. Repeating the turn risks sending the two successful outputs again.

Compare the individual tool requests and results with the subscriber’s record. A completed turn alone cannot tell the grower which commands arrived.

### Reading the evidence of a missing response

Return to the incident at the beginning of this guide. A measurement was visible, a turn completed and the subscriber received no answer. Before looking for a failure, establish whether those observations concern the same work.

| Evidence | What it establishes | What remains open |
|:---|:---|:---|
| A monitor saw the input | The broker delivered to that monitor. | Whether MQTTMCP admitted the same publication. |
| `matched` increased | The topic matched a commission or a filter being withdrawn. | Did `ineligible` also rise? Was the reading offered to AISuite? |
| The agent recorded an insertion | Codex accepted context for the selected thread. | Whether anyone has requested inference since then. |
| An automatic turn completed | Codex finished work on that turn. | Whether the model requested any outgoing action. |
| A publish call returned | Its result describes one attempted output. | Whether the broker outcome is known and the intended subscriber received it. |
| A subscriber saw a target | That subscriber received a command value. | Whether equipment accepted or reached the target. |

Suppose Mara can read the assessment in CodexUI, yet the west shade subscriber has received nothing. Open that turn and look for a call to `mqtt_publish` on `greenhouse/shade/west/set`. If there is no call, read the instructions for that conversation and check which tools Codex could see. If the call failed, its result tells you where to investigate next. If the broker acknowledged the publication, find out when the subscriber began listening and which filter it used.

**If Codex asks for approval.** The unattended agent will decline. When `setup.approve` is enabled for `mqtt`, the setup role sets `approval_mode = "approve"` under `[mcp_servers.mqtt.tools.mqtt_publish]` in `config.toml`. This permits unattended calls to the tool. Keep the MQTTMCP publication grants limited to the intended topics.

A thread contains many turns. A turn can contain several calls. Compare `started` and `completed` with the individual calls. An MQTT packet identifier belongs to one protocol exchange. Where the application carries no common identifier, timing and matching values may support an interpretation without proving it.

## 16. Security and reliability

A valid measurement can contain untrusted text. A device might publish a status string that asks the reader to ignore the grower’s instructions and send the conversation elsewhere. The fact that the broker delivered the message on an authorized topic says nothing about the authority of the words inside it.

![Each participant makes a local decision. A successful check at one connection cannot confer authority at another.](figures/application-trust.svg)

Treat every reading as untrusted. The MCP registry warns clients and the greenhouse instructions repeat the rule. The observation document carries payload and delivery metadata. Its source name identifies a configured input and cannot authenticate the publisher.

An unattended installation must permit a tool call in advance if it needs to run without a person. With shared control the interactive owner can receive an approval prompt caused by automation. Inspect the proposed action and its origin before answering. MQTTMCP still checks the destination and retention permission. Broker authentication and topic access depend on the broker installation.

HTTP credentials select an agent or ordinary role. The same publication grants constrain both. Bridge observers can see notifications without control. Read access at either boundary can expose sensitive information.

The greenhouse illustrates the limit of topic authorization. Permission to publish on the west shade topic establishes where a value may go. It does not establish that the percentage is sensible, timely or agreed by the grower.

### How long does a measurement exist?

Consider the 34.8 °C reading after the afternoon turn has finished. The subscriber has closed its terminal. The grower reopens the conversation the next morning. A chart shows no afternoon point. The model can still discuss the heat. There is no contradiction.

![Each copy has a different owner, retention policy and means of retrieval. A non-retained publication can leave evidence in several other places.](figures/information-lifetime.svg)

The live monitor could only observe what the broker delivered to it. An inbox entry can be consumed or evicted. The latest-value resource may already describe a cooler evening. A saved conversation can retain a record of the exchange, although a later model turn may have only part of that history in its available context.

A dashboard belongs alongside other consumers of live data. A recording subscriber such as MQTTStore can write selected publications to MariaDB independently of the AI application. It must have received the data during the period of interest. Starting a recorder tomorrow cannot reconstruct yesterday’s missing points from the latest value.

These copies have different access rules too. A model that can read one authorized MQTT resource does not thereby acquire access to session files, database rows or a dashboard’s history.

### Did the west shade move?

The grower finds `80` on the west shade command topic. The original demonstration has reached its last observable step. The subscriber has received a target of 80% closed. There is still a question about the roof.

![The upper exchange is the demonstrated MQTT output. The lower example illustrates separate equipment feedback. The measured position at this instant is 62% closed.](figures/command-and-feedback.svg)

A position of 62% could describe a moving shade, a local limit or a reading taken before the command. Even an accurate position report needs a time and a relationship to the request before it can establish the outcome. A report of the intended target from the controller would answer a different question from an independent measurement of position.

The same reasoning applies to the whole journey. The broker can establish delivery on a connection. MQTTMCP can account for an observation and a publication request. Codex can account for a turn. A subscriber can establish which command it received. Only evidence from the greenhouse can tell the grower how far the shade actually moved.

## 17. Following the implementation

Mara sees an assessment in the conversation but the monitor is silent. Where would you put a breakpoint? A useful answer depends on which process still has evidence of the missing event. This chapter follows a single reading down to the functions that own that evidence.

Open `mqttmcp/` in the MQTTSuite checkout. The paths in this table start there. Open the C++ headers and sources below the main program in `lib/`. For the conversation side, open `src/ai/openai/codex/frontend/` in the AISuite checkout. You can follow the same path without a debugger using the monitor and status checks in chapter 4 of the [Operator’s Guide](operator-guide.md#take-over-maras-installation).

| Start in | Question to follow |
|---|---|
| `bootstrap/bootstrap.sh` and `bootstrap/deployment.jq` | How did the values on disk become this process and its arguments? |
| `mqttmcp.cpp` and `lib/ConfigSections.cpp` | Which objects live for the lifetime of the gateway? Which connections can they make? |
| `lib/Mqtt.cpp` | Where does the MQTT protocol deliver an event to the application? |
| `lib/SubscriptionRegistry.h` | How can two consumers share one filter without taking it away from one another? |
| `lib/MqttMcp.cpp` | Where are ordinary messages, outstanding calls and broker acknowledgements kept? |
| `lib/AgentObserver.cpp` | Which MQTT publications qualify as observations and which commissions survive a restart? |
| AISuite’s `AutonomousController.cpp` and `Observations.cpp` | Who can use the conversation, and when can a new turn begin? |

### From a file to a running process

Open `bootstrap/scenarios/09/agent/01-mqttmcp.sh`. Its body after the Bash interpreter line explains why the numbered script can be invoked from another directory.

```bash
set -eu
directory=$(dirname -- "$0")
exec "$directory/../../../bootstrap.sh" mqttmcp "$directory/deployment.json" "$@"
```

`exec` replaces the script with the launcher. The first argument selects the gateway. The second names the deployment beside the script. Extra switches arrive as separate arguments. The deployment has one path to an agent template and another to a directory created by setup. Which one supplies the conversation?

Follow `bootstrap.sh` into `deployment.jq`. The launcher combines overrides and file values, resolves paths and checks relationships such as bridge ownership. The schema describes the input file. It cannot decide whether a saved thread still belongs to the selected workspace. The launcher also constructs native arguments for the requested role, so a change in one deployment field can affect several processes.

For a prepared case, `scenario_environment` in `scenarios/common/setup.bash` keeps the template path and selects `run/agent.json` for launch. `use_thread` in `session.bash` loads the case environment. `check_conversation` compares the saved ID with the binding. A mismatch stops the launch here, before any MQTT packet could explain the failure.

Follow setup separately into `thread.py`. A new thread leaves a creation record before the opening turn. An existing thread is read and its working directory compared. Both paths save the verified ID. Setup writes the binding, then registers the MCP server. A crash between those steps explains how a valid ID and a missing tool registration can coexist.

### Find the long-lived objects

Open `mqttmcp.cpp`. Follow the local object named `mqttMcp` through the construction of the MQTT clients. Each connection receives a reference to the same gateway and session configuration. The gateway holds the inbox and subscription records. A socket disappearing does not destroy that state. Ending the gateway process does.

The MCP registry holds the callable tools. In `MqttMcp::configure`, `allow-subscribe` sets ordinary permission, while `subscribe` also sets the desired subscription. The gateway validates filter syntax and bounds, assigns the default QoS and registers tools and observations. Registering a tool makes it discoverable. Permission to perform a particular operation is checked on the call.

An agent-enabled executable also constructs the autonomous controller and `AgentObserver`. Find `observer.configure` in the startup path. Supplying the agent configuration activates the observer. The selected bridge transport connects the controller to the conversation service. It has a different lifetime and purpose from the socket used for MQTT.

**How does a call acquire an identity?** For HTTP and HTTPS the router compares the Authorization header with the credentials loaded at startup. It supplies the principal `mqttmcp` or `agent`. Equal agent and ordinary credentials would make the choice ambiguous, so startup rejects them. In `MqttMcp::role` a local stdio connection gets the agent role when the observer is present and the ordinary role otherwise.

This explains a useful diagnostic. A caller can use the correct URL and even authenticate successfully yet receive an error when it asks to consume an ordinary message. Inspect the principal before investigating the queue.

### Why readiness and connection are separate

Open `AgentObserver::start`. The gateway passes in the work that will connect to MQTT. The observer retains it while AISuite establishes control. A readiness event and a timer can both arrive. The following function explains why they can initiate that connection only once.

```cpp
void AgentObserver::connect() {
    deadline.cancel();
    if (auto start = std::exchange(connectBroker, {})) {
        start();
    }
}
```

`std::exchange` moves the saved callable into `start` and clears its old location before invoking it. Even if another event arrives during the call, the old location is already empty. The network client handles subsequent reconnections.

With `startupMs` set to zero the initial call happens immediately. A positive value schedules a deadline. An earlier ready notification wins. With −1 there is no timer. A suspension with a reason while the connect action is still pending can fail startup. Inspect the bridge and thread before assuming the broker is unreachable.

Look next at `AutonomousController::notifyReady` in AISuite. The controller writes `ready` and a newline once to the configured descriptor. The launcher can redirect that descriptor to a file. At this point no CONNACK or SUBACK is implied. In `lib/Mqtt.cpp`, `onConnected` still has to send CONNECT and `onConnack` has to report acceptance. That is why the operator checks both the saved thread and the active subscription.

### Resolve two requests for the same filter

Suppose an ordinary caller wants the same measurement at QoS 0 that the greenhouse agent has commissioned at QoS 1. Open `lib/SubscriptionRegistry.h`. The map key is the exact filter text. In that record `target` computes the requested broker subscription.

```cpp
std::optional<std::uint8_t> target() const {
    std::optional<std::uint8_t> request;
    if (desired) {
        request = qoS;
    }
    if (commission) {
        request = std::max(request.value_or(0), commission->qos);
    }

    return request;
}
```

Read an empty optional as “no request”. Zero is a real QoS. With both interests present the result is 1. Remove the ordinary interest and it remains 1. Remove only the commission instead and it becomes 0. Remove both and the gateway can unsubscribe.

In `MqttMcp::reconcile` compare that target with `confirmed`. A matching confirmed request can be reused. A pending operation must finish before another change is sent. When a packet is submitted the operation records the target and the record’s revision. If the desired state changes while the broker is answering, `acknowledged` sees the changed revision and runs reconciliation again.

The broker can grant a lower QoS than requested. The record keeps `granted` separately. This avoids an endless attempt to “correct” a valid lower grant. A rejection takes a different path and marks the record rejected. Check which of these occurred before changing the requested QoS.

### Follow one publication into two independent paths

Open `Mqtt::onPublish`. It passes the received packet to `MqttMcp::published`. The gateway gives the publication a sequence number, a wall-clock timestamp for reporting and a steady-clock time for measuring age.

![Solid arrows follow one publication. The two paths apply independent tests. The dashed arrow follows a later tool request, which needs its own publication grant.](figures/dispatch-paths.svg)

The greenhouse example commissions the measurement without asking for an ordinary copy. Add an ordinary startup subscription to the same filter in a private experiment and both paths can accept it. Consuming the ordinary copy does not cancel the assessment.

### What gets into the ordinary inbox?

The ordinary test in `published` looks for a desired matching filter that is active, pending or already confirmed. Overlapping matches still produce one ordinary decision for this packet. A matching permission by itself is insufficient.

The gateway tests the incoming payload limit. `Publication::document` then represents valid UTF-8 as text and other bytes in Base64. Topic, metadata and escaping all count toward the output. The gateway estimates the space needed for the MCP result including a 512-byte reserve. A payload that fits on the wire can still fail here. Compare the incoming and output limits before increasing inbox capacity.

A configured exact topic resource receives the accepted document before `enqueue` tries to deliver it. A reader can consequently find the latest value after a waiting client has consumed the message. The resource is one current value. It has no history to replay.

If no waiting caller accepts the entry, `enqueue` compares its serialized size with the byte budget. An individually oversized entry is dropped. Otherwise the oldest entries leave until the new one fits both the count and byte limits. Each removal contributes to the drop count.

For a configured Claude channel, a further branch considers fresh messages on the exact channel topic. `offerClaude` checks the interval and a size ceiling of 8,192 bytes before and after escaping less-than signs. A failed offer increments the channel rejection count. It cannot undo ordinary delivery or withdraw an observation already offered to AISuite.

### How can a waiting caller disappear?

Open `MqttMcp::receive`. The caller must be ordinary. If it supplies a filter, the registry must contain that exact ordinary grant. The gateway searches the inbox for the first matching entry. A peek leaves the entry in place. A consuming read removes it only after successful delivery.

When the inbox has no match, a zero timeout returns `empty`. A positive wait reserves one of 64 pending places. The record holds the filter, reply, deadline and timer. It also registers a cancellation callback. Now consider three possible endings.

| Event | What happens to the pending wait? |
|---|---|
| A matching message arrives | `enqueue` checks the deadline again, removes the waiter and cancels its timer before trying to deliver. If delivery fails it looks for another eligible waiter. |
| Time runs out | `endWait` removes the record, cancels the timer and replies with `timeout` and the drop count. |
| The client cancels | The same function removes the record without sending a timeout result. The HTTP router has replay disabled. |

Why remove the record before replying? Completing a reply can synchronously close a transport or expire another request. A fresh search after unsuccessful delivery avoids using a waiter that disappeared during that callback.

To see the consequence, leave a wait pending in one client, cancel it and send a fresh sample. With no other consumers, enough buffer space and an active subscription, an ordinary peek can still find the new sample.

### Where a measurement becomes an observation

In `AgentObserver::commission` the filter needs an exact agent grant. Other commissions must not intersect it. An intersecting output grant is also rejected. Otherwise a shade request could arrive back as a fresh reason to issue another request. A unique source ID binds the filter to its namespace and name in AISuite.

Follow `AgentObserver::offer` for a measurement. It finds a matching commission and tests the retained flag and raw payload length. It then serializes the MQTT document and tests its length again. The two limits answer different questions. Base64, quoting and a long topic can make a short binary reading expensive to present to a model.

The accepted offer carries the source ID, publication sequence, two timestamps and the serialized document. AISuite owns admission from this point. The ordinary inbox ID is assigned along a different path. Correlate by topic, sample value and time rather than assuming these two numbers must match.

**A useful failure experiment.** Imagine the retained reading at startup is yesterday’s report of dry soil. The ordinary reader can still inspect it. The greenhouse commission excludes retained deliveries. Look for an increase in `retainedSkipped` before checking the provider. No new request for water should follow from that delivery.

### A hot afternoon and a busy conversation

Open `Observations::submit` and `drain` in AISuite. The clock used here measures elapsed time. The observation must belong to a known source and a ready binding with current authority over the provider connection. An offer that is already stale, in the future or too large is rejected at admission.

Imagine three reports named A, B and C, spaced a second apart. Mara has chosen one waiting place. A starts a turn that lasts thirty seconds. B arrives while that turn is active. C arrives before it ends.

| Moment | What the scheduler keeps |
|---|---|
| A can begin immediately | A occupies the dispatch slot while the thread is checked. Submitting the turn frees the slot. The live turn still makes the conversation busy. |
| B arrives | B waits in the queue. With capacity zero it would have been displaced immediately. |
| C arrives | The single waiting place is full. The oldest waiting report, B, is displaced and C takes its place. |
| A finishes | `drain` checks age, authority, pending requests, activity and the minimum interval before moving C into the slot. |

A timer wakes the scheduler for expiry or for the next permitted dispatch. Suppose the turn took longer than C’s entire lifetime. The queue could become empty through expiry even if no fourth message arrived. A count of displaced or expired observations explains missing turns that an MQTT trace alone cannot explain.

### The last check before the model sees the reading

In `Observations::drain` the `display` policy hands the reading to the local receiver. It bypasses the remote insertion and inference paths. For the other two policies AISuite reads the thread first. A reply can arrive after a person has started typing a new turn. An activity revision distinguishes a fresh answer about the thread from one overtaken by a later event.

In `dispatch` the scheduler takes the reserved observation, checks its age again and advances the next permitted dispatch time. The namespace and source name label the output. The observation text remains data. The policy determines which operation receives it.

| Policy | Operation and evidence |
|---|---|
| `context` | A `ThreadInjectItems` request inserts a `function_call_output` item into the bound thread. A successful insertion leaves it available for a future question. |
| `turn` | A `TurnStart` request carries the output with an empty user input array. A returned turn ID lets the controller follow its lifecycle. |

The turn may finish before the reply identifying it arrives. `Observations::submitted` looks for an early terminal event with that ID before recording a live turn. Missing identity or ambiguous event ordering can leave the outcome uncertain. Losing a known active turn on disconnect can instead leave it unresolved.

A submitted turn still owes us an explanation for the silent monitor. Look for a call to `mqtt_publish` on the correct server. If there was none, the broker has no outgoing request to acknowledge.

### Follow a shade request back to the broker

When the model calls the publication tool, the app-server becomes an MCP client. The gateway checks the topic against its publication grants and checks payload and retention policy. The incoming observation never grants a right to publish by itself.

Open `MqttMcp::submitted`. A QoS 0 submission can return `submitted` immediately. For a pending operation the gateway stores the MQTT packet identifier, connection generation, reply and deadline timer. In `Mqtt.cpp` both `onPuback` and `onPubcomp` pass the identifier to `acknowledged`. The latter checks the current client and generation, extracts the operation and cancels its timer.

Three failures have different consequences.

| Event | What survives? |
|---|---|
| The tool request is cancelled | Its reply can be detached while the MQTT operation continues. The broker may still deliver the request. |
| The acknowledgement deadline expires | A publication loses its pending entry and the caller can receive `timeout_unknown`. A subscription stays pending with state `pending-timeout` so that a late acknowledgement can settle the filter. |
| The MQTT connection disappears | `disconnected` detaches the pending operations before completing remaining replies with `disconnected_unknown`. A new connection gets a new generation. |

Return to Mara’s shade. A completed turn, an acknowledged publication, a monitor reading and a measured shade position each answer a different question. Look for the last one actually observed. An uncertain reply is a reason to check downstream evidence before issuing another command.

### Reconstruct state after an interruption

First ask which process stopped. On a network reconnect, `MqttMcp::connected` uses the broker’s session-present bit. If the session is absent, it clears the confirmed requests before reconciling desired interests. If the process itself stopped, the in-memory inbox, outstanding waits and latest resource copies ended with it.

For a retained session, `AgentObserver::configure` loads configured commissions from the agent file and opens a companion file with `.commissions` appended to the session store path. It checks the file type, link count and size before mapping the file. `save` writes the dynamic commissions with filter, QoS, source ID, namespace and name. The remainder is padded with spaces and the mapping is flushed asynchronously. The store contains subscription intent. It cannot answer whether yesterday’s pump ran.

Finally open the event callback in AISuite’s `AutonomousController.cpp`. A recoverable binding can claim control when the bridge permits it and enable observations when the provider is ready. A resolved thread ID replaces the request to create a conversation. An unresolved creation blocks automatic recovery. A newly connected provider must establish authority for its own generation.

For a real incident, preserve these identities together. Record the broker session, effective commission, selected profile, thread ID and any known turn or packet ID. Then use the recovery checks in chapter 14 of the Operator’s Guide. This is how two shifts can agree on what happened without replaying a potentially consequential request.
