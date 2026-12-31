# MQTTIntegrator — System Guide

*Follow a transformation through the shared mapper*

[Guide collection](README.md) · [Install MQTTIntegrator](../README.md#installation) · [Examples](examples/) · [Next · Quickstart](quickstart.md)

Copyright © 2026 Volker Christian · [me@vchrist.at](mailto:me@vchrist.at)

The roof sensor sends a perfectly valid report. A subscriber on `vendor/roof` sees it, yet Mara’s display on `greenhouse/measurements` stays blank. To understand where a report can stop, follow the same input through two decisions. First the broker decides who receives it. Then the mapper decides what to make of it.

Open [the greenhouse mapping](examples/greenhouse.json) beside [the sensor report](examples/roof.json). The same mapping language works in the standalone MQTTIntegrator client and inside MQTTBroker. The difference is where the new publication begins.

**Predict before you start.** At what point does a selected message become a new publication?

## 1. Build a subscription set

Follow the two `topic_level` entries in the file, first `vendor` and then `roof`. The mapping reader loads the configuration and the mapper follows these nested names to derive the filter `vendor/roof`. That is how the standalone client knows what to ask the broker for.

The connection settings in the document supply the MQTT CONNECT options. The selected network instance supplies the broker address. After each successful connection the client requests the current filters. A new clean session has no previous subscriptions. A resumed session can also have earlier filters or pending messages. A grant confirms the broker accepted a request. It cannot prove a removed filter is gone. Check the broker’s list separately. The mapper still selects only branches in its current tree.

A concrete topic reaches the mapper after broker routing. The second match is local. It chooses the rule that describes the payload. Shared prefix, wildcard and terminal nodes determine where traversal stops. A bare terminal hash can cover a parent with zero remaining levels. A rule for several outputs belongs at the selected subscription.

![From vendor keys to a stable topic](figures/translation.svg)

Suppose Mara adds a second display. It subscribes to the same normalised topic and needs no copy of the manufacturer rule. A second standalone translator matching the same device, by contrast, can emit another copy. Select a single mapping owner for each route. If the broker performs the mapping internally, the separate MQTTIntegrator connection is unnecessary.

## 2. Turn one publication into several

Open [alerts.json](examples/alerts.json) and look at the two templates for one room. When the sensor reports 79% humidity, the display still needs a summary. The alarm has nothing to say. At 80% both recipients should hear from the same sensor report.

The [mapper](../../lib/MqttMapper.cpp) can look up a fixed input or evaluate a template. For a JSON rule it parses the payload before the template can read individual values. It can use the topic and message to form both the output name and the payload. Once it has rendered a result, it tests that value against the suppression list. Suppressing the alarm leaves the summary intact.

The [MQTT client](../lib/Mqtt.cpp) can publish a result straight away or keep it in memory until its delay expires. A negative delay selects immediate delivery. Zero still schedules the work, so it can run after an immediate publication from the same report. A pending result already contains its topic and payload. Suppose `vendor/roof` schedules a message to `greenhouse/measurements` with `delay` set to 10 seconds. An in-place change to `audit/roof` two seconds later leaves the first result in that client’s queue. It still arrives under the original name if the client remains connected. Destroying the client on reconnect or shutdown cancels its timer. The broker’s own mapping path has a separate owner. Its timer can outlive a publishing client, but unsent results do not survive a broker restart.

At startup [the application configuration](../../lib/ConfigApplication.cpp) loads only an explicit mapping file, relative to the process working directory when needed. A syntax error or unreadable file stops startup. Without a selected file, the built-in example runs in memory. It cannot tell you whether tomorrow’s report will contain the field a template expects. Check the translator log as you send the first sample. A subscriber to the original topic can receive it even if the transformation fails.

To trace a change from the editor, start at the [administration router](../../lib/MappingAdminRouter.cpp). The next chapter follows that path.

## 3. Replace active rules

Where does a change live between typing it and seeing a different message? In the [mapping editor](../ui/README.md#change-one-output), **Save changes** updates the browser’s copy. **Upload to server** opens a diff. The adapter displays one kind on a mixed subscription, carries the other kinds through the edit and checks the import for lost fields. It blocks a lossy conversion before any server change.

**Deploy reviewed changes** creates a fresh named draft. The editor compares its base with the active revision it loaded. It supplies the draft revision on replacement and checks that validation still describes that version. Deployment checks both revisions. The [mapping reader](../../lib/JsonMappingReader.cpp) reads the draft once, checks the active and base revisions and the draft revision, and validates the same document. Missing preconditions produce 428. Stale values produce 412.

![Two editors share a named draft](figures/revision.svg)

A and B both read revision 1. A’s edit creates 2. B’s first patch fails. After reading 2 and reviewing the change, B can successfully edit it to produce 3. Even if the live configuration never changed, A’s deployment of 2 must fail. A must inspect and approve the new draft or prepare another. When the active base changes, create a fresh draft from it and reapply only reviewed edits.

The [mapper](../../lib/MqttMapper.cpp) validates a separate candidate and loads its plugin callbacks while the live rules remain usable. A missing library rejects the candidate. Before activation the reader saves a snapshot of the active mapping and, when a file was selected, replaces it with a synchronized temporary file in the same directory. A failed write leaves the old mapping and the draft available. A stop after a successful rename may leave the new file and a draft together. Inspect the active revision, file and history before deciding what to retry.

Activation swaps the rules, template environment and library handles together. Existing clients retain their mapper reference. After activation the service removes the draft and requests the necessary MQTT changes. A hot change compares the new filters with the client’s known list. Changing only the destination requests no new subscriptions. Connection parameter changes require reconnection. Reload counts report local requests. The [operator exercise](operator-guide.md#3-deploy-and-measure) checks the selected file, actual grants and a fresh output separately. Without an explicit mapping file, a successful deployment applies only in memory.
