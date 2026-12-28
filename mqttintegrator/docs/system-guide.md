# MQTTIntegrator — System Guide

*Follow a transformation through the shared mapper*

Copyright © 2026 Volker Christian · [me@vchrist.at](mailto:me@vchrist.at)

The roof sensor sends a perfectly valid report. A subscriber on `vendor/roof` sees it, yet Mara’s display on `greenhouse/measurements` stays blank. To understand where a report can stop, follow the same input through two decisions. First the broker decides who receives it. Then the mapper decides what to make of it.

Open [the greenhouse mapping](examples/greenhouse.json) beside [the sensor report](examples/roof.json). The same mapping language works in the standalone MQTTIntegrator client and inside MQTTBroker. The difference is where the new publication begins.

![Transformation responsibilities](figures/system-guide.svg)

## 1. Build a subscription set

Follow the two `topic_level` entries in the file, first `vendor` and then `roof`. The mapping reader loads the configuration and the mapper follows these nested names to derive the filter `vendor/roof`. That is how the standalone client knows what to ask the broker for.

The connection settings in the document supply the MQTT CONNECT options. The selected network instance supplies the broker address. After the broker accepts a new session the client requests its filters. A resumed session may already have those subscriptions.

A concrete topic reaches the mapper after broker routing. The second match is local. It chooses the rule that describes the payload. Shared prefix, wildcard and terminal nodes determine where traversal stops. A bare terminal hash can cover a parent with zero remaining levels. A rule for several outputs belongs at the selected subscription.

![From vendor keys to a stable topic](figures/translation.svg)

Suppose Mara adds a second display. It subscribes to the same normalised topic and needs no copy of the manufacturer rule. A second standalone translator matching the same device, by contrast, can emit another copy. Select a single mapping owner for each route. If the broker performs the mapping internally, the separate MQTTIntegrator connection is unnecessary.

## 2. Turn one publication into several

Open [alerts.json](examples/alerts.json) and look at the two templates for one room. When the sensor reports 79% humidity, the display still needs a summary. The alarm has nothing to say. At 80% both recipients should hear from the same sensor report.

The [mapper](../../lib/MqttMapper.cpp) can look up a fixed input or evaluate a template. For a JSON rule it parses the payload before the template can read individual values. It can use the topic and message to form both the output name and the payload. Once it has rendered a result, it tests that value against the suppression list. Suppressing the alarm leaves the summary intact.

The [MQTT client](../lib/Mqtt.cpp) can publish a result straight away or keep it in memory until its delay expires. A negative delay selects immediate delivery. Zero still schedules the work, so it can run after an immediate publication from the same report. Stopping the process can lose a pending result.

The [mapping reader](../../lib/JsonMappingReader.cpp) can reject a file with a syntax error before the sensor comes online. It cannot tell you whether tomorrow’s report will contain the field a template expects. Check the translator log as you send the first sample. A subscriber to the original topic can receive it even if the transformation fails.

To trace a change from the editor, start at the [administration router](../../lib/MappingAdminRouter.cpp). The next chapter follows that path.

## 3. Replace active rules

Where does a change live between typing it and seeing a different message? In the [mapping editor](../ui/README.md#change-one-output), **Save changes** updates the browser’s copy. **Upload to server** sends a patch for the default draft, asks the administration router to validate the mapping and then requests deployment. Reloading the browser before upload can lose a local edit.

The [operator exercise](operator-guide.md#2-inspect-without-changing-traffic) separates those requests. Two people can work on a named draft, each using its revision to say which version they edited. Deployment can also check the revision of the active mapping. A change to connection settings can require a new MQTT connection. Other changes can update subscriptions on the existing clients.

After a successful upload, listen on the new destination and wait for the broker to grant your subscription. Send a fresh report. Finding it on the new topic tells you that the running translator used your edit.

![Two editors share a named draft](figures/revision.svg)

Imagine one editor changes the destination while another adjusts a threshold. Both read revision 1. Once the first patch succeeds, revision 1 no longer describes the draft. The second editor must read the change and decide whether the new threshold still belongs on that route. Omitting the revision produces HTTP 428. Guessing a fresh number defeats the purpose of the check.
