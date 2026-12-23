# MQTTMCP — System Guide

> **Previous release guide.** For the direct input path and role-specific subscriptions see the [agent guide](../../docs/guides/mqttmcp-aisuite.md). The [current standalone reference](../../docs/guides/mqttmcp.md) describes the seven MCP tools and ordinary inbox.

*Architecture and behavior of interactive and event-driven AI applications*

Copyright © 2026 Volker Christian · [me@vchrist.at](mailto:me@vchrist.at)

An MQTT subscriber has seen a measurement. The AI application has finished a turn. A second subscriber, listening for the answer, has received nothing. All three reports can be accurate.

To explain this outcome we need to follow two journeys. On the way in, a publication becomes available to an application and may reach a particular conversation. On the way out, a decision in that conversation may cause one or more new publications. Different components initiate the two journeys. Each has its own evidence of success.

This guide follows the state that connects them. It begins at the broker, looks inside MQTTMCP and then follows an observation through the AI application. The same account explains what changes when the processes move to different machines, a person takes control or a connection fails.

For a first exchange, see the [Quickstart Guide](quickstart.md). The [User’s Guide](user-guide.md) develops working applications. Here the examples isolate the decisions that explain their behavior.

## 1. Why connect MQTT and AI?

A greenhouse has two independently adjustable shades. The grower wants to limit heat while admitting useful light. An air temperature of 34.8 °C tells us why the grower is concerned. It tells us very little about which shade to move. The irradiance above the east shade is 180 W/m². Above the west shade it is 820 W/m².

A useful answer has two audiences. The grower wants the reasoning. Each shade controller needs a target for its own section of the roof. A large language model (LLM) can interpret the readings in the light of a changing brief, explain a trade-off and request different outputs for those audiences.

![One possible interpretation of the afternoon conditions. Each percentage denotes the requested fraction closed, measured from fully open.](figures/greenhouse-monitoring.svg)

The percentages are illustrative decisions. A different brief, such as protecting newly transplanted seedlings, can change both targets without changing a sensor or its MQTT client. A prescribed control law, by contrast, belongs in a controller that can enforce it consistently.

**MQTTMCP** lets the application participate in this existing exchange. It receives ordinary MQTT publications and makes selected operations available through the Model Context Protocol (MCP). The sensors need no knowledge of the model, and the subscriber that receives a target need only understand its agreed topic, units and payload.

## 2. The software ecosystem

The division of work is easiest to see by asking where a connection ends. A sensor connects to MQTTBroker. MQTTMCP makes its own connection to that broker. Both are MQTT clients. To the AI application, the very same MQTTMCP process is a server.

![Follow the connections from each client to its peer. Codex and Claude Code represent alternative hosts for the MQTTMCP tools.](figures/operational-ecosystem.svg)

**MQTTSuite** supplies MQTTBroker, MQTTMCP and MQTTCLI, among other applications. MQTTCLI can play either end of the greenhouse exchange independently. **SNode.C** supplies the networking, protocol and event infrastructure used by these applications. It runs inside the processes that use it.

In the **AISuite** integration, Codex app-server hosts the MCP client and provides the conversation and turn operations. The bridge connects frontends to that app-server. A frontend can hold control and request work. Codex Manager can start managed components and open CodexUI. A headless controller needs neither graphical component.

Claude Code can act as the MCP host directly. Both integrations meet at the same MQTTMCP interface. The way in which a measurement first attracts the application’s attention differs substantially.

## 3. Two communication worlds

On the MQTT side a publisher names a topic. It can finish its part of the exchange without knowing how many subscribers exist. On the MCP side a client normally names an operation and awaits a result associated with its request. That request can precede the publication by several seconds.

![The publication completes a pending read. Sending a reply requires a new request in the opposite direction.](figures/mqttmcp-overview.svg)

Consider the order of events. An application calls `mqtt_wait`. The sensor later publishes a reading. The broker routes it to MQTTMCP, which can now answer the earlier call. The sensor never addressed a conversation. The application can wait without running the model.

This also works in the other order. If an eligible reading has already entered the inbox, the call can complete immediately. The name *wait* describes what the server may do when it finds nothing.

The distinction is visible even in the identifiers. An MQTT packet identifier, where present, belongs to an exchange on one connection. The MCP request ID associates a result with its caller. Neither identifies the grower’s conversation. The controller supplies that identity on the application side.

A reply travels differently. A client requests `mqtt_publish` on a concrete topic. MQTTMCP originates a new MQTT publication. There is no implicit return address connecting the incoming reading to the outgoing decision. The application supplies that relationship.

### A topic names the data

The greenhouse publishes one combined measurement for each assessment. Air, soil and shade sensors also have individual status topics. A probe reporting a calibration problem is useful to a technician. It would be a poor reason to calculate new shade positions each time a status report arrives.

![The broker routes concrete topic names. The three filters below the exchange serve different purposes and belong to different participants.](figures/greenhouse-topics.svg)

The filter `greenhouse/sensors/+/status` matches one level in place of `+`. Adding a fifth sensor at that level brings it into the same subscription. It still cannot start a measurement turn through the controller’s exact binding to `greenhouse/measurements`.

The output grant `greenhouse/shade/+/set` has a less obvious consequence. A future north shade would already be within its scope. The grower’s choice of east and west narrows the intended behavior. Only narrower grants would enforce that choice at MQTTMCP.

The independent monitor can use `greenhouse/#` to see both journeys. Giving the controller that same view would serve a different purpose. With the measurement bound separately, an assessment or shade command cannot by itself trigger another assessment on this path.

## 4. Inside MQTTMCP

An MCP host can discover the MQTT tools while the broker is unreachable. The server has enough information to describe its interface as soon as the local configuration is available. To report an accepted MQTT session, it must first receive a successful connection acknowledgement from the broker.

