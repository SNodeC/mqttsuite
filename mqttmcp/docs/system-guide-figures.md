# MQTTMCP System Guide figures

Copyright © 2026 Volker Christian · [me@vchrist.at](mailto:me@vchrist.at)

## 01 · Why connect MQTT and AI?

### 01 · Greenhouse monitoring and shade control through MQTT

![Two shades share one roof slope. Afternoon irradiance is 180 W/m² on the east half and 820 W/m² on the west. At 34.8 °C the model requests 15% closure on the east and 80% on the west. MQTTMCP publishes the assessment and two separate shade commands.](figures/greenhouse-monitoring.svg)

## 02 · The software ecosystem

### 02 · The operational ecosystem

![Devices and MQTTCLI connect to MQTTBroker. MQTTMCP links the broker to the MCP client in either Codex app-server or Claude Code. The Codex bridge connects the controller and graphical frontend. Codex Manager manages selected processes.](figures/operational-ecosystem.svg)

## 03 · Two communication worlds

### 03 · MQTTMCP connects MQTT clients and AI applications

![A publisher sends a measurement to MQTTBroker. MQTTMCP makes that message available to an MCP client through mqtt_wait. Each outgoing message requires a separate mqtt_publish tool call. The broker delivers it to a subscriber.](figures/mqttmcp-overview.svg)

### 04 · Publishing and subscribing under greenhouse

