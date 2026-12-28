# MQTTBridge — Operator’s Guide

*Maintain a live topology*

Copyright © 2026 Volker Christian · [me@vchrist.at](mailto:me@vchrist.at)

A definition update can close working connections. Prepare a rollback file, observe connection changes, then check data in both directions. Keep the administration surface private even during maintenance.

![Change a live route](figures/operator-guide.svg)

## 1. Establish a maintenance window

Run both Quickstart brokers and stop the bridge. Pause senders. Use a disposable copy so a live PATCH cannot modify the supplied example. Start the bridge from the repository root.

```bash
umask 077
export TMPDIR=$(mktemp -d)
cp mqttbridge/docs/examples/greenhouse.json "$TMPDIR/lab.json"
mqttbridge \
    --config-file /dev/null \
    bridge \
        --definition "$TMPDIR/lab.json" \
    admin-legacy \
        local \
            --host 127.0.0.1 \
            --port 18081 \
    admin-tls \
        --disabled=true
```

Open `http://127.0.0.1:18081/config/index.html`. The browser reads the live definition. Inspect the logical bridge and both connections. Check the names and directions against the [editor notes](../ui/README.md). Restrict access even on multiuser hosts. The management router has no application login.

From another terminal keep an event stream open.

```bash
curl -N -H 'Accept: text/event-stream' \
    http://127.0.0.1:18081/api/bridge/sse
```

## 2. Apply one change

Use the editor or the following HTTP operation. Make one change through one interface. Confirm that element zero is the intended bridge and that its prefix is `relay/`.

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

Expect success and `audit/` on the readback. Inspect the working JSON and wait for both connections to return. Subscribe on 18884 to `audit/#` before repeating the Quickstart input. The destination becomes `audit/site/office/greenhouse/measurements`.

If a response is lost, read the current document before considering another patch. Inserting a member twice is not safe. A 409 means the bridge is restarting. Wait, inspect and re-evaluate the intended edit.

## 3. Recover after a link failure

Test the site with the office broker stopped. Local readers should still see a fresh site message. The disconnected office client is absent from the fan-out. Restore the office broker, wait for reconnect and subscription acknowledgement and send a new marker. Compare both endpoints. Never promise that all intervening messages will arrive.

Persistent MQTT sessions can preserve protocol work under the configured IDs. A retained topic can answer a later subscription. Neither is a complete audit trail. Use local storage for gap analysis and establish an explicit backfill procedure for historical records. Keep backfill away from live command filters.

For a failed configuration stop the bridge, restore a verified definition with its original ownership, then restart and repeat the two-direction test. Reconcile retained topics under the previous prefix separately. A configuration change does not erase those values.

## 4. Secure a distributed installation

Use one identity per broker connection. Match each certificate to the remote host. Set the transport and encryption in the network object and the trust options on the dynamically named client. Check the [TLS field example](reference/topology.md#encrypted-remote-broker-connection). Test a rejected certificate before opening routing.

Keep administration listeners off unless required. Put a remote editor behind authenticated access and TLS. Debug logs can contain credentials. Restrict logs and snapshot files and rotate exposed credentials. On upgrades keep plugin and framework ABIs aligned and test both native and upgraded connections.