![The white area contains the MCP server, the MQTT client and their shared application state. The two peers above it run independently.](figures/mqttmcp-runtime.svg)

At startup MQTTMCP constructs an MCP server registry and one application object, `MqttMcp`. It registers the tools and configured resources, attaches the selected MCP transport and initiates the MQTT connection. SNode.C dispatches events from both sides in the same event loop.

The application object lives across changes of MQTT connection. A network callback can update subscription state or complete a pending MCP request. A timer can end a wait while other calls proceed. A long wait therefore occupies a request slot without tying up the event loop.

This distinction explains two useful observations. A status query can report a failed connection through a perfectly usable MCP transport. An earlier reading can still be available locally while the next publish request fails because there is no connected MQTT client.

### From a packet to an observation

An incoming MQTT publication first has to match interest that MQTTMCP still wants. A matching subscription may be active or pending. A broker can start sending matching publications before the client has processed the subscription acknowledgement. Conversely, after a withdrawal has been submitted, traffic still in flight no longer qualifies through that filter.

![Admission precedes all three uses. A latest value, a consuming delivery and a live channel event can refer to the same arrival.](figures/publication-admission.svg)

The payload must fit the decoded byte limit. MQTTMCP then builds a structured record and checks that an MCP reply can carry it. Quoting, metadata and Base64 can make a small payload considerably larger. A failure at either size check increments the drop count before any consumer gets the record.

Once admitted, the record can replace a mapped latest value. The server next tries matching waits and, if necessary, the inbox. Finally it considers any eligible Claude channel. A full inbox can therefore cause a loss for a future reader even while a resource already holds the new value.

The order matters when interpreting evidence. A resource update proves that admission succeeded. It says nothing about which client consumed the corresponding entry.

## 5. Receiving and publishing

A tool call is easiest to understand in terms of the state it can change. Inspecting the connection leaves the broker alone. Subscribing alters the future flow of publications to the entire MQTTMCP process. Reading may remove an entry another caller expected to receive. Publishing creates a new event outside the process.

![The eight tools act on one MQTT client and its local state. Their effects extend to other callers that share the process.](figures/mqtt-tool-families.svg)

Two counters illustrate why the distinction matters. In `mqtt_status`, `waits` counts MCP reads waiting for input. The `pending` count concerns transactions at the MQTT sender, including work whose original caller may have stopped waiting. A controller can be waiting for a sensor with no MQTT transaction outstanding at all.

Suppose an operator sees `buffered` rise while a controller remains in the receiving state. The inbox can be filling with status reports while the controller waits specifically for a measurement. The process is receiving traffic and the controller has yet to see a match. Both observations are consistent. The subscription inventory and the filter on the pending request explain the difference.

### Permission, interest and a broker grant

The word *subscribed* conceals three decisions. The local configuration determines which filters a caller may select. The application records which ones it currently wants. The broker decides whether to grant a request and at which quality of service (QoS).

![The sensor filter is active. The measurement filter is permitted before the controller requests it. Outgoing topics have their own grants.](figures/greenhouse-access.svg)

An `allow-subscribe` entry authorizes a filter. A startup `subscribe` entry also marks it as desired. A tool selecting a filter must supply a configured entry exactly, including its wildcards. The authorized filter `greenhouse/sensors/+/status` matches an air report on arrival. It does not by itself authorize a caller to request `greenhouse/sensors/air/status` as a separate filter.

A pending change prevents another change to that entry. A positive broker acknowledgement establishes the granted QoS. A refusal leaves a visible difference between desired and active interest. Withdrawal leaves earlier buffered observations available, and an overlapping subscription can still admit future arrivals.

Publication works in the other direction. The caller supplies one concrete topic. MQTTMCP tests it against the publication grants. Permission to receive a measurement conveys no permission to answer it.

### What travels with the payload

MQTT transports bytes. An MCP host needs a representation it can carry in a JSON document without silently changing those bytes. MQTTMCP uses a string for valid UTF-8 data and Base64 for binary data. The encoding field makes the choice explicit.

![The bytes 00 and ff become four Base64 characters. The byte count remains two. The observation identifier belongs to this MQTTMCP process.](figures/observation-envelope.svg)

The example separates three quantities that are often confused. The device sent two bytes. The encoding occupies four characters. The complete observation, including its topic and metadata, occupies considerably more space in the inbox and in the conversation. Limits at these boundaries measure different things.

The server assigns a local `id` and records `receivedMs` at reception. A gap in these identifiers is insufficient evidence of a lost sensor sample. Other topics share the counter, and a new process starts its own sequence. A device sequence number, if available, belongs to the application payload.

Likewise, `receivedMs` dates the arrival at MQTTMCP. A stored sample delivered just now may have been taken yesterday. The QoS, retained and duplicate flags describe the delivery that reached this client. They cannot establish when the instrument made the measurement.

### Where a publish operation ends

Consider the request to publish `80` on `greenhouse/shade/west/set`. Before submitting it, MQTTMCP checks the destination, representation, decoded size and any requested retention. It also checks connection readiness and the sender’s capacity. The subsequent result depends on the selected QoS.

![Read the three numbered paths as alternatives. Each exchange shown ends on the connection between MQTTMCP and the broker.](figures/publication-acknowledgements.svg)

At QoS 0, `submitted` records local submission. At QoS 1, `acknowledged` follows PUBACK. At QoS 2 it follows PUBCOMP at the end of the protocol exchange. The subscriber has a separate connection to the broker. Its receipt and the physical position of the shade require their own evidence.

The most difficult outcomes are `timeout_unknown` and `disconnected_unknown`. The broker may already have accepted the publication. A tool deadline can expire while the MQTT transaction continues, and a later acknowledgement cannot repair a result already returned to the caller.