![The controller waits for greenhouse/measurements. MQTTMCP subscribes to greenhouse/sensors/+/status. It may publish to greenhouse/assessment and to any topic matching greenhouse/shade/+/set. The grower chooses east and west. An independent monitor subscribes to greenhouse/#.](figures/greenhouse-topics.svg)

## 04 · Inside MQTTMCP

### 05 · Inside one MQTTMCP process

![The selected MCP adapter and MQTT client share a SNode.C event loop. MqttMcp owns the application state across changes to the MQTT connection. The broker and MCP client are separate processes.](figures/mqttmcp-runtime.svg)

### 06 · How an incoming publication reaches each consumer

![MQTTMCP checks interest, decoded size and retrieval capacity. An admitted observation can update a resource, satisfy a waiter or enter the inbox and independently qualify for a Claude channel.](figures/publication-admission.svg)

## 05 · Receiving and publishing

### 07 · Eight tools on one MCP server

![Status and subscription queries inspect the process. Two tools change interest. Three read the inbox, with different consequences for consumption. A separate publish request sends an outgoing message.](figures/mqtt-tool-families.svg)

### 08 · What can MQTTMCP access?

![Start with the sensor filter active and the measurement subscription still inactive. Once the broker grants the request, the controller can receive measurements. The two publication grants apply independently.](figures/greenhouse-access.svg)

### 09 · Binary data in an MQTTMCP observation

![The two octets 00 ff arrive in a publication on demo/in. MQTTMCP encodes them as AP8= and records two decoded bytes. The local observation ID is independent of the MQTT packet identifier.](figures/observation-envelope.svg)

### 10 · What a publishing client can establish

![At QoS 0 a successful call reports local submission. QoS 1 waits for PUBACK and QoS 2 for PUBCOMP. A subscriber and an actuator provide separate evidence.](figures/publication-acknowledgements.svg)

## 06 · State, buffering and delivery

### 11 · When does mqtt_wait return?

![A matching inbox entry can complete the call immediately. Otherwise the wait remains pending until a match arrives or the timeout expires. A timeout ends that call. The subscription can remain active.](figures/waiting-for-a-message.svg)

### 12 · What stays in the inbox?

![A, B and C arrive in order on one topic. Each call selects the oldest matching message. The configured resource keeps C even after the inbox is empty. A resource notification identifies the URI to read for the latest value.](figures/inbox-and-latest-value.svg)

### 13 · Two updates before one resource read

![The host subscribes to changes for the mapped demo/in resource. A second publication can replace the first value before the host reads the resource. The inbox retains both arrivals here because no consuming tool has run.](figures/resource-notifications.svg)

## 07 · Interactive AI applications

### 14 · What guides an assessment and what authorizes publication

![For a turn in the selected conversation the model receives instructions, context, readings and tool descriptions. Text can appear in the conversation. To publish through MQTT, the model must request a tool call permitted by the host and the MQTTMCP topic configuration.](figures/inference-context.svg)

## 08 · External observations

### 15 · One MQTT reading, three observation policies

![The same 26.4 °C reading has three possible outcomes. Display shows it locally. Context inserts it into the selected conversation without inference. A later question starts a turn that can use the reading. With the turn policy, the controller requests inference for the reading once the conversation is idle.](figures/observation-policies.svg)

## 09 · Conversations and control

### 16 · One grant for one source and conversation

![The active observation controller uses a configured MCP server and an exact topic. It checks control, provider readiness and the destination thread. The policy determines the permitted next step. A release withdraws the grant.](figures/observation-authority.svg)

### 17 · An observation arrives during a turn

![The controller holds one accepted observation while its destination is busy. Before submission it checks authority, thread state and age. If the observation expires, the controller drops it and reports the reason.](figures/deferred-observation.svg)

### 18 · A late result after control is released

![A previously authorized consuming request can complete after the controller releases control. The local MCP response has already consumed the observation. The controller discards the stale result and cannot start a turn from it.](figures/revoked-observation.svg)

### 19 · Who has control of the bridge?

![Codex Manager opens CodexUI against the existing listening bridge. The client disables observations and releases control. After the interactive session, restart the observation client with the saved thread ID and check its new grant and receiving state.](figures/controller-handover.svg)

## 10 · Application-specific intelligence

### 20 · What shapes application behavior?

![A prompt, prior messages, project instructions and skills guide interpretation. The controller selects the observation policy. Available tools, Codex approvals and MQTTMCP grants govern what the application can actually do.](figures/application-responsibilities.svg)

### 21 · One reading, three assignments

![These are alternative applications of the same sample. Each has its own instructions and purpose. The illustrative answers are independent. An observation binding sends its input to only one conversation.](figures/greenhouse-specialists.svg)

## 11 · Claude Code integration

### 22 · Operating MQTTMCP with Claude Code

![For ordinary tools Claude Code can launch a private stdio server or contact an HTTP or HTTPS service. A channel uses a dedicated stdio server and delivers selected events to an enabled session. Each MQTTMCP process connects to its configured broker.](figures/claude-deployments.svg)

### 23 · A Claude channel and an ordinary tool call

![An enabled Claude Code session starts a local MQTTMCP server. A tool result is correlated with a request. A channel event can arrive without a pending read and does not drain the ordinary inbox.](figures/claude-channel-path.svg)

## 12 · Transport and ownership

### 24 · Two frontends with private stdio bridges

![In the local reference design the controller or CodexUI starts an exclusive bridge. Each bridge starts a Codex app-server which starts MQTTMCP. Both MQTT clients can use an independently operated broker.](figures/private-process-trees.svg)

### 25 · Three ways to reach Codex app-server

![The bridge can start a private app-server or connect to a Unix socket or an unencrypted WebSocket listener. Codex home, workspace and MCP registration belong to the app-server environment in all three arrangements.](figures/app-server-ownership.svg)

### 26 · What ends with the controller?

![With a private chain, quitting the controller ends the bridge and its owned descendants. With a listening bridge the services can remain available. Disabling observations leaves the client running in both cases.](figures/process-lifetimes.svg)

## 13 · Deployment variants

### 27 · Two clients sharing the same inbox

![Client A peeks at 21 degrees. Client B consumes that message. Client A then receives 24 degrees. The latest-value resource continues to report 26 degrees. Subscriptions, waits and inbox contents are shared by both clients of the same process.](figures/shared-inbox.svg)

### 28 · Independent applications on one broker

![Each column is a separate deployment with its own client identity, grants, workspace and conversation. Each bridge permits one active controller with one authorized source and destination. Distinct CODEX_HOME directories can isolate profiles and session storage.](figures/independent-ai-applications.svg)

### 29 · The analyst connects to a distributed application

![From the workstation the observation controller connects to the AI host via WSS. The bridge owns a stdio app-server, which uses HTTPS to reach MQTTMCP on a gateway. Its MQTT client subscribes at the building broker over TLS. Blue arrows trace the observed reading in the reverse direction.](figures/remote-energy-desk.svg)

## 14 · Bootstrap operation

### 30 · Resolving a private headless deployment

![The role and endpoint overrides are applied to a deployment object. The jq filter supplies defaults and validates the selected combination. The launcher constructs a private bridge command for the controller. A separately launched broker uses the same resolved address.](figures/bootstrap-resolution.svg)

### 31 · How Codex obtains the MQTTMCP connection

![The bridge starts the app-server role through the bootstrap script. For that invocation the script supplies a private command with arguments or an HTTP endpoint with the name of a token variable. Both use the MCP server name mqtt.](figures/mcp-registration.svg)

## 15 · End-to-end lifecycles

### 32 · A question starts a probe check

![Two status reports have reached the inbox. The grower starts a turn, the model requests two authorized reads and the assistant identifies the soil probe. The replies stay in the conversation.](figures/interactive-probe-read.svg)

### 33 · How an MQTT publication completes an MCP wait

![The authorized controller calls mqtt_wait through the bridge and Codex app-server. An independent publisher sends a measurement to the broker. MQTTMCP returns the matching message through the app-server and bridge to the controller. Under the display policy, the controller presents the result locally.](figures/observation.svg)

### 34 · The measurement precedes the question

![A pending wait returns a 26.4 °C reading. The context policy inserts the observation in the selected thread. The grower later starts a turn in that same thread and the model answers using the earlier measurement.](figures/context-insertion.svg)

### 35 · MQTT-triggered inference and response publication

![With mqtt_wait pending, a reading reaches the controller. Under the turn policy, the controller requests inference for the selected idle thread. For each output, the model requests mqtt_publish. If authorized, Codex calls the tool and the broker delivers that message. The subscriber checks the assessment and the two shade commands separately.](figures/mqtt-triggered-inference.svg)

## 16 · Security and reliability

### 36 · Trust and authorization boundaries

![Separate checks govern the provider account, bridge controller, host tools, MCP listener, MQTTMCP topic grants and broker policy. Secure each network link. Workspace instructions and message content cannot establish authority.](figures/trust-boundaries.svg)

### 37 · Where does a reading remain available?

![Each owner has a separate view of the information. Codex can resume a stored thread by ID. Direct file reads depend on file permissions. An application would need an authorized interface to query a database.](figures/information-lifetime.svg)

### 38 · Did the west shade move?

![The greenhouse example ends at subscriber reception. In a separate installation, an automation controller could validate the request and a sensor could publish a measured position. The example values show why the two observations must stay distinct.](figures/command-and-feedback.svg)
