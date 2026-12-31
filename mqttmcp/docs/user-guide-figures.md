<!-- snodec:begin page-header -->
<a id="banner"></a><a id="page-overview"></a>
<p><picture><source media="(max-width: 640px)" srcset="../../docs/media/nav/banner-mqttmcp-compact.svg"><img src="../../docs/media/nav/banner-mqttmcp.svg" alt="MQTTSuite — MQTTMCP" width="100%"></picture></p>
<p><a href="README.md#banner" title="Up to Guides"><picture><source media="(prefers-color-scheme: dark)" srcset="../../docs/media/nav/up-guides-dark.svg"><img src="../../docs/media/nav/up-guides-light.svg" alt="Up to Guides" title="Up to Guides" width="160" height="28"></picture></a><a href="https://github.com/VolkerChristian#banner" title="Volker Christian account"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../docs/media/nav/account-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../docs/media/nav/account-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../docs/media/nav/account-dark.svg"><img align="right" src="../../docs/media/nav/account-light.svg" alt="Volker Christian account" title="Volker Christian account"></picture></a><a href="https://github.com/SNodeC#banner" title="SNode.C organization"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../docs/media/nav/organization-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../docs/media/nav/organization-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../docs/media/nav/organization-dark.svg"><img align="right" src="../../docs/media/nav/organization-light.svg" alt="SNode.C organization" title="SNode.C organization"></picture></a><a href="../../README.md#banner" title="MQTTSuite repository"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../docs/media/nav/repository-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../docs/media/nav/repository-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../docs/media/nav/repository-dark.svg"><img align="right" src="../../docs/media/nav/repository-light.svg" alt="MQTTSuite repository" title="MQTTSuite repository"></picture></a><br clear="all"></p>
<!-- snodec:end page-header -->

# MQTTMCP User’s Guide figures

Copyright © 2026 Volker Christian · [me@vchrist.at](mailto:me@vchrist.at)

Follow the [User’s Guide](user-guide.md) from the grower’s deployment choices to an independently verified reply. The figures follow the PDF in order.

## 1. The AI-Driven MQTT Greenhouse

### 01 · A morning in the tomato greenhouse

![In the Morning preview the east shade is 80% closed and the west shade 15% closed. The roof vent is open, the grow lights are off and the simulated 50 mL dose for the test pot is complete.](figures/greenhouse-morning.png)

Each shade rolls down from the ridge over its own bed. The vent between the rollers serves both beds. Only the test pot has a soil probe and a dripper.

The east bed receives 820 W/m² of sunlight and the west bed 180 W/m². At 34.8 °C and 82% relative humidity, the recorded reply requests an 80% opening for the vent. The soil probe reads 24%, so the reply also requests 50 mL for the pot.

### 02 · Six readings and four selected targets

![The simulated dose falls from 50 mL to zero when the soil reading rises. The two shade targets exchange places as the sun moves. Under cloud both shades open. The vent stays at 80% open, then drops to 40% and finally closes as the air cools and dries.](figures/greenhouse-rounds.svg)

Each row follows four selected outputs for one observation. The grower also receives an explanation. The two shade percentages in sunlight illustrate one possible choice.

### 03 · From a reading to a request

![Bidirectional MQTT, stdio turns through codex-bridge, the HTTP tool return and five inference choices.](figures/greenhouse-architecture.svg)

MQTTBroker delivers the reading to MQTTMCP. The agent sends it through the bridge to Codex. The tool call returns to MQTTMCP, which checks the topic before publishing the request.

### 04 · A local greenhouse installation

![MQTTMCP connects to the local MQTT broker. It launches codex-bridge over stdio. The bridge launches the Codex app-server over stdio. CodexUI connects to the bridge over Unix. The app-server calls MQTTMCP tools over HTTP on port 13337.](figures/local-deployment.svg)

A solid arrow means that a parent starts a child. A dashed arrow points towards an address where a service listens.

## 2. MQTTBroker distributes the measurements

### 05 · Three clients of the same MQTT broker

