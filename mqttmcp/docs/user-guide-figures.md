# MQTTMCP User’s Guide figures

These figures accompany the previous-edition chapters of the [User’s Guide](user-guide.md). See the [System Guide figures](system-guide-figures.md) for AISuite 4.

Copyright © 2026 Volker Christian · [me@vchrist.at](mailto:me@vchrist.at)

## Making information accessible

### 01 · A greenhouse with two roof shades

![Two shades share one roof slope. Afternoon irradiance is 180 W/m² on the east half and 820 W/m² on the west. At 34.8 °C the model requests 15% closure on the east and 80% on the west. MQTTMCP publishes the assessment and two separate shade commands.](figures/greenhouse-monitoring.svg)

The air temperature is the same under both shades. The two light sensors give the grower a reason to ask for a different position on each half of the roof.

### 02 · Where MQTT meets MCP

![A publisher sends a measurement to MQTTBroker. MQTTMCP makes that message available to an MCP client through mqtt_wait. Each outgoing message requires a separate mqtt_publish tool call. The broker delivers it to a subscriber.](figures/mqttmcp-overview.svg)

Follow the measurement from the publisher to the MCP client. The return journey starts with a separate call to `mqtt_publish` for each output.

### 03 · What can MQTTMCP access?

![Start with the sensor filter active and the measurement subscription still inactive. Once the broker grants the request, the controller can receive measurements. The two publication grants apply independently.](figures/greenhouse-access.svg)

MQTTMCP requests the sensor filter at startup. The controller must still request `greenhouse/measurements` and wait for broker approval. Separate grants govern publication.

### 04 · Which device reported a problem?

![Four devices publish on individual status topics. A single filter, network/+/status, matches all four. After the subscription is active, an administrator can ask the AI application to compare the reports. The warning comes from a switch. A missing report alone would leave the device state unknown.](figures/network-status.svg)

A single subscription to `network/+/status` covers four devices. The topic identifies the switch that reported a lost link. Silence from a device would leave its state unknown.

### 05 · What stays in the inbox?

![A, B and C arrive in order on one topic. Each call selects the oldest matching message. The configured resource keeps C even after the inbox is empty. A resource notification identifies the URI to read for the latest value.](figures/inbox-and-latest-value.svg)

`mqtt_peek` leaves the first matching message in place. Each `mqtt_receive` removes one. The configured resource still returns C after the inbox empties.

### 06 · When does mqtt_wait return?

![A matching inbox entry can complete the call immediately. Otherwise the wait remains pending until a match arrives or the timeout expires. A timeout ends that call. The subscription can remain active.](figures/waiting-for-a-message.svg)

An existing match can satisfy `mqtt_wait` immediately. A timeout ends this call and leaves the subscription available for the next one.

## Giving information context

### 07 · Three ways to handle a reading

![The same 26.4 °C reading has three possible outcomes. Display shows it locally. Context inserts it into the selected conversation without inference. A later question starts a turn that can use the reading. With the turn policy, the controller requests inference for the reading once the conversation is idle.](figures/observation-policies.svg)

The controller can display a reading, add it to a conversation or request a turn. Only the third policy asks for inference when a reading arrives.

### 08 · Four readings, one question

![The controller adds four observations to the same conversation under the context policy. The operator’s question at 18:00 starts the only inference turn. The comparison covers four samples and says nothing about the intervals between them.](figures/energy-observations.svg)

Under the `context` policy, four samples enter the same conversation. Only the operator’s question starts inference. Demand exceeded generation at two of the four sample times.

### 09 · Which conversation has the readings?

![The same workspace can serve two conversations. Resuming the saved thread lets the operator ask about earlier observations that remain in context. A new thread starts a separate history. The letters A and B stand for actual thread IDs.](figures/conversation-identity.svg)

Both threads use the same workspace instructions. Only thread A has the earlier readings in context. Resume it by its thread ID to continue that exchange.

## Home automation

### 10 · The connected home

![A cutaway house shows a guest room, a study, a living room, a hall and a kitchen. The study is at 21 °C. A Zigbee contact reports an open kitchen window. The floor lamp and Philips Hue hall light are on. A push button beside the front door announces departure.](figures/connected-home.svg)

The household wants a window reminder and a lighting check on departure. On an isolated broker, MQTTCLI can simulate the sensors and the button and receive the commands without operating any lights.

### 11 · How household devices reach MQTTMCP

![The ESP32 devices and smart plug speak MQTT directly. The kitchen window contact reports through a ConBee USB adapter to Zigbee2MQTT on a Raspberry Pi. The hall light uses the Philips Hue Bridge and hue2mqtt. All three paths meet at MQTTBroker. Codex uses MQTTMCP to read reports and request permitted actions.](figures/home-mqtt-integration.svg)