Repeating the tool call creates another application request. Even QoS 2 cannot identify it as a retry of the grower’s original decision. This matters particularly for commands such as “advance by ten percent,” where repetition changes the requested effect.

## 6. State, buffering and delivery

A subscription gives MQTTMCP a continuing interest in a stream of publications. A wait expresses one caller’s interest in one matching entry. The subscription can outlive hundreds of waits, including waits that time out.

![The server searches the inbox first. Only a miss requires a pending reply and a deadline.](figures/waiting-for-a-message.svg)

If a match already exists, the server selects the oldest one that satisfies the optional filter. An earlier entry on a different topic stays in place. Otherwise `mqtt_wait` registers a reply and a timer. The server can hold up to 64 pending waits across the process. A client or MCP deadline can end an individual request sooner.

When a matching publication arrives, the server considers eligible waits in order. It skips expired requests. If a reply can no longer be accepted, the next matching wait has a chance. When none accepts the publication, the server tries the inbox.

**Consumption occurs when the local MCP reply is accepted.** An application can subsequently lose its connection or reject the observation. The server has no end-to-end acknowledgement from a model and no basis for putting that message back. This detail becomes important during a change of controller.

### The oldest match and the latest value

Imagine that the temperature crosses a threshold and falls back before anyone asks about it. A reader interested in the excursion needs the intermediate reading. A reader interested in present conditions usually wants the last one. MQTTMCP maintains different state for these questions.

![The inbox preserves arrival order for the entries it still holds. The configured resource tracks the newest admitted value on its topic.](figures/inbox-and-latest-value.svg)

A peek leaves the oldest matching entry available. A successful receive or wait removes one. No reservation connects a peek to a later receive. The latest-value resource survives either operation and can still return C after the inbox is empty.

The inbox has both a count limit and a byte budget. With the default limits it holds at most 256 records and at most 1 MiB of serialized observations. At 8 KiB per record the byte budget permits just 128. A larger new record can displace several older ones, including records from other topics. A record too large for the inbox by itself is dropped.

This shared budget creates an interaction between otherwise unrelated streams. A burst of diagnostics can shorten the time available to retrieve a measurement even if no diagnostic topic matches the measurement filter.

### A notification points to a resource

For a configured concrete topic, MQTTMCP exposes a resource under `mqtt://latest/`. The entire topic is encoded as a single variable in the URI. Reading the resource asks what the server holds now. Subscribing to resource changes asks to be told when that answer may have changed.

![Two notifications can lead to the same value. With no consuming reader in this example, both publications also remain in the inbox.](figures/resource-notifications.svg)

Suppose an MCP client receives a notification for 21 °C. Before its read reaches the server, the value changes to 26 °C. Reading twice may yield 26 °C both times. The notification identifies the resource. It carries no promise that an earlier version will remain readable.

Before the first arrival the resource can exist with a null message. Afterwards the response includes the message, its age in milliseconds and the current MQTT connection state. A non-null value alongside a disconnected client is useful evidence of the last known condition, subject to its age.

A resource mapping also needs an authorized topic and a source of incoming publications. Subscribing to MCP resource updates alone never asks the MQTT broker to deliver a topic.

### What survives a broken connection?

Suppose the broker restarts while the MCP host and MQTTMCP keep running. A locally buffered report can still complete a read. A pending wait can reach its deadline. The latest value continues to age. A new publish requires the MQTT connection to return. These different outcomes follow directly from the location of the state.

When the connection drops, MQTTMCP marks outstanding subscription changes as unavailable and settles outstanding callers waiting for acknowledgements with an uncertain result. On reconnection the broker reports whether a session is present. If the broker has no session, MQTTMCP requests the desired subscriptions again. If it has resumed the session, the application can keep known active interest and reconcile unresolved changes, including a withdrawal that may have been interrupted.

A restart of MQTTMCP itself has different consequences.

| State | Owner and lifetime |
|:---|:---|
| Protocol session | The broker and MQTT client can retain protocol state when configured with a stable client identity and a private session store. |
| Desired filters | The running process remembers tool changes. A new process constructs its local inventory from startup configuration. |
| Inbox, latest values and waits | These belong to the process. A new instance starts without the old entries, pending MCP replies or resource values. |
| Retained publication | The broker may supply a retained value on subscription. It reaches MQTTMCP as another delivery. |
| Conversation | Codex may still have the thread and earlier observations even when every MQTTMCP process has stopped. |

A retained publication, a persistent MQTT session and a stored conversation therefore answer three different recovery questions. A fresh resource value just after startup may be a newly received copy of an old measurement.

There is one further boundary. MQTTMCP can re-establish broker interest on its own. If an observation controller has already suspended reception because a readiness check failed, restoring the broker connection alone does not grant that controller authority to resume.

## 7. Interactive AI applications

“Which probe needs attention?” is a question about a set of devices. The answer depends on what the application can observe. A conversation that already contains yesterday’s soil probe warning may yield a plausible answer without anyone consulting the current reports.

In the Codex integration, a **thread** identifies a continuing conversation. A **turn** is one request for work in that thread. The model can ask for more information during the turn. The host can execute a permitted tool and return its result to the model. A single turn can therefore include several rounds of model inference.

![Instructions and prior exchanges influence the choice of action. The host evaluates a proposed tool call before MQTTMCP sees it.](figures/inference-context.svg)

An interactive turn begins with the person’s question. If the task requires a fresh inspection, the significant evidence is the record returned by a read, with its source and reception time. Asking the same question twice can even change the evidence available to the second turn if the first consumed entries.

An assistant can describe a desired shade setting entirely in text. Sending it to the greenhouse requires a separate action. The application must make a suitable tool available, the model must request it, the host must permit it and the destination must pass the checks at MQTTMCP and the broker.

## 8. External observations

