# MQTTMCP User’s Guide figures

Copyright © 2026 Volker Christian · [me@vchrist.at](mailto:me@vchrist.at)

Follow the [User’s Guide](user-guide.md) from an ordinary read to a commissioned observation and an independently verified reply. The figures follow the PDF in order.

## 1. Making information accessible

### 01 · Greenhouse monitoring and shade control through MQTT

![Two shades share one roof slope. Afternoon irradiance is 180 W/m² on the east half and 820 W/m² on the west. At 34.8 °C the model requests 15% closure on the east and 80% on the west. MQTTMCP publishes the assessment and two separate shade commands.](figures/greenhouse-monitoring.svg)

One afternoon measurement leads to a recommendation for the grower and a separate target for each shade. The stripes show requested closure.

### 02 · MQTTMCP connects MQTT clients and AI applications

![A publisher sends a measurement to MQTTBroker. MQTTMCP makes that message available to an MCP client through mqtt_wait. Each outgoing message requires a separate mqtt_publish tool call. The broker delivers it to a subscriber.](figures/mqttmcp-overview.svg)

Read down from the publisher to the application, then back up to the subscriber. The two journeys have separate starting points.

### 03 · The greenhouse inputs and output grants

![Ordinary readers follow sensor reports. A commission selects the combined measurement for the agent. The broker grants the subscription. Each output must match an independent publication grant.](figures/greenhouse-grants.svg)

An ordinary client can read the status topics. A commissioned measurement can start work for the agent. Publication rights are a separate choice.

### 04 · Which device reported a problem?

![Four devices publish on individual status topics. A single filter, network/+/status, matches all four. After the subscription is active, an administrator can ask the AI application to compare the reports. The warning comes from a switch. A missing report alone would leave the device state unknown.](figures/network-status.svg)

The final topic identifies switch-02. Its report says that a link is down. It gives no cause.

### 05 · What stays in the inbox?

![A peek leaves all three entries available. Three successful mqtt_wait calls consume the entries in arrival order. The latest value stays at 26 °C.](figures/ordinary-inbox.svg)

Both peeks identify A. The first wait takes A. A separate resource already holds C when all three reports have arrived.

### 06 · When does mqtt_wait return?

![A matching inbox entry can complete the call immediately. Otherwise the wait remains pending until a match arrives or the timeout expires. A timeout ends that call. The subscription can remain active.](figures/waiting-for-a-message.svg)

A positive deadline lets one caller consume a matching arrival. With an empty inbox and no new publication the last call returns timeout.

## 2. A conversation for the meter

### 07 · One MQTT reading, three observation policies

![The agent can display a commissioned reading at the gateway, insert it into the selected thread or start a turn with it. Only the last policy requests inference on arrival.](figures/commission-policies.svg)

One commission selects the observation. The binding policy determines whether it ends in the log, enters the conversation or requests a turn.

### 08 · Four readings, one question

![The MQTTMCP agent adds four observations to the same conversation under the context policy. The operator’s question at 18:00 starts the only inference turn. The comparison covers four samples and says nothing about the intervals between them.](figures/energy-observations.svg)

At two sample times the demand bar is higher than generation. Each insertion adds evidence for the evening question.

### 09 · Two grants for the same conversation

![A trusted listening bridge grants MQTTMCP observation rights for the meter thread. CodexUI can hold interactive control and ask about readings in that same thread. Releasing interactive control leaves the agent able to collect more readings.](figures/controller-handover.svg)

The agent inserts readings into the selected conversation. CodexUI has a separate interactive grant. Releasing it leaves the agent able to receive the next sample.

### 10 · Who has control of the bridge?

![The gateway agent leaves the independently operated bridge. CodexUI takes control for an interactive turn and releases it. The restarted agent selects the saved thread and checks the binding again.](figures/agent-handover.svg)

For exclusive control only, the agent disconnects before the interactive client claims the bridge. Use the confirmed ID to return to the same conversation.

## 3. Home automation

### 11 · The connected home

![A cutaway house shows a guest room, a study, a living room, a hall and a kitchen. The study is at 21 °C. A Zigbee contact reports an open kitchen window. The floor lamp and Philips Hue hall light are on. A push button beside the front door announces departure.](figures/connected-home.svg)

The study sensor and the kitchen contact report conditions. A smart plug controls the floor lamp. The hall light belongs to a separate lighting system.

### 12 · How household devices reach MQTTMCP

