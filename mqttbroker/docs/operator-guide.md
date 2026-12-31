# MQTTBroker — Operator’s Guide

*Operate a private broker and recover its state*

[Guide collection](README.md) · [Install MQTTBroker](../README.md#installation) · [Examples](examples/) · [Next · System Guide](system-guide.md)

Copyright © 2026 Volker Christian · [me@vchrist.at](mailto:me@vchrist.at)

A grower reports that the replacement display is blank. You can open the broker’s dashboard, but that tells you little about the display. Does the broker see the client? Did the client subscribe to the right topic? Is there still a saved value to send it?

Use the local dashboard to watch a retained value appear. Then restart the broker and check whether a new subscriber can read it. Work on an isolated test host so the exercise cannot interrupt another reader.

**Predict before you start.** If one listener fails, which other bindings should you check before a restart?

## 1. Inventory the attack surface

Install `mqttbroker` and `mqttcli` and open the matching source tree as described in the [Quickstart](quickstart.md#1-start-in-isolation). For this Linux exercise you also need `ss`, curl, jq, a browser and the dashboard assets. Work as an unprivileged user on a private host.

**Treat the web listener as an administration interface.** Anyone with access to the management routes can disconnect clients, change subscriptions or clear retained messages. Both event streams expose client details, Will data and retained values. Even loopback permits other processes on this host. Do not forward the whole listener to WebSocket clients. Allow only the required upgrade route through an authenticated proxy.

Open `mqttbroker/docs/examples/dashboard.conf`. It binds native MQTT to 127.0.0.1 on port 18883 and HTTP to the same address on 18080. Confirm both ports are free with `ss -ltn`. In terminal 1 start the broker at the top of the repository.

```bash
mqttbroker --config-file mqttbroker/docs/examples/dashboard.conf
```

In terminal 2 run `ss -ltn` and look for the two addresses on `127.0.0.1`. Open `http://127.0.0.1:18080/` in a browser on this machine. Leave the dashboard visible while you work.

If the listener starts but the page is missing, check `broker --html-root` and the installed assets. The packaged dashboard opens a server-sent event stream (SSE) to receive changes. You can inspect this stream separately in chapter 2.

The broker accepts MQTT credentials without an account lookup and has no per-topic access control list. Keep clients with different privileges behind enforced trust boundaries. Test a rejected connection and a blocked management action before trusting a remote installation. Keep logs and snapshots private even at the ordinary Info level.

## 2. Observe delivery

**Terminal 2.** A browser draws the dashboard from data supplied by the broker. To see the updates as they arrive, ask for the event stream with curl. The `Accept` header selects events. An ordinary page request can take you back to the dashboard.

```bash
curl -N -H 'Accept: text/event-stream' http://127.0.0.1:18080/api/mqtt/events
```

Read the initial snapshot and leave the stream running. In terminal 3 start the `greenhouse/#` subscriber from [A live message has a moment](quickstart.md#2-a-live-message-has-a-moment). Wait for its grant. Open terminal 4 in the same directory and send the temperature `34.8` from that chapter. Where should the value appear?

Terminal 3 shows `34.8`. Terminal 2 may show the publisher connecting and leaving, but there is no change in retained data. The dashboard can stay quiet about the temperature while live delivery works perfectly.

**Terminal 4.** Now ask the broker to retain a vent request.

```bash
mqttcli \
    --config-file "" \
    in-mqtt \
        --disabled=false \
        remote \
            --host 127.0.0.1 \
            --port 18883 \
        socket \
            --retry=false \
            --reconnect=false \
        session \
            --qos 1 \
        pub \
            --topic greenhouse/vent/roof/set \
            --message 80 \
            --retain=true
```

Look for a `retained-message-set` event in terminal 2 with topic `greenhouse/vent/roof/set` and size 2. Compare the panel in your browser. The already connected reader in terminal 3 receives the live `80` with `Retain: false`. Restart that reader. Does the flag change to `true` on the saved copy?

**Terminal 4.** Before allowing a restricted role near this listener, verify that it cannot clear the value. On this isolated broker the following request supplies a foreign browser origin. Expect HTTP 403. The name is a header value, so this test contacts only the local broker.

```bash
curl -sS -w '%{http_code}\n' \
    -H 'Origin: https://other.invalid' \
    -H 'Content-Type: application/json' \
    --data '{"topic":"greenhouse/vent/roof/set"}' \
    http://127.0.0.1:18080/api/mqtt/release
```

In terminal 2 press Ctrl+C and repeat the curl command from the start of this chapter. The snapshot should still contain `80`. The browser check alone cannot protect the service. A command-line client can omit the origin. For a real boundary repeat the test on a private replica through the restricted account’s proxy, without the Origin header. Require a denial and unchanged state before accepting that policy. See the [administration contract](reference/README.md#dashboard-administration).

Apply the same control to a monitoring account. On a private replica, grant access only to the intended event path and deny the four POST routes. Use a disposable client and retained test topic. Across the denied requests, expect the client to stay connected, its filters to remain unchanged and a new reader to recover the same retained value. A 403 without the state checks proves only that one HTTP request was denied.

Finish with the empty retained publication from [Remove a snapshot](quickstart.md#4-remove-a-snapshot) in terminal 4. Look for an empty publication in terminal 3 and `retained-message-deleted` in terminal 2. A fresh reader waits for the next value. The event stream can mark binary data for display without showing the bytes. Check original bytes with a binary-aware MQTT consumer.

If curl still sees updates while the browser stalls, check proxy buffering and idle timeouts. A reopened stream starts with the current snapshot. It cannot replay every missed event. Stop terminal 3 and terminal 2 with Ctrl+C, close the page, then stop terminal 1. Leave the shells open.

## 3. Rehearse a restart

How can you tell whether a value came from disk or from a sensor that sent it again? In this test the sensor will publish only once. **Terminal 1.** At the repository root, create a private directory for this run and start a fresh broker. This time you give it a file in which to save its state at shutdown.

```bash
umask 077
mkdir -p ../mqtt-work
state_dir=$(mktemp -d "$PWD/../mqtt-work/broker.XXXXXXXX")
mqttbroker \
    --config-file mqttbroker/docs/examples/private.conf \
    broker \
        --mqtt-session-store "$state_dir/lab-session.json"
```

**Terminal 2.** Run the MQTTCLI publisher from chapter 2 once. Wait for it to finish. In terminal 1 stop the broker with Ctrl+C and wait for the shell prompt. Stay in terminal 1 for the following checks. This is the shell that knows the value of `state_dir`.

```bash
test -s "$state_dir/lab-session.json"
jq -e 'has("retain_tree")' "$state_dir/lab-session.json"
cp -p "$state_dir/lab-session.json" "$state_dir/lab-session.backup"
```

Expect `true` and an exit status of zero from jq. If the file or key is missing, stop and check the ownership, configured filename, retained flag and shutdown log before changing the service. Keep the backup separate. On startup the broker consumes the working file after opening it, even when it cannot parse the contents. A crash can also leave you without a fresh snapshot.

**Terminal 1.** Repeat only the `mqttbroker` command above, starting at its first line and ending at `lab-session.json`. Running `mktemp` again would point the broker at a new, empty directory. In terminal 3 start the vent subscriber from [A target has a lifetime](quickstart.md#3-a-target-has-a-lifetime). If it receives `80` before you publish anything else, you have verified recovery of retained data. Stop that subscriber.

Now check the other state a site depends on. In terminal 3 start the [archive reader](user-guide.md#3-decide-what-survives-a-disconnect). After `r: 1` stop it with Ctrl+C. Leave it offline. In terminal 2 publish the ordinary `34.8` temperature at level 1. Wait for `PUBACK received`. Stop terminal 1 normally. Before restarting, inspect all three structures and preserve another closed copy.

```bash
jq -e 'has("retain_tree") and has("subscription_tree")
       and has("session_store")' "$state_dir/lab-session.json"
cp -p "$state_dir/lab-session.json" "$state_dir/archive.backup"
```

Expect `true`. Restart the same broker command and the same archive reader. Look for `Session present: 1` and `34.8` without another publication. That result depends on the client identity and its saved subscription. Change the ID and the ordinary reading should be absent. Stop the reader and then the broker.

If recovery fails, stop clients and broker before replacing the working file with a copy of the matching backup. Preserve the failed file if one remains. Recheck with the sensor disconnected. A restored request can be stale. Review pending actions before reconnecting equipment.

## 4. Plan a site upgrade

For remote WebSocket clients, check the bind address before switching binaries. The HTTP and HTTPS IP listeners default to loopback. Keep that setting when using a local proxy. For a separate, authenticated gateway choose a private address explicitly under `in-http local --host` or the matching TLS or IPv6 listener. Limit network access to the gateway and deny administrative routes there. Verify the approved upgrade, a new MQTT reading and a blocked management request from the restricted side. Also restrict the Unix socket directory and disable unused listeners.

Capture the active configuration, binary versions, plugin locations and the number of active sessions. Stop upstream publishers, watch the subscriber settle, then stop the service with a generous shutdown timeout. Preserve the closed file and its ownership. Test restoration with a copy in isolation before changing any service path.

Start the new broker first, then storage, bridges and transformation services, then writers. Compare one retained sample with one new event. For a rollback restore a consistent binary, plugin and configuration set with the matching state copy. Reconcile any changes made since the backup separately.

Run the [supervised service](../../docs/guides/deployment.md#service-supervision) under its own account. Give it read access to configuration, certificates, rules and web files, and write access to its private state directory. Prevent concurrent writers and delay automatic restart while restoring a snapshot. Recheck the bound addresses after every change. Follow the [TLS exercise](../../docs/guides/deployment.md#configure-tls) for trust and certificate checks before allowing remote peers.

If an archive goes offline, measure the duration and message rate. Ten level 1 messages per second for an hour can leave 36,000 messages in one session. Watch process memory, storage for the shutdown file and the time it takes the reader to catch up. The offline queue has no configured count or byte cap here. Socket write limits govern a different stage. If recovery falls behind, slow producers and reconnect the intended consumer before admitting more traffic. Clearing its session discards the backlog.

Inspect mapping and bridge routes when CPU or traffic rises suddenly. Stop the offending input first. Keep diagnostic captures private. At the default Info level, SNode.C can log payload bytes while matching subscriptions and again for each receiving session.

At Debug the MQTT WebSocket adapter can also dump incoming frames, including a client's CONNECT credentials. To limit all three components to warnings and more serious events, stop the test broker and repeat chapter 2 with this command in terminal 1.

```bash
mqttbroker \
    --config-file mqttbroker/docs/examples/dashboard.conf \
    --log-component-level=iot.mqtt.broker=3,iot.mqtt.session=3 \
    --log-component-level=iot.mqtt.websocket=3
```

Check that terminal 3 receives the temperature and terminal 1 shows no byte dump of the reading. Look for fragments when checking longer messages. Keep Trace off for real identities. Even with all three limits, raw CONNECT packets can reveal credentials. The dashboard password mask applies only to its events.