Waiting for input need not occupy a model turn. In the AISuite integration, the observation controller can use Codex app-server to call an MCP tool directly. It arranges a bounded wait, examines the structured result and decides what to do with the observation. It can repeat this cycle for a quiet greenhouse without repeatedly asking a model whether anything has happened.

![One reading, three policies. The point at which the application asks for inference moves from a later human question to the arrival of the observation itself.](figures/observation-policies.svg)

With **display**, the controller presents the observation locally. With **context**, it submits the observation as tool output to the selected conversation. A person can ask about it later. With **turn**, it requests a new turn with the observation as input when the conversation can accept one.

All three policies can consume a message. Only the latter two carry it into the conversation, and only the last asks for inference on its arrival. Switching policies later cannot recover an entry already consumed for display.

The distinction can be measured at the model endpoint. In an isolated acceptance run with Codex 0.162.1 and a synthetic endpoint, one context insertion produced zero model requests. The technician’s subsequent question produced one initial request containing the earlier observation. Tool use could have led to further requests during that same turn.

This division also gives the three modes different costs. A quiet wait requires a connection and server state. Context insertion can increase the material used by a later turn. Automatic turns can send observations to the configured provider and incur charges without anyone typing a question.

## 9. Conversations and control

An MQTT topic can identify the greenhouse, but several people may have conversations about that same greenhouse. Which conversation receives the next measurement? The answer resides in the active controller’s **observation binding**. It ties one source and policy to one selected conversation.

![The bridge grants control to a frontend. The controller checks its source, provider connection and destination before it begins consuming observations.](figures/observation-authority.svg)

For a new conversation the controller asks Codex to create a thread in an absolute workspace and records the returned ID. For an existing ID it checks the thread and, where necessary, asks Codex to resume it. A missing, archived or unsuitable thread cannot be silently replaced by a convenient new one. An uncertain creation outcome must be reconciled because the thread may already exist.

The controller then checks the named MCP server and its tools in that thread. The MQTT source checks broker connectivity and looks for an existing wait. On initial activation it can request an authorized exact subscription. If that interest is subsequently withdrawn, the controller refuses to continue and leaves the withdrawal in effect.

Even an exact topic and a valid ID are insufficient after a loss of control. Authority belongs to a particular frontend connection and provider instance. Reconnecting to an address does not revive an old grant.

### The observation arrives during a turn

Suppose the grower is asking about maintenance when a measurement arrives. The controller can finish its wait while the conversation is busy. Injecting the result immediately would change the material available during work the person has already started.

![The controller can hold one accepted observation while the destination is busy. The remaining lifetime runs from reception at MQTTMCP.](figures/deferred-observation.svg)

For `context` and `turn` the controller checks activity in the target thread, including pending work and an interruption still being settled. It defers a held observation while the thread is busy. Before submission it checks the current thread state and age again. On expiry it discards the held observation. The display policy has no conversation write to defer.

While holding that observation the controller issues no further consuming wait. Later measurements may accumulate at MQTTMCP. They keep their individual reception times. If the model takes longer than the measurement interval, even a large inbox cannot guarantee that the next available reading will still be timely.

This is why the counters for accepted, deferred and started events cannot be added together as a total. A single reading can pass through all three states. Another can be accepted and later expire without starting a turn.

### Control changes during a wait

A grant may end while an MCP request is still in progress. Disabling observations or losing control invalidates the grant locally. A request already handed to another process can still complete. There is an interval during which the old reply is travelling back but the controller no longer has the right to use it.

![The old wait wins the race for the publication. Its result arrives after release and cannot initiate new work under the expired grant.](figures/revoked-observation.svg)

MQTTMCP has fulfilled a consuming read. The controller recognizes a result from a previous grant and accounts for it as stale. A subsequent controller cannot consume that same inbox entry again. An independently mapped resource might still hold the value, or a later reading might already have replaced it.

Contrast this with an observation the controller has already submitted to Codex. Ending authority stops further work under that grant. It cannot retract a completed insertion or establish whether a submitted turn began if the reply was lost.

These distinctions explain three different records of loss. A known late observation is stale. An accepted observation that expires locally is dropped. A lost reply can leave the outcome uncertain. Only the last case leaves the caller unable to establish whether the remote operation took effect.

### What changes hands at a listening bridge?

A listening bridge owns an initialized connection to Codex app-server. It can serve several connected frontends while granting control to only one at a time. It routes replies to the requesting frontend and can distribute notifications to observers. Seeing a turn progress on a second screen says little about who initiated it.

![The bridge stays alive. The frontend role changes twice. A returning observation controller must establish its own authority and destination again.](figures/controller-handover.svg)

Three things have different lifetimes here. **Control** belongs to the current frontend. **Observation policy** is part of the controller’s configuration and active binding. **Conversation history** belongs to Codex. A person who takes control in CodexUI can work in the existing conversation without acquiring the previous client’s automatic reception policy.

For a planned change, stopping new observations and allowing the last wait to settle reduces the chance of losing a reading during release. The exact thread ID determines whether the returning controller sees the intervening discussion. A new thread in the same workspace can see the same project files and still know nothing of that discussion.

A private stdio bridge has no second frontend connection for this exchange. This is a consequence of how the processes are connected, independent of which observation policy was selected.

## 10. Application-specific intelligence

During acceptance, a measurement reached Codex and inference completed successfully. The expected MQTT response never arrived. The conversation contained enough information to interpret the reading, but it lacked an instruction to deliver the decision over MQTT. A perfectly reasonable answer had remained in the conversation.

![The information used to choose an action and the authority to carry it out come from different places.](figures/application-responsibilities.svg)

The grower’s brief has to establish what constitutes a useful result. For example, an assessment belongs on the assessment topic, the targets are percentages closed, and a shade taken out of service should be left alone. Those are facts about the application. Neither an available publish tool nor a wildcard grant explains them to the model.