![The ESP32 devices and smart plug speak MQTT directly. The kitchen window contact reports through a ConBee USB adapter to Zigbee2MQTT on a Raspberry Pi. The hall light uses the Philips Hue Bridge and hue2mqtt. All three paths meet at MQTTBroker. The agent sends the departure snapshot through the bridge. Codex calls MQTTMCP to request permitted actions.](figures/home-mqtt-integration.svg)

The window contact and the hall light use separate Zigbee networks. Their gateways meet the direct MQTT clients at the household broker.

### 13 · Who is staying in the house?

![In two runs the same readings are included in the departure event. The kitchen window is open and both lights are on. With everyone leaving, the household asks for both lights to be switched off. When a guest stays, the household asks to leave the hall light alone. Both runs call for a window reminder.](figures/home-departure-context.svg)

The window is open on both evenings. The plan determines whether the hall receives a command.

### 14 · Leaving home with a guest still inside

![A press of the departure button publishes to home/leave. MQTTMCP delivers the snapshot to its agent and keeps an ordinary inbox copy. The turn policy starts a turn in the selected idle conversation. In this example the model requests a floor lamp command and a household report. It sends no hall light command.](figures/home-departure-event.svg)

Follow the second button press. The agent starts one turn. The plan calls for a floor lamp request and a reminder, leaving the hall light alone.

## 4. A low-flow alarm

### 15 · From a pump alarm to an assessment

![A monitor publishes a low-flow alarm. MQTTMCP offers the observation to its agent. The agent requests a turn via the bridge for the selected idle thread. The example grants publication only on the assessment topic.](figures/pump-alarm-sequence.svg)

Read from the broker to MQTTMCP. The agent checks the conversation through the bridge. Codex can then call back into MQTTMCP to publish the assessment.

### 16 · An observation arrives during a turn

![With room for a waiting reading the agent can defer work until the thread is idle. If the reading reaches its age limit first, it expires without starting a turn.](figures/queued-reading.svg)

Time in the queue counts towards the age limit. An idle conversation may become available in time, or a reading may expire first.

### 17 · What guides an assessment and what authorizes publication

![For a turn in the selected conversation the model receives instructions, context, readings and tool descriptions. Text can appear in the conversation. To publish through MQTT, the model must request a tool call permitted by the host and the MQTTMCP topic configuration.](figures/inference-context.svg)

The model can produce a text answer without requesting a tool. A publication also depends on the host’s tool policy and the destination grant.

### 18 · Two pump alarms, two ways to reach Claude

![An ordinary MCP reading waits for the technician to ask. With a channel, MQTTMCP also offers a notification to the active Claude Code session. The manual example uses 12 L/min and the channel example uses 17 L/min. Their shortfalls are 8 and 3 L/min respectively. Both examples deny MQTT publication.](figures/claude-pump-alarm.svg)

On the left the technician asks for a report. On the right a new alarm reaches an open session through a channel. Neither path needs a Codex controller.

## 5. Turning interpretation into action

### 19 · East and west shade commands on a single roof slope

![Morning and afternoon have the same air temperature of 34.8 °C. With stronger light in the east, the example targets are 80% closed in the east and 15% in the west. When the light shifts west the targets reverse. At 21 °C under cloud, both receive 0.](figures/greenhouse-shade-targets.svg)

The first two readings test which shade receives the larger target. Under cloud both shades should receive an opening request.

### 20 · One turn, three publications

![The afternoon observation starts one authorized turn. Codex calls mqtt_publish separately for each destination. Compare both integers with the assessment at the independent subscriber. A QoS 0 submission alone cannot establish delivery.](figures/three-publications.svg)

Each destination has its own tool call. Use the topic names to match the numbers to the assessment, regardless of arrival order.

### 21 · Opening a shade and leaving it alone

![Normal operation requests two positions. A zero explicitly requests full opening. During maintenance the west shade is outside the publication grants. The drawing keeps its earlier target for reference. Its physical position remains unknown.](figures/shade-maintenance.svg)

In the middle example both shades receive explicit opening requests. On the right, the faded west shade shows the previous target for comparison.

## 6. Giving an application its identity

### 22 · What shapes application behavior?

![A prompt, prior messages, project instructions and skills guide interpretation. The controller selects the observation policy. Available tools, Codex approvals and MQTTMCP grants govern what the application can actually do.](figures/application-responsibilities.svg)

Instructions and conversation history guide the model. The host and gateway authorize the available actions. The observation controller in this figure runs inside MQTTMCP.

### 23 · One reading, three assignments

![These are alternative applications of the same sample. Each has its own instructions and purpose. The illustrative answers are independent. An observation binding sends its input to only one conversation.](figures/greenhouse-specialists.svg)

