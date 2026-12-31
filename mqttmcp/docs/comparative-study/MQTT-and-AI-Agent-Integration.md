<a id="p1"></a>

# MQTT and AI Agent Integration

*From a sensor reading to a conversation and back to the broker*

## Which shade should close?

At nine in the morning the east side of the greenhouse roof receives more than four times as much sunlight as the west side. In the afternoon a nearby building shades the east side. The temperature inside is still 34.8 °C.

You can see both readings in your MQTT subscriber. The grower can see the roof. Between the two of you, you know exactly what has changed.

How do you give an AI application the same information? How do you let the grower decide when it should answer? And once it has answered, how do you check which commands appeared on the broker?

### A comparative study for IT professionals

Follow a publication from an existing MQTT broker through five Model Context Protocol servers. Then examine seven ways of connecting MQTT traffic to an AI application. The same greenhouse supplies the measurements throughout the study.

**About this comparison.** Volker Christian, a contributor to both MQTTMCP and AISuite, authored this project study. The sample covers contrasting designs, selected for [how they handle a reading](#p7). Scores reflect source review of the [server revisions](#p47) and [application revisions](#p48), including MQTTSuite `6498b7d43859`, its Quickstart `d4aab171db3c` and AISuite `dd9983fd359f`.

[Findings](#p2)  ·  [Contents](#p3)  ·  [Server ranking](#p15)  ·  [Application ranking](#p39)

*Engineering study · 15 December 2026*

---

<a id="p2"></a>

## Findings for the integration team

Your operator asks for the last reading. A minute later the same operator asks to be told whenever the greenhouse needs attention. Both requests concern the same sensor. They place quite different demands on the application.

### Choose the server for the way you read

**MQTTMCP and Schimmilab each score 8 of 12 points.** With MQTTMCP, a tool call can already be waiting when the next publication arrives. A configured resource keeps the latest value after the call completes. With Schimmilab, you can go back to Tuesday morning, read a sequence of values and check whether the collector was connected.

If two applications must each consume the same stream at their own pace, look first at **mqtt5-mcp-server**. Its subscription sessions have separate buffers. That difference matters more to those applications than the total score.

### Decide who may start a turn

**MQTTMCP with AISuite scores 17 of 20 points. Pine scores 16.** AISuite lets a controller insert a measurement into a selected idle conversation and leave it there until the grower asks a question. Pine gives the operator more choices when another message arrives during a running task.

The one-point lead depends on what you value. Give more weight to structured output and reviewing past runs, and **Home Assistant and EMQX MQTT Agent** share first place under the operations weights on page 40.

### Check the outcome at the right place

This study checks three publications after a tool reply. The [MQTTMCP Quickstart](../quickstart.md) dispatches observations independently. A complete report calls for eight commands and an assessment. Partial reports can yield fewer. In this study, compare the assessment and both shade targets at a subscriber. Only position feedback can confirm movement.

**Scope.** These results describe capabilities found in the selected code and interfaces. We reviewed the code and test fixtures without running a common live trial. The scores cover integration features. They do not measure model accuracy or throughput.

---

<a id="p3"></a>

## Contents

| Part | Start here | Page |
| --- | --- | --- |
| Introduction | [The greenhouse and the comparison method](#p4) | [4](#p4) |
| I · MQTT servers | [MQTTMCP and the lifetime of a reading](#p8) | [8](#p8) |
|  | [Four alternative servers](#p10) | [10](#p10) |
|  | [Two readers and the server ranking](#p14) | [14](#p14) |
| II · Agent paths | [MQTTMCP, AISuite and Codex](#p16) | [16](#p16) |
|  | [MonsterMQ and EMQX MQTT Agent](#p22) | [22](#p22) |
|  | [Pine and the Claude Code MQTT channel](#p26) | [26](#p26) |
|  | [n8n and Home Assistant](#p30) | [30](#p30) |
| III · Decisions | [Conversations, busy periods and missing results](#p34) | [34](#p34) |
|  | [Application ranking and alternative weights](#p38) | [38](#p38) |
|  | [Verification, limitations and recommendations](#p42) | [42](#p42) |
| References | [Related systems, research and source index](#p45) | [45](#p45) |

### Two routes through the study

**If you maintain the broker**, begin with the morning publication on page 4. Follow it through the five servers. On page 14, ask what remains available to a second reader.

**If you integrate an agent**, start with the question on page 16. Follow the same conversation as the grower changes from manual questions to automatic assessment. Compare it with the six alternatives beginning on page 22.

### Reading a figure

Blue identifies MQTT components. Teal shows the integration code. Purple identifies the AI application or model. Grey marks supporting components and state. A solid arrow carries data or a result. A double arrow shows two-way communication. Dashed arrows identify calls. The dotted links in the workflow examples are connections you supply.

Follow a letter under a figure to open the first source for that marker. In the HTML edition, select the figure to see all its references. Select a rating on page 15 or 39 to open the scoring worksheet.

---

<a id="p4"></a>

## 1. The greenhouse changes during the day

Here the controller waits for five fields on `greenhouse/measurements` and requests three publications. The Quickstart’s full eight-field report calls for nine. Compare east and west sunlight before predicting which shade will close further.

![Compare the darker bands on the roof. The morning and afternoon examples differ only in which side receives more sunlight.](figures/F00.svg)

**Figure F00.** Compare the darker bands on the roof. The morning and afternoon examples differ only in which side receives more sunlight.

Source markers · [A](https://github.com/SNodeC/mqttsuite/blob/d4aab171db3cd2f494c07a3dc1fda5d276e6f59c/mqttmcp/docs/quickstart.md#L305-L324)  [B](https://github.com/SNodeC/mqttsuite/blob/d4aab171db3cd2f494c07a3dc1fda5d276e6f59c/mqttmcp/docs/quickstart.md#L181-L216)  [C](https://github.com/SNodeC/mqttsuite/blob/d4aab171db3cd2f494c07a3dc1fda5d276e6f59c/mqttmcp/docs/quickstart.md#L150-L158)  [D](https://github.com/SNodeC/mqttsuite/blob/d4aab171db3cd2f494c07a3dc1fda5d276e6f59c/mqttmcp/docs/quickstart.md#L288-L297)

The percentages are examples. The useful check is the direction of the change. When the bright side moves from east to west, the greater closure should move with it. A model that recommends the same position for both shades has missed the reason for installing two sensors.

---

<a id="p5"></a>

## What should the subscriber see?

The existing sensor publishes measurements. You can replace it during a test with an ordinary MQTT client. Keep a second client subscribed to `greenhouse/#` so that it sees both the input and the results.

### The input

Here is the complete [morning payload](https://github.com/SNodeC/mqttsuite/blob/d4aab171db3cd2f494c07a3dc1fda5d276e6f59c/mqttmcp/docs/quickstart.md#L468-L476). It carries no prompt, conversation identifier or instruction to call a tool.

```json
{
    "humidity": 82,
    "soil_moisture": 24,
    "solar_east": 820,
    "solar_west": 180,
    "temperature": 34.8
}
```

The grower wants to keep the daytime temperature between 24 and 28 °C and preserve useful daylight. Humid air can coexist with dry soil. The 24% reading deserves attention, but it does not tell you which half of the roof is in the sun.

### The expected exchange

| Topic under `greenhouse/` | Example payload |
| --- | --- |
| `assessment` | At 34.8 °C, close the east shade to 80% and the west shade to 15% to keep light on the shaded side. |
| `shade/east/set` | `80` |
| `shade/west/set` | `15` |

Each command is an **absolute percentage closed**. A second `80` requests the same position. It does not add another 80 percentage points. The devices expect decimal digits only. Keep the percent sign in the grower’s explanation.

### An easy mistake to catch

Swap the two solar values and keep the other three fields unchanged. Check which command has the higher value. Then try 21 °C with just 60 W/m² in the east and 65 W/m² in the west. The instructions call for both shades to open.

Count the zeroes. A single `0` on the east topic leaves the west target unknown. An application that treats zero as an empty result loses precisely the command the grower needs.

The [example workspace](https://github.com/SNodeC/mqttsuite/blob/d4aab171db3cd2f494c07a3dc1fda5d276e6f59c/mqttmcp/docs/quickstart.md#L179-L221) supplies these instructions. Its independent subscriber stands in for both shade controllers.

---

<a id="p6"></a>

## 2. What are we comparing?

An MQTT client can subscribe once and listen for hours. An MCP client can ask for a tool result and move on to its next operation. A model may take several seconds to answer a question. These three activities have different lifetimes.

Suppose the operator leaves for lunch and a reading arrives. An hour later the operator asks what happened. Before you select a component, decide which of the following promises you intend to make.

### Read the data

Can you get the latest value immediately? Can you wait for the next one? Can you reconstruct the interval during lunch? If another application has already read a message, is it still available to you?

**Part I** examines five servers that expose MQTT data through the Model Context Protocol (MCP). A server can be useful on its own. It need not own a conversation to answer these questions.

### Decide when to involve a model

Can the measurement enter a particular conversation? Can it stay there until someone asks a question? What if the model is already answering the operator? Who decides whether to queue, combine or discard another observation?

**Part II** examines seven application paths. The unit of comparison is the combination you would deploy. For example, the MQTTMCP server and the AISuite observation controller take on different parts of the task. The study names both when evaluating their joint behaviour.

### Find the evidence

At the end of the shift, a colleague wants to know why one shade stayed open. What can you recover from the broker, the application and the conversation? Which part would you have to record yourself?

**Part III** follows those questions across systems. It gives separate scores for the ability to initiate work, direct it to a conversation, constrain the result and inspect what happened.

Throughout this study, a **turn** means one request for the agent to work on a conversation. A turn may involve several model requests and several tool calls.

---

<a id="p7"></a>

## How the implementations were examined

Start with the MQTT callback. Follow the value until it reaches a reader, a store or an agent. Then trace the return path to the publication call. At each step ask which component holds the state, what identifies it and when the component can discard it.

### Why these projects?

The server group covers five ways of receiving data, from a waiting operation to an indexed history. The application group includes a host controller, two broker integrations, an event-driven agent, a coding assistant extension and two automation systems. All provide an inspectable implementation for the path under discussion.

The selection is deliberate. It represents different architectural choices. It gives no estimate of their market share. Page 45 explains where the other projects fit.

### What the evidence can establish

**Source code** establishes which branch handles an event, which state it changes and what operation it calls. Follow the links in the text or the letters in a figure to examine the corresponding revision.

**Configuration** establishes which path an installation selects. The greenhouse workspace is a worked configuration. For n8n and Home Assistant, the study shows a possible composition of the supplied components. The dotted connections identify work the integrator must do.

**Tests and documentation** help interpret a public interface. A synthetic provider can establish the content of a request. It cannot establish how a live model will interpret a new reading. The acceptance checks in these chapters are proposed checks unless specifically attributed to an existing fixture.

### Reading the scores

Each criterion earns **2** for the defined capability, **1** for the narrower behaviour described in the rubric, or **0** where the examined path does not establish either. A zero leaves open what a different release, plugin or custom extension could do.

The two comparisons use different criteria. They begin with equal weights. The worksheets then change the weights while keeping every rating fixed. Tied totals share a rank. The HTML worksheet and the accompanying scores CSV explain each cell, including the zeroes.

---

<a id="p8"></a>

## 3. MQTTMCP as a standalone server

If the broker restarts, what does the application lose? Compare the lifetime of the adapter with that of the inbox. The socket factory creates a new MQTT adapter for each connection. The application creates the object that owns the inbox when the process starts.

![Follow the callbacks down from the MQTT client. The object at the bottom remains in place when the connection changes.](figures/S00.svg)

**Figure S00.** Follow the callbacks down from the MQTT client. The object at the bottom remains in place when the connection changes.

Source markers · [A](https://github.com/SNodeC/mqttsuite/blob/6498b7d4385903369e48fd8f10944dfbc81e8641/mqttmcp/mqttmcp.cpp#L83-L92)  [B](https://github.com/SNodeC/mqttsuite/blob/6498b7d4385903369e48fd8f10944dfbc81e8641/mqttmcp/SocketContextFactory.cpp#L21-L28)  [C](https://github.com/SNodeC/mqttsuite/blob/6498b7d4385903369e48fd8f10944dfbc81e8641/mqttmcp/mqttmcp.cpp#L104-L110)  [D](https://github.com/SNodeC/mqttsuite/blob/6498b7d4385903369e48fd8f10944dfbc81e8641/mqttmcp/lib/MqttMcp.h#L97-L114)  [E](https://github.com/SNodeC/mqttsuite/blob/6498b7d4385903369e48fd8f10944dfbc81e8641/mqttmcp/lib/MqttMcp.h#L57-L62)  [F](https://github.com/SNodeC/mqttsuite/blob/6498b7d4385903369e48fd8f10944dfbc81e8641/mqttmcp/lib/MqttMcp.h#L70-L80)  [G](https://github.com/SNodeC/mqttsuite/blob/6498b7d4385903369e48fd8f10944dfbc81e8641/mqttmcp/lib/MqttMcp.h#L64-L68)

### After a reconnect

The server compares its desired subscriptions with the broker session. A pending operation may have an uncertain outcome. Read the status before deciding what to repeat. Restarting the process is a different test. It clears the in-memory inbox and reconstructs the configured interest.

The [socket factory](https://github.com/SNodeC/mqttsuite/blob/6498b7d4385903369e48fd8f10944dfbc81e8641/mqttmcp/SocketContextFactory.cpp#L21-L28) and the [state held by MqttMcp](https://github.com/SNodeC/mqttsuite/blob/6498b7d4385903369e48fd8f10944dfbc81e8641/mqttmcp/lib/MqttMcp.h#L97-L114) explain the difference. Compare the [stdio and HTTP entry points](https://github.com/SNodeC/mqttsuite/blob/6498b7d4385903369e48fd8f10944dfbc81e8641/mqttmcp/mqttmcp.cpp#L166-L198). They expose the same server logic. Moving to HTTPS does not give each caller a separate inbox.

---

<a id="p9"></a>

## How many times can you read a message?

Ask for the next measurement with `mqtt_wait`. If the inbox already contains a match, the call can complete immediately. Otherwise the server can keep the call pending until a message arrives or the deadline passes.

![The two downward paths answer different questions. One keeps the latest value. The other delivers a message to a consumer.](figures/F01.svg)

**Figure F01.** The two downward paths answer different questions. One keeps the latest value. The other delivers a message to a consumer.

Source markers · [A](https://github.com/SNodeC/mqttsuite/blob/6498b7d4385903369e48fd8f10944dfbc81e8641/mqttmcp/mqttmcp.cpp#L83-L107)  [B](https://github.com/SNodeC/mqttsuite/blob/6498b7d4385903369e48fd8f10944dfbc81e8641/mqttmcp/lib/Mqtt.cpp#L64-L66)  [C](https://github.com/SNodeC/mqttsuite/blob/6498b7d4385903369e48fd8f10944dfbc81e8641/mqttmcp/lib/MqttMcp.cpp#L325-L348)  [D](https://github.com/SNodeC/mqttsuite/blob/6498b7d4385903369e48fd8f10944dfbc81e8641/mqttmcp/lib/MqttMcp.cpp#L358-L396)  [E](https://github.com/SNodeC/mqttsuite/blob/6498b7d4385903369e48fd8f10944dfbc81e8641/mqttmcp/lib/MqttMcp.cpp#L165-L202)  [F](https://github.com/SNodeC/mqttsuite/blob/6498b7d4385903369e48fd8f10944dfbc81e8641/mqttmcp/lib/MqttMcp.cpp#L137-L162)

Try `mqtt_peek` before `mqtt_receive`. Both can show the same message if nobody else consumes it in the meantime. Once MCP accepts a consuming reply, the entry is gone. A configured latest-value resource can still show the reading.

The default inbox holds up to 256 messages and 1 MiB of serialized data. Watch the drop counter during bursts. See [inbox limits](https://github.com/SNodeC/mqttsuite/blob/6498b7d4385903369e48fd8f10944dfbc81e8641/mqttmcp/lib/ConfigSections.cpp#L115-L122) and [delivery order](https://github.com/SNodeC/mqttsuite/blob/6498b7d4385903369e48fd8f10944dfbc81e8641/mqttmcp/lib/MqttMcp.cpp#L479-L514).

---

<a id="p10"></a>

## 4. A buffer for each subscription

The grower wants to see every east-side reading. Your diagnostic tool watches the entire greenhouse. With **mqtt5-mcp-server**, start two subscription sessions and keep both returned IDs.

![One delivery matches both filters. Draining the east session leaves the other session’s copy available.](figures/S01.svg)

**Figure S01.** One delivery matches both filters. Draining the east session leaves the other session’s copy available.

Source markers · [A](https://github.com/nagarjunr/iot-mcp-servers/blob/eb4532aacbf0d42d05f6aad04038a997958fbd17/mqtt/mqttmcpserver.py#L134-L165)  [B](https://github.com/nagarjunr/iot-mcp-servers/blob/eb4532aacbf0d42d05f6aad04038a997958fbd17/mqtt/mqttmcpserver.py#L52-L64)  [C](https://github.com/nagarjunr/iot-mcp-servers/blob/eb4532aacbf0d42d05f6aad04038a997958fbd17/mqtt/mqttmcpserver.py#L300-L335)  [D](https://github.com/nagarjunr/iot-mcp-servers/blob/eb4532aacbf0d42d05f6aad04038a997958fbd17/mqtt/mqttmcpserver.py#L209-L258)

The session ID identifies a buffer inside the server. It is separate from the MQTT client ID at the broker. Both sessions use the same underlying client. The server appends a copy to each matching deque and signals the waiting reader.

Each deque holds up to 10,000 entries. The oldest entry leaves a full deque when another arrives. A slow reader can therefore lose data while a faster one keeps up. Stopping a session discards its buffer. See [dispatch](https://github.com/nagarjunr/iot-mcp-servers/blob/eb4532aacbf0d42d05f6aad04038a997958fbd17/mqtt/mqttmcpserver.py#L102-L111), [draining](https://github.com/nagarjunr/iot-mcp-servers/blob/eb4532aacbf0d42d05f6aad04038a997958fbd17/mqtt/mqttmcpserver.py#L300-L335) and [subscription removal](https://github.com/nagarjunr/iot-mcp-servers/blob/eb4532aacbf0d42d05f6aad04038a997958fbd17/mqtt/mqttmcpserver.py#L338-L357).

---

<a id="p11"></a>

## 5. Asking a probe for a reply

A technician wants to ask a probe for its status. The **mcpMQTT** query accepts two names, one for the request and one for the reply. Who subscribes to the second topic?

![Trace the return arrow from the broker. A local waiter needs the broker to deliver the matching publication.](figures/S02.svg)

**Figure S02.** Trace the return arrow from the broker. A local waiter needs the broker to deliver the matching publication.

Source markers · [A](https://github.com/tspspi/mcpMQTT/blob/89511ce9df65dd35399e41e6bd90dfdab3435c16/mcpMQTT/app/mcp_server.py#L240-L284)  [B](https://github.com/tspspi/mcpMQTT/blob/89511ce9df65dd35399e41e6bd90dfdab3435c16/mcpMQTT/app/mqtt_client.py#L220-L261)  [C](https://github.com/tspspi/mcpMQTT/blob/89511ce9df65dd35399e41e6bd90dfdab3435c16/mcpMQTT/app/mqtt_client.py#L147-L172)  [D](https://github.com/tspspi/mcpMQTT/blob/89511ce9df65dd35399e41e6bd90dfdab3435c16/mcpMQTT/app/mqtt_client.py#L68-L91)  [E](https://github.com/tspspi/mcpMQTT/blob/89511ce9df65dd35399e41e6bd90dfdab3435c16/mcpMQTT/app/mcp_server.py#L191-L211)

The [read tool](https://github.com/tspspi/mcpMQTT/blob/89511ce9df65dd35399e41e6bd90dfdab3435c16/mcpMQTT/app/mcp_server.py#L191-L206) explicitly subscribes before waiting. The [query tool](https://github.com/tspspi/mcpMQTT/blob/89511ce9df65dd35399e41e6bd90dfdab3435c16/mcpMQTT/app/mcp_server.py#L240-L266) follows a different path. Its helper starts a wait task, sleeps briefly and publishes. The wait registers a future in a dictionary. In this revision that operation does not subscribe at the broker.

Check the active subscription before testing. If two requests await the same response topic, the later registration replaces the first. The [callback](https://github.com/tspspi/mcpMQTT/blob/89511ce9df65dd35399e41e6bd90dfdab3435c16/mcpMQTT/app/mqtt_client.py#L68-L91) selects the future by topic alone. A reply is useful only if you know which request it answers.

---

<a id="p12"></a>

## 6. Was the sensor silent?

You find a gap in the temperature chart between 11:20 and 11:35. Before sending a technician to the greenhouse, check whether you were connected to the broker during those fifteen minutes.

![Schimmilab’s collector records connection changes separately from measurements. Both histories are available to MCP queries.](figures/S03.svg)

**Figure S03.** Schimmilab’s collector records connection changes separately from measurements. Both histories are available to MCP queries.

Source markers · [A](https://github.com/Schimmilab/mqtt-mcp-server/blob/1b4d6a2f02c1ee26a9c4dd006fea068d02cb1030/src/mqtt_mcp_server/server.py#L17-L21)  [B](https://github.com/Schimmilab/mqtt-mcp-server/blob/1b4d6a2f02c1ee26a9c4dd006fea068d02cb1030/src/mqtt_mcp_server/store.py#L76-L88)  [C](https://github.com/Schimmilab/mqtt-mcp-server/blob/1b4d6a2f02c1ee26a9c4dd006fea068d02cb1030/src/mqtt_mcp_server/server.py#L42-L68)  [D](https://github.com/Schimmilab/mqtt-mcp-server/blob/1b4d6a2f02c1ee26a9c4dd006fea068d02cb1030/src/mqtt_mcp_server/server.py#L182-L187)

Start with `get_history` and compare the interval with `get_gaps`. A disconnect explains why the collector could have missed traffic. It leaves the activity of the sensor during the gap unresolved.

There is a second timing detail. The [collector](https://github.com/Schimmilab/mqtt-mcp-server/blob/1b4d6a2f02c1ee26a9c4dd006fea068d02cb1030/src/mqtt_mcp_server/collector.py#L96-L108) labels arrivals in its first five seconds after connecting as possible backlog. It stores the MQTT retain flag separately. If a probe publishes a fresh reading during those seconds, a query that excludes the startup window may hide it as well. See [history filtering](https://github.com/Schimmilab/mqtt-mcp-server/blob/1b4d6a2f02c1ee26a9c4dd006fea068d02cb1030/src/mqtt_mcp_server/store.py#L197-L215).

---

<a id="p13"></a>

## 7. Two brokers, one recent-message list

Imagine a second greenhouse with its own broker. Both sites publish to `greenhouse/measurements`. Give the connections different IDs in **mqtt-bridge** and keep those IDs with the readings.

![Each connection has its own MQTT client. The message callback appends to a common list. The JSON file records subscription choices.](figures/S04.svg)

**Figure S04.** Each connection has its own MQTT client. The message callback appends to a common list. The JSON file records subscription choices.

Source markers · [A](https://github.com/rsbohn/mqtt-bridge/blob/9b18b0a3a05390c0f6c532bfa0625e78e0c5effe/src/mqtt_bridge/server.py#L31-L42)  [B](https://github.com/rsbohn/mqtt-bridge/blob/9b18b0a3a05390c0f6c532bfa0625e78e0c5effe/src/mqtt_bridge/server.py#L423-L441)  [C](https://github.com/rsbohn/mqtt-bridge/blob/9b18b0a3a05390c0f6c532bfa0625e78e0c5effe/src/mqtt_bridge/server.py#L80-L98)  [D](https://github.com/rsbohn/mqtt-bridge/blob/9b18b0a3a05390c0f6c532bfa0625e78e0c5effe/src/mqtt_bridge/server.py#L621-L646)  [E](https://github.com/rsbohn/mqtt-bridge/blob/9b18b0a3a05390c0f6c532bfa0625e78e0c5effe/src/mqtt_bridge/server.py#L561-L600)

The [recent-message tool](https://github.com/rsbohn/mqtt-bridge/blob/9b18b0a3a05390c0f6c532bfa0625e78e0c5effe/src/mqtt_bridge/server.py#L747-L768) takes the last 100 arrivals before applying its text filter. Suppose the first broker supplies one reading and the second supplies 100. The first reading falls outside this search even if it is only seconds old. Raising the result limit cannot bring it back.

The [connection setup](https://github.com/rsbohn/mqtt-bridge/blob/9b18b0a3a05390c0f6c532bfa0625e78e0c5effe/src/mqtt_bridge/server.py#L482-L510) looks for saved subscriptions under the connection ID. Reuse that ID when you reconnect. Restoring a topic and its QoS gives you future traffic. The subscription file contains no measurement history.

---

<a id="p14"></a>

## 8. Give the same reading to two clients

Leave the first application running. Start a second one and ask for the morning reading after the first has consumed it. What you can still see depends on where the server placed the message.

![Read across each row. The centre column identifies the first destination. The right column explains what a later caller can retrieve.](figures/X02.svg)

**Figure X02.** Read across each row. The centre column identifies the first destination. The right column explains what a later caller can retrieve.

Source markers · [A](https://github.com/SNodeC/mqttsuite/blob/6498b7d4385903369e48fd8f10944dfbc81e8641/mqttmcp/lib/MqttMcp.cpp#L363-L377)  [B](https://github.com/nagarjunr/iot-mcp-servers/blob/eb4532aacbf0d42d05f6aad04038a997958fbd17/mqtt/mqttmcpserver.py#L102-L111)  [C](https://github.com/tspspi/mcpMQTT/blob/89511ce9df65dd35399e41e6bd90dfdab3435c16/mcpMQTT/app/mqtt_client.py#L68-L91)  [D](https://github.com/Schimmilab/mqtt-mcp-server/blob/1b4d6a2f02c1ee26a9c4dd006fea068d02cb1030/src/mqtt_mcp_server/collector.py#L100-L105)  [E](https://github.com/rsbohn/mqtt-bridge/blob/9b18b0a3a05390c0f6c532bfa0625e78e0c5effe/src/mqtt_bridge/server.py#L423-L439)

With MQTTMCP, configure a latest-value resource in advance if the second client needs the current state. With mqtt5-mcp-server, create both sessions before the reading arrives if each reader needs its own copy.

For a question such as “What did the east probe report while I was away?”, the start time matters. Only a collector that was listening during that interval can supply its own record of those events.

---

<a id="p15"></a>

## Comparing the five servers

The following six checks concern the broker-facing service. Ask them before choosing a model or a conversation host.

| Criterion | 2 points | 1 point |
| --- | --- | --- |
| Wait | A timed call can deliver buffered or new messages. | A timed call waits only for live traffic. |
| Readers | Each can drain its own matching subscription. | A second reader can inspect shared data without consuming it. |
| Past | Time-range queries survive a restart and show collection gaps. | A recent window is available for retrospective queries. |
| Topics | It checks separate read and write grants. | It restricts one direction or blocks selected destinations. |
| Receipt | It can wait for MQTT completion at QoS 1 or 2. | It receives the client’s submission result. |
| Restart | Runtime subscriptions or collected readings persist. | Configured startup interest or optional protocol state returns. |

| Implementation | Wait | Readers | Past | Topics | Receipt | Restart | Total |
| --- | --- | --- | --- | --- | --- | --- | --- |
| MQTTMCP | 2 | 1 | 0 | 2 | 2 | 1 | **8** |
| Schimmilab | 0 | 1 | 2 | 1 | 2 | 2 | **8** |
| mqtt5-mcp-server | 2 | 2 | 0 | 0 | 2 | 0 | **6** |
| mqtt-bridge | 0 | 1 | 1 | 0 | 1 | 2 | **5** |
| mcpMQTT | 1 | 0 | 0 | 2 | 1 | 0 | **4** |

**Why the tie?** MQTTMCP can wait for an arrival, retain a separate latest value and check topic grants in both directions. Schimmilab can look back through stored measurements and connection gaps. Their equal totals hide different answers to the question on page 12.

**Receipt** refers to the available completion path at MQTT quality of service (QoS) level 1 or 2. At QoS 0, even a successful send cannot establish broker acknowledgement. In mqtt5-mcp-server, inspect [how the flag is initialized](https://github.com/nagarjunr/iot-mcp-servers/blob/eb4532aacbf0d42d05f6aad04038a997958fbd17/mqtt/mqttmcpserver.py#L241-L256) before interpreting `acknowledged`. The flag starts out true for QoS 0.

A zero means the reviewed interface did not establish the capability. The [server evidence](#p47) identifies the implementation behind each row. Page 41 changes the weights to suit three different jobs.

---

<a id="p16"></a>

## 9. Who may start an analysis?

The broker has delivered a measurement. The grower is already discussing a soil probe with an AI assistant. How can the measurement reach that particular conversation?

![The controller addresses the selected thread through the bridge. Codex uses the MCP connection that belongs to the loaded thread.](figures/F02.svg)

**Figure F02.** The controller addresses the selected thread through the bridge. Codex uses the MCP connection that belongs to the loaded thread.

Source markers · [A](https://github.com/SNodeC/AISuite/blob/dd9983fd359f9ebaa5e887d37e3a67cd746811f6/src/ai/openai/codex/frontend/Observations.cpp#L53-L62)  [B](https://github.com/SNodeC/AISuite/blob/dd9983fd359f9ebaa5e887d37e3a67cd746811f6/src/ai/openai/codex/bridge/CodexBridge.cpp#L367-L411)  [C](https://github.com/SNodeC/AISuite/blob/dd9983fd359f9ebaa5e887d37e3a67cd746811f6/src/ai/openai/codex/provider/StdioAppServer.cpp#L79-L139)  [D](https://github.com/SNodeC/mqttsuite/blob/d4aab171db3cd2f494c07a3dc1fda5d276e6f59c/mqttmcp/bootstrap/bootstrap.sh#L199-L215)  [E](https://github.com/openai/codex/blob/092d3acd6bec3e3a14bdc7e7a2810ab628ab759d/codex-rs/app-server/src/request_processors/turn_processor.rs#L542-L613)  [F](https://github.com/SNodeC/mqttsuite/blob/6498b7d4385903369e48fd8f10944dfbc81e8641/mqttmcp/lib/Mqtt.cpp#L64-L74)

In the study deployment the controller connects to a Unix socket. The bridge starts the app-server over standard input and output. The app-server starts MQTTMCP in the same way. The model provider can be remote.

Follow the call from the controller to [Codex’s MCP processor](https://github.com/openai/codex/blob/092d3acd6bec3e3a14bdc7e7a2810ab628ab759d/codex-rs/app-server/src/request_processors/mcp_processor.rs#L682-L703). It looks up the thread and invokes its tool asynchronously. A technician can wait for a reading without asking the model to poll the broker.

---

<a id="p17"></a>

## Which conversation is listening?

Two operators have opened the same greenhouse workspace. One is discussing shade settings. The other is investigating a calibration report. The workspace path alone cannot tell an incoming measurement where to go.

### Identify the thread

The controller accepts a specific conversation ID. The value `new` explicitly requests creation. For an existing ID the controller reads the thread, checks its status and can resume it if it is unloaded. A failed lookup calls for an operator decision. Substituting a fresh conversation would lose the very history the grower expects to keep.

Record the ID before restarting a controller. Compare it with the `conversation` field in `events status` afterwards. This check is particularly useful when the replacement controller displays a plausible answer about the right greenhouse but apparently knows nothing about yesterday’s discussion.

### Establish one consumer

The source checks the server status and subscription inventory. On initial enablement it can request the exact authorized topic and wait for an acknowledgement. Another pending consumer or a subsequent loss of interest can suspend reception.

The server itself can serve multiple pending waits. The controller adopts a stricter policy because an accepted wait consumes its result. A second consumer could take the only copy intended for this conversation. Use an independent MQTT subscriber to observe the traffic during a test.

### Check two probes with one subscription

Leave observation handling disabled. Publish `ok` for the air probe and `calibration_due` for the soil probe. The [study’s probe check](https://github.com/SNodeC/mqttsuite/blob/d4aab171db3cd2f494c07a3dc1fda5d276e6f59c/mqttmcp/docs/quickstart.md#L350-L383) uses `greenhouse/sensors/+/status` twice with `mqtt_receive`. Both reports come through one filter. You can identify each probe from the concrete topic in its result. The automatic source requires one exact topic.

### Keep the two identities separate

The bridge grants control to a frontend connection. The thread ID identifies a conversation. Acquiring control tells you who may submit a request. Selecting a thread tells you where the request goes. Both are needed before the observation controller can work.

See [thread selection](https://github.com/SNodeC/AISuite/blob/dd9983fd359f9ebaa5e887d37e3a67cd746811f6/src/ai/openai/codex/frontend/Observations.cpp#L217-L259), [source preparation](https://github.com/SNodeC/AISuite/blob/dd9983fd359f9ebaa5e887d37e3a67cd746811f6/src/ai/openai/codex/frontend/MqttSource.cpp#L32-L70), [role checks](https://github.com/SNodeC/AISuite/blob/dd9983fd359f9ebaa5e887d37e3a67cd746811f6/src/ai/openai/codex/bridge/CodexBridge.cpp#L458-L470) and [controller authority](https://github.com/SNodeC/AISuite/blob/dd9983fd359f9ebaa5e887d37e3a67cd746811f6/src/ai/openai/codex/frontend/Observations.cpp#L53-L70).

---

<a id="p18"></a>

## Three ways to handle one reading

Start with `display`. You should be able to compare the controller’s report with a subscriber’s copy before any provider sees a request. Now keep the same thread ID and change only the policy.

![The controller can show the reading locally, add it to the conversation or request a new turn.](figures/F03.svg)

**Figure F03.** The controller can show the reading locally, add it to the conversation or request a new turn.

Source markers · [A](https://github.com/SNodeC/AISuite/blob/dd9983fd359f9ebaa5e887d37e3a67cd746811f6/src/ai/openai/codex/frontend/MqttSource.cpp#L13-L49)  [B](https://github.com/SNodeC/AISuite/blob/dd9983fd359f9ebaa5e887d37e3a67cd746811f6/src/ai/openai/codex/frontend/Observations.cpp#L318-L366)  [C](https://github.com/SNodeC/AISuite/blob/dd9983fd359f9ebaa5e887d37e3a67cd746811f6/src/apps/codex-bridge-client/ClientSession.cpp#L55-L68)  [D](https://github.com/SNodeC/AISuite/blob/dd9983fd359f9ebaa5e887d37e3a67cd746811f6/src/ai/openai/codex/frontend/Observations.cpp#L386-L441)  [E](https://github.com/SNodeC/AISuite/blob/dd9983fd359f9ebaa5e887d37e3a67cd746811f6/src/ai/openai/codex/frontend/Observations.cpp#L443-L446)  [F](https://github.com/SNodeC/AISuite/blob/dd9983fd359f9ebaa5e887d37e3a67cd746811f6/src/ai/openai/codex/frontend/Observations.cpp#L447-L449)

### A question without numbers

Under `context`, send a fresh reading of 26.4 °C. Wait for `inserted` to increase while `started` remains at zero. Disable reception. Ask “What is the current situation in the greenhouse?” without supplying any numbers.

Compare the answer with the new reading. Check for an intervening MQTT tool call as well. This distinguishes a value already present in the conversation from a fresh read. See the [study check](https://github.com/SNodeC/mqttsuite/blob/d4aab171db3cd2f494c07a3dc1fda5d276e6f59c/mqttmcp/docs/quickstart.md#L414-L442) and [submission code](https://github.com/SNodeC/AISuite/blob/dd9983fd359f9ebaa5e887d37e3a67cd746811f6/src/ai/openai/codex/frontend/Observations.cpp#L432-L450).

---

<a id="p19"></a>

## What starts the first model request?

Switch to `turn`. Wait for the controller to report that it is receiving. Leave the keyboard alone and publish the morning measurement once.

![Read down the columns. The wait is already in progress when the broker delivers the publication. Only the later turn request needs the model.](figures/F04.svg)

**Figure F04.** Read down the columns. The wait is already in progress when the broker delivers the publication. Only the later turn request needs the model.

Source markers · [A](https://github.com/SNodeC/AISuite/blob/dd9983fd359f9ebaa5e887d37e3a67cd746811f6/src/ai/openai/codex/frontend/MqttSource.cpp#L53-L70)  [B](https://github.com/SNodeC/mqttsuite/blob/6498b7d4385903369e48fd8f10944dfbc81e8641/mqttmcp/lib/MqttMcp.cpp#L363-L408)  [C](https://github.com/SNodeC/mqttsuite/blob/6498b7d4385903369e48fd8f10944dfbc81e8641/mqttmcp/lib/Mqtt.cpp#L64-L66)  [D](https://github.com/SNodeC/AISuite/blob/dd9983fd359f9ebaa5e887d37e3a67cd746811f6/src/ai/openai/codex/frontend/Observations.cpp#L386-L441)  [E](https://github.com/SNodeC/AISuite/blob/dd9983fd359f9ebaa5e887d37e3a67cd746811f6/src/ai/openai/codex/frontend/Observations.cpp#L442-L449)  [F](https://github.com/openai/codex/blob/092d3acd6bec3e3a14bdc7e7a2810ab628ab759d/codex-rs/core/src/mcp_tool_call.rs#L443-L483)

A timeout is an ordinary outcome when the greenhouse is quiet. The source checks its status and requests another finite wait. Counting these timeouts as model turns would overstate the number of inference requests.

When a reading qualifies, the controller sends an empty user input array and a named external tool output. Codex handles that output as a response item. Inspect the [wait callback](https://github.com/SNodeC/AISuite/blob/dd9983fd359f9ebaa5e887d37e3a67cd746811f6/src/ai/openai/codex/frontend/Observations.cpp#L318-L345) and the [turn input conversion](https://github.com/openai/codex/blob/092d3acd6bec3e3a14bdc7e7a2810ab628ab759d/codex-rs/app-server/src/request_processors/turn_processor.rs#L595-L615).

---

<a id="p20"></a>

## The agent is still answering the grower

Suppose a human turn is active when a fresh reading arrives. The controller has already consumed the result. It can hold one observation while it waits for the thread to become idle.

![The age of the reading runs from receipt at MQTTMCP. Later messages may be waiting in a different place.](figures/F05.svg)

**Figure F05.** The age of the reading runs from receipt at MQTTMCP. Later messages may be waiting in a different place.

Source markers · [A](https://github.com/SNodeC/mqttsuite/blob/6498b7d4385903369e48fd8f10944dfbc81e8641/mqttmcp/lib/MqttMcp.cpp#L422-L446)  [B](https://github.com/SNodeC/AISuite/blob/dd9983fd359f9ebaa5e887d37e3a67cd746811f6/src/ai/openai/codex/frontend/Observations.cpp#L283-L296)  [C](https://github.com/SNodeC/AISuite/blob/dd9983fd359f9ebaa5e887d37e3a67cd746811f6/src/ai/openai/codex/frontend/Observations.cpp#L386-L425)  [D](https://github.com/SNodeC/mqttsuite/blob/6498b7d4385903369e48fd8f10944dfbc81e8641/mqttmcp/lib/MqttMcp.cpp#L499-L513)  [E](https://github.com/SNodeC/AISuite/blob/dd9983fd359f9ebaa5e887d37e3a67cd746811f6/src/ai/openai/codex/frontend/Observations.cpp#L352-L364)  [F](https://github.com/SNodeC/AISuite/blob/dd9983fd359f9ebaa5e887d37e3a67cd746811f6/src/ai/openai/codex/frontend/Observations.cpp#L186-L192)

With the default 60-second limit, a reading that spent 45 seconds in the inbox has about 15 seconds left. The controller rechecks the thread and age before submission. A busy thread can outlast the remaining time.

Check `deferred` and `dropped` at the controller and the inbox counters at the server. A drop in one place need not change the counters in the other. See [age defaults](https://github.com/SNodeC/AISuite/blob/dd9983fd359f9ebaa5e887d37e3a67cd746811f6/src/ai/agent/Observation.h#L11-L25) and [deferral](https://github.com/SNodeC/AISuite/blob/dd9983fd359f9ebaa5e887d37e3a67cd746811f6/src/ai/openai/codex/frontend/Observations.cpp#L386-L441).

---

<a id="p21"></a>

## Three calls, three outcomes

The grower sees an assessment recommending 80% in the east and 15% in the west. The subscriber shows the assessment and an east command. What do you know about the west shade?

![The example grants publication to one exact topic and one pattern. The model must request each output separately.](figures/F06.svg)

**Figure F06.** The example grants publication to one exact topic and one pattern. The model must request each output separately.

Source markers · [A](https://github.com/SNodeC/mqttsuite/blob/d4aab171db3cd2f494c07a3dc1fda5d276e6f59c/mqttmcp/docs/quickstart.md#L180-L221)  [B](https://github.com/openai/codex/blob/092d3acd6bec3e3a14bdc7e7a2810ab628ab759d/codex-rs/core/src/mcp_tool_call.rs#L443-L483)  [C](https://github.com/SNodeC/mqttsuite/blob/d4aab171db3cd2f494c07a3dc1fda5d276e6f59c/mqttmcp/docs/quickstart.md#L147-L159)  [D](https://github.com/SNodeC/mqttsuite/blob/6498b7d4385903369e48fd8f10944dfbc81e8641/mqttmcp/lib/MqttMcp.cpp#L534-L596)  [E](https://github.com/SNodeC/mqttsuite/blob/d4aab171db3cd2f494c07a3dc1fda5d276e6f59c/mqttmcp/docs/quickstart.md#L283-L299)

The pattern `greenhouse/shade/+/set` accepts one topic level in place of `+`. It also matches `greenhouse/shade/centre/set`. If the two installed devices are the entire allowed set, list their two concrete topics individually.

The tool checks the destination, encoding and payload size. It has no greenhouse-specific rule that rejects `105` or compares a command with the explanation. The [workspace instructions](https://github.com/SNodeC/mqttsuite/blob/d4aab171db3cd2f494c07a3dc1fda5d276e6f59c/mqttmcp/docs/quickstart.md#L181-L216) and the [publication handler](https://github.com/SNodeC/mqttsuite/blob/6498b7d4385903369e48fd8f10944dfbc81e8641/mqttmcp/lib/MqttMcp.cpp#L165-L202) govern different decisions.

---

<a id="p22"></a>

## 10. MonsterMQ gives the reading a task ID

Imagine that you operate the broker and want to run the greenhouse agent there. Which client subscribes to the sensor? In MonsterMQ an internal MQTT client takes that job. It forwards each matching publication to the agent’s inbox.

![Follow the two routes back to the broker. One distributes a response. The other lets the agent choose a payload for each call.](figures/A01.svg)

**Figure A01.** Follow the two routes back to the broker. One distributes a response. The other lets the agent choose a payload for each call.

Source markers · [A](https://github.com/vogler75/monster-mq/blob/dbdc0d41b44049418efa2d65d2b1f3a0e279c214/broker/src/main/kotlin/agents/AgentExtension.kt#L177-L196)  [B](https://github.com/vogler75/monster-mq/blob/dbdc0d41b44049418efa2d65d2b1f3a0e279c214/broker/src/main/kotlin/agents/AgentExecutor.kt#L1302-L1327)  [C](https://github.com/vogler75/monster-mq/blob/dbdc0d41b44049418efa2d65d2b1f3a0e279c214/broker/src/main/kotlin/agents/AgentExecutor.kt#L1486-L1534)  [D](https://github.com/vogler75/monster-mq/blob/dbdc0d41b44049418efa2d65d2b1f3a0e279c214/broker/src/main/kotlin/agents/AgentExecutor.kt#L1547-L1558)  [E](https://github.com/vogler75/monster-mq/blob/dbdc0d41b44049418efa2d65d2b1f3a0e279c214/broker/src/main/kotlin/agents/AgentTools.kt#L83-L101)

### Follow the task

The [forwarding code](https://github.com/vogler75/monster-mq/blob/dbdc0d41b44049418efa2d65d2b1f3a0e279c214/broker/src/main/kotlin/agents/AgentExecutor.kt#L1302-L1327) constructs a task with its own ID and a reference to the source topic. A task lets you associate the answer with the request. To find out what the agent remembers from earlier requests, follow the session ID through the [worker](https://github.com/vogler75/monster-mq/blob/dbdc0d41b44049418efa2d65d2b1f3a0e279c214/broker/src/main/kotlin/agents/AgentExecutor.kt#L1744-L1763).

---

<a id="p23"></a>

## What does the second task remember?

Suppose you add a greenhouse across the road. It has its own sensor and its own pair of shades. Both sensors publish to different topics. You put both topics on one agent’s input list.

The first greenhouse reports a bright morning. Across the road it is already cloudy. Does the second task start with an empty conversation?

### Look for the key used by memory

The input forwarder supplies a new task ID each time. It leaves out the session ID. The [task handler](https://github.com/vogler75/monster-mq/blob/dbdc0d41b44049418efa2d65d2b1f3a0e279c214/broker/src/main/kotlin/agents/AgentExecutor.kt#L1500-L1535) accepts a session ID when the caller provides one. The [worker](https://github.com/vogler75/monster-mq/blob/dbdc0d41b44049418efa2d65d2b1f3a0e279c214/broker/src/main/kotlin/agents/AgentExecutor.kt#L1744-L1763) otherwise uses the default session. In an installation with memory enabled, two different task IDs can therefore lead to the same memory.

If each greenhouse needs its own history, make the separation explicit. You could use separate agents or submit tasks with distinct session IDs. Verify the IDs in your test before you ask a model what it remembers. A plausible answer from the second greenhouse tells you very little about how the sessions were chosen.

The [single worker](https://github.com/vogler75/monster-mq/blob/dbdc0d41b44049418efa2d65d2b1f3a0e279c214/broker/src/main/kotlin/agents/AgentExecutor.kt#L1577-L1591) has another consequence. A long request for one house can delay a request for the other even when the memory keys differ.

### Where do 80 and 15 go?

Put both shade topics on the normal output list and inspect the [response loop](https://github.com/vogler75/monster-mq/blob/dbdc0d41b44049418efa2d65d2b1f3a0e279c214/broker/src/main/kotlin/agents/AgentExecutor.kt#L1867-L1883). Each destination receives the same response text. That works well for two displays showing the assessment.

For the shades, use separate [publishMessage calls](https://github.com/vogler75/monster-mq/blob/dbdc0d41b44049418efa2d65d2b1f3a0e279c214/broker/src/main/kotlin/agents/AgentTools.kt#L83-L101). Supply the permitted topics explicitly. An empty list skips this tool’s destination check. Observe both command topics independently. Even a successful tool message leaves open whether the west controller received its value.

If the grower only wants a report on demand, consider [context enrichment](https://github.com/vogler75/monster-mq/blob/dbdc0d41b44049418efa2d65d2b1f3a0e279c214/broker/src/main/kotlin/agents/AgentExecutor.kt#L834-L876). Fetch the measurements when a request runs. You can avoid creating a task for every sensor update when only the latest conditions matter.

---

<a id="p24"></a>

## 11. EMQX starts a pipeline

The sensor publishes at nine. You want a pipeline to collect the reading, send it to a model and return a decision. In the EMQX agent plugin the place to begin your inspection is the broker event that matches the pipeline.

![The pipeline instance and the model session have different lifetimes. Follow the session key across the boundary between them.](figures/A02.svg)

**Figure A02.** The pipeline instance and the model session have different lifetimes. Follow the session key across the boundary between them.

Source markers · [A](https://github.com/emqx/emqx/blob/39a22b149f30c9c106b372edc7663e8e2546c4ed/plugins/emqx_agent/src/emqx_agent_pipeline_mgr.erl#L43-L82)  [B](https://github.com/emqx/emqx/blob/39a22b149f30c9c106b372edc7663e8e2546c4ed/plugins/emqx_agent/src/emqx_agent_pipeline.erl#L244-L260)  [C](https://github.com/emqx/emqx/blob/39a22b149f30c9c106b372edc7663e8e2546c4ed/plugins/emqx_agent/src/emqx_agent_session.erl#L154-L174)  [D](https://github.com/emqx/emqx/blob/39a22b149f30c9c106b372edc7663e8e2546c4ed/plugins/emqx_agent/src/emqx_agent_session.erl#L715-L725)  [E](https://github.com/emqx/emqx/blob/39a22b149f30c9c106b372edc7663e8e2546c4ed/plugins/emqx_agent/src/emqx_agent_pipeline.erl#L495-L536)

The [broker hook](https://github.com/emqx/emqx/blob/39a22b149f30c9c106b372edc7663e8e2546c4ed/plugins/emqx_agent/src/emqx_agent_pipeline_mgr.erl#L43-L74) handles the `$evt/` namespace. Check how your installation supplies that event from the greenhouse traffic. Publishing the original sensor message to an ordinary application topic alone does not demonstrate a match.

The [model step](https://github.com/emqx/emqx/blob/39a22b149f30c9c106b372edc7663e8e2546c4ed/plugins/emqx_agent/src/emqx_agent_pipeline.erl#L244-L260) can send a request. The session can also receive an event. That distinction becomes visible when the second reading arrives.

---

<a id="p25"></a>

## When is an event enough to start a call?

You have asked for the morning assessment. The answer has arrived and the session is idle. Now the afternoon reading comes in. Can the agent keep it until the grower returns?

### Three points in the life of a session

**Before the first request.** The session has an [initial waiting state](https://github.com/emqx/emqx/blob/39a22b149f30c9c106b372edc7663e8e2546c4ed/plugins/emqx_agent/src/emqx_agent_session.erl#L618-L650). An event reaching the general event handler here goes into the pending list. Seeing no immediate model request in this experiment might lead you to expect quiet collection throughout the day.

**After the first answer.** Send the event to the established idle session. The [idle clause](https://github.com/emqx/emqx/blob/39a22b149f30c9c106b372edc7663e8e2546c4ed/plugins/emqx_agent/src/emqx_agent_session.erl#L715-L725) cancels the idle timer, appends the event to the messages and starts a model call. The same test now has a different result.

**During a call.** The general handler buffers events. When the current response is ready, the [completion path](https://github.com/emqx/emqx/blob/39a22b149f30c9c106b372edc7663e8e2546c4ed/plugins/emqx_agent/src/emqx_agent_session.erl#L543-L559) can add those events to the messages and call the model again. A new request has its own [first-in, first-out queue](https://github.com/emqx/emqx/blob/39a22b149f30c9c106b372edc7663e8e2546c4ed/plugins/emqx_agent/src/emqx_agent_session.erl#L726-L738). Do not count queued requests to estimate how many readings are pending.

Use the [session key](https://github.com/emqx/emqx/blob/39a22b149f30c9c106b372edc7663e8e2546c4ed/plugins/emqx_agent/src/emqx_agent_pipeline.erl#L309-L317) to verify that both of your test events reached the same session. A new pipeline instance can still address an existing session. Starting each test with a fresh one would hide the behaviour you were looking for.

### Check the payload before sending it

The [publish tool](https://github.com/emqx/emqx/blob/39a22b149f30c9c106b372edc7663e8e2546c4ed/plugins/emqx_agent/src/tools/emqx_agent_tool_publish.erl#L185-L201) combines a configured topic prefix with the supplied suffix. It checks the payload against the configured schema before handing the message to the broker.

Try a test schema that accepts only the command format required by the shade. Check a valid zero and an out-of-range value. Repeat with a valid value for the wrong side. A schema can check the value and still leave a perfectly formed east command on the west topic. Compare the returned topic with the measured sunlight and the subscriber’s record.

---

<a id="p26"></a>

## 12. Pine routes the observation

The operator would like the latest temperature to be available throughout the day. Only a change in conditions should interrupt the current discussion. With Pine, begin by deciding what each incoming event should update.

![Follow the branch to shared state first. Then return to the route and follow the optional branch to an agent session.](figures/A03.svg)

**Figure A03.** Follow the branch to shared state first. Then return to the route and follow the optional branch to an agent session.

Source markers · [A](https://github.com/pmndre/pine/blob/15af5a6cfa595b0e5f50ddcc2a03613e37ad068e/src/sources/mqtt.ts#L77-L120)  [B](https://github.com/pmndre/pine/blob/15af5a6cfa595b0e5f50ddcc2a03613e37ad068e/src/router.ts#L66-L78)  [C](https://github.com/pmndre/pine/blob/15af5a6cfa595b0e5f50ddcc2a03613e37ad068e/src/router.ts#L220-L231)  [D](https://github.com/pmndre/pine/blob/15af5a6cfa595b0e5f50ddcc2a03613e37ad068e/src/router.ts#L289-L305)  [E](https://github.com/pmndre/pine/blob/15af5a6cfa595b0e5f50ddcc2a03613e37ad068e/src/sources.ts#L608-L618)

The [MQTT source](https://github.com/pmndre/pine/blob/15af5a6cfa595b0e5f50ddcc2a03613e37ad068e/src/sources/mqtt.ts#L100-L120) tries to parse JSON and can pass on text. The [router](https://github.com/pmndre/pine/blob/15af5a6cfa595b0e5f50ddcc2a03613e37ad068e/src/router.ts#L214-L228) can update state without submitting agent work. A separate [agent route](https://github.com/pmndre/pine/blob/15af5a6cfa595b0e5f50ddcc2a03613e37ad068e/src/router.ts#L280-L306) can address a session.

Ask the grower to return after lunch. To discuss the latest temperature, the agent needs a way to read that state. Saving the value alone leaves the conversation unchanged.

---

<a id="p27"></a>

## Which of three readings will the agent see?

Set up a short test. On one topic, send an east-heavy reading, a west-heavy reading and then the cloudy example. Leave one second between publications. Start with a minimum interval of ten seconds and a fresh source.

### Before the route

The [interval check](https://github.com/pmndre/pine/blob/15af5a6cfa595b0e5f50ddcc2a03613e37ad068e/src/sources/mqtt.ts#L100-L111) keeps the time of the last accepted interval for each topic. Under those conditions, the first message can pass and the other two arrive too soon. Waiting another ten seconds will not bring back the cloudy message. The interval check has already returned from its callback.

If the grower expects the most recent condition at the end of a burst, examine the [router’s debounce and pacing options](https://github.com/pmndre/pine/blob/15af5a6cfa595b0e5f50ddcc2a03613e37ad068e/src/router.ts#L134-L179). A router can choose among the events it receives. It cannot recover an update that the source has discarded.

### During a conversation

Now let all three readings reach the router. Ask a question that keeps the selected session busy. Submit an agent event while the answer is streaming.

The route can select a session by name and request steering. Steering lets an active task take account of an event while the answer is still in progress. The [manager](https://github.com/pmndre/pine/blob/15af5a6cfa595b0e5f50ddcc2a03613e37ad068e/src/agents.ts#L1848-L1876) considers the active run and the reply destination. If steering is unavailable, inspect the [queue path](https://github.com/pmndre/pine/blob/15af5a6cfa595b0e5f50ddcc2a03613e37ad068e/src/agents.ts#L1986-L2000). Look for a new task as well as a change in the current answer. Either could explain what the operator sees.

### After the answer

Use the [event reference](https://github.com/pmndre/pine/blob/15af5a6cfa595b0e5f50ddcc2a03613e37ad068e/docs/references/events.md) and [task lookup](https://github.com/pmndre/pine/blob/15af5a6cfa595b0e5f50ddcc2a03613e37ad068e/src/agents.ts#L7202-L7215) to follow the work back to the source. Compare the last value on the broker with the last event the router received. This is often the quickest way to explain why an agent still thinks the sun is shining.

Pine’s [outbound handler](https://github.com/pmndre/pine/blob/15af5a6cfa595b0e5f50ddcc2a03613e37ad068e/src/sources/mqtt.ts#L123-L132) checks a concrete destination against the configured publish list. A successful send returns a short message. Keep the subscriber running to check which value was actually published.

---

<a id="p28"></a>

## 13. A channel into Claude Code

You already have a conversation open in Claude Code. Sometimes you want a reading to appear there immediately. At other times you want to collect the readings and look through them later.

![The channel plugin can push an admitted message to the host or save a message in its SQLite inbox for a later read.](figures/A04.svg)

**Figure A04.** The channel plugin can push an admitted message to the host or save a message in its SQLite inbox for a later read.

Source markers · [A](https://github.com/mattstein111/claude-code-mqtt/blob/4a602df6a36d91e08f796e7526cf0b8997fe6664/server.ts#L754-L782)  [B](https://github.com/mattstein111/claude-code-mqtt/blob/4a602df6a36d91e08f796e7526cf0b8997fe6664/inbox.ts#L163-L171)  [C](https://github.com/mattstein111/claude-code-mqtt/blob/4a602df6a36d91e08f796e7526cf0b8997fe6664/server.ts#L802-L809)  [D](https://github.com/mattstein111/claude-code-mqtt/blob/4a602df6a36d91e08f796e7526cf0b8997fe6664/server.ts#L811-L821)  [E](https://github.com/mattstein111/claude-code-mqtt/blob/4a602df6a36d91e08f796e7526cf0b8997fe6664/server.ts#L423-L438)

### Start with one watched topic

Watch the greenhouse sensor without admitting it for live delivery. Leave it unmuted. Send the morning reading and look for it with the [inbox tool](https://github.com/mattstein111/claude-code-mqtt/blob/4a602df6a36d91e08f796e7526cf0b8997fe6664/server.ts#L482-L504). You can retrieve it while working in the same session.

The plugin’s [notification call](https://github.com/mattstein111/claude-code-mqtt/blob/4a602df6a36d91e08f796e7526cf0b8997fe6664/server.ts#L811-L820) tells you how a live message crosses into Claude Code. The host decides when to process it.

---

<a id="p29"></a>

## Why did the message stay in the inbox?

Two readings arrived on the same connection. The first appeared in the conversation. You had to retrieve the second one yourself. Before looking for a broker problem, check how the plugin classified the message.

### Read the decisions in order

The plugin [examines the incoming message](https://github.com/mattstein111/claude-code-mqtt/blob/4a602df6a36d91e08f796e7526cf0b8997fe6664/server.ts#L754-L781) and looks for a correlation ID. The small [routing function](https://github.com/mattstein111/claude-code-mqtt/blob/4a602df6a36d91e08f796e7526cf0b8997fe6664/inbox.ts#L163-L171) is particularly useful here. Read its conditions from top to bottom.

1. A reply matching a pending request resolves that request first. A second notification would make the answer look like an unrelated new event.
2. The remaining messages can be dropped because they are muted or because they are neither admitted nor watched.
3. Backlog takes the catch-up path. Pull mode and watched-only traffic take the storage path.
4. An admitted live message can reach the push path. If the push fails, the plugin [tries to save the message](https://github.com/mattstein111/claude-code-mqtt/blob/4a602df6a36d91e08f796e7526cf0b8997fe6664/server.ts#L802-L821).

Check the [inbox limits](https://github.com/mattstein111/claude-code-mqtt/blob/4a602df6a36d91e08f796e7526cf0b8997fe6664/inbox.ts#L37-L85) before promising a complete shift history. A stored copy helps someone catch up. A collection system that records gaps answers a different question about what might be missing.

### Look at the bytes on the return trip

The grower says “Send 15 to the west shade.” The plugin’s [publish tool](https://github.com/mattstein111/claude-code-mqtt/blob/4a602df6a36d91e08f796e7526cf0b8997fe6664/server.ts#L423-L438) can wrap the message in a JSON envelope. That gives another participant a place to carry message metadata. The shade controller expects two characters.

Select raw publication for this test. Compare the two bytes with the subscriber’s payload. Check the outgoing topic separately. Admission and mute rules govern incoming messages. They do not specify which devices the caller may address.

### What if you already use MQTTMCP?

Its [Claude channel option](https://github.com/SNodeC/mqttsuite/blob/6498b7d4385903369e48fd8f10944dfbc81e8641/mqttmcp/lib/MqttMcp.cpp#L309-L323) requires stdio and authorized concrete topics. The [delivery branch](https://github.com/SNodeC/mqttsuite/blob/6498b7d4385903369e48fd8f10944dfbc81e8641/mqttmcp/lib/MqttMcp.cpp#L442-L451) updates the resource and inbox before checking whether a publication qualifies for notification. An incoming message with the retain flag set can therefore appear in the inbox without reaching the channel. Compare that with the plugin’s catch-up path.

---

<a id="p30"></a>

## 14. n8n passes items between nodes

You have an MQTT Trigger and an AI Agent in a workflow. You add an MQTT node for the result. Send one measurement. How many times will the last node publish?

![Follow one item to the agent. The dotted links identify where you decide what the next node receives.](figures/A05.svg)

**Figure A05.** Follow one item to the agent. The dotted links identify where you decide what the next node receives.

Source markers · [A](https://github.com/n8n-io/n8n/blob/3d66d927aa86da1c87abeccbf18a41f458c5c06b/packages/nodes-base/nodes/MQTT/MqttTrigger.node.ts#L96-L149)  [B](https://github.com/n8n-io/n8n/blob/3d66d927aa86da1c87abeccbf18a41f458c5c06b/packages/@n8n/nodes-langchain/nodes/agents/Agent/V3/AgentV3.node.ts#L134-L149)  [C](https://github.com/n8n-io/n8n/blob/3d66d927aa86da1c87abeccbf18a41f458c5c06b/packages/@n8n/nodes-langchain/nodes/agents/Agent/agents/ToolsAgent/V3/execute.ts#L122-L184)  [D](https://github.com/n8n-io/n8n/blob/3d66d927aa86da1c87abeccbf18a41f458c5c06b/packages/nodes-base/nodes/MQTT/Mqtt.node.ts#L133-L159)  [E](https://github.com/n8n-io/n8n/blob/3d66d927aa86da1c87abeccbf18a41f458c5c06b/packages/nodes-base/nodes/MQTT/MqttTrigger.node.ts#L113-L149)

The [trigger](https://github.com/n8n-io/n8n/blob/3d66d927aa86da1c87abeccbf18a41f458c5c06b/packages/nodes-base/nodes/MQTT/MqttTrigger.node.ts#L96-L149) emits workflow data. The [agent executor](https://github.com/n8n-io/n8n/blob/3d66d927aa86da1c87abeccbf18a41f458c5c06b/packages/@n8n/nodes-langchain/nodes/agents/Agent/agents/ToolsAgent/V3/execute.ts#L98-L121) receives items and can work in batches. The [MQTT output node](https://github.com/n8n-io/n8n/blob/3d66d927aa86da1c87abeccbf18a41f458c5c06b/packages/nodes-base/nodes/MQTT/Mqtt.node.ts#L138-L159) obtains a topic and message for each input item.

One agent result containing three fields can still be one item. To publish three messages, decide how to turn those fields into three items or give each destination its own action.

---

<a id="p31"></a>

## Inspect the items before the MQTT node

Open a test execution and look at the output of the agent. Imagine the result below. The field names belong to this example. You choose them when you configure the workflow.

```json
{
    "assessment": "The east roof is in full sun.",
    "east": 80,
    "west": 15
}
```

### Decide which values the agent supplies

Configure an [output parser](https://github.com/n8n-io/n8n/blob/3d66d927aa86da1c87abeccbf18a41f458c5c06b/packages/@n8n/nodes-langchain/nodes/agents/Agent/V3/AgentV3.node.ts#L89-L107) to describe the fields. Check each percentage before using it. In this example the workflow knows the destination of every field. The model only has to supply the assessment and two numbers.

| Field | Topic under `greenhouse/` | Message |
| --- | --- | --- |
| `assessment` | `assessment` | The east roof is in full sun. |
| `east` | `shade/east/set` | `80` |
| `west` | `shade/west/set` | `15` |

Inspect these items immediately before publication. Replace the two numbers with zeroes. If the last two rows disappear, check for a condition that treats zero as false.

The [output implementation](https://github.com/n8n-io/n8n/blob/3d66d927aa86da1c87abeccbf18a41f458c5c06b/packages/nodes-base/nodes/MQTT/Mqtt.node.ts#L138-L159) waits for the publish promises and returns the input items. Three items in the output tell you what the node processed. Compare them with three messages captured independently on the broker.

### Bring the grower into the workflow

An [agent with memory](https://docs.n8n.io/integrations/builtin/cluster-nodes/sub-nodes/n8n-nodes-langchain.memorypostgreschat.md) can use a session key. Choose how an incoming sensor event finds the same key as the grower’s chat. Test two users with the same sensor before relying on the result.

The [Chat Memory Manager](https://docs.n8n.io/integrations/builtin/cluster-nodes/sub-nodes/n8n-nodes-langchain.memorymanager/) supplies another way to insert messages. You select the role, content and memory. When two executions overlap, check which one writes first and when the chat reads the value. The MQTT Trigger has no direct knowledge of a busy conversation.

Use [execution history](https://docs.n8n.io/workflows/executions/all-executions/) to inspect each step. For a tool call that needs a person’s decision, n8n also documents [human review](https://docs.n8n.io/advanced-ai/human-in-the-loop-tools/). Check which calls actually pass through that review in your workflow.

---

<a id="p32"></a>

## 15. Home Assistant runs an automation

You have an automation for the greenhouse. You would like an AI task to suggest the two positions, while the automation keeps control of the devices it can address. Where can you inspect those suggestions?

![Follow the result back to the script. The response variable is the place to inspect the proposed values before the actions use them.](figures/A06.svg)

**Figure A06.** Follow the result back to the script. The response variable is the place to inspect the proposed values before the actions use them.

Source markers · [A](https://github.com/home-assistant/core/blob/18bdddac9029b112e22a9f85f629ac14ae57a10c/homeassistant/components/mqtt/trigger.py#L59-L126)  [B](https://github.com/home-assistant/core/blob/18bdddac9029b112e22a9f85f629ac14ae57a10c/homeassistant/components/ai_task/services.py#L48-L54)  [C](https://github.com/home-assistant/core/blob/18bdddac9029b112e22a9f85f629ac14ae57a10c/homeassistant/components/ai_task/entity.py#L62-L113)  [D](https://github.com/home-assistant/core/blob/18bdddac9029b112e22a9f85f629ac14ae57a10c/homeassistant/helpers/script.py#L1311-L1363)  [E](https://github.com/home-assistant/core/blob/18bdddac9029b112e22a9f85f629ac14ae57a10c/homeassistant/components/mqtt/services.py#L45-L59)

An [MQTT trigger](https://github.com/home-assistant/core/blob/18bdddac9029b112e22a9f85f629ac14ae57a10c/homeassistant/components/mqtt/trigger.py#L89-L125) supplies the incoming topic and payload. The [AI Task service](https://github.com/home-assistant/core/blob/18bdddac9029b112e22a9f85f629ac14ae57a10c/homeassistant/components/ai_task/services.py#L73-L94) accepts instructions and an optional structure. A [script action](https://github.com/home-assistant/core/blob/18bdddac9029b112e22a9f85f629ac14ae57a10c/homeassistant/helpers/script.py#L1311-L1363) can keep the result in a variable.

The remaining dotted links are decisions for the automation author. Choose the fields to read, the conditions that allow publication and the action that uses each field.

---

<a id="p33"></a>

## A second trigger arrives during the task

You are waiting for an assessment of the morning reading. A new message announces cloud cover. Should the first assessment still reach the shades?

### Choose the behaviour of the automation

Home Assistant offers four [automation modes](https://www.home-assistant.io/docs/automation/modes/). Try each one with a test action that takes long enough for the second reading to arrive. Leave the devices disconnected and record the results on the test broker.

| Mode | What to look for in this example |
| --- | --- |
| `single` | A running automation can prevent the cloudy reading from starting another run. |
| `restart` | When conditions allow a restart, the new run replaces the active one. A message already sent remains sent. |
| `queued` | Both accepted runs can execute in order. The first target may be old by the time it is published. |
| `parallel` | Both runs can proceed. Check whether the older result arrives last. |

The [script implementation](https://github.com/home-assistant/core/blob/18bdddac9029b112e22a9f85f629ac14ae57a10c/homeassistant/helpers/script.py#L1654-L1681) owns the run. The AI integration owns its model call. Test what a cancelled run leaves behind with your chosen integration. A change of automation mode cannot retract a publication already received by a device.

### Whose conversation is this?

The [AI Task entity](https://github.com/home-assistant/core/blob/18bdddac9029b112e22a9f85f629ac14ae57a10c/homeassistant/components/ai_task/task.py#L185-L201) gets a chat log for the task. The result can feed a fixed [MQTT action](https://github.com/home-assistant/core/blob/18bdddac9029b112e22a9f85f629ac14ae57a10c/homeassistant/components/mqtt/services.py#L74-L107). That is enough to complete this automation. The grower’s separate chat may still have no record of the reading.

If your requirement is to continue a dialogue, examine [conversation.process](https://www.home-assistant.io/actions/conversation.process/) and the way your conversation agent uses a conversation ID. That would be a different path from the AI Task shown here.

For a first acceptance check, open an [automation trace](https://www.home-assistant.io/docs/automation/troubleshooting/). Find the trigger payload, inspect the response variable and compare each rendered action with your subscriber’s messages. Look particularly closely at the order of the two runs.

---

<a id="p34"></a>

## 16. When does a reading start a model call?

The operator asks for a quiet hour. Keep the measurements available. Let the operator decide when to ask about them. Can you promise that the next accepted measurement will leave the model idle?

![Start at the left of each row. Find the operation that changes the state on the right. Then ask what has to happen before the model sees the reading.](figures/X01.svg)

**Figure X01.** Start at the left of each row. Find the operation that changes the state on the right. Then ask what has to happen before the model sees the reading.

Source markers · [A](https://github.com/SNodeC/AISuite/blob/dd9983fd359f9ebaa5e887d37e3a67cd746811f6/src/ai/openai/codex/frontend/Observations.cpp#L432-L446)  [B](https://github.com/SNodeC/AISuite/blob/dd9983fd359f9ebaa5e887d37e3a67cd746811f6/src/ai/openai/codex/frontend/Observations.cpp#L443-L449)  [C](https://github.com/emqx/emqx/blob/39a22b149f30c9c106b372edc7663e8e2546c4ed/plugins/emqx_agent/src/emqx_agent_session.erl#L715-L729)  [D](https://github.com/pmndre/pine/blob/15af5a6cfa595b0e5f50ddcc2a03613e37ad068e/src/router.ts#L214-L228)  [E](https://github.com/mattstein111/claude-code-mqtt/blob/4a602df6a36d91e08f796e7526cf0b8997fe6664/inbox.ts#L16-L28)

With AISuite you can insert a result into the selected idle thread. With Pine you can save state. With the Claude Code plugin you can keep a watched message in the inbox. The next question can use each of these values, provided the application retrieves any data still outside the conversation.

In an established idle EMQX session, sending an event can itself end the quiet hour.

---

<a id="p35"></a>

## The operator changes shifts

At noon Karin hands the greenhouse over to Sam. She has been discussing a faulty soil probe. Sam opens the same application and asks whether the last reading is reliable. Which parts of Karin’s work should Sam be able to recover?

### Find three identifiers

| Look for | What it identifies | A question to ask at handover |
| --- | --- | --- |
| Topic and broker | The message stream | Are both operators looking at the same greenhouse? |
| Task or execution ID | One piece of work | Can Sam inspect what happened to the noon reading? |
| Conversation or memory key | The history available to the assistant | Will Sam’s next question include Karin’s earlier discussion? |

The morning task in MonsterMQ has a unique ID even when it uses default memory. An EMQX pipeline instance can use a session that already exists. In n8n a stored execution can explain the noon publication without supplying any memory to the next chat.

### Try a handover with an unmistakable detail

During the first conversation, give the suspect probe a temporary name such as “north bench probe”. Leave that name out of the MQTT payload. Send one measurement and record its actual topic. Then switch operators using the handover procedure you intend to support.

Ask which probe needs checking. Inspect the input to the next request in your test environment. Find the earlier conversation item, the measurement and any intervening retrieval. The answer itself is weak evidence. A system could infer a sensible location or fetch it from a different store.

### Decide what should follow the person

If both operators share responsibility for the same crop, they may need a common log and separate private conversations. A time-range query against the collector on page 12 can serve both people without transferring their chats. If the discussion itself must continue, preserve the selected conversation and verify who may take control of it.

The [AISuite handover fixture](https://github.com/SNodeC/mqttsuite/blob/6498b7d4385903369e48fd8f10944dfbc81e8641/tests/mqttmcp_controllers.py#L215-L260) gives you an example of checking both continuity and what should stay out of the next request.

---

<a id="p36"></a>

## Four readings in a minute

Suppose an assessment takes 45 seconds. During that time the sensor publishes again at 10, 20 and 30 seconds. The sun disappears just before the last publication. At 45 seconds the operator wants to know whether the newest reading will be considered.

Start by writing down the four arrival times. For this example assume that receipt at the server is immediate and that the first turn starts at zero.

### Work through a queue on paper

If every reading waits its turn, each assessment takes exactly 45 seconds and no work overlaps, the schedule looks like this.

| Reading arrives | Work starts | Age at start | Work finishes |
| --- | --- | --- | --- |
| 0 s | 0 s | 0 s | 45 s |
| 10 s | 45 s | 35 s | 90 s |
| 20 s | 90 s | 70 s | 135 s |
| 30 s | 135 s | 105 s | 180 s |

Three minutes after the first publication the operator finally has the cloudy assessment. This is arithmetic under the stated assumptions. It is not a timing measurement of any project.

### Add a freshness check

Now discard a reading if it is more than 60 seconds old when work can begin. At 90 seconds the third reading is already 70 seconds old. Discarding it immediately brings the last reading into consideration at age 60. The AISuite submission check rejects ages greater than the limit. At exactly 60 seconds the value passes that check. One millisecond later it fails.

For AISuite, inspect the [actual age checks](https://github.com/SNodeC/AISuite/blob/dd9983fd359f9ebaa5e887d37e3a67cd746811f6/src/ai/openai/codex/frontend/Observations.cpp#L349-L365) and [submission path](https://github.com/SNodeC/AISuite/blob/dd9983fd359f9ebaa5e887d37e3a67cd746811f6/src/ai/openai/codex/frontend/Observations.cpp#L386-L441). The controller can hold one reading while others remain at the server. Measure both intervals before explaining a drop.

### Ask the grower what to preserve

A history of the change in sunlight needs all four samples. A current-position recommendation may need only the last one. You can record the stream separately and choose the observations that deserve an assessment. Count the samples, tasks and model calls separately when comparing the result.

---

<a id="p37"></a>

## The west shade is still open

Sam calls at the end of the shift. The grower saw an assessment recommending 80% closure in the west. The west side still looks fully open. Where would you start?

### Work back from the device

| Evidence you have | What to check next |
| --- | --- |
| A position report | Match the device, time and units to the requested absolute position. Check which command the report follows. |
| A copy at the test subscriber | Compare the topic and raw bytes. The device may have been offline or listening on another topic. |
| A broker acknowledgement | Check the subscriber’s connection and subscription. Delivery to this broker is only one leg of the journey. |
| A tool result | Inspect the chosen QoS and what the tool actually waited for. Check for an uncertain outcome. |
| An assessment in the chat | Locate a separate publish call for the west shade. Read its arguments and its result. |
| Only the input reading | Trace reception, eligibility, the selected session and the decision to start work. |

### Why a successful test can mislead you

In this study, the subscriber stands in for both shade controllers. Seeing `80` on the west topic is a successful observation at that subscriber. The test stops there. Without feedback from a real controller you cannot tell the grower that the shade moved.

At QoS 0 the publication has no MQTT protocol acknowledgement. For QoS 1 and 2, inspect which completion the [server reports](https://github.com/SNodeC/mqttsuite/blob/6498b7d4385903369e48fd8f10944dfbc81e8641/mqttmcp/lib/MqttMcp.cpp#L534-L596). A disconnect can leave the outcome unknown. Repeating an old target after the sun has moved can undo a newer decision. Check the latest desired position before deciding what to repeat.

### Keep the original question visible

If both targets reached the test subscriber, read the assessment again. Did it recommend 80% for the west while the west command contained `15`? A complete set of messages can still describe two different decisions. This is why the acceptance check on page 5 compares the contents as well as counting the messages.

---

<a id="p38"></a>

## 17. How the application paths earn points

Use the criteria below to decide which capabilities matter to your installation. Each row describes the behaviour that earns two points and the narrower behaviour that earns one. Award zero where the selected path establishes neither.

| Criterion | 2 points | 1 point |
| --- | --- | --- |
| Input | An adapter accepts ordinary MQTT on an existing broker. | The path requires a particular broker or event convention. |
| Start | A matched event directly dispatches a task or turn. | An extension notifies a host whose response is outside the reviewed code. |
| Thread | A host conversation is addressable or receives events directly. | A machine session, default memory or configured key gives partial continuity. |
| Later | It enters the chosen conversation through a separate idle operation. | A separate store or buffer can supply it later with additional retrieval. |
| Busy | The target session or automation has explicit busy handling. | A worker, trigger or buffer controls part of the overlap. |
| Split | An agent can make separate calls with distinct payloads. | The workflow author maps the result into separate actions or items. |
| Scope | A grant, prefix or fixed action bounds outgoing topics. | Only a general tool or connection restriction is established. |
| Proof | A broker acknowledgement is distinguishable from submission. | A tool outcome, local return or client callback is available. |
| Schema | A configurable payload schema runs at dispatch. | A structured result can be requested before mapping. |
| Trace | The platform exposes queryable task, event or run records. | Counters, local logs or lifecycle messages offer partial evidence. |

**Scope and Schema** answer different questions. The service might know exactly where the message may go and still accept `105` as a percentage. A fixed workflow action earns destination credit when its author fixes that topic.

**Later** asks specifically about adding information while the model remains idle. A state store or a memory node can support that job with further work. Busy buffering by itself earns no credit here.

**Proof** stops at the broker. All seven paths would need separate evidence to verify physical movement. Trace credit assumes that the relevant records are enabled and retained.

---

<a id="p39"></a>

## Which application covers the most steps?

The table gives every criterion on page 38 the same weight. The highest possible score is 20. The numbers describe available capabilities in the paths shown in the figures.

| Implementation | Input | Start | Thread | Later | Busy | Split | Scope | Proof | Schema | Trace | Total |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| MQTTMCP + AISuite | 2 | 2 | 2 | 2 | 2 | 2 | 2 | 2 | 0 | 1 | **17** |
| Pine | 2 | 2 | 2 | 1 | 2 | 2 | 2 | 1 | 0 | 2 | **16** |
| EMQX MQTT Agent | 1 | 2 | 1 | 0 | 2 | 2 | 2 | 1 | 2 | 1 | **14** |
| n8n | 2 | 2 | 1 | 1 | 1 | 1 | 2 | 1 | 1 | 2 | **14** |
| Home Assistant | 2 | 2 | 0 | 0 | 2 | 1 | 2 | 1 | 1 | 2 | **13** |
| MonsterMQ | 1 | 2 | 1 | 1 | 1 | 2 | 2 | 1 | 0 | 1 | **12** |
| Claude Code channel | 2 | 1 | 2 | 1 | 1 | 2 | 0 | 1 | 0 | 1 | **11** |

### Where the single point comes from

MQTTMCP with AISuite and Pine receive the same rating in seven columns. In the other three, follow the measurement from the MQTT client to the next conversation and back.

**Later.** AISuite can insert the named result into the idle thread. Pine’s state branch leaves a value to be retrieved. That gives the reference path one additional point.

**Proof.** MQTTMCP can report broker acknowledgement at a suitable QoS. Pine’s send handler reports a successful publication through its callback. The distinction adds a second point. If you limit the reference path to the study’s QoS 0, reduce its Proof rating by one. Under that restriction the two paths tie at 16.

**Trace.** Pine gives the operator task and event queries. The controller counters in the reference path help you find where work stopped. They leave you to reconstruct the complete exchange. Pine gains a point here.

### Two ways to score 14

EMQX can validate an outgoing payload at the publish tool. n8n can connect an output parser and let the workflow author inspect and map the fields. n8n also gives you execution history. Ask an operator to locate a rejected value in each design. The place to look differs even though the totals agree.

The electronic worksheet links each rating to its evidence. You can use those links to challenge an individual point before you change the weights.

---

<a id="p40"></a>

## What does your team spend time doing?

A conversation designer wants the grower to return to a particular discussion. An operations engineer wants to reconstruct yesterday’s run and check the messages before publication. Give the same ratings to both people and let them set their own priorities.

**Column order** · Input · Start · Thread · Later · Busy · Split · Scope · Proof · Schema · Trace

| Implementation | Conversation / 26 | Operations / 30 | Omit Thread and Later / 16 |
| --- | --- | --- | --- |
| Weights in column order | 1 1 3 3 2 1 1 0 0 1 | 1 1 0 0 2 1 2 2 3 3 | 1 1 0 0 1 1 1 1 1 1 |
| MQTTMCP + AISuite | **25** | 21 | **13** |
| Pine | 23 | 22 | **13** |
| EMQX MQTT Agent | 15 | **24** | **13** |
| n8n | 17 | 22 | 12 |
| Home Assistant | 13 | **24** | **13** |
| MonsterMQ | 16 | 16 | 10 |
| Claude Code channel | 17 | 12 | 8 |

### Read the totals within one column

For each column, multiply each rating by its weight and add the products. The maximum is twice the sum of the weights. A zero weight leaves the criterion out. These weights illustrate possible priorities.

**Conversation.** Place three times as much weight on Thread and Later as on Input. MQTTMCP with AISuite scores 25 of 26. Pine follows with 23. The ability to place a result in the grower’s conversation matters most here.

**Operations.** Give Schema and Trace three times the weight of Input. EMQX and Home Assistant share first place at 24 of 30. The former checks the payload in the publish tool. The latter lets the operator inspect an automation run and choose what happens during overlap.

**Leave out Thread and Later.** Four systems now share first place at 13 of 16. The reference path’s advantage depends on the conversation requirement. If nobody will return to a chat, start your selection with the operational constraints.

---

<a id="p41"></a>

## What if you only need an MQTT server?

The engineer responsible for the broker has a smaller job. The team already has a model and a way to start it. The engineer needs a server that makes the right messages available to the right readers.

**Column order** · Wait · Readers · Past · Topics · Receipt · Restart

| Implementation | Live reception / 18 | Investigation / 16 | Independent drains / 12 |
| --- | --- | --- | --- |
| Weights in column order | 3 2 0 2 2 0 | 0 1 3 1 1 2 | 1 4 0 0 1 0 |
| MQTTMCP | **16** | 7 | 8 |
| Schimmilab | 8 | **14** | 6 |
| mqtt5-mcp-server | 14 | 4 | **12** |
| mqtt-bridge | 4 | 9 | 5 |
| mcpMQTT | 9 | 3 | 2 |

### Choose the question before looking at the totals

**Live reception.** You want a pending call to collect the next message and a way to limit what the application can do. MQTTMCP earns 16 of 18. Its shared inbox costs two points under these weights. The separate latest value still lets another user inspect current conditions.

**Investigation.** You want to know whether the sensor was silent while the operator was at lunch. Schimmilab earns 14 of 16. A history without a record of collection gaps makes that question difficult to answer. A recent list can help for a short interval, provided enough entries remain.

**Independent drains.** Two applications each need to collect every matching reading while connected. The session buffers in mqtt5-mcp-server earn 12 of 12 for this profile. That score says nothing about restoring the buffers after a process exit. The profile gives Restart a weight of zero.

### A requirement can rule out a candidate

If the application must enforce separate read and write grants, inspect Topics first. Only MQTTMCP and mcpMQTT earn two points in that column. If you also require a queryable history across restarts, no single row earns two points on both tests. Decide where you will collect that history before selecting a server.

---

<a id="p42"></a>

## 18. What reaches the model?

The operator has a payload that displays correctly in the MQTT client. The conversation still shows an older value. You need to find out what crossed the provider interface. The MQTTMCP project includes a useful example of how to check this without asking a live model.

### Inspect the request

The [controller fixture](https://github.com/SNodeC/mqttsuite/blob/6498b7d4385903369e48fd8f10944dfbc81e8641/tests/mqttmcp_controllers.py#L281-L298) captures requests at a local endpoint. It runs the integrity case with [two provider interfaces](https://github.com/SNodeC/mqttsuite/blob/6498b7d4385903369e48fd8f10944dfbc81e8641/tests/mqttmcp_controllers.py#L512-L515). In the Responses case it looks for a named `function_call_output` associated with `mqtt_wait`. In the native Messages case it looks for a plain-text document describing external data.

The [comparison](https://github.com/SNodeC/mqttsuite/blob/6498b7d4385903369e48fd8f10944dfbc81e8641/tests/mqttmcp_controllers.py#L334-L354) extracts the documents and compares their order and content with the expected list. It also checks that the content has not appeared elsewhere in the input. This catches a surprisingly hard problem to see in a chat window. A single measurement could arrive twice in the request.

### Count the bytes in the document

Take the two bytes `00 FF` in hexadecimal. They cannot travel together as ordinary UTF-8 text. The [binary example](https://github.com/SNodeC/mqttsuite/blob/6498b7d4385903369e48fd8f10944dfbc81e8641/tests/mqttmcp_controllers.py#L170-L182) expects `AP8=` in the encoded representation and checks the independent latest value after consumption.

The [boundary cases](https://github.com/SNodeC/mqttsuite/blob/6498b7d4385903369e48fd8f10944dfbc81e8641/tests/mqttmcp_controllers.py#L363-L387) use binary, multibyte text and characters that require escaping. The examples distinguish an 8,192-byte document from one of 8,193 bytes. The first fits this controller path under the fixture settings. The second is dropped. A raw payload smaller than the limit can still exceed it once the observation includes its metadata and encoding.

### Know what this establishes

Those numbers concern the serialized observation in the tested Codex path. They tell you nothing about a broker’s maximum packet size or the number of tokens remaining in the conversation.

These are assertions in the inspected test source. This study did not execute the fixture or run a provider comparison. The fixture shows how to verify the input. It cannot tell you whether the resulting recommendation is appropriate for the crop.

---

<a id="p43"></a>

## How much weight can the ranking carry?

Imagine a colleague who has already installed Home Assistant. The greenhouse is one of twenty automations. Nobody needs to chat with the controller. Should that colleague replace the installation because another path scores four points more?

Probably not. First remove the two conversation criteria. The scores on page 40 now give both systems 13. Then examine what an installation change would cost. The score contains no allowance for that work.

### Where the comparison favours the reference

The study follows the three-output recipe linked on page 47. It asks for an existing broker, an operator’s conversation and an explicit choice about starting a turn. Thread and Later together account for four of twenty available points. That matches the reference design closely. Reporting the result without them makes that choice visible.

The study also has a worked reference configuration and a detailed request fixture for MQTTMCP. Some alternatives supply components that an integrator must connect. For those cases the figures distinguish the implementation from the proposed wiring. A site with an existing workflow may already have completed that work.

### Where the figures stop

The Claude Code channel figure stops at the host notification. The Home Assistant figure stops at the selected task implementation and the automation actions. The EMQX example follows the broker plugin. Results cannot be transferred automatically to a separately hosted offering with the same product family name.

Review the version and the selected path before interpreting a zero. To change one, identify the operation, show how the illustrated deployment reaches it and check the returned evidence. Document any additional component the new path requires.

### What remains to measure

No common live trial established latency, message loss, operating cost, model accuracy or recovery time. The comparison also leaves deployment hardening and physical control design to a site review. Two nearby scores give you good candidates for a trial. A difference of one point is one rubric decision, with no statistical confidence attached to it.

---

<a id="p44"></a>

## 19. What would you put in the greenhouse?

Begin with the person who will use the answer. Ask what that person expects to find after leaving the room for an hour.

**“I want to continue this conversation.”** Start with MQTTMCP and AISuite if you need to choose, for the same thread, between displaying a reading, recording it quietly and asking for an assessment. Compare Pine if you need to route many event sources and inspect what happened to their tasks.

**“I want yesterday’s readings.”** Start with Schimmilab. Check collection gaps and retention. If two live consumers need their own buffers, try mqtt5-mcp-server. A historical query and an independent drain solve different problems.

**“I want an automation I can inspect.”** Try Home Assistant or n8n when you already operate those systems. If you run the integration at the broker, compare the EMQX publish schema with MonsterMQ’s task and tool paths.

### A short acceptance run

Use an isolated test broker, a simulated publisher and an independent subscriber. Save the original messages with their arrival times. Keep real devices out of the test.

1. Publish the [morning reading](https://github.com/SNodeC/mqttsuite/blob/d4aab171db3cd2f494c07a3dc1fda5d276e6f59c/mqttmcp/docs/quickstart.md#L468-L476). Verify the selected topic, all five values and the identity of the reader.
2. Let the grower ask a question later. Check where the reading waited and count any earlier requests to the model.
3. Switch to automatic assessment. [Move the sunlight west](https://github.com/SNodeC/mqttsuite/blob/d4aab171db3cd2f494c07a3dc1fda5d276e6f59c/mqttmcp/docs/quickstart.md#L502-L522). Compare the explanation with the two commands.
4. First send the [cloudy example](https://github.com/SNodeC/mqttsuite/blob/d4aab171db3cd2f494c07a3dc1fda5d276e6f59c/mqttmcp/docs/quickstart.md#L524-L550) when idle. Repeat it while another request is active. Find out which reading survives. Look for both zeroes.
5. Interrupt the connection. Reconnect, then restart the process separately. Record what you can recover after each interruption.

### Return to the grower

At the end of the run you should be able to say which reading the application used, why it answered when it did and which commands the subscriber saw. If the grower asks whether the west shade has moved, point to a position report or say that you still need one.

---

<a id="p45"></a>

## 20. Where the other systems fit

The web review turned up several products that could belong in the same greenhouse. Including every one in a single table would make it hard to tell whether a score describes a broker, a tool interface, an automation or an entire deployment.

### Close alternatives for an installation trial

[HiveMQ Act](https://docs.hivemq.com/hivemq-platform/act/act-overview.html) is directly relevant. Its documentation describes [triggers](https://docs.hivemq.com/hivemq-platform/act/triggers.html), [human oversight](https://docs.hivemq.com/hivemq-platform/act/set-human-oversight.html) and [actions](https://docs.hivemq.com/hivemq-platform/act/actuate-stage.html). It deserves consideration if those are your procurement questions. The review did not establish a comparable public implementation trace for the complete path. A documentation-only figure would have a different evidentiary basis.

[ThingsBoard](https://thingsboard.io/docs/user-guide/integrations/mqtt/) documents MQTT integration, an [AI request node](https://thingsboard.io/docs/reference/rule-engine/nodes/external/ai-request/) and [MQTT output](https://thingsboard.io/docs/reference/rule-engine/nodes/external/mqtt/). It is a useful candidate when telemetry is already managed there. The study selected n8n to illustrate workflow mapping and Home Assistant to illustrate automation concurrency. It did not trace a third composed rule chain or assign it a score.

[Node-RED](https://cookbook.nodered.org/mqtt/connect-to-broker) offers another way to connect MQTT flows and keep [context](https://nodered.org/docs/user-guide/context). Which model node, memory and review operations would you deploy with it? Those choices materially affect the comparison. The selected n8n example fixes a particular agent implementation so you can examine that question in detail.

### Similar vocabulary, different work

The [EMQX MCP Bridge](https://docs.emqx.com/en/emqx/latest/develop/emqx-ai/mcp-bridge/overview.html) and the [EMQX agent plugin](https://docs.emqx.com/en/emqx/latest/extensions/plugin-catalog/6.3/emqx-agent.html) answer different integration questions. The figure on page 24 follows the plugin. [EMQX Cloud Agents](https://docs.emqx.com/en/cloud/latest/emqx_agents/emqx_agents_overview.html) has its own documented deployment and connectors. Count only the components your installation actually uses.

[AgentBus](https://github.com/jefflaplante/agentbus) uses MQTT for communication between agents. The greenhouse sensor supplies measurements without adopting an agent message contract. If your primary problem is coordinating several assistants, begin with that contract instead.

[Home Assistant’s MCP server](https://www.home-assistant.io/integrations/mcp_server/) exposes another way for an assistant to use the platform. Adding its capabilities to the AI Task automation would combine two different paths in one score.

---

<a id="p46"></a>

## Related research and protocol references

The same installation raises questions that the completeness tables deliberately leave open. These publications give you a starting point for investigating them.

### What happens over a growing season?

Toskov and Toskova describe [AgroNova](https://pmc.ncbi.nlm.nih.gov/articles/PMC13030659/), a greenhouse deployment with local rules, a server and language-model advice. Their field study puts a different question first. Which decisions should continue near the crop while other components supply context? A comparison of message paths alone cannot establish the value of a control policy over a season.

### What if there are many devices?

Yang and colleagues propose [IoT-MCP](https://arxiv.org/abs/2510.01260) and a benchmark of tasks involving IoT systems. Their approach is relevant if you want to measure how often a model actually completes the task. For the greenhouse, repeat each sunlight case and score the agreement between the explanation and both commands.

[Interacting with IoT Data Spaces Using LLMs and the Model Context Protocol](https://www.mdpi.com/1424-8220/26/4/1193) examines access to data through a shared representation. Consider that approach when operators need to combine measurements from several sites whose topic names and units differ.

Zhan and colleagues examine long-running coordination in [HearthNet](https://arxiv.org/abs/2604.09618). It is useful background when an assistant must continue operating across individual interactions and device failures. HearthNet and IoT-MCP are linked here as arXiv preprints.

### Which layer makes the promise?

Use the OASIS specifications for [MQTT 3.1.1](https://docs.oasis-open.org/mqtt/mqtt/v3.1.1/os/mqtt-v3.1.1-os.html) and [MQTT 5.0](https://docs.oasis-open.org/mqtt/mqtt/v5.0/os/mqtt-v5.0-os.html) to check delivery semantics, session behaviour and topic filters. Read the QoS rules in section 4.3 with the sending and receiving peers in mind.

For a Python client, compare an immediate publish result with [Paho’s publication completion interface](https://eclipse.dev/paho/files/paho.mqtt.python/html/client.html). Then inspect how much of that information the server returns to its caller.

The [MCP tools specification](https://modelcontextprotocol.io/specification/2025-11-25/server/tools) describes tool discovery and invocation. The host’s choice to add an external result to a particular conversation requires a separate implementation trace. That trace begins on page 16.

---

<a id="p47"></a>

## Source index · Servers and reference system

Open a revision to inspect the tree. The links alongside it take you to the relevant functions. The accompanying figure register gives the complete commit ID, file and line interval for every letter in a diagram.

### From the greenhouse to the broker

[MQTTSuite Quickstart · d4aab171db3c](https://github.com/SNodeC/mqttsuite/tree/d4aab171db3cd2f494c07a3dc1fda5d276e6f59c) · Read the [deployment and versions](https://github.com/SNodeC/mqttsuite/blob/d4aab171db3cd2f494c07a3dc1fda5d276e6f59c/mqttmcp/docs/quickstart.md#L35-L54), [workspace instructions](https://github.com/SNodeC/mqttsuite/blob/d4aab171db3cd2f494c07a3dc1fda5d276e6f59c/mqttmcp/docs/quickstart.md#L179-L221) and [terminal roles](https://github.com/SNodeC/mqttsuite/blob/d4aab171db3cd2f494c07a3dc1fda5d276e6f59c/mqttmcp/docs/quickstart.md#L225-L278). The guide identifies MQTTSuite v1.3.0, SNode.C v5.0.1, AISuite v2.0.0 and Codex v0.162.1 as the base versions. Use the linked revisions to identify the exact source.

[MQTTSuite implementation · 6498b7d43859](https://github.com/SNodeC/mqttsuite/tree/6498b7d4385903369e48fd8f10944dfbc81e8641) · **S00, F01, F06.** Start at [application setup](https://github.com/SNodeC/mqttsuite/blob/6498b7d4385903369e48fd8f10944dfbc81e8641/mqttmcp/mqttmcp.cpp#L83-L103). Follow [incoming messages](https://github.com/SNodeC/mqttsuite/blob/6498b7d4385903369e48fd8f10944dfbc81e8641/mqttmcp/lib/MqttMcp.cpp#L479-L514), [publication results](https://github.com/SNodeC/mqttsuite/blob/6498b7d4385903369e48fd8f10944dfbc81e8641/mqttmcp/lib/MqttMcp.cpp#L534-L596) and [session recovery](https://github.com/SNodeC/mqttsuite/blob/6498b7d4385903369e48fd8f10944dfbc81e8641/mqttmcp/lib/MqttMcp.cpp#L597-L634). For the controller tests, read the [provider checks](https://github.com/SNodeC/mqttsuite/blob/6498b7d4385903369e48fd8f10944dfbc81e8641/tests/mqttmcp_controllers.py#L334-L387).

### Four more server implementations

[mqtt5-mcp-server · eb4532aacbf0](https://github.com/nagarjunr/iot-mcp-servers/tree/eb4532aacbf0d42d05f6aad04038a997958fbd17) · **S01.** Compare [matching sessions](https://github.com/nagarjunr/iot-mcp-servers/blob/eb4532aacbf0d42d05f6aad04038a997958fbd17/mqtt/mqttmcpserver.py#L102-L111) with [message collection](https://github.com/nagarjunr/iot-mcp-servers/blob/eb4532aacbf0d42d05f6aad04038a997958fbd17/mqtt/mqttmcpserver.py#L300-L335). The session ID selects the buffer.

[mcpMQTT · 89511ce9df65](https://github.com/tspspi/mcpMQTT/tree/89511ce9df65dd35399e41e6bd90dfdab3435c16) · **S02.** Follow [query authorization](https://github.com/tspspi/mcpMQTT/blob/89511ce9df65dd35399e41e6bd90dfdab3435c16/mcpMQTT/app/mcp_server.py#L240-L264) into [the waiter and request](https://github.com/tspspi/mcpMQTT/blob/89511ce9df65dd35399e41e6bd90dfdab3435c16/mcpMQTT/app/mqtt_client.py#L235-L295). Look for the key used to resolve the reply.

[Schimmilab · 1b4d6a2f02c1](https://github.com/Schimmilab/mqtt-mcp-server/tree/1b4d6a2f02c1ee26a9c4dd006fea068d02cb1030) · **S03.** Compare the [collector](https://github.com/Schimmilab/mqtt-mcp-server/blob/1b4d6a2f02c1ee26a9c4dd006fea068d02cb1030/src/mqtt_mcp_server/collector.py#L96-L108) with [history and gap queries](https://github.com/Schimmilab/mqtt-mcp-server/blob/1b4d6a2f02c1ee26a9c4dd006fea068d02cb1030/src/mqtt_mcp_server/store.py#L197-L253). The SQLite file carries data across process restarts.

[mqtt-bridge · 9b18b0a3a053](https://github.com/rsbohn/mqtt-bridge/tree/9b18b0a3a05390c0f6c532bfa0625e78e0c5effe) · **S04.** Follow [saved subscriptions](https://github.com/rsbohn/mqtt-bridge/blob/9b18b0a3a05390c0f6c532bfa0625e78e0c5effe/src/mqtt_bridge/subscription_persistence.py#L50-L115) and the [recent list](https://github.com/rsbohn/mqtt-bridge/blob/9b18b0a3a05390c0f6c532bfa0625e78e0c5effe/src/mqtt_bridge/server.py#L747-L768) separately. Only one of these paths reads a file on startup.

### Selecting an existing conversation

[AISuite · dd9983fd359f](https://github.com/SNodeC/AISuite/tree/dd9983fd359f9ebaa5e887d37e3a67cd746811f6) · **F02–F05.** Start with [MQTT source preparation](https://github.com/SNodeC/AISuite/blob/dd9983fd359f9ebaa5e887d37e3a67cd746811f6/src/ai/openai/codex/frontend/MqttSource.cpp#L32-L70), then follow [thread selection](https://github.com/SNodeC/AISuite/blob/dd9983fd359f9ebaa5e887d37e3a67cd746811f6/src/ai/openai/codex/frontend/Observations.cpp#L217-L259) and [the decision to submit](https://github.com/SNodeC/AISuite/blob/dd9983fd359f9ebaa5e887d37e3a67cd746811f6/src/ai/openai/codex/frontend/Observations.cpp#L386-L450).

[Codex · 092d3acd6bec](https://github.com/openai/codex/tree/092d3acd6bec3e3a14bdc7e7a2810ab628ab759d) · Inspect [MCP tool dispatch](https://github.com/openai/codex/blob/092d3acd6bec3e3a14bdc7e7a2810ab628ab759d/codex-rs/app-server/src/request_processors/mcp_processor.rs#L682-L703), [idle insertion](https://github.com/openai/codex/blob/092d3acd6bec3e3a14bdc7e7a2810ab628ab759d/codex-rs/core/src/session/inject.rs#L74-L99) and [external output conversion](https://github.com/openai/codex/blob/092d3acd6bec3e3a14bdc7e7a2810ab628ab759d/codex-rs/app-server/src/request_processors/turn_processor.rs#L595-L615). Look for the operation that actually creates work for the model.

---

<a id="p48"></a>

## Source index · Other application paths

### Broker integrations

[MonsterMQ · dbdc0d41b440](https://github.com/vogler75/monster-mq/tree/dbdc0d41b44049418efa2d65d2b1f3a0e279c214) · **A01.** The [forwarder](https://github.com/vogler75/monster-mq/blob/dbdc0d41b44049418efa2d65d2b1f3a0e279c214/broker/src/main/kotlin/agents/AgentExecutor.kt#L1302-L1327) creates a task. Compare [the worker’s session choice](https://github.com/vogler75/monster-mq/blob/dbdc0d41b44049418efa2d65d2b1f3a0e279c214/broker/src/main/kotlin/agents/AgentExecutor.kt#L1744-L1763), [response fan-out](https://github.com/vogler75/monster-mq/blob/dbdc0d41b44049418efa2d65d2b1f3a0e279c214/broker/src/main/kotlin/agents/AgentExecutor.kt#L1867-L1883) and [the agent tool](https://github.com/vogler75/monster-mq/blob/dbdc0d41b44049418efa2d65d2b1f3a0e279c214/broker/src/main/kotlin/agents/AgentTools.kt#L83-L101). Which operation can give the shades different values?

[EMQX · 39a22b149f30](https://github.com/emqx/emqx/tree/39a22b149f30c9c106b372edc7663e8e2546c4ed) · **A02.** Follow the [event hook](https://github.com/emqx/emqx/blob/39a22b149f30c9c106b372edc7663e8e2546c4ed/plugins/emqx_agent/src/emqx_agent_pipeline_mgr.erl#L43-L74) to the [pipeline request](https://github.com/emqx/emqx/blob/39a22b149f30c9c106b372edc7663e8e2546c4ed/plugins/emqx_agent/src/emqx_agent_pipeline.erl#L279-L300). Compare the [idle and busy clauses](https://github.com/emqx/emqx/blob/39a22b149f30c9c106b372edc7663e8e2546c4ed/plugins/emqx_agent/src/emqx_agent_session.erl#L715-L738) and the [publish tool](https://github.com/emqx/emqx/blob/39a22b149f30c9c106b372edc7663e8e2546c4ed/plugins/emqx_agent/src/tools/emqx_agent_tool_publish.erl#L185-L201).

### Event routing and channels

[Pine · 15af5a6cfa59](https://github.com/pmndre/pine/tree/15af5a6cfa595b0e5f50ddcc2a03613e37ad068e) · **A03.** Read the [MQTT adapter](https://github.com/pmndre/pine/blob/15af5a6cfa595b0e5f50ddcc2a03613e37ad068e/src/sources/mqtt.ts#L100-L132), the [state branch](https://github.com/pmndre/pine/blob/15af5a6cfa595b0e5f50ddcc2a03613e37ad068e/src/router.ts#L214-L228) and the [agent branch](https://github.com/pmndre/pine/blob/15af5a6cfa595b0e5f50ddcc2a03613e37ad068e/src/router.ts#L280-L306). The [manager](https://github.com/pmndre/pine/blob/15af5a6cfa595b0e5f50ddcc2a03613e37ad068e/src/agents.ts#L1848-L1876) decides whether a running task can accept the event.

[Claude Code MQTT channel · 4a602df6a36d](https://github.com/mattstein111/claude-code-mqtt/tree/4a602df6a36d91e08f796e7526cf0b8997fe6664) · **A04.** Start with the [routing function](https://github.com/mattstein111/claude-code-mqtt/blob/4a602df6a36d91e08f796e7526cf0b8997fe6664/inbox.ts#L163-L171). Find the [notification fallback](https://github.com/mattstein111/claude-code-mqtt/blob/4a602df6a36d91e08f796e7526cf0b8997fe6664/server.ts#L802-L821) and compare [raw and wrapped publication](https://github.com/mattstein111/claude-code-mqtt/blob/4a602df6a36d91e08f796e7526cf0b8997fe6664/server.ts#L423-L438).

### Workflow and automation components

[n8n · 3d66d927aa86](https://github.com/n8n-io/n8n/tree/3d66d927aa86da1c87abeccbf18a41f458c5c06b) · **A05.** Compare [trigger output](https://github.com/n8n-io/n8n/blob/3d66d927aa86da1c87abeccbf18a41f458c5c06b/packages/nodes-base/nodes/MQTT/MqttTrigger.node.ts#L96-L149), [agent execution](https://github.com/n8n-io/n8n/blob/3d66d927aa86da1c87abeccbf18a41f458c5c06b/packages/@n8n/nodes-langchain/nodes/agents/Agent/agents/ToolsAgent/V3/execute.ts#L98-L121) and [per-item publication](https://github.com/n8n-io/n8n/blob/3d66d927aa86da1c87abeccbf18a41f458c5c06b/packages/nodes-base/nodes/MQTT/Mqtt.node.ts#L138-L159). The workflow author chooses the mapping between them.

[Home Assistant Core · 18bdddac9029](https://github.com/home-assistant/core/tree/18bdddac9029b112e22a9f85f629ac14ae57a10c) · **A06.** Follow the [MQTT trigger](https://github.com/home-assistant/core/blob/18bdddac9029b112e22a9f85f629ac14ae57a10c/homeassistant/components/mqtt/trigger.py#L89-L125), [AI Task](https://github.com/home-assistant/core/blob/18bdddac9029b112e22a9f85f629ac14ae57a10c/homeassistant/components/ai_task/task.py#L185-L201), [script result](https://github.com/home-assistant/core/blob/18bdddac9029b112e22a9f85f629ac14ae57a10c/homeassistant/helpers/script.py#L1311-L1363) and [MQTT action](https://github.com/home-assistant/core/blob/18bdddac9029b112e22a9f85f629ac14ae57a10c/homeassistant/components/mqtt/services.py#L74-L107). Check the automation mode separately.

### Reproduce a rating

Open the electronic worksheet and select Pine’s Later score. Follow the first link to the state operation. Find the separate branch that submits work to a session. Compare that with the idle insertion on page 47. Now set the weight for Later to zero and keep every other weight at one. Both leading paths score 15.

For a separate calculation, join `scores.csv` and `weights.csv` by group and criterion. Multiply each rating by the weight for your chosen profile. Sum the products for each project and compare the totals with `rankings.csv`. Use `figure-sources.csv` to trace a diagram back to the same revision.