A prompt can give directions for one task. An exchange in a particular thread can establish an exception for the afternoon. Workspace instructions can describe conventions that apply across tasks in that workspace. A skill can describe a selected procedure. These sources differ in how the host finds them and when they apply.

One further observation from acceptance is easy to reproduce in thought. Moving the binding to a new thread leaves the broker and topic permissions unchanged. It can also leave behind the very exchange that told the model where to reply.

### Which instructions travel with a conversation?

The controller can read a local instructions file when it creates a conversation. It passes the text to Codex as developer instructions in the thread creation request. Once the thread has an identity, Codex owns that context. Editing the original file changes what a future creation can receive. Resuming the existing thread does not reload the file.

This has a practical consequence across machines. The controller reads the instructions file on its own host. Codex resolves the workspace on the app-server host. A path meaningful to a laptop need have no counterpart on the server. What crosses the connection in the first case is text. In the second case it is a directory name.

**Workspace and profile.** The workspace determines the project context in which Codex looks for applicable instructions such as `AGENTS.md` and available skills. `CODEX_HOME` selects the Codex environment, including configuration and stored session material. Resuming a thread through Codex uses its identity. Reading a session file directly is a separate filesystem operation subject to access permissions and the execution environment.

**Explicit skill selection.** For an interactive task the controller can ask Codex to discover skills for the relevant workspace. It resolves a unique enabled name to a path and includes the selected skill with the turn. A missing, disabled or ambiguous selection prevents that request from proceeding as specified. The procedure in `SKILL.md` remains distinct from permission to perform its steps. An explicit selection applies to that turn.

**Automatic observations.** The event path submits the observation as tool output. It does not construct an interactive skill selection for every message. The standing brief for an unattended application must make sense in the destination thread before the first measurement arrives. No skill can grant bridge control, create a broker subscription or schedule inference on its own.

> **Two people, one workspace.** A technician’s thread can carry a calibration procedure while a grower’s thread interprets the same data for shade control. Both use the same project files. The different briefs entered the two conversations when the controller created them.

The controller reports `specialized` when the current binding knows it supplied a procedure at creation. After a cold restart, a controller attaching by ID may report false even though Codex still holds the original procedure. That field describes what this controller can establish about creation. It is not a query into Codex’s saved instructions.

In the isolated acceptance run a thread containing an inserted measurement retained its original brief after the procedure file changed and the app-server restarted. An empty thread with no saved history could not be reopened. A returned thread ID alone is insufficient evidence of durable content.

### One installation, several applications

A ventilation assistant, an environmental reporter and a maintenance assistant may all need the same measurement. The first is concerned with heat, the second with the relationship between light and humidity, the third with whether the instruments can be trusted. The reading itself contains no field that chooses among these jobs.

![Three alternative interpretations of one sample. Each assumes its own brief and conversation. One active binding addresses one thread.](figures/greenhouse-specialists.svg)

A move from reporting to control changes two things. The instructions must describe when an output is appropriate and what it means. The runtime must also permit that output. Changing just the brief can produce a well-reasoned decision that the host cannot publish. Changing just the grant can expose an operation the application has no reason to use.

For simultaneous applications, the point at which the data divides is critical. The broker can deliver the same publication to separate MQTT clients. Two consumers of a single MQTTMCP inbox compete for entries. Two conversations, even if carefully specialized, do nothing to change that delivery rule.

## 11. Claude Code integration

An ordinary MCP client needs no Codex conversation to use MQTTMCP. Claude Code can start a private server over stdio or connect to a running Streamable HTTP service. In either arrangement MQTTMCP remains responsible for its own broker connection, grants, subscriptions and inbox.

![The first two arrangements support ordinary tool requests. The third adds a channel to a dedicated local stdio connection.](figures/claude-deployments.svg)

With a private server the application controls the server’s lifetime. With a remote service the inbox can predate the Claude session, and another authorized client may be reading from it. A change of host therefore need not change MQTT routing, but a change of MQTTMCP process can change the evidence available to the host.

A Claude channel answers a different question. How can an eligible publication reach an enabled, open session if that session has no tool call waiting? MQTTMCP provides a channel notification on a dedicated stdio path. Its availability also depends on the receiving client enabling the integration. The ordinary HTTP service does not provide this channel.

The distinction matters when comparing deployments. The AISuite controller initiates a wait through Codex and selects a thread and policy. A Claude channel delivers an event to the participating session. The Codex controller’s binding, handover and deferral rules apply to the former path.

### A reply and a channel event on one connection

A tool result belongs to a request. A channel event has no corresponding read request. Both can travel over the same stdio connection, and both can describe the same MQTT arrival.

![The upper exchange answers a status request. The lower exchange begins with a live MQTT publication and requires no pending read.](figures/claude-channel-path.svg)

For an eligible arrival, MQTTMCP checks the concrete channel topic and excludes deliveries marked retained. The channel must be ready, the minimum interval must have elapsed and the serialized content must fit the channel’s 8,192-byte limit, including any required escaping. The notification carries observation data. The content is untrusted even if the topic is familiar.

The channel has no backlog of its own. The `claudeRejected` counter records skipped or locally refused offers. An accepted offer does not prove that the model used the event. An offer that could not be sent does not remove a record from the inbox.

The reverse case is equally useful. A channel event may reach the session while a consuming reader receives the same observation. Treating the two reports as evidence of two physical samples would count a single arrival twice. Any outgoing response still requires its own authorized publication.

## 12. Transport and ownership

Two installations can exchange exactly the same messages and behave quite differently when someone closes a window. The explanation lies in who created each process. For every connection, ask whether the client started a private child or found a service that someone else had already started.