Three roles give three useful answers. Each works from the same five values. The replies illustrate different assignments for the model.

### 24 · A reviewer with no MQTT output

![A 24% reading enters the conversation under the context policy. AGENTS.md assigns the job and the review-probe skill is selected explicitly for each question. After a hand reading of 37% the gap is 13 percentage points. Neither question requires an MQTT command.](figures/probe-review.svg)

The new reviewer receives the same measurements. Its instructions define the job, its skill supplies the procedure and its MQTTMCP instance has no publication grant.

### 25 · Two conversations at the technician’s desk

![Both conversations use the same review procedure. The first knows a paired measurement of 24% and 37%. The technician supplies only the new reading of 38% to the second thread, which lacks a hand measurement for that occasion.](figures/desk-review.svg)

The technician checks the original pair, then gives a fresh thread only the later probe value. The earlier hand reading belongs to a different sample.

### 26 · From cultivation to diagnostics

![The two applications can use the same software and communication paths. The topics, knowledge, permitted outputs and audience change. A pump assessment gives the technician information without authority to operate the equipment.](figures/application-comparison.svg)

Read across each row. The grower needs actionable targets, while the technician needs a defensible assessment of the alarm.

## 7. Operating in a distributed world

### 27 · Three starting points at an existing site

![A broker account requires an MQTT client such as MQTTMCP. An MCP endpoint already has a broker connection. A bridge profile reaches a Codex environment with its own tools, conversation and workspace. Arrows indicate who connects.](figures/site-access.svg)

The arrows show who opens each connection. Read across one row to see which components you need on your own machine.

### 28 · The analyst connects to a distributed application

![CodexUI observes the selected thread over WSS. The gateway sends meter readings through its own WSS connection to the bridge. Codex calls the gateway’s MCP tools over HTTPS. The gateway subscribes to the broker over TLS.](figures/meter-gateway.svg)

CodexUI observes over WSS. The gateway sends observations to the bridge. Tool calls travel back over HTTPS. The broker supplies the meter readings.

### 29 · Two arrangements of the same system

![In these local examples each frontend connects to a listening bridge. The operator starts the headless roles. Codex Manager manages the graphical profile. The bridge owns its stdio app-server, which starts MQTTMCP. Both arrangements use an independent MQTT broker.](figures/headless-and-managed.svg)

Two ordinary tool deployments. The client joins a listening bridge. In each example the app-server launches its own MQTTMCP child over stdio.

### 30 · Independent applications on one broker

![Each MQTTMCP process has its own client ID, agent policy and output grants. The three agents use separate bridges and conversations. One inserts context while the other two request turns.](figures/independent-agents.svg)

Read down one column at a time. Each job has its own gateway, controls its own bridge and sends observations to its own conversation.

### 31 · Where is the missing message?

![Trace one publication using independent evidence at each boundary. An intentional stop, a refusal, an uncertain outcome and a missing delivery require different responses. Check existing evidence before repeating anything that could start a turn.](figures/missing-message.svg)

Follow a single event and stop at the first missing piece of evidence. A display or an insertion can be the intended end of the exchange.

## 8. Keeping useful evidence

### 32 · Where does a reading remain available?

![Each owner has a separate view of the information. Codex can resume a stored thread by ID. Direct file reads depend on file permissions. An application would need an authorized interface to query a database.](figures/information-lifetime.svg)

A reading can remain available in several places. Each copy answers a different question and has its own lifetime.

### 33 · Which conversation has the readings?

![The same workspace can serve two conversations. Resuming the saved thread lets the operator ask about earlier observations that remain in context. A new thread starts a separate history. The letters A and B stand for actual thread IDs.](figures/conversation-identity.svg)

One workspace can supply instructions to many conversations. A newly opened conversation has no automatic copy of the readings from the earlier one.

### 34 · Did the west shade move?

![The greenhouse example ends at subscriber reception. In a separate installation, an automation controller could validate the request and a sensor could publish a measured position. The example values show why the two observations must stay distinct.](figures/command-and-feedback.svg)

A subscriber receives a target of 80% closed. A position sensor in an installation with feedback could report 62% at the time of measurement.

### 35 · Where MQTTMCP fits in a larger installation

![Independent applications can share a broker. Each AI application uses its own MQTTMCP instance with its own agent. A dashboard, a database writer and an automation controller can subscribe directly to the topics they need. The dashed path shows optional integrations.](figures/mqtt-application-ecosystem.svg)

An installation can combine direct MQTT clients, independent AI applications, a live display, storage and local automation. The dashed path indicates optional subscribers.
