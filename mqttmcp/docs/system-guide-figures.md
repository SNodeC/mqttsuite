<!-- snodec:begin page-header -->
<a id="banner"></a><a id="page-overview"></a>
<p><picture><source media="(max-width: 640px)" srcset="../../docs/media/nav/banner-mqttmcp-compact.svg"><img src="../../docs/media/nav/banner-mqttmcp.svg" alt="MQTTSuite — MQTTMCP" width="100%"></picture></p>
<p><a href="README.md#banner" title="Up to Guides"><picture><source media="(prefers-color-scheme: dark)" srcset="../../docs/media/nav/up-guides-dark.svg"><img src="../../docs/media/nav/up-guides-light.svg" alt="Up to Guides" title="Up to Guides" width="160" height="28"></picture></a><a href="https://github.com/VolkerChristian#banner" title="Volker Christian account"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../docs/media/nav/account-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../docs/media/nav/account-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../docs/media/nav/account-dark.svg"><img align="right" src="../../docs/media/nav/account-light.svg" alt="Volker Christian account" title="Volker Christian account"></picture></a><a href="https://github.com/SNodeC#banner" title="SNode.C organization"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../docs/media/nav/organization-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../docs/media/nav/organization-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../docs/media/nav/organization-dark.svg"><img align="right" src="../../docs/media/nav/organization-light.svg" alt="SNode.C organization" title="SNode.C organization"></picture></a><a href="../../README.md#banner" title="MQTTSuite repository"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../docs/media/nav/repository-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../docs/media/nav/repository-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../docs/media/nav/repository-dark.svg"><img align="right" src="../../docs/media/nav/repository-light.svg" alt="MQTTSuite repository" title="MQTTSuite repository"></picture></a><br clear="all"></p>
<!-- snodec:end page-header -->

# MQTTMCP System Guide figures

Copyright © 2026 Volker Christian · [me@vchrist.at](mailto:me@vchrist.at)

## 01 · Why connect MQTT and AI?

### 01 · Greenhouse monitoring and shade control through MQTT

![Two shades cover the east and west beds of the tomato greenhouse. This example controls only the shades. Afternoon irradiance is 180 W/m² on the east half and 820 W/m² on the west. At 34.8 °C the model requests 15% closure on the east and 80% on the west. MQTTMCP publishes the assessment and two separate shade commands.](figures/greenhouse-monitoring.svg)

## 02 · The software ecosystem

### 02 · The operational ecosystem

![The MQTTMCP agent connects to the bridge. Codex app-server calls MQTTMCP tools independently. CodexUI and the interactive terminal are also bridge clients. Claude Code uses ordinary MCP and can receive channel events.](figures/mqttmcp-peers.svg)

## 03 · Two communication worlds

### 03 · MQTTMCP connects MQTT clients and AI applications

![A publisher sends a measurement to MQTTBroker. MQTTMCP makes that message available to an MCP client through mqtt_wait. Each outgoing message requires a separate mqtt_publish tool call. The broker delivers it to a subscriber.](figures/mqttmcp-overview.svg)

### 04 · Publishing and subscribing under greenhouse

![The agent follows greenhouse/measurements. The ordinary sensor filter covers four reports. The output grants permit an assessment and individual shade targets. A separate monitor sees both directions.](figures/greenhouse-routing.svg)

## 04 · Inside MQTTMCP

### 05 · Inside one MQTTMCP process

![MQTTMCP shares one MQTT connection between ordinary tools and commissioned sources. The agent opens its own frontend connection to the bridge. SNode.C dispatches events for all these connections.](figures/mqttmcp-runtime.svg)

### 06 · How an incoming publication reaches each consumer

![One arrival is examined independently for ordinary demand and for an agent commission. The two paths enforce their own limits. Ordinary delivery can update a resource, satisfy a reader and feed an eligible channel. The agent applies its binding policy.](figures/publication-admission.svg)

## 05 · Receiving and publishing

### 07 · Seven tools on one MCP server

![Both roles can inspect status, list their subscriptions, change authorized interest and publish. Ordinary clients can also peek or consume. A zero timeout selects an immediate consuming read.](figures/mqtt-tool-families.svg)

