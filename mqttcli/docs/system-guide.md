# MQTTCLI — System Guide

*Follow a client from configuration to disconnect*

Copyright © 2026 Volker Christian · [me@vchrist.at](mailto:me@vchrist.at)

MQTTCLI uses the same connection machinery for publishing and subscribing. A publisher can return to the shell after its exchange completes. A subscriber needs the connection for subsequent deliveries. Run the broker and display in [Quickstart chapter 1](quickstart.md#1-put-the-observer-in-place) and send the [machine report](quickstart.md#2-send-the-machine-report) to observe both lifetimes.

![One connection lifecycle](figures/system-guide.svg)

## 1. From options to a connection

The application registers supported transports as named instances. They share option definitions and maintain independent configuration and connection state. A disabled instance creates no active client.

For native MQTT, [SocketContextFactory](../SocketContextFactory.cpp) attaches a handler directly to the stream. The HTTP client first requests an upgrade at the configured target with `Sec-WebSocket-Protocol: mqtt`. After negotiation, [SubProtocolFactory](../websocket/SubProtocolFactory.cpp) supplies the equivalent MQTT handler over WebSocket. When configured, TLS precedes the application protocol. Failure at this stage prevents MQTT connection acceptance.

In [the client entry point](../mqttcli.cpp) and the [configuration sections](../lib/ConfigSections.cpp), action data consists of strings. The client assigns no physical type to a reading and performs no unit conversion.

![Upgrade before MQTT starts](figures/upgrade.svg)

The dashboard broker supplies both server roles. A redirect or ordinary HTTP response leaves the client without an upgraded channel. After an upgrade the MQTT connection acknowledgement, CONNACK, reports acceptance or refusal. On refusal inspect MQTT identity and broker policy. Changing the HTTP target cannot resolve an MQTT rejection.

## 2. After connection acceptance

Each factory supplies a handler for a connection using its selected settings. CONNECT carries the identity, clean-session policy, keepalive and optional credentials. A Will specifies what the broker should publish on unexpected loss. Refusal closes the connection before any requested action starts.

On acceptance `Mqtt::onConnack` splits topic arguments at the final double hash. Only `##0`, `##1` and `##2` are valid suffixes. A malformed suffix such as `##1x` or a wildcard publication destination fails. The client submits all filters in one request. The framework validates syntax. Local rejection skips publication and disconnects without waiting for a grant.

When both actions are configured the handler also submits the publication before waiting for subscription acknowledgement (SUBACK). For independent evidence use two clients and wait for the reader’s SUBACK first.

The framework tracks submissions that remain pending. Others complete immediately or fail. At quality of service (QoS) 0 an accepted publication needs no acknowledgement. Levels 1 and 2 finish on PUBACK and PUBCOMP respectively. SUBACK has one result per filter. A refusal of 128 makes the request unsuccessful. Any granted filter keeps the client listening even if another failed.

![Two acknowledgements for two deliveries](figures/acknowledgements.svg)

The broker can forward a message before acknowledging the publisher. Packet identifiers belong to the separate connections. A level 2 sender exchanges PUBLISH, PUBREC, PUBREL and PUBCOMP with its peer. The receiving connection has its own negotiated level. To establish application processing you may need a separate acknowledgement topic.

After submission and each final acknowledgement, `finishIfReady` checks outstanding work. Either acknowledgement can arrive first. The other exchange keeps the connection open. Once no exchange or granted subscription remains, the handler sends DISCONNECT.

Enabled instances begin in an unfinished set. Successful completion removes the instance name. Failure before MQTT, local rejection, missing acknowledgement at disconnect or a refused grant leaves work unfinished. Normal event-loop exit with unfinished instances returns 1. Configuration errors and signals can produce other nonzero results. Retry or reconnect can start further attempts. See the [bounded probe](operator-guide.md#2-bound-a-scheduled-probe).

With the isolated reader running, insert `sub --topic workshop/measurements` immediately before `pub` in the Quickstart publisher. This client can receive its own message and stays connected after PUBACK. Stop it with Ctrl+C and keep the independent reader for chapter 3.

## 3. What reaches the terminal

Compare the compact machine report with its display. The header includes topic, QoS, retain and duplicate flags. MQTTCLI tries JSON parsing and formats successful results with two-space indentation. It wraps plain text to terminal width. An out-of-range JSON number appears as original text and the client can receive another message. The log frame can add lines.

Publish once with `--message '{"load":82}'` and again with `--message '"{\"load\":82}"'`. Inside the first log border, braces enclose an object with a numeric property.

```text
{
  "load": 82
}
```

The second value is a string. Its escaped quotation marks enclose text, so a consumer cannot access a numeric `load` property directly.

```text
"{\"load\":82}"
```

Compare a broker-side capture with an observer for a message containing escaped newlines. JSON formatting can change spacing while preserving values. For suspected duplicates check client identities, reconnect times and the sender’s event ID. The duplicate flag describes a packet exchange.

In [Mqtt.cpp](../lib/Mqtt.cpp) follow CONNACK, SUBACK, PUBLISH and both completion handlers separately from the presentation code.
