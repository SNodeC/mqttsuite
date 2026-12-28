# MQTTBroker — Operator’s Guide

*Operate a private broker and recover its state*

Copyright © 2026 Volker Christian · [me@vchrist.at](mailto:me@vchrist.at)

An operator has to prove that the correct listeners opened, that a client really subscribed and that restart preserves intended state. Practice each step on loopback before accepting external clients.

![A restart you can verify](figures/operator-guide.svg)

## 1. Inventory the attack surface

Use the full native build and the dashboard configuration in the repository. In terminal 1 run the following with 18883 and 18080 free.

```bash
mqttbroker --config-file mqttbroker/docs/examples/dashboard.conf
```

Check `ss -ltn` for the two loopback addresses. Open `http://127.0.0.1:18080/`. A missing page with a working MQTT connection often indicates an incorrect `broker --html-root` or missing installed assets. The HTTP listener also accepts WebSocket upgrades. A proxy rule that allows all paths can unintentionally expose inspection data.

CONNECT credentials are not checked against an account database and no per-topic ACL is enforced. Isolate clients by trust domain. For a remote site use an authenticated boundary and tested TLS identity. Keep administrative traffic separate and restrict access to logs and backups. Test a rejected connection before trusting the boundary.

## 2. Observe delivery

In terminal 2 request an event stream explicitly. A general browser request can redirect to the dashboard.

```bash
curl -N -H 'Accept: text/event-stream' http://127.0.0.1:18080/api/mqtt/events
```

Read the initial snapshot and leave the stream running. In terminal 3 publish a retained value.

```bash
mqttcli \
    --config-file /dev/null \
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
            --topic greenhouse/vent/roof/set \
            --message 80 \
            --retain=true
```

Find the retained change and original payload size in the event stream. Now subscribe from a fresh MQTTCLI and compare the MQTT payload. A non-retained temperature can reach that subscriber without changing the retained display. For binary values the display deliberately substitutes a label. Read the actual bytes through an MQTT client.

If one browser stops updating, compare a direct curl stream before restarting the broker. Check proxy buffering and idle timeouts. Close this broker before the recovery drill.

## 3. Rehearse a restart

Stop the dashboard broker. From the repository root in terminal 1 create a private directory for durable data and start the broker with the loopback profile.

```bash
umask 077
state_dir=$(mktemp -d)
mqttbroker \
    --config-file mqttbroker/docs/examples/private.conf \
    broker \
        --mqtt-session-store "$state_dir/lab-session.json"
```

In terminal 2 send the retained vent command, then stop the broker gracefully. Inspect the file before restarting.

```bash
test -s "$state_dir/lab-session.json"
jq -S --indent 4 'keys' "$state_dir/lab-session.json"
cp -p "$state_dir/lab-session.json" "$state_dir/lab-session.backup"
```

Expect a retained tree when the value is present. Restart the broker with the same state directory. Reuse the variable and run just the mqttbroker command. The working file is removed after it is opened for restore, including the corrupt-input recovery path. The independent backup must remain intact. Subscribe from a new client and check the value. Do not assume abrupt termination produces an updated file.

## 4. Plan a site upgrade

Capture the active configuration, binary versions, plugin locations and the number of active sessions. Stop upstream publishers, watch the subscriber settle, then stop the service with a generous shutdown timeout. Preserve the closed file and its ownership. Test restoration with a copy in isolation before changing any service path.

Start the new broker first, then storage, bridges and transformation services, then writers. Compare one retained sample with one new event. For a rollback restore a consistent binary, plugin and configuration set with the matching state copy. Reconcile any changes made since the backup separately.

When a reader reports gaps, check the exact grant, disconnect times, session policy and queue limits. If CPU or log volume rises abruptly, inspect feedback between mappings and bridges. Stop the offending input before restarting an entire site. Avoid collecting payload traces longer than needed.
