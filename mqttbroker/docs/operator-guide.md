# MQTTBroker — Operator’s Guide

*Operate a private broker and recover its state*

Copyright © 2026 Volker Christian · [me@vchrist.at](mailto:me@vchrist.at)

A grower reports that the replacement display is blank. You can open the broker’s dashboard, but that tells you little about the display. Does the broker see the client? Did the client subscribe to the right topic? Is there still a saved value to send it?

Use the local dashboard to watch a retained value appear. Then restart the broker and check whether a new subscriber can read it. Work on an isolated test host so the exercise cannot interrupt another reader.

![A restart you can verify](figures/operator-guide.svg)

## 1. Inventory the attack surface

Open `mqttbroker/docs/examples/dashboard.conf` in the checkout. The file selects a private MQTT listener on 18883 and a web listener on 18080. Use a full native build with dashboard assets. With both ports free, open terminal 1 at the top of the repository and start the broker.

```bash
mqttbroker --config-file mqttbroker/docs/examples/dashboard.conf
```

In terminal 2 run `ss -ltn` and look for the two addresses on `127.0.0.1`. Open `http://127.0.0.1:18080/` in a browser on this machine. Leave the dashboard visible while you work.

If MQTT works but the page is missing, check `broker --html-root` and the installed assets. The same HTTP listener accepts WebSocket upgrades. If a proxy forwards every path to it, people who only need MQTT may also be able to inspect the dashboard.

CONNECT credentials are not checked against an account database and no per-topic ACL is enforced. Isolate clients by trust domain. For a remote site use an authenticated boundary and tested TLS identity. Keep administrative traffic separate and restrict access to logs and backups. Test a rejected connection before trusting the boundary.

## 2. Observe delivery

**Terminal 2.** A browser draws the dashboard from data supplied by the broker. To see the updates as they arrive, ask for the event stream with curl. The `Accept` header selects events. An ordinary page request can take you back to the dashboard.

```bash
curl -N -H 'Accept: text/event-stream' http://127.0.0.1:18080/api/mqtt/events
```

Read the initial snapshot and leave the stream running. In terminal 3 publish a retained value.

```bash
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
            --topic greenhouse/vent/roof/set \
            --message 80 \
            --retain=true
```

In terminal 2 find the change for `greenhouse/vent/roof/set`. The payload `80` has two bytes. In terminal 3 run the **subscriber** from [A target has a lifetime](quickstart.md#3-a-target-has-a-lifetime). You should see `80` even though that reader joined after the publication. Now compare the value with the one in your browser.

A live temperature report can reach the same dashboard without adding a retained value. For a binary payload the dashboard can show a label. If the bytes themselves matter, read them through an MQTT client.

If a browser stops updating while curl still receives events, check the browser connection and any proxy buffering or idle timeouts. To finish the exercise, press Ctrl+C in terminal 3, then terminal 2 and finally terminal 1. Leave the shells open.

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
jq -S --indent 4 'keys' "$state_dir/lab-session.json"
cp -p "$state_dir/lab-session.json" "$state_dir/lab-session.backup"
```

Look for retained data in the saved document. Keep the backup separate. On startup the broker consumes the working file after opening it, even when it cannot parse the contents. A crash can also leave you without a fresh snapshot.

**Terminal 1.** Repeat only the `mqttbroker` command above, starting at its first line and ending at `lab-session.json`. Running `mktemp` again would point the broker at a new, empty directory. In terminal 3 start the vent subscriber again. If it receives `80` before you publish anything else, you have verified recovery. Stop the subscriber and broker with Ctrl+C.

## 4. Plan a site upgrade

Capture the active configuration, binary versions, plugin locations and the number of active sessions. Stop upstream publishers, watch the subscriber settle, then stop the service with a generous shutdown timeout. Preserve the closed file and its ownership. Test restoration with a copy in isolation before changing any service path.

Start the new broker first, then storage, bridges and transformation services, then writers. Compare one retained sample with one new event. For a rollback restore a consistent binary, plugin and configuration set with the matching state copy. Reconcile any changes made since the backup separately.

When a reader reports gaps, check the exact grant, disconnect times, session policy and queue limits. If CPU or log volume rises abruptly, inspect feedback between mappings and bridges. Stop the offending input before restarting an entire site. Avoid collecting payload traces longer than needed.
