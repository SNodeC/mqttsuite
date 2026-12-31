# MQTTIntegrator — System Guide

*Follow a transformation through the shared mapper*

Copyright © 2026 Volker Christian · [me@vchrist.at](mailto:me@vchrist.at)

MQTTIntegrator applies a second selection after the broker has routed a publication. The broker decides which subscriptions receive the input. The mapper selects a rule and can produce several outputs or none. A successful subscription to `vendor/machine` alone cannot establish that `workshop/measurements` was published.

Compare [the workshop mapping](examples/workshop.json) with [the machine report](examples/machine.json). MQTTBroker and the standalone client share a mapping language. They differ in which component owns the new publication.

![Transformation responsibilities](figures/system-guide.svg)

## 1. Build a subscription set

The mapping reader loads the document. The mapper traverses nested `topic_level` entries, joining `vendor` and `machine` to derive `vendor/machine` for the standalone client.

The document supplies MQTT CONNECT settings. The network instance supplies the address. After each successful connection the client requests its current filters. A clean session starts without previous subscriptions. A resumed session can also have earlier filters or pending messages. A grant confirms acceptance of one request. To verify removals inspect the broker’s list separately.

After delivery, traversal within the current mapping tree selects a local branch for the concrete topic. Shared prefixes, wildcards and terminal nodes determine where matching stops. A terminal `#` can match the parent with zero levels left. Group multiple outputs at the chosen subscription.

![From vendor keys to a stable topic](figures/translation.svg)

Another display can subscribe to the normalised topic without knowing the vendor format. A second translator on the same input can duplicate output. Assign one owner to a transformation. Internal broker mapping removes the need for a separate connection for that rule.

## 2. Turn one publication into several

In [alerts.json](examples/alerts.json) a report with 79% room humidity produces a summary. At 80% it produces both a summary and an alert. The [mapper](../../lib/MqttMapper.cpp) can perform a lookup or render templates. JSON rules parse the payload before evaluating fields. Topic and message data can determine both destination and payload. The suppression list is applied to each rendered value, so omitting the alert leaves the summary intact.

The [MQTT client](../lib/Mqtt.cpp) sends results immediately for negative delays. Nonnegative delays schedule work in memory. Even zero can run after immediate results from the same input. A queued publication already has a name and payload. For example, schedule `workshop/measurements` from `vendor/machine` with a ten-second delay. Change the destination in place to `audit/machine` two seconds later. The first result still uses the original name while that client remains connected.

Destroying the client on reconnect or shutdown cancels its timer. Internal broker mapping can outlive a publisher’s connection, but pending results disappear on broker restart.

At startup [the application configuration](../../lib/ConfigApplication.cpp) reads only an explicitly selected file. Relative paths start at the working directory. Unreadable or malformed input stops startup. Without a file, a built-in example runs in memory. Configuration checks cannot establish whether a future message contains the expected fields. Inspect the translator log alongside the first sample. Original traffic can reach other readers even when rendering fails.

The [administration router](../../lib/MappingAdminRouter.cpp) handles changes from the editor.

## 3. Replace active rules

In the [mapping editor](../ui/README.md#change-one-output), **Save changes** updates a local copy. **Upload to server** opens a comparison. The adapter displays one kind on a mixed subscription, preserves the others and refuses an import that would lose fields before changing the server.

**Deploy reviewed changes** creates a fresh named draft. The editor compares its base with the active revision originally loaded. It supplies the draft revision on replacement and checks the validated version. At deployment the [mapping reader](../../lib/JsonMappingReader.cpp) reads the draft once, checks active, base and draft revisions and validates that same document. Missing preconditions produce HTTP 428 and stale ones 412.

![Two editors share a named draft](figures/revision.svg)

Both editors read revision 1. A creates 2. B’s first patch fails. B reads and reviews 2 and can then create 3. A’s deployment of 2 must fail even if the active rules never changed. A must review 3 or prepare another draft. If the active base changes, start from that version and reapply only reviewed edits.

The [mapper](../../lib/MqttMapper.cpp) validates a separate candidate and loads plugin callbacks while current rules remain available. A missing library rejects it. The reader saves a snapshot of the active mapping and replaces a selected file via a synchronised temporary file in the same directory. Failed writes preserve the live mapping and draft. A stop after a successful rename may leave both new file and draft. Inspect active revision, disk and history before retrying.

Activation replaces rules, template environment and library handles together. Existing clients keep their mapper reference. The service removes the draft and requests MQTT changes. A hot reload compares filter names and levels with each client’s list. A new destination alone requires no subscriptions. Changing connection parameters requires reconnection.

Reload counts describe local requests. The [operator exercise](operator-guide.md#3-deploy-and-measure) verifies the selected file, broker grants and fresh output independently. With no explicit file a successful deployment applies only in memory.