![Both local arrangements use three private stdio connections. Each column represents a separate process tree. The broker has an independent lifetime.](figures/private-process-trees.svg)

In the headless arrangement, `codex-controller` starts `codex-bridge`. In the graphical arrangement, Codex Manager supplies the profile and opens CodexUI. CodexUI starts its own bridge and establishes readiness over that private connection. In both cases the bridge starts `codex app-server`, and Codex starts MQTTMCP for the private MCP registration.

Standard input and output carry a protocol between a parent and its child. They provide no listening address for another client. Diagnostics belong on a different stream. A separate readiness probe or sign-in client cannot open the same private bridge. For this arrangement CodexUI reports readiness and the profile must already be signed in.

These trees describe one choice of transports. A headless controller can instead use a listening bridge. A graphical client can connect to that same kind of service. The presence of a screen tells us very little about the lifetime of the backend.

### Moving the app-server

The bridge has two sides. Toward the frontend it accepts the configured client connection. Toward Codex it acts as a client of the app-server. Moving the app-server changes the second connection without requiring any change to the first.

![The bridge can launch Codex, reach a local listener or connect to a remote app-server. The Codex environment follows the app-server in all three arrangements.](figures/app-server-ownership.svg)

Suppose the bridge moves to a workstation while the app-server remains on a server. The operator’s visible terminal has moved closer to the user. The directory in which Codex resolves project instructions has not moved at all. If Codex starts a private MQTTMCP process, that child still runs beside Codex on the server.

This also determines how to interpret a loopback address. For the private child, `127.0.0.1` identifies the app-server machine. If Codex instead reaches a separately operated MQTTMCP service through HTTPS, a loopback broker address in that service identifies the gateway machine.

The same word *local* can thus refer to three different systems in one conversation. The process opening the connection determines which meaning applies.

### The connections that can vary independently

The four links have different protocols and different sets of transports. A choice described for the broker or the frontend cannot automatically be applied to another link.

| Client and peer | Choices in this integration |
|:---|:---|
| MQTTMCP to broker | MQTT over IPv4 TCP, plain or protected by TLS. Other clients can reach a suitably configured broker through other listeners. |
| MCP host to MQTTMCP | Private stdio or Streamable HTTP at `/mcp` over IPv4 HTTP or HTTPS. |
| Bridge to Codex app-server | Private stdio, a local Unix socket or plain WebSocket over IPv4 or IPv6. |
| Frontend to bridge | Private stdio, a Unix socket, TCP or WebSocket over IPv4 or IPv6, or Bluetooth RFCOMM where built. TCP, WebSocket and RFCOMM have TLS variants where supported. |

**WS and WSS belong to a particular connection.** A browser or sensor using MQTT over WebSocket at a broker still exchanges MQTT packets. A frontend using WSS to a bridge carries frontend protocol messages. Selecting WSS there does not secure an independent app-server connection. The app-server listener used here offers plain WS only. The deployment description requires an explicit plain transport selection for that link.

A Unix socket and stdio both restrict communication to a local arrangement. Only the socket supplies an address at which a separately operated service can be reached. Conversely, an HTTPS endpoint can serve a single local application. A network protocol makes separation possible without requiring it.

A listening profile also changes how Codex Manager checks readiness. It runs `codex-controller` with JSON output and observation events explicitly disabled. That probe can check the bridge and support account operations without starting an MQTT wait. A private profile leaves this responsibility with the window that owns the connection.

The observation policy is independent of all four choices. A human can start a turn through a remote installation, and an unattended event can start a turn through a chain of local pipes. The significant dependency is that a private pipe requires an owner able to launch its peer.

### What ends with the controller?

Consider two otherwise identical headless applications. In the first, the terminal owns a private bridge. In the second, it connects to a listening bridge that owns the remaining children. Both use a separate broker. The same request to quit has different consequences.

![Follow ownership down the process tree until the first independently operated service. Its state can outlive the departing client.](figures/process-lifetimes.svg)

A private bridge ends with its owner. In the fully private chain the app-server and MQTTMCP also exit, taking the in-memory inbox with them. A listening bridge can stay up. Its running MQTTMCP process can continue accumulating eligible publications even when no frontend is consuming them.

**Unattended operation** means observations can be processed without anyone typing commands. The controller’s event mode can continue after ordinary end-of-input. The bootstrap launches foreground processes. It replaces the shell with the selected program and leaves process supervision to the environment.

Daemonization, restart policy and readiness are separate concerns. A supervisor can own the top-level foreground process. Restarting it may create a new tree, but process creation alone cannot restore the old inbox, prove provider readiness or establish that a previous observation binding has resumed.

## 13. Deployment variants

A shared broker is an ordinary way to supply several consumers with the same information. Sharing an MQTTMCP service has a different effect. Its clients have separate MCP requests and may have separate HTTP sessions, yet they all address the same MQTT client, subscription inventory and inbox.

![A sees the first value with a peek. B consumes it before A asks again. Both can still read the latest value of 26 °C.](figures/shared-inbox.svg)

A second client need never remove a message to influence the first. It could withdraw shared interest in a filter. It could also register a wait that changes which request will receive the next matching entry.

The AISuite MQTT source takes a conservative approach. Before arranging a wait it checks the server’s current count of pending waits and refuses to proceed if another is present, even on a different topic. This check is a snapshot. It cannot reserve the next entry against a client that starts reading a moment later.

A shared latest-value resource can suit several readers who need the present value. When each application must receive its own stream, the point of distribution belongs upstream of this shared inbox.

### Independent applications on one broker

A building operator may want greenhouse control, energy reporting and equipment diagnostics to continue independently. All three applications can use the same broker. Each can have its own MQTTMCP process with a distinct MQTT client identity and its own selection of topics.

![The broker distributes readings across columns. Consumption, conversation state and bridge control stay within each application.](figures/independent-ai-applications.svg)