![Sensor connects to MQTTBroker over MQTT. MQTTMCP connects to MQTTBroker over MQTT. Monitor connects to MQTTBroker over MQTT.](figures/part-broker.svg)

A sensor and the gateway connect to one broker. The independent monitor sees published targets in the same way a simulated controller would.

## 3. MQTTMCP has three neighbours

### 06 · Three connections at the greenhouse gateway

![MQTTMCP connects to MQTTBroker over MQTT. Codex app-server connects to MQTTMCP using MCP over HTTP. MQTTMCP starts codex-bridge over stdio.](figures/part-gateway.svg)

The app-server calls tools on the gateway. An autonomous observation takes a separate route to the bridge.

## 4. The app-server runs the conversation

### 07 · The two sides of the greenhouse app-server

![codex-bridge starts Codex app-server over stdio. Codex app-server connects to MQTTMCP using MCP over HTTP.](figures/part-provider.svg)

The bridge sends conversation requests to the app-server. The app-server can in turn contact an MQTT tool server.

## 5. The bridge serves more than one client

### 08 · Two frontend paths and one provider

![MQTTMCP starts codex-bridge over stdio. CodexUI connects to codex-bridge over Unix. codex-bridge starts Codex app-server over stdio.](figures/part-bridge.svg)

The two frontends share the bridge. The provider connection in the last row is chosen independently.

## 6. CodexUI brings the operator to the thread

### 09 · Two ways to open the graphical client

![CodexUI starts Private bridge over stdio. CodexUI connects to Shared bridge over Unix or IP.](figures/part-ui.svg)

The UI can start a private bridge or join a service. Only the private arrangement makes its lifetime depend on the window.

## 7. A terminal at the grower’s desk

### 10 · Two ways to use the terminal client

![codex-controller starts Private bridge over stdio. codex-controller connects to Shared bridge over Unix or IP.](figures/part-controller.svg)

The terminal can own a private service or use the same bridge listener as the graphical client.

## 8. Describe the installation in JSON

### 11 · Resolving a private headless deployment

![The private controller profile uses TLS with a default broker port of 8883. Passing --mqttbroker-port 9883 to both launches makes the broker and the controller’s MQTTMCP descendant use 127.0.0.1:9883.](figures/bootstrap-resolution.svg)

This second example changes a TLS port. Read the arrows from one resolved value to the listener and its client.

## 13. Making information accessible

### 12 · MQTTMCP connects MQTT clients and AI applications

![A publisher sends a measurement to MQTTBroker. MQTTMCP makes that message available to an MCP client through mqtt_wait. Each outgoing message requires a separate mqtt_publish tool call. The broker delivers it to a subscriber.](figures/mqttmcp-overview.svg)

Read down from the publisher to the application, then back up to the subscriber. The two journeys have separate starting points.

### 13 · The greenhouse inputs and output grants

![Ordinary readers follow sensor reports. A commission selects the combined measurement for the agent. The broker grants the subscription. Each output must match an independent publication grant.](figures/greenhouse-grants.svg)

An ordinary client can read the status topics. A commissioned measurement can start work for the agent. Publication rights are a separate choice.

### 14 · Which device reported a problem?

![Four devices publish on individual status topics. A single filter, network/+/status, matches all four. After the subscription is active, an administrator can ask the AI application to compare the reports. The warning comes from a switch. A missing report alone would leave the device state unknown.](figures/network-status.svg)

The final topic identifies switch-02. Its report says that a link is down. It gives no cause.

### 15 · What stays in the inbox?

![A peek leaves all three entries available. Three successful mqtt_wait calls consume the entries in arrival order. The latest value stays at 26 °C.](figures/ordinary-inbox.svg)

Both peeks identify A. The first wait takes A. A separate resource already holds C when all three reports have arrived.

### 16 · When does mqtt_wait return?

![With a positive timeout, a matching inbox entry can complete the call immediately. Otherwise the wait remains pending until a match arrives or the timeout expires. A timeout ends that call. The subscription can remain active.](figures/waiting-for-a-message.svg)

