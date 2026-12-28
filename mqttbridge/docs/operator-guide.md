# MQTTBridge — Operator’s Guide

*Maintain a live topology*

Copyright © 2026 Volker Christian · [me@vchrist.at](mailto:me@vchrist.at)

The office wants greenhouse reports to appear under `audit/` instead of `relay/`. Changing that prefix can briefly disconnect a working bridge. How will you tell the difference between a missed report and a reader that is still listening under the old name?

Make the edit on a private copy. Keep the old file, watch the connections as you save and follow a fresh reading all the way to the office.

![Change a live route](figures/operator-guide.svg)

## 1. Establish a maintenance window

Start the two brokers from [chapter 1 of the Quickstart](quickstart.md#1-start-two-brokers). Stop the bridge and pause the publishers. In terminal 3 at the top of the checkout, run the following block. It creates a private copy called `lab.json` and starts the bridge with that copy. Any change you make through the editor will now affect the copy.

```bash
umask 077
mkdir -p ../mqtt-work
export TMPDIR=$(mktemp -d "$PWD/../mqtt-work/bridge.XXXXXXXX")
cp mqttbridge/docs/examples/greenhouse.json "$TMPDIR/lab.json"
mqttbridge \
    --config-file "" \
    bridge \
        --definition "$TMPDIR/lab.json" \
    admin-legacy \
        local \
            --host 127.0.0.1 \
            --port 18081 \
    admin-tls \
        --disabled=true
```

On the same computer, open `http://127.0.0.1:18081/config/index.html`. Under **Bridges**, find `garden`. Expand **Broker 1** and **Broker 2** and compare their ports and topics with [the working definition](examples/greenhouse.json). Leave the fields alone for now. Moving out of an edited field can save a change. Anyone who can reach this listener can change the topology.

The [editor exercise](../ui/README.md#trace-a-direction) shows how to narrow the office subscription. Here we will keep both subscriptions and change the name a reader sees at the destination.

**Terminal 4.** Leave this event stream open so that you can follow both connections as the bridge restarts.

```bash
curl -N -H 'Accept: text/event-stream' \
    http://127.0.0.1:18081/api/bridge/sse
```

## 2. Apply one change

**Terminal 5.** The bridge prefix is in the JSON definition. Use the configuration API to change it. Run the first two lines below and check the response. You should see `garden` with prefix `relay/`. The `0` in the patch means the first bridge in that list. If you see another name, stop and check which service you opened.

Run the PATCH request once. The last line reads the prefix back from the server.

```bash
url=http://127.0.0.1:18081/api/bridge/config
curl -fsS "$url" | jq -c '.bridges[0] | {name, prefix}'
curl -i -X PATCH "$url" --json '[
    {
        "op": "replace",
        "path": "/bridges/0/prefix",
        "value": "audit/"
    }
]'
curl -fsS "$url" | jq -r '.bridges[0].prefix'
```

Look for `audit/` in terminal 5. Watch terminal 4 for both connections to return and reload the editor. A saved definition alone cannot tell you whether the office is receiving messages.

Open [Export a measurement](quickstart.md#2-export-a-measurement). Run its office reader in terminal 6, replacing the filter with `audit/#`. After the subscription succeeds, use its publisher in terminal 5. Look for `audit/site/office/greenhouse/measurements` in terminal 6. Only the first part of the name should have changed.

If a response is lost, read the current document before considering another patch. Inserting a member twice is not safe. A 409 means the bridge is restarting. Wait, inspect and re-evaluate the intended edit.

## 3. Recover after a link failure

Leave the bridge running. In a new terminal 7 start the [greenhouse reader](../../mqttcli/docs/quickstart.md#1-put-the-observer-in-place) on `greenhouse/#`. Use only its subscriber command. Stop the office broker with Ctrl+C in terminal 2. Wait until terminal 4 shows that the office has disconnected.

In terminal 5 repeat the measurement publication with `--message 'office-offline'` in place of `--message "$reading"`. Watch terminal 7. The site still has a working broker, so its reader should see the text. The bridge has no connected office client to send it to.

In terminal 2 repeat the [office broker command](quickstart.md#1-start-two-brokers). Wait for the bridge to reconnect. In terminal 6 restart the office reader if needed and check its subscription. Publish `office-back` from terminal 5. Both readers should see that marker. Receiving the second message tells you the route works again. It cannot tell you how many reports the office missed.

Persistent MQTT sessions can preserve protocol work under the configured IDs. A retained topic can answer a later subscription. Neither is a complete audit trail. Use local storage for gap analysis and establish an explicit backfill procedure for historical records. Keep backfill away from live command filters.

For a failed configuration stop the bridge, restore a verified definition with its original ownership, then restart and repeat the two-direction test. Reconcile retained topics under the previous prefix separately. A configuration change does not erase those values.

## 4. Secure a distributed installation

Use one identity per broker connection. Match each certificate to the remote host. Set the transport and encryption in the network object and the trust options on the dynamically named client. Check the [TLS field example](reference/topology.md#encrypted-remote-broker-connection). Test a rejected certificate before opening routing.

Keep administration listeners off unless required. Put a remote editor behind authenticated access and TLS. Debug logs can contain credentials. Restrict logs and snapshot files and rotate exposed credentials. On upgrades keep plugin and framework ABIs aligned and test both native and upgraded connections.
