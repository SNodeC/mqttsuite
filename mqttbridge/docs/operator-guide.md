# MQTTBridge — Operator’s Guide

*Maintain a live topology*

Copyright © 2026 Volker Christian · [me@vchrist.at](mailto:me@vchrist.at)

MQTTBridge changes can interrupt traffic while connections restart. A successful save, a new connection and a delivered report each verify different parts of the change. Track all three to distinguish an actual gap from a subscriber using the previous name.

Use a private definition to replace `relay/` with `audit/`. Preserve the original, watch both connections and verify fresh data in both directions.

![Change a live route](figures/operator-guide.svg)

## 1. Establish a maintenance window

Use seven terminals at the repository root with jq, curl supporting `--json`, MQTTBroker, MQTTBridge and MQTTCLI. Isolate the host. This exercise opens an unauthenticated listener exposing the entire definition, including any credentials.

Start the brokers from [MQTTBridge Quickstart, chapter 1](quickstart.md#1-start-two-brokers). Use terminal 1 for the site.

```bash
mqttbroker --config-file mqttbroker/docs/examples/private.conf
```

Use terminal 2 for the office.

```bash
mqttbroker --config-file mqttbroker/docs/examples/central.conf
```

Keep both running. Stop any previous bridge and pause publishers. Terminal 3 makes a private `lab.json` and a backup so edits affect only the working copy.

```bash
umask 077
mkdir -p ../mqtt-work
export TMPDIR=$(mktemp -d "$PWD/../mqtt-work/bridge.XXXXXXXX")
cp mqttbridge/docs/examples/workshop.json "$TMPDIR/lab.json"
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

For both `workshop+site` and `workshop+office` check the subscription acknowledgement (SUBACK) in terminal 3. The extra logging shows `Return codes: 0x01` for quality of service (QoS) 1. MQTTCLI reports `r: 1`. A grant of 0 limits delivery to level 0. Stop on `0x80` or `r: 128`, which indicate refusal.

On the same host open `http://127.0.0.1:18081/config/index.html`. Under **Bridges** locate `workshop`. Expand **Broker 1** and **Broker 2** and compare ports and topics with [the working definition](examples/workshop.json). Avoid editing during inspection. Moving focus away from a changed field can save it. Anyone reaching this listener can change routes.

Use unique group names and unique instance labels within each group. If a patch reports duplicate positions, compare both, including disabled entries. Reuse an instance label across groups only for distinct clients. Enforce traffic restrictions independently at the brokers.

The [editor exercise](../ui/README.md#trace-a-direction) narrows an office subscription. Here retain both subscriptions and change the common prefix.

## 2. Apply one change

In terminal 4 follow the server-sent event stream throughout the restart.

```bash
curl -N -H 'Accept: text/event-stream' \
    http://127.0.0.1:18081/api/bridge/sse
```

In terminal 5 run just the first two lines below. Index `0` selects the first bridge. Require `workshop` and `relay/` or stop and verify the service.

Record the latest event ID and time in terminal 4. Agree a quiet interval for **all** groups because each will restart. Send the PATCH once. Its first operation checks the current prefix to detect an intervening change before replacement.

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

HTTP 200 with `persisted: true` and `activation: pending` confirms a checked file replacement. Connections may still be closing. Follow new events in terminal 4, allowing for replay on stream reconnect. In terminal 5 poll the active configuration for a bounded interval.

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

Stop unless the final line shows `audit/`. Check for a closing client or stopped service. HTTP 409 means another restart is pending. A 422 indicates a failed test or invalid candidate. For 500 on replacement inspect space, file type and permissions. If a response is lost, inspect active and saved documents before considering a retry.

Reload the editor after both clients return. A connected event can precede a subscription grant. Verify both grants, then run the office reader in terminal 6.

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

After the reader’s grant, publish at the site from terminal 5.

```bash
reading=$(jq -c . mqttcli/docs/examples/reading.json)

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
            --topic workshop/measurements \
            --message "$reading"
```

Verify `audit/site/office/workshop/measurements` in terminal 6. To check the return path, start a site reader in terminal 7.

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

Wait for its grant. In terminal 5 send the office reply.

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

Check for `checked` on `audit/office/site/reports/shift` in terminal 7. Both directions must carry new data.

In terminal 3 stop the bridge with Ctrl+C. Check that `jq -r '.bridges[0].prefix' "$TMPDIR/lab.json"` prints `audit/`. Repeat only the chapter 1 `mqttbridge` command in that shell. Copying again would replace the working file. After the new grants test both directions with distinct markers.

## 3. Recover after a link failure

Leave the bridge and office observer ready. Stop the return reader in terminal 7 and use that terminal to listen directly to site traffic.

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
            --topic 'workshop/#'
```

Wait for its grant. Stop the office broker with Ctrl+C in terminal 2. Wait for the office disconnect in terminal 4. Repeat the measurement publication in terminal 5 with `--message 'office-offline'` replacing `--message "$reading"`. Terminal 7 should show the marker. No office client is available to forward it.

Restart the [office broker command](quickstart.md#1-start-two-brokers) in terminal 2. Check bridge reconnection and the subscription in terminal 6, restarting that reader if needed. Send `office-back` from terminal 5. Receipt at both ends verifies recovery but leaves the number of missed reports unknown.

Persistent sessions can preserve protocol work under configured IDs. Retained values can reach later subscribers. To identify gaps keep local history and define a separate backfill procedure that excludes live command filters.

Before narrowing `reports/#` to `reports/shift`, account for queued messages. The exercise uses clean sessions. A resumed office session may still contain `reports/#`. Inspect the broker’s list and remove obsolete filters there. Agree how to handle pending work before resetting a session. The bridge checks incoming topics against the active filter even if the broker delivers older traffic.

Use the editor to narrow the office subscription. After reconnection restore the chapter 2 return reader in terminal 7. At the office publish `retired` on `reports/stock` followed by `current` on `reports/shift`. Only `current` should cross.

To recover a failed configuration stop the bridge. In terminal 3 restore the verified definition with `cp "$TMPDIR/backup.json" "$TMPDIR/lab.json"` and run the same bridge command again. Restore `relay/#` on both readers and test both directions. Reconcile retained values under previous prefixes separately. A configuration change leaves them intact.

## 4. Secure a distributed installation

Assign one identity per connection and match each certificate to the remote host. The network object selects transport and encryption. Configure trust on the dynamically named client as in the [TLS field example](reference/topology.md#encrypted-remote-broker-connection). Test rejection of an untrusted certificate before opening routing.

Disable unnecessary administration listeners. Require authenticated access and TLS for remote editing. Keep the service account’s work directory private. Grant read access to client keys and restrict writes to sessions and editor changes. Saving produces a new private file. Review ownership and backups. Never share raw HTTP responses. Rotate credentials exposed in files, diagnostics or browser sessions.

Supervise one foreground process with a consistent working directory and definition across reboots. Stop retries on repeated startup errors. Monitor links, refusals, route latency and unexpected namespace growth. Before upgrading pause publishers, stop the bridge and back up the definition and session files together. Test the new binary against isolated brokers. Keep the previous binary and backup together until cold restart and both directions pass.

Stop readers in terminals 6 and 7, stream in 4, bridge in 3 and brokers in 2 and 1. Keep the backup until retained readings are reconciled.
