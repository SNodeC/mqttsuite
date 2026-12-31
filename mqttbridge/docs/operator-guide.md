# MQTTBridge — Operator’s Guide

*Maintain a live topology*

[Guide collection](README.md) · [Install MQTTBridge](../README.md#installation) · [Examples](examples/) · [Next · System Guide](system-guide.md)

Copyright © 2026 Volker Christian · [me@vchrist.at](mailto:me@vchrist.at)

The office wants greenhouse reports to appear under `audit/` instead of `relay/`. Changing that prefix can briefly disconnect a working bridge. How will you tell the difference between a missed report and a reader that is still listening under the old name?

Make the edit on a private copy. Keep the old file, watch the connections as you save and follow a fresh reading all the way to the office.

**Predict before you start.** How will you tell a rule change from a disconnected office?

## 1. Establish a maintenance window

Use seven terminals at the top of the repository, jq, curl with `--json`, MQTTBroker, MQTTBridge and MQTTCLI. Keep the exercise on a private host. It opens an unauthenticated administration listener with access to the whole definition and any credentials it contains.

Start the two brokers from [MQTTBridge Quickstart, chapter 1](quickstart.md#1-start-two-brokers). In terminal 1 run the site broker.

```bash
mqttbroker --config-file mqttbroker/docs/examples/private.conf
```

In terminal 2 run the office broker.

```bash
mqttbroker --config-file mqttbroker/docs/examples/central.conf
```

Leave both running. Stop the bridge and pause the publishers. In terminal 3 at the top of the checkout, run the following block. It creates a private copy called `lab.json` and starts the bridge with that copy. Any change you make through the editor will now affect the copy.

```bash
umask 077
mkdir -p ../mqtt-work
export TMPDIR=$(mktemp -d "$PWD/../mqtt-work/bridge.XXXXXXXX")
cp mqttbridge/docs/examples/greenhouse.json "$TMPDIR/lab.json"
cp "$TMPDIR/lab.json" "$TMPDIR/backup.json"
printf 'Working directory %s\n' "$TMPDIR"
mqttbridge \
    --config-file "" \
    --log-component-level=iot.mqtt.client=5 \
    bridge \
        --definition "$TMPDIR/lab.json" \
    admin-legacy \
        local \
            --host 127.0.0.1 \
            --port 18081 \
    admin-tls \
        --disabled=true
```

The extra logging shows the broker’s reply to each subscription request. Look in terminal 3 for `Return codes: 0x01` beside each of `garden+site` and `garden+office`. The broker granted quality of service (QoS) 1. In MQTTCLI look for `r: 1`. A grant of 0 means delivery at QoS 0. Stop on `0x80` or `r: 128`, which mean refusal.

On the same computer, open `http://127.0.0.1:18081/config/index.html`. Under **Bridges**, find `garden`. Expand **Broker 1** and **Broker 2** and compare their ports and topics with [the working definition](examples/greenhouse.json). Leave the fields alone for now. Moving out of an edited field can save a change. Anyone who can reach this listener can change the topology.

The two levels of naming prevent accidental sharing. Use one name per logical bridge and one instance label per member of a group. If a patch reports duplicate positions, compare both, including disabled entries. Reuse an instance label in a different group only when you intend two distinct clients. Broker-side controls must independently limit traffic.

The [editor exercise](../ui/README.md#trace-a-direction) shows how to narrow the office subscription. Here we will keep both subscriptions and change the name a reader sees at the destination.

## 2. Apply one change

**Terminal 4.** Leave this event stream open so that you can follow both connections as the bridge restarts.

```bash
curl -N -H 'Accept: text/event-stream' \
    http://127.0.0.1:18081/api/bridge/sse
```

**Terminal 5.** The bridge prefix is in the JSON definition. Use the configuration API to change it. Run the first two lines below and check the response. You should see `garden` with prefix `relay/`. The `0` in the patch means the first bridge in that list. If you see another name, stop and check which service you opened.

Note the latest event ID and time in terminal 4. Run the PATCH request once. Its first operation checks the current prefix to prevent overwriting an intervening edit. The second requests the change. Every group will restart, so agree a quiet interval for all of them.

```bash
url=http://127.0.0.1:18081/api/bridge/config
curl -fsS "$url" | jq -c '.bridges[0] | {name, prefix}'
curl -i -X PATCH "$url" --json '[
    {
        "op": "test",
        "path": "/bridges/0/prefix",
        "value": "relay/"
    },
    {
        "op": "replace",
        "path": "/bridges/0/prefix",
        "value": "audit/"
    }
]'
```

A 200 response with `persisted: true` and `activation: pending` confirms that a checked file replacement succeeded. Active clients may still be closing. Watch terminal 4 for this restart. A reconnect to the event stream can replay previously buffered events. In terminal 5 poll the active definition for a limited time.

```bash
for attempt in $(seq 1 15); do
    prefix=$(curl -fsS --max-time 2 "$url" | jq -r '.bridges[0].prefix')
    if [ "$prefix" = audit/ ]; then
        break
    fi
    sleep 1
done
printf 'Active prefix %s\n' "$prefix"
```

Stop if the last line does not show `audit/`. Check whether a client is still closing or the service has exited. A 409 means another restart is pending. A 422 means the test or candidate failed. A 500 while replacing the definition calls for a check of space, file type and permissions. If a response goes missing, inspect both the active document and the saved file before considering a retry.

After both connections return, reload the editor and wait for both brokers to grant the bridge subscriptions. A connected event can arrive before a grant. In terminal 6 run the office reader.

```bash
mqttcli \
    --config-file "" \
    in-mqtt \
        --disabled=false \
        remote \
            --host 127.0.0.1 \
            --port 18884 \
        session \
            --qos 1 \
        sub \
            --topic 'audit/#'
```

After the reader’s grant, publish in terminal 5.

```bash
reading=$(jq -c . mqttcli/docs/examples/morning.json)

mqttcli \
    --config-file "" \
    in-mqtt \
        --disabled=false \
        remote \
            --host 127.0.0.1 \
            --port 18883 \
        socket \
            --reconnect=false \
        session \
            --qos 1 \
        pub \
            --topic greenhouse/measurements \
            --message "$reading"
```

Look for `audit/site/office/greenhouse/measurements` in terminal 6. Check the return route too. Start this site reader in terminal 7.

```bash
mqttcli \
    --config-file "" \
    in-mqtt \
        --disabled=false \
        remote \
            --host 127.0.0.1 \
            --port 18883 \
        session \
            --qos 1 \
        sub \
            --topic 'audit/#'
```

After its grant, send the office reply in terminal 5.

```bash
mqttcli \
    --config-file "" \
    in-mqtt \
        --disabled=false \
        remote \
            --host 127.0.0.1 \
            --port 18884 \
        socket \
            --reconnect=false \
        session \
            --qos 1 \
        pub \
            --topic reports/shift \
            --message checked
```

Check for `checked` on `audit/office/site/reports/shift` in terminal 7. Both directions must carry fresh data. For a cold restart stop the bridge with Ctrl+C in terminal 3. Check `jq -r '.bridges[0].prefix' "$TMPDIR/lab.json"` for `audit/`. Run only the `mqttbridge` command from chapter 1 in that same terminal. Repeating the copy commands would replace your working file. After the new grants repeat both checks with distinct markers.

## 3. Recover after a link failure

Leave the bridge running. Stop the return-path subscriber in terminal 7 with Ctrl+C. Start this MQTTCLI reader at the site and wait for its grant.

```bash
mqttcli \
    --config-file "" \
    in-mqtt \
        --disabled=false \
        remote \
            --host 127.0.0.1 \
            --port 18883 \
        session \
            --qos 1 \
        sub \
            --topic 'greenhouse/#'
```

Keep the office observer ready. Stop the office broker with Ctrl+C in terminal 2. Wait until terminal 4 shows that the office has disconnected.

In terminal 5 repeat the measurement publication with `--message 'office-offline'` in place of `--message "$reading"`. Watch terminal 7. The site still has a working broker, so its reader should see the text. The bridge has no connected office client to send it to.

In terminal 2 repeat the [office broker command](quickstart.md#1-start-two-brokers). The [private office profile](../../mqttbroker/docs/examples/central.conf) enables address reuse so closed connections can finish while the new listener starts. A live listener still owns the port. If you see `Address already in use`, check `ss -ltnp sport = :18884` before starting anything else. Wait for a new `listener started` in terminal 2, then `transport connected` and a fresh `Return codes: 0x01` for `garden+office` in terminal 3. In terminal 6 restart the office reader if needed and check its subscription. Publish `office-back` from terminal 5. Both readers should see that marker. Receiving the second message tells you the route works again. It cannot tell you how many reports the office missed.

Persistent MQTT sessions can preserve protocol work under the configured IDs. A retained topic can answer a later subscription. Neither is a complete audit trail. Use local storage for gap analysis and establish an explicit backfill procedure for historical records. Keep backfill away from live command filters.

When narrowing `reports/#` to `reports/shift`, first account for messages waiting in any persistent session. The exercise uses clean sessions. A resumed session can still include `reports/#` at the office broker. Inspect that broker’s subscriptions and remove obsolete filters there. If a session reset is necessary, agree how to handle undelivered work first. The bridge checks incoming topics against the active filter even when the broker sends stale traffic. At the office publish `reports/stock` with marker `retired` followed by `reports/shift` with marker `current`. Only `current` should cross to the site. Check with the chapter 2 return reader in terminal 7.

For a failed configuration stop the bridge, restore the verified definition with `cp "$TMPDIR/backup.json" "$TMPDIR/lab.json"` in terminal 3 and run the same bridge command again. Restore the `relay/#` filters on both readers and repeat the two-direction test. Reconcile retained topics under the previous prefix separately. A configuration change does not erase those values.

## 4. Secure a distributed installation

Use one identity per broker connection. Match each certificate to the remote host. Set the transport and encryption in the network object and the trust options on the dynamically named client. Check the [TLS field example](reference/topology.md#encrypted-remote-broker-connection). Test a rejected certificate before opening routing.

Keep administration listeners off unless required. Put a remote editor behind authenticated access and TLS. Keep the service account’s work directory private. Grant it read access to client keys and write access only where sessions or editor changes require it. A saved definition is a new private file, so review ownership and backups. Never share raw HTTP responses. Rotate any credentials exposed in files, diagnostics or browser sessions.

Have the supervisor run one foreground process with the same definition and working directory after reboot. Treat a repeated startup error as a reason to stop the retry loop. Monitor both links, refused filters, route latency and unexpected namespace growth. Before upgrading, stop publishers, stop the bridge, back up the definition and session files together and test the new binary against isolated brokers. Keep the preceding executable and backup together until cold restart and both directions pass.

Finish the exercise by stopping the readers in terminals 6 and 7, then the stream in 4, the bridge in 3 and the brokers in 2 and 1. Keep the backup until you have reconciled any retained readings.