The ESP32 devices and smart plug use MQTT directly. On a Raspberry Pi, [Zigbee2MQTT](https://www.zigbee2mqtt.io/guide/getting-started/) receives window reports through a [ConBee USB adapter](https://www.zigbee2mqtt.io/guide/adapters/deconz.html). [hue2mqtt](https://github.com/owagner/hue2mqtt) connects the Hue Bridge to the same broker.

### 12 · Who is staying in the house?

![In two runs the same readings are available in the selected conversation. The kitchen window is open and both lights are on. With everyone leaving, the household asks for both lights to be switched off. When a guest stays, the household asks to leave the hall light alone. Both runs call for a window reminder.](figures/home-departure-context.svg)

The household wants a window reminder in both cases. Change only the instruction in the selected conversation. For the hall light, a `0` requests that it turn off. To leave it alone, send no command.

### 13 · Leaving home with a guest still inside

![A press of the departure button publishes to home/leave. MQTTMCP returns the event to the observation controller through Codex. The turn policy starts a turn in the selected idle conversation. In this example the model requests a floor lamp command and a household report. It sends no hall light command.](figures/home-departure-event.svg)

Before pressing the button, monitor `home/#` and `hue/set/lights/Hall`. In this run the subscriber should see the plug command and the reminder. Check the plug’s status separately to confirm the result.

## Deciding when to think

### 14 · From a pump alarm to an assessment

![A monitor publishes a low-flow alarm. The pending mqtt_wait call returns the observation through Codex app-server and the bridge. The controller requests a turn for the selected idle thread. The example grants publication only on the assessment topic.](figures/pump-alarm-sequence.svg)

The alarm completes a pending `mqtt_wait` call. The controller requests a turn for the selected thread. The application can publish a diagnostic assessment on one authorized topic.

### 15 · An observation arrives during a turn

![The controller holds one accepted observation while its destination is busy. Before submission it checks authority, thread state and age. If the observation expires, the controller drops it and reports the reason.](figures/deferred-observation.svg)

The controller checks authority, thread state and observation age before starting a deferred turn. If the observation expires first, the controller reports why it dropped it.

### 16 · What guides an AI decision?

![For a turn in the selected conversation the model receives instructions, context, readings and tool descriptions. Text can appear in the conversation. To publish through MQTT, the model must request a tool call permitted by the host and the MQTTMCP topic configuration.](figures/inference-context.svg)

The model can answer in the conversation. To send a result over MQTT, it must request a publication that both the host and MQTTMCP permit.

### 17 · Two pump alarms, two ways to reach Claude

![An ordinary MCP reading waits for the technician to ask. With a channel, MQTTMCP also offers a notification to the active Claude Code session. The manual example uses 12 L/min and the channel example uses 17 L/min. Their shortfalls are 8 and 3 L/min respectively. Both examples deny MQTT publication.](figures/claude-pump-alarm.svg)

Use separate sessions. A channel can deliver a new alarm while the same observation is still available in the ordinary inbox.

## Turning interpretation into action

### 18 · Sunlight shifts across the roof

![Morning and afternoon have the same air temperature of 34.8 °C. With stronger light in the east, the example targets are 80% closed in the east and 15% in the west. When the light shifts west the targets reverse. At 21 °C under cloud, both receive 0.](figures/greenhouse-shade-targets.svg)

The two sunny examples hold the temperature steady while the brighter side changes. Each number is a requested percentage of closure. Zero requests a fully open shade.

### 19 · One turn, three publications

![The afternoon observation starts one authorized turn. Codex calls mqtt_publish separately for each destination. Compare both integers with the assessment at the independent subscriber. A QoS 0 submission alone cannot establish delivery.](figures/three-publications.svg)

Check the assessment and both numeric payloads at the independent subscriber. A successful QoS 0 submission alone cannot tell you whether the subscriber received the command.

### 20 · Opening a shade and leaving it alone

![Normal operation requests two positions. A zero explicitly requests full opening. During maintenance the west shade is outside the publication grants. The drawing keeps its earlier target for reference. Its physical position remains unknown.](figures/shade-maintenance.svg)

During maintenance, restrict publication to the assessment and east shade topics. The faded west shade shows the previous target. Its actual position remains unknown.

## Giving an application its identity

### 21 · What shapes application behavior?

![A prompt, prior messages, project instructions and skills guide interpretation. The controller selects the observation policy. Available tools, Codex approvals and MQTTMCP grants govern what the application can actually do.](figures/application-responsibilities.svg)

Instructions and skills guide interpretation. The controller applies the configured policy. Tool availability, approvals and topic grants determine which actions can proceed.

### 22 · One reading, three assignments

![These are alternative applications of the same sample. Each has its own instructions and purpose. The illustrative answers are independent. An observation binding sends its input to only one conversation.](figures/greenhouse-specialists.svg)

These are three alternative uses of one sample. Each configuration gives the model a different job. A single observation binding still delivers to one conversation.

### 23 · A reviewer with no MQTT output

![A 24% reading enters the conversation under the context policy. AGENTS.md assigns the job and the review-probe skill is selected explicitly for each question. After a hand reading of 37% the gap is 13 percentage points. Neither question requires an MQTT command.](figures/probe-review.svg)

Compare the original grower’s responsibilities with the reviewer’s. The same sensor data supports a different question and a narrower set of permissions.

### 24 · From cultivation to diagnostics

![The two applications can use the same software and communication paths. The topics, knowledge, permitted outputs and audience change. A pump assessment gives the technician information without authority to operate the equipment.](figures/application-comparison.svg)

The grower needs two shade targets and an explanation. The technician needs a fault assessment. Give each application the topics and permissions its task requires.

## Operating in a distributed world

### 25 · Three starting points at an existing site

![A broker account requires an MQTT client such as MQTTMCP. An MCP endpoint already has a broker connection. A bridge profile reaches a Codex environment with its own tools, conversation and workspace. Arrows indicate who connects.](figures/site-access.svg)

Choose the row that matches the access supplied by the site. Start only the client or application you own.

### 26 · The analyst connects to a distributed application

![From the workstation the observation controller connects to the AI host via WSS. The bridge owns a stdio app-server, which uses HTTPS to reach MQTTMCP on a gateway. Its MQTT client subscribes at the building broker over TLS. Blue arrows trace the observed reading in the reverse direction.](figures/remote-energy-desk.svg)

The operator supplies the three services. The analyst starts one client, verifies the thread and requests a comparison of two samples.

### 27 · Two arrangements of the same system

![In these local examples each frontend connects to a listening bridge. The operator starts the headless roles. Codex Manager manages the graphical profile. The bridge owns its stdio app-server, which starts MQTTMCP. Both arrangements use an independent MQTT broker.](figures/headless-and-managed.svg)

Both examples use a listening bridge for handover. For an exclusive session, either codex-controller or CodexUI can instead own a private stdio bridge.

### 28 · Who has control of the bridge?

![Codex Manager opens CodexUI against the existing listening bridge. The client disables observations and releases control. After the interactive session, restart the observation client with the saved thread ID and check its new grant and receiving state.](figures/controller-handover.svg)

Keep the bridge running during handover. When returning control to the observation client, restore the saved thread ID and check the new grant and reception state.

### 29 · Two conversations at the technician’s desk

![Both conversations use the same review procedure. The first knows a paired measurement of 24% and 37%. The technician supplies only the new reading of 38% to the second thread, which lacks a hand measurement for that occasion.](figures/desk-review.svg)

CodexUI lets the technician separate two investigations. Check the subscription in the conversation that will perform a read.

### 30 · Independent applications on one broker

![Each column is a separate deployment with its own client identity, grants, workspace and conversation. Each bridge permits one active controller with one authorized source and destination. Distinct CODEX_HOME directories can isolate profiles and session storage.](figures/independent-ai-applications.svg)

In the two-application check the greenhouse uses a listening bridge and the energy controller owns its private bridge. The broker distributes publications by subscription.

### 31 · Where is the missing message?

![Trace one publication using independent evidence at each boundary. An intentional stop, a refusal, an uncertain outcome and a missing delivery require different responses. Check existing evidence before repeating anything that could start a turn.](figures/missing-message.svg)

Start with the intended outcome. A local display or a context insertion can be a complete success. Check the last confirmed step before repeating a potentially billable turn.

## Where to go next

### 32 · Where does a reading remain available?

![Each owner has a separate view of the information. Codex can resume a stored thread by ID. Direct file reads depend on file permissions. An application would need an authorized interface to query a database.](figures/information-lifetime.svg)

Resuming a saved thread, reading session files and querying archived measurements require different kinds of access. MQTTStore can record selected publications independently.

### 33 · Did the west shade move?

![The greenhouse example ends at subscriber reception. In a separate installation, an automation controller could validate the request and a sensor could publish a measured position. The example values show why the two observations must stay distinct.](figures/command-and-feedback.svg)

The example ends when the subscriber receives 80. A separate position sensor could report 62% closure while the shade is moving. Only feedback can establish the measured position.

### 34 · Where MQTTMCP fits in a larger installation

![Independent applications can share a broker. Each AI application uses its own MQTTMCP instance and controller. A dashboard, a database writer and an automation controller can subscribe directly to the topics they need. The dashed path shows optional integrations.](figures/mqtt-application-ecosystem.svg)

A live dashboard, MQTTStore and a local automation controller can subscribe alongside the AI applications. The dashed arrow marks these optional integrations.
