# MQTTCLI — System Guide

*Follow a client from configuration to disconnect*

[Guide collection](README.md) · [Install MQTTCLI](../README.md#installation) · [Examples](examples/) · [Next · Quickstart](quickstart.md)

Copyright © 2026 Volker Christian · [me@vchrist.at](mailto:me@vchrist.at)

Start the private broker and display in [Quickstart chapter 1](quickstart.md#1-put-the-observer-in-place). Then send the [morning report](quickstart.md#2-send-the-morning-report). The publisher returns to the shell. The reader stays connected. Both ran the same executable and both exchanged MQTT packets with the same broker. Which decision lets one finish while the other waits?

Follow the publisher and the reader through the same connection steps below. They part company after the broker accepts the session.

**Predict before you start.** At which step can a successful TCP connection still fail to deliver a message?

## 1. From options to a connection

The application registers supported transports. Named instances share the option structure but have separate configuration and connection state. A disabled instance creates no active client. Selecting a transport determines the path to the common MQTT handler.

For a native connection [SocketContextFactory](../SocketContextFactory.cpp) attaches the MQTT handler directly to the stream. An HTTP client builds an upgrade request with the configured target and `Sec-WebSocket-Protocol: mqtt`. A successful upgrade lets [SubProtocolFactory](../websocket/SubProtocolFactory.cpp) attach the same kind of handler to the WebSocket subprotocol. TLS precedes the corresponding application protocol. Failure before that point prevents CONNECT from being accepted.

Read [the client entry point](../mqttcli.cpp) together with [configuration sections](../lib/ConfigSections.cpp). The action fields are strings. The client does not infer a temperature type or convert units.

![Upgrade before MQTT starts](figures/upgrade.svg)

The two server roles belong to the same broker in the dashboard example. An HTTP redirect or a normal page response leaves the client without the upgraded channel. After an upgrade, the MQTT peer accepts or rejects the connection in an acknowledgement called CONNACK. A successful upgrade followed by CONNACK refusal calls for a check of the MQTT identity and broker policy. Changing the WebSocket target cannot repair that refusal.

## 2. After connection acceptance

The factories read the selected configuration and supply one handler per connection. It sends CONNECT with its identity, clean-session policy, keepalive and optional credentials. A client can also leave a Will, a message the broker sends on an unexpected departure. A refused CONNACK closes the connection without starting the requested actions.

On acceptance `Mqtt::onConnack` splits each composite topic at the last double hash. If present, the suffix must be exactly `##0`, `##1` or `##2`. A value such as `##1x` fails. A wildcard publication target also fails. The client submits the complete filter list in one request. The framework checks the filter syntax. If it refuses that submission locally, the handler skips publication and disconnects without waiting for a grant that can never arrive.

A single MQTTCLI process can also subscribe and publish as soon as the broker accepts it. The client sends both requests from the same handler without waiting for the subscription acknowledgement. To check delivery independently, use two terminals. Wait for SUBACK in the reader before you run the publisher.

A local submission can complete immediately, remain pending or fail. The framework owns the outstanding exchanges. At level 0 an accepted publication needs no acknowledgement. Levels 1 and 2 finish on PUBACK and PUBCOMP respectively. SUBACK supplies one grant or refusal per filter. A refusal of 128 leaves that request unsuccessful. A valid grant keeps the reader listening even if another filter failed.

![Two acknowledgements for two deliveries](figures/acknowledgements.svg)

This is one possible ordering. The broker can forward the publication before the publisher sees its acknowledgement. Each connection owns its own packet identifiers. A level 2 sender instead exchanges PUBLISH, PUBREC, PUBREL and PUBCOMP with its peer. The receiving connection still uses the level negotiated for that delivery. The observer’s application may need an additional acknowledgement on a separate topic.

`finishIfReady` checks pending transactions after submission and after each final acknowledgement. Imagine the publication completes before SUBACK. The outstanding subscription still prevents disconnect. Reverse the order and the handler still waits for the publication. With no remaining exchange and no granted subscription it sends DISCONNECT.

Each enabled instance starts as unfinished. A successfully completed set of actions removes its name from that set. A connection failure before MQTT starts, a local refusal, a missing acknowledgement on disconnect or a refused grant leaves work unfinished. If the event loop returns normally with unfinished instances, the command returns 1. Configuration errors and signals can have other nonzero results. Retry or reconnect can start another attempt. The [bounded probe](operator-guide.md#2-bound-a-scheduled-probe) turns those outcomes into an operator decision.

Test this prediction in two terminals on the isolated broker. In the first, open the Quickstart reader. In the second, combine its `sub` section with the publisher by placing `sub --topic greenhouse/measurements` immediately before `pub`. The combined client can see its own report, yet it must remain connected for new ones even after the publication acknowledgement. Stop it with Ctrl+C. Leave the first reader running for chapter 3.

## 3. What reaches the terminal

Compare the five fields of the morning report with the single line the publisher passed to MQTTCLI. The receiver writes a header with the topic, QoS, retain and duplicate flags. It then tries to parse the payload as JSON. It renders parsed values with two spaces of indentation and wraps ordinary text to fit the terminal. If a number exceeds the JSON parser’s range, the reader displays the original text and can receive the next message. The surrounding log frame can add more lines.

For a small test, repeat the Quickstart publication once with `--message '{"humidity":82}'` and once with `--message '"{\"humidity\":82}"'`. Ignore the log border and compare the payloads. The first is an object. Its key and numeric value appear inside braces.

```text
{
  "humidity": 82
}
```

The second is a string containing JSON text. The escaped quotation marks show why a consumer looking for the numeric `humidity` property cannot find it.

```text
"{\"humidity\":82}"
```

Compare an observer and a broker-side capture with a payload containing escaped newlines. JSON formatting can change spacing without changing values. To investigate a duplicate, compare connection identities, reconnect times and the sender’s own event ID. The MQTT duplicate flag concerns a packet exchange.

Use [Mqtt.cpp](../lib/Mqtt.cpp) to follow CONNACK, SUBACK, PUBLISH and the two completion handlers. Keep the decoding path and presentation code separate when interpreting test results.