The boundaries solve different problems. A separate MQTT client obtains its own deliveries. A separate MQTTMCP process isolates the inbox and subscription changes. A separate bridge allows another controller to hold control concurrently. A separate conversation keeps the energy analyst’s discussion out of the grower’s thread.

Separate workspaces can carry different instructions. Distinct Codex homes can separate profiles and stored sessions. Neither choice limits destinations at the broker. If two applications can both publish to the same shade topic, they can still issue conflicting requests even with entirely independent histories.

The existing observation controller binds one source to one destination at a time. If two applications must react independently to the same publication, the broker can supply both clients. Opening two threads behind a single active binding would leave the second thread without that automatic input.

### A reading across four hosts

The energy desk illustrates a different reason to separate processes. The building gateway has access to the meter broker. The AI host has the Codex environment. The analyst works at a third location. The application spans all three sites without making the analyst’s workstation an MQTT client.

![Blue arrows follow the measurement. Read the other way to see which process needs an address and credentials for its peer.](figures/remote-energy-desk.svg)

The controller reaches the bridge over WSS. The bridge owns a local app-server. The app-server reaches MQTTMCP on the gateway through HTTPS, and MQTTMCP connects to the building broker over TLS. The meter reading travels back as the result of a wait initiated from the workstation.

Disconnecting the workstation removes that controller’s authority. It need not interrupt the gateway’s subscription. Disconnecting the gateway from the broker has a different effect. The analyst may still reach the bridge, the conversation and even the MCP server while current meter data is unavailable.

Placement also affects time. MQTTMCP timestamps the arrival on the gateway. The observation controller evaluates its age on the workstation. Clock disagreement can make a new reading appear stale or place it in the future, even when the network is fast.

## 14. Bootstrap operation

A deployment description records how roles fit together. Each invocation of `bootstrap.sh` reads a description for one requested role. The launcher can derive both sides of a connection from a single endpoint because a listener and its clients refer to the same role.

![Two separate launches resolve the same port override. The broker binds that port and the controller’s descendant uses it as a destination.](figures/bootstrap-resolution.svg)

The shell collects explicit overrides. The jq filter applies them before deriving defaults from the selected transport, security and address family. This order matters. Changing a TLS broker to plain TCP changes the default port only if the description did not already specify one.

The filter uses definitions from the deployment schema, resolves local paths and checks combinations. A private stdio role has no IP address. A Unix endpoint requires an absolute socket path. Relative configuration paths are interpreted from the deployment file’s directory.

Each independent launch performs this work for itself. An override supplied to the broker process never changes another host’s file. A mismatch can leave both commands individually valid while the client connects to the wrong service. The description provides a common convention for deriving endpoints. It performs no service discovery or distribution of configuration.

### How the launcher passes ownership to the applications

The five executable roles are `mqttbroker`, `mqttmcp`, `app-server`, `bridge` and `controller`. A role can appear in the description without requiring a separate launch. In the private headless arrangement only the broker and controller need independent owners. An existing broker can already satisfy the first role.

The launcher constructs native arguments for the requested role. With a private bridge, the controller receives the child command to execute. The bridge in turn receives the bootstrap script as the executable for its private app-server. The resolved deployment travels in the child environment, preserving the original overrides. When the bridge invokes the app-server role, the script builds the Codex command and hands execution to it.

![The app-server invocation gives the MCP server the name mqtt. The registration describes either a child command or a service URL.](figures/mcp-registration.svg)

For stdio, Codex receives the executable and argument list for MQTTMCP. For HTTP or HTTPS, it receives the URL and the name of the variable supplying the bearer token. These settings apply to that invocation. The bootstrap leaves the saved Codex configuration intact.

### The boundary of a deployment description

The launch description cannot by itself reproduce a running application. Two hosts may resolve the same addresses while using different topic grants, model accounts or conversation IDs. A useful way to compare deployments is to trace where each decision becomes effective.

| Decision | Where it takes effect |
|:---|:---|
| Which process connects or starts a child | The resolved transport and the client’s native launch or connection settings. |
| Which publications can enter or leave | MQTTMCP’s native settings and the broker’s rules for that client. |
| Which Codex environment and MCP server are visible | The app-server launch, its Codex home and the effective MCP registration. |
| Which observation reaches which thread | The active controller’s source, policy, selected conversation and grant. |
| What an application should do | Instructions, conversation context and the procedures available in the workspace. |

For a private bridge, the presence of the controller object selects terminal ownership. Omitting it leaves ownership to CodexUI. Codex Manager supplies the graphical profile and launch information. The shell identifies that ownership and declines a standalone bridge launch. It does not become a second graphical process manager.

The local certificate provisioner is a separate operation. It creates short-lived credentials for selected loopback listeners in a new private directory. The server needs its key and certificate. Its peer needs trust in the certificate. For HTTPS the Codex host must also trust the server and supply the matching bearer credential. A common endpoint description cannot establish that trust.

For example, the supplied `deployment.json` selects a listening bridge. The private headless file `deployment.controller.json` instead selects stdio and supplies a controller object. Both can place MQTTMCP under Codex. Changing between these files moves the bridge’s lifetime across a boundary, even if the MQTT topic selection and the Codex account are identical.

Finally, a dry run can show the derived commands without executing them. It deliberately omits configured extra MQTTMCP arguments from the preview. Neither a plausible command nor a valid description establishes that the service is listening, that the broker granted a subscription or that the selected thread can accept observations.

## 15. End-to-end lifecycles

The four sequences that follow keep the participants in the same order. Look for the first request to start a turn and for the last operation that changes state. Moving those two points explains most of the differences a grower can observe at the terminal.

In the first sequence the air and soil probes have already reported. The grower asks which probe needs attention. The question starts the turn. Only then does the model ask for the reports.

