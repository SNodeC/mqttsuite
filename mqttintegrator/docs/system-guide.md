# MQTTIntegrator — System Guide

*Follow a transformation through the shared mapper*

Copyright © 2026 Volker Christian · [me@vchrist.at](mailto:me@vchrist.at)

The same mapping language works inside a broker and in a standalone subscriber. Follow ownership from the definition file to a new publication and back through the management interface.

![Transformation responsibilities](figures/system-guide.svg)

## 1. Build a subscription set

The mapping reader loads the configuration and the mapper walks nested topic levels to derive subscription filters. The standalone application uses the connection settings in that document for MQTT CONNECT. The named network instance supplies the actual peer address. A new accepted session subscribes to the current set. A resumed session can already have broker coverage.

A concrete topic reaches the mapper after broker routing. The second match is local. It chooses the rule that describes the payload. Shared prefix, wildcard and terminal nodes determine where traversal stops. A bare terminal hash can cover a parent with zero remaining levels. A rule for several outputs belongs at the selected subscription.

![From vendor keys to a stable topic](figures/translation.svg)

Suppose Mara adds a second display. It subscribes to the same normalised topic and needs no copy of the manufacturer rule. A second standalone translator matching the same device, by contrast, can emit another copy. Select a single mapping owner for each route. If the broker performs the mapping internally, the separate MQTTIntegrator connection is unnecessary.

## 2. Turn one publication into several

The mapper looks up the static input or builds an expression context. JSON parsing precedes access to object properties. A template can use topic and message data for both destination and payload. The mapper checks suppressions against the rendered value and constructs outgoing publications with their own delivery policy.

A negative delay takes the immediate path. Nonnegative delays create scheduled work, including zero delay. The standalone client passes these results to its delayed queue and sends immediate publications on its MQTT connection. A delayed publication in memory is not a durable job. A broker-side rule goes through the broker’s publication path.

A syntax error can reject a file. A missing property may only surface when a particular input reaches a rule. Observe both startup and the per-message log. An error in one transformation does not retract the original publication already routed to other subscribers.

## 3. Replace active rules

The editor uses the mapping administration router. A draft has its own identity and revision. Deployment checks the active revision when supplied, applies the selected document and returns reload and persistence information. A change that affects connection parameters can require reconnecting. Otherwise the application can update subscriptions on its existing clients.

The HTTP acknowledgement and a broker SUBACK are distinct observations. A control-plane success does not tell you which test payload reached the destination. Keep the input generator stopped until the intended subscription is ready.

Review [MqttMapper](../../lib/MqttMapper.cpp), [the router](../../lib/MappingAdminRouter.cpp), [the reader](../../lib/JsonMappingReader.cpp) and [the MQTT client](../lib/Mqtt.cpp) together. The broker shares transformation semantics while each application retains its own delivery lifecycle.

![Two editors share a named draft](figures/revision.svg)

Accepting the first edit protects it from accidental replacement. The second editor should read the changed draft, compare the affected paths and construct a patch against that revision. Substituting a fresh revision blindly can overwrite an intentional change. A missing precondition yields HTTP 428. Deployment is a separate operation.