### 08 · The greenhouse inputs and output grants

![Ordinary readers follow sensor reports. A commission selects the combined measurement for the agent. The broker grants the subscription. Each output must match an independent publication grant.](figures/greenhouse-grants.svg)

### 09 · Binary data in an MQTTMCP observation

![The two octets 00 ff arrive in a publication on demo/in. MQTTMCP encodes them as AP8= and records two decoded bytes. The local observation ID is independent of the MQTT packet identifier.](figures/observation-envelope.svg)

### 10 · What a publishing client can establish

![At QoS 0 a successful call reports local submission. QoS 1 waits for PUBACK and QoS 2 for PUBCOMP. A subscriber and an actuator provide separate evidence.](figures/publication-acknowledgements.svg)

## 06 · State, buffering and delivery

### 11 · When does mqtt_wait return?

![With a positive timeout, a matching inbox entry can complete the call immediately. Otherwise the wait remains pending until a match arrives or the timeout expires. A timeout ends that call. The subscription can remain active.](figures/waiting-for-a-message.svg)

### 12 · What stays in the inbox?

![A peek leaves all three entries available. Three successful mqtt_wait calls consume the entries in arrival order. The latest value stays at 26 °C.](figures/ordinary-inbox.svg)

### 13 · Two updates before one resource read

![The host subscribes to changes for the mapped demo/in resource. A second publication can replace the first value before the host reads the resource. The inbox retains both arrivals here because no consuming tool has run.](figures/resource-notifications.svg)

## 07 · Interactive AI applications

### 14 · What guides an assessment and what authorizes publication

![For a turn in the selected conversation the model receives instructions, context, readings and tool descriptions. Text can appear in the conversation. To publish through MQTT, the model must request a tool call permitted by the host and the MQTTMCP topic configuration.](figures/inference-context.svg)

## 08 · External observations

### 15 · One MQTT reading, three observation policies

![The agent can display a commissioned reading at the gateway, insert it into the selected thread or start a turn with it. Only the last policy requests inference on arrival.](figures/commission-policies.svg)

## 09 · Conversations and control

### 16 · Several sources and one conversation

![A roof measurement and a soil report have distinct source labels. Both use the same policy and selected thread. The active agent needs bridge control, a ready provider and a verified conversation.](figures/observation-authority.svg)

### 17 · An observation arrives during a turn

![With room for a waiting reading the agent can defer work until the thread is idle. If the reading reaches its age limit first, it expires without starting a turn.](figures/queued-reading.svg)

### 18 · When the reply to a turn request is lost

![A request can fail to arrive or a turn can begin before its reply is lost. The agent counts the outcome as uncertain and never resubmits that reading. After recoverable loss it verifies the same thread before accepting new work.](figures/revoked-observation.svg)

### 19 · Who has control of the bridge?

![In exclusive mode the gateway agent leaves the independently operated bridge. CodexUI takes control for an interactive turn and releases it. The restarted agent selects the saved thread and checks the binding again.](figures/agent-handover.svg)

## 10 · Application-specific intelligence

### 20 · What shapes application behavior?

![A prompt, prior messages, project instructions and skills guide interpretation. The controller selects the observation policy. Available tools, Codex approvals and MQTTMCP grants govern what the application can actually do.](figures/application-responsibilities.svg)

### 21 · One reading, three assignments

![A grower asks about sunlight, a reporter compares the temperature with a target and a technician checks the soil probe. All three questions concern the same afternoon reading.](figures/greenhouse-specialists.svg)

## 11 · Claude Code integration

### 22 · Operating MQTTMCP with Claude Code

![For ordinary tools Claude Code can launch a private stdio server or contact an HTTP or HTTPS service. A channel uses a dedicated stdio server and delivers selected events to an enabled session. Each MQTTMCP process connects to its configured broker.](figures/claude-deployments.svg)

### 23 · A Claude channel and an ordinary tool call

![An enabled Claude Code session starts a local MQTTMCP server. A tool result is correlated with a request. A channel event can arrive without a pending read and does not drain the ordinary inbox.](figures/claude-channel-path.svg)

## 12 · Transport and ownership

### 24 · Two frontends with private stdio bridges

