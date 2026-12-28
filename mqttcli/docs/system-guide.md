# MQTTCLI — System Guide

*Follow a client from configuration to disconnect*

Copyright © 2026 Volker Christian · [me@vchrist.at](mailto:me@vchrist.at)

The client chooses its work at connection time. Trace a publish-only process beside a subscriber to see why one normally exits and the other stays open.

![One connection lifecycle](figures/system-guide.svg)

## 1. From options to a connection

The application registers supported transports. Named instances share the option structure but have separate configuration and connection state. A disabled instance creates no active client. Selecting a transport determines the path to the common MQTT handler.

A native socket carries MQTT directly. An HTTP client builds an upgrade request with the configured target and `Sec-WebSocket-Protocol: mqtt`. A successful upgrade connects the subprotocol to MQTT. TLS precedes the corresponding application protocol. Failure before that point prevents CONNECT from being accepted.

Read [the client entry point](../mqttcli.cpp) together with [configuration sections](../lib/ConfigSections.cpp). The action fields are strings. The client does not infer a temperature type or convert units.

![Upgrade before MQTT starts](figures/upgrade.svg)

The two server roles belong to the same broker in the dashboard example. An HTTP redirect or a normal page response leaves the client without the upgraded channel. A successful upgrade followed by CONNACK refusal calls for a check of the MQTT identity and broker policy. Changing the WebSocket target cannot repair that refusal.

## 2. After connection acceptance

The MQTT client sends CONNECT with its identity, clean-session policy, keepalive, Will and optional credentials. A rejected CONNACK leads to disconnect. On acceptance the handler converts the subscription list into topic and QoS pairs. It splits a composite topic at the last double hash and parses the suffix. An invalid override can yield a malformed-topic diagnostic.

When both operations are configured, the client can send a subscription and a publication from the same acceptance handler. It does not wait there for a separate subscription grant. For an independent end-to-end assertion, wait for SUBACK on a different client first.

A publication at level 0 needs no PUBACK. With no subscription the client requests disconnect. At levels 1 and 2, the publish-only handler disconnects on PUBACK or PUBCOMP respectively. An active subscriber keeps the connection. Socket reconnect can start this sequence again.

![Two acknowledgements for two deliveries](figures/acknowledgements.svg)

This is one possible ordering. The broker can forward the publication before the publisher sees its acknowledgement. Each connection owns its own packet identifiers. A level 2 sender instead exchanges PUBLISH, PUBREC, PUBREL and PUBCOMP with its peer. The receiving connection still uses the level negotiated for that delivery. The observer’s application may need an additional acknowledgement on a separate topic.

## 3. What reaches the terminal

The receive handler builds a header containing topic, QoS, retain and duplicate flags. It attempts to parse JSON and pretty-prints a successful parse. Otherwise it wraps the text into log lines. The displayed bytes need not equal the original payload. Logs are observations of a transfer, not a lossless transport.

Compare an observer and a broker-side capture with a payload containing escaped newlines. JSON formatting can change spacing without changing values. To investigate a duplicate, compare connection identities, reconnect times and the sender’s own event ID. The MQTT duplicate flag concerns a packet exchange.

Use [Mqtt.cpp](../lib/Mqtt.cpp) to follow CONNACK, SUBACK, PUBLISH and the two completion handlers. Keep the decoding path and presentation code separate when interpreting test results.