A positive deadline lets one caller consume a matching arrival. With an empty inbox and no new publication the last call returns timeout.

## 14. A conversation for the meter

### 17 · One MQTT reading, three observation policies

![The agent can display a commissioned reading at the gateway, insert it into the selected thread or start a turn with it. Only the last policy requests inference on arrival.](figures/commission-policies.svg)

One commission selects the observation. The binding policy determines whether it ends in the log, enters the conversation or requests a turn.

### 18 · Four readings, one question

![The MQTTMCP agent adds four observations to the same conversation under the context policy. The operator’s question at 18:00 starts the only inference turn. The comparison covers four samples and says nothing about the intervals between them.](figures/energy-observations.svg)

At two sample times the demand bar is higher than generation. Each insertion adds evidence for the evening question.

### 19 · Two grants for the same conversation

![MQTTMCP inserts the first three readings. CodexUI claims interactive control. While CodexUI holds control, MQTTMCP inserts the 17:00 reading and the bridge confirms it. The operator asks about all four readings and releases control after the reply.](figures/controller-handover.svg)

MQTTMCP inserts the 17:00 reading while CodexUI holds interactive control. If a reading arrives during an active turn, it can wait in the queue until the thread is idle.

### 20 · Who has control of the bridge?

![In exclusive mode the gateway agent leaves the independently operated bridge. CodexUI takes control for an interactive turn and releases it. The restarted agent selects the saved thread and checks the binding again.](figures/agent-handover.svg)

For exclusive control only, the agent disconnects before the interactive client claims the bridge. Use the confirmed ID to return to the same conversation.

### 21 · One reading, two audiences

![In the read-only example the conversation holds the measurement until an analyst asks a question. In the reporting example the same reading starts a turn. MQTTMCP can publish a shortfall report through the broker to the operator’s display. The meter receives no command.](figures/energy-report.svg)

The meter publishes the same reading in both examples. Only the reporting agent sends a publication back to the broker. The operator subscribes to the report.

## 15. Home automation

### 22 · The connected home

![A cutaway house shows a guest room, a study, a living room, a hall and a kitchen. The study is at 21 °C. A Zigbee contact reports an open kitchen window. The floor lamp and Philips Hue hall light are on. A push button beside the front door announces departure.](figures/connected-home.svg)

The study sensor and the kitchen contact report conditions. A smart plug controls the floor lamp. The hall light belongs to a separate lighting system.

### 23 · How household devices reach MQTTMCP

![The ESP32 devices and smart plug speak MQTT directly. Paired arrows show two-way communication between MQTTBroker, Zigbee2MQTT on a Raspberry Pi, the ConBee USB adapter and the kitchen window contact. The hall light uses the Philips Hue Bridge and hue2mqtt. All three paths meet at MQTTBroker. The agent sends the departure snapshot through the bridge. Codex calls MQTTMCP to request permitted actions.](figures/home-mqtt-integration.svg)

The window contact and hall light use separate Zigbee networks. Both gateways send device reports to the broker and receive commands from it.

### 24 · Who is staying in the house?

![In two runs the same readings are included in the departure event. The kitchen window is open and both lights are on. With everyone leaving, the household asks for both lights to be switched off. When a guest stays, the household asks to leave the hall light alone. Both runs call for a window reminder.](figures/home-departure-context.svg)

The window is open on both evenings. The plan determines whether the hall receives a command.

### 25 · Leaving home with a guest still inside

![A press of the departure button publishes to home/leave. MQTTMCP delivers the snapshot to its agent and keeps an ordinary inbox copy. The turn policy starts a turn in the selected idle conversation. In this example the model requests a floor lamp command and a household report. It sends no hall light command.](figures/home-departure-event.svg)

Follow the second button press. The agent starts one turn. The plan calls for a floor lamp request and a reminder, leaving the hall light alone.

## 16. A low-flow alarm

### 26 · From a pump alarm to an assessment