![In these ordinary tool installations the terminal or CodexUI owns a bridge. Each bridge starts a Codex app-server which can launch MQTTMCP. Both connect to a separately operated broker. Solid arrows show who starts each process. Dashed arrows lead to listeners.](figures/private-process-trees.svg)

### 25 · Three ways to reach Codex app-server

![The bridge starts a private app-server over stdio or connects over WebSocket using a local Unix socket or an unencrypted IP connection. Codex home, workspace and MCP registration stay with the app-server.](figures/app-server-ownership.svg)

### 26 · What ends with the controller?

![Closing a terminal can end its private process tree. A listening service with a separate owner can continue to serve other clients. Any process that exits loses its in-memory inbox.](figures/process-lifetimes.svg)

## 13 · Deployment variants

### 27 · Two clients sharing the same inbox

![Ordinary client A peeks. Client B consumes the first reading. A consumes the second. Both can still read the latest value. These operations do not consume commissioned observations.](figures/ordinary-readers.svg)

### 28 · Independent applications on one broker

![Each MQTTMCP process has its own client ID, agent policy and output grants. The three agents use separate bridges and conversations. One inserts context while the other two request turns.](figures/independent-agents.svg)

### 29 · The analyst connects to a distributed application

![CodexUI observes the selected thread over WSS. The gateway sends meter readings through its own WSS connection to the bridge. Codex calls the gateway’s MCP tools over HTTPS. The gateway subscribes to the broker over TLS.](figures/meter-gateway.svg)

## 14 · Bootstrap operation

### 30 · Resolving a private headless deployment

![The private controller profile uses TLS with a default broker port of 8883. Passing --mqttbroker-port 9883 to both launches makes the broker and the controller’s MQTTMCP descendant use 127.0.0.1:9883.](figures/bootstrap-resolution.svg)

### 31 · How Codex obtains the MQTTMCP connection

![The bridge starts the app-server role through the bootstrap script. For that invocation the script supplies a private command with arguments or an HTTP endpoint with the name of a token variable. Both use the MCP server name mqtt.](figures/mcp-registration.svg)

## 15 · End-to-end lifecycles

### 32 · A question starts a probe check

![The grower’s question starts an interactive turn. The host makes two ordinary mqtt_wait calls with timeoutMs set to zero. Codex can answer from the two reports. Neither call publishes an answer.](figures/interactive-probe-read.svg)

### 33 · A reading displayed at the gateway

![The display callback sends the reading to the gateway logger at INFO level. The displayed counter records a successful callback even if the logger suppresses the message. The reading never crosses the bridge.](figures/local-display.svg)

### 34 · The measurement precedes the question

![The agent sends thread/inject_items through the bridge. Codex stores the labelled measurement without requesting inference. Later, with control of the same thread, the grower asks a question. The answer uses the earlier reading.](figures/context-insertion.svg)

### 35 · MQTT-triggered inference and response publication

![A commissioned reading starts a turn through the bridge. Codex calls mqtt_publish on MQTTMCP separately for the assessment and each shade target. The diagram shows one of the three exchanges. A subscriber sees the three outputs independently.](figures/measurement-turn.svg)

## 16 · Security and reliability

### 36 · Trust and authorization boundaries

![Instructions guide the model. Codex checks permissions. Unattended requests for approval are refused. With shared control the interactive owner can receive prompts. MQTTMCP enforces the publication grants for both roles. The broker checks its own policy.](figures/application-trust.svg)

### 37 · Where does a reading remain available?

![Each owner has a separate view of the information. Codex can resume a stored thread by ID. Direct file reads depend on file permissions. An application would need an authorized interface to query a database.](figures/information-lifetime.svg)

### 38 · Did the west shade move?

![The greenhouse example ends at subscriber reception. In a separate installation, an automation controller could validate the request and a sensor could publish a measured position. The example values show why the two observations must stay distinct.](figures/command-and-feedback.svg)

## 17 · Following the implementation

[Trace the publication through both consumers](system-guide.md#follow-one-publication-into-two-independent-paths).

### 39 · One reading and two consumers

![Solid arrows follow one publication. The two paths apply independent tests. The dashed arrow follows a later tool request, which needs its own publication grant.](figures/dispatch-paths.svg)