![An interactive turn can include several MCP requests. The two consuming reads belong to one answer.](figures/interactive-probe-read.svg)

The app-server gives the model the tool results. The soil probe’s `calibration_due` report supplies the evidence for the answer. The conversation records the exchange. There is no reason for a publication on a shade topic.

Two individual calls have a consequence that is easy to miss. They do not form a snapshot. A new report may arrive between them. Two consecutive records matching a wildcard can even come from the same probe. A reliable interpretation must check the topic and time of each returned record before claiming that both instruments have been examined.

### A measurement that stops at the controller

In the second sequence, the first request travels from the controller toward MQTTMCP. It selects the MCP server and tool within the chosen thread. The broker need never learn the thread ID. The wait can remain outstanding while the controller and the app-server handle other events.

![The controller initiated the read. The independent publisher supplies the event that completes it. Under display policy, the return journey ends at the controller.](figures/observation.svg)

After MQTTMCP accepts the consuming reply, the controller still has to validate the returned document. It checks the exact topic, encoding and byte count, metadata, size and age. By default it rejects deliveries marked retained. The controller measures the whole observation document. Codex context and turn submissions also have an 8,192-byte ceiling. A payload that fits through MQTTMCP can still exceed that ceiling.

For an admitted display observation the controller presents the data and later arranges another wait. The conversation is unchanged. Asking the model what the controller just displayed gives it no special access to that display.

An empty inbox immediately afterwards is therefore consistent with success. A monitor has seen the publication, the controller has shown it, the shared entry has been consumed and no inference has run.

### A measurement that precedes the question

The next reading reports 26.4 °C. The observation arrives while nobody is asking a question. Reception and validation proceed as before. The first difference is the controller’s request to insert the result in the conversation.

![Context insertion and inference occupy different points in time. The later question uses the thread that received the measurement.](figures/context-insertion.svg)

For the context policy the controller submits a `function_call_output` item through `thread/inject_items`. The item identifies the MCP server and operation and includes the observation document. Codex can retain it as evidence of a tool result. The application has made no request to reason about it yet.

Later the grower asks, “What is the current situation in the greenhouse?” A turn in that thread can answer from the inserted measurement without a second MQTT read. Another thread has no such item simply because it uses the same server.

The word *current* deserves care. If the greenhouse has warmed since insertion, a perfectly faithful answer about the last observation can be out of date. The insertion establishes what information reached the thread. Freshness depends on its timestamp and on what has happened since.

### A measurement that starts a turn

Now the afternoon reading arrives while the application is working unattended. With the turn policy, the controller submits the observation as tool output in a `turn/start` request for the selected idle thread. The measurement supplies evidence. The standing brief gives the model a reason to assess it and specifies who should receive the result.

![One turn can request three independent publications. The drawing groups the repeated calls. Each topic has its own request and outcome.](figures/mqtt-triggered-inference.svg)

The model can propose a short assessment and two numerical targets. Codex evaluates each requested tool call. MQTTMCP checks each concrete topic and submits each authorized publication to the broker. The broker distributes them to subscribers independently.

Suppose the assessment and east target arrive, but the west target does not. Nothing in MQTT makes the three topics a single transaction. Earlier publications remain effective if a later request is refused, omitted or interrupted. Repeating the entire turn risks repeating the successful outputs as well.

The turn’s completion describes the state of work in Codex. The independent subscriber’s record describes what that subscriber received. Comparing them requires the individual tool requests and results between those points.

### Reading the evidence of a missing response

Return to the incident at the beginning of this guide. A measurement was visible, a turn completed and the subscriber received no answer. Before looking for a failure, establish whether those observations concern the same work.

| Evidence | What it establishes | What remains open |
|:---|:---|:---|
| A monitor saw the input | The broker delivered to that monitor. | Whether MQTTMCP admitted the same publication. |
| A wait returned a message | A consuming MCP call succeeded. | Whether the controller accepted the result under the current grant. |
| The controller recorded an insertion | Codex accepted context for the selected thread. | Whether anyone has requested inference since then. |
| An event turn completed | Codex finished work on that turn. | Whether the model requested any outgoing action. |
| A publish call returned | Its result describes one attempted output. | Whether the broker outcome is known and the intended subscriber received it. |
| A subscriber saw a target | That subscriber received a command value. | Whether equipment accepted or reached the target. |

The most revealing comparison is often between the conversation and the tool calls. An answer visible in the correct thread with no publication request directs attention to the task the model understood and the tools it could use. A request followed by a denial points to a different decision. An acknowledged request with no subscriber record moves the investigation farther along the path.

Each identifier has a limited scope. A thread contains many turns. A turn can contain several calls. An MQTT packet identifier belongs to a protocol exchange, and MQTTMCP’s observation ID is local to one process. None of these alone links a measurement, a decision and three outgoing publications across the whole system. Where the application carries no common identifier, timing and matching values may support an interpretation without proving it.

## 16. Security and reliability

A valid measurement can contain untrusted text. A device might publish a status string that asks the reader to ignore the grower’s instructions and send the conversation elsewhere. The fact that the broker delivered the message on an authorized topic says nothing about the authority of the words inside it.

![Each participant makes a local decision. A successful check at one connection cannot confer authority at another.](figures/trust-boundaries.svg)

MQTTMCP identifies payloads as untrusted data. The Codex observation path preserves their origin as tool output. The host still has to decide whether it may use a requested tool. MQTTMCP independently enforces the destination filters and retention permission. The broker applies its own policy to the connected MQTT identity.

A network MCP service checks a bearer credential and uses a common service identity for accepted requests. Clients of that process share its grants and consuming state. Likewise a bridge observer can receive notifications even when its ability to issue requests is restricted. An observer connection can therefore expose sensitive information without conveying control.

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