![A monitor publishes a low-flow alarm. MQTTMCP offers the observation to its agent. The agent requests a turn via the bridge for the selected idle thread. The example grants publication only on the assessment topic.](figures/pump-alarm-sequence.svg)

Read from the broker to MQTTMCP. The agent checks the conversation through the bridge. Codex can then call back into MQTTMCP to publish the assessment.

### 27 · An observation arrives during a turn

![With room for a waiting reading the agent can defer work until the thread is idle. If the reading reaches its age limit first, it expires without starting a turn.](figures/queued-reading.svg)

Time in the queue counts towards the age limit. An idle conversation may become available in time, or a reading may expire first.

### 28 · What guides an assessment and what authorizes publication

![For a turn in the selected conversation the model receives instructions, context, readings and tool descriptions. Text can appear in the conversation. To publish through MQTT, the model must request a tool call permitted by the host and the MQTTMCP topic configuration.](figures/inference-context.svg)

The model can produce a text answer without requesting a tool. A publication also depends on the host’s tool policy and the destination grant.

### 29 · Two pump alarms, two ways to reach Claude

![An ordinary MCP reading waits for the technician to ask. With a channel, MQTTMCP also offers a notification to the active Claude Code session. The manual example uses 12 L/min and the channel example uses 17 L/min. Their shortfalls are 8 and 3 L/min respectively. Both examples deny MQTT publication.](figures/claude-pump-alarm.svg)

On the left the technician asks for a report. On the right a new alarm reaches an open session through a channel. Neither path needs a Codex controller.

## 17. Turning interpretation into action

### 30 · How the shades follow the sun

![The shades roll down from either side of the ridge vent. Morning and afternoon have the same air temperature of 34.8 °C. With stronger light in the east, the example targets are 80% closed in the east and 15% in the west. When the light shifts west the targets reverse. At 21 °C under cloud, both receive 0.](figures/greenhouse-shade-targets.svg)

The first two readings test which shade receives the larger target. Under cloud both shades should receive an opening request.

### 31 · One turn, three publications

![The afternoon observation starts one authorized turn. Codex calls mqtt_publish separately for each destination. Compare both integers with the assessment at the independent subscriber. A QoS 0 submission alone cannot establish delivery.](figures/three-publications.svg)

Each destination has its own tool call. Use the topic names to match the numbers to the assessment, regardless of arrival order.

### 32 · Opening a shade and leaving it alone

![Normal operation requests two positions. A zero explicitly requests full opening. During maintenance the west shade is outside the publication grants. The drawing keeps its earlier target for reference. Its physical position remains unknown.](figures/shade-maintenance.svg)

In the middle example both shades receive explicit opening requests. On the right, the faded west shade shows the previous target for comparison.

## 18. Giving an application its identity

### 33 · What shapes application behavior?

![A prompt, prior messages, project instructions and skills guide interpretation. The controller selects the observation policy. Available tools, Codex approvals and MQTTMCP grants govern what the application can actually do.](figures/application-responsibilities.svg)

Instructions and conversation history guide the model. The host and gateway authorize the available actions. The observation controller in this figure runs inside MQTTMCP.

### 34 · One reading, three assignments

![A grower asks about sunlight, a reporter compares the temperature with a target and a technician checks the soil probe. All three questions concern the same afternoon reading.](figures/greenhouse-specialists.svg)

Three roles give three useful answers. Each works from the same five values. The replies illustrate different assignments for the model.

### 35 · A reviewer with no MQTT output

![A 24% reading enters the conversation under the context policy. AGENTS.md assigns the job and the review-probe skill is selected explicitly for each question. After a hand reading of 37% the gap is 13 percentage points. Neither question requires an MQTT command.](figures/probe-review.svg)

The new reviewer receives the same measurements. Its instructions define the job, its skill supplies the procedure and its MQTTMCP instance has no publication grant.

### 36 · Two conversations at the technician’s desk

![Both conversations use the same review procedure. The first knows a paired measurement of 24% and 37%. The technician supplies only the new reading of 38% to the second thread, which lacks a hand measurement for that occasion.](figures/desk-review.svg)

The technician checks the original pair, then gives a fresh thread only the later probe value. The earlier hand reading belongs to a different sample.

### 37 · From cultivation to diagnostics

![The two applications can use the same software and communication paths. The topics, knowledge, permitted outputs and audience change. A pump assessment gives the technician information without authority to operate the equipment.](figures/application-comparison.svg)

Read across each row. The grower needs actionable targets, while the technician needs a defensible assessment of the alarm.

## 19. Operating in a distributed world

### 38 · Three starting points at an existing site

![A broker account requires an MQTT client such as MQTTMCP. An MCP endpoint already has a broker connection. A bridge profile reaches a Codex environment with its own tools, conversation and workspace. Arrows indicate who connects.](figures/site-access.svg)

The arrows show who opens each connection. Read across one row to see which components you need on your own machine.

### 39 · The analyst connects to a distributed application

![CodexUI observes the selected thread over WSS. The gateway sends meter readings through its own WSS connection to the bridge. Codex calls the gateway’s MCP tools over HTTPS. The gateway subscribes to the broker over TLS.](figures/meter-gateway.svg)

CodexUI observes over WSS. The gateway sends observations to the bridge. Tool calls travel back over HTTPS. The broker supplies the meter readings.

### 40 · Two arrangements of the same system

![In these local examples each frontend connects to a listening bridge. The operator starts the headless roles. Codex Manager manages the graphical profile. The bridge owns its stdio app-server, which starts MQTTMCP. Both arrangements use an independent MQTT broker. Solid arrows show who starts each process. Dashed arrows lead to listeners.](figures/headless-and-managed.svg)

Two ordinary tool deployments. The client joins a listening bridge. In each example the app-server launches its own MQTTMCP child over stdio.

### 41 · Independent applications on one broker

![Each MQTTMCP process has its own client ID, agent policy and output grants. The three agents use separate bridges and conversations. One inserts context while the other two request turns.](figures/independent-agents.svg)

Read down one column at a time. Each job has its own gateway, controls its own bridge and sends observations to its own conversation.

### 42 · Where is the missing message?

![Trace one publication using independent evidence at each boundary. An intentional stop, a refusal, an uncertain outcome and a missing delivery require different responses. Check existing evidence before repeating anything that could start a turn.](figures/missing-message.svg)

Follow a single event and stop at the first missing piece of evidence. A display or an insertion can be the intended end of the exchange.

## 20. Keeping useful evidence

### 43 · Where does a reading remain available?

![Each owner has a separate view of the information. Codex can resume a stored thread by ID. Direct file reads depend on file permissions. An application would need an authorized interface to query a database.](figures/information-lifetime.svg)

A reading can remain available in several places. Each copy answers a different question and has its own lifetime.

### 44 · Which conversation has the readings?

![The same workspace can serve two conversations. Resuming the saved thread lets the operator ask about earlier observations that remain in context. A new thread starts a separate history. The letters A and B stand for actual thread IDs.](figures/conversation-identity.svg)

One workspace can supply instructions to many conversations. A newly opened conversation has no automatic copy of the readings from the earlier one.

### 45 · Did the west shade move?

![The site example ends at subscriber reception. In a separate installation, an automation controller could validate the request and a sensor could publish a measured position. The example values show why the two observations must stay distinct.](figures/command-and-feedback.svg)

A subscriber receives a target of 80% closed. A position sensor in an installation with feedback could report 62% at the time of measurement.

### 46 · Where MQTTMCP fits in a larger installation

![The greenhouse sends measurements and receives control requests. The energy meter and pump monitor publish readings and alarms. Three MQTTMCP applications use the same broker. The grower’s requests go to greenhouse controllers, energy reports go to an operator and pump assessments go to a technician. The dashed path leads to optional subscribers.](figures/mqtt-application-ecosystem.svg)

All three MQTTMCP applications publish through the broker. The energy operator and pump technician receive reports. Only the greenhouse receives control requests. The dashed path indicates optional subscribers.
