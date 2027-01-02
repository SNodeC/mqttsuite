# MQTTBroker — Operator’s Guide

*Operate a private broker and recover its state*

Copyright © 2026 Volker Christian · [me@vchrist.at](mailto:me@vchrist.at)

MQTTBroker exposes message delivery and administration on separately configured listeners. A working dashboard establishes access to its web listener. To diagnose a missing value, verify the client connection, its subscription and the saved value independently.

Use an isolated host for the following checks. You will observe a retained publication through both interfaces and recover it after an orderly restart without interrupting other clients.

![A restart you can verify](figures/operator-guide.svg)

## 1. Inventory the attack surface

Install `mqttbroker` and `mqttcli` and open the matching source tree as in the [Quickstart](quickstart.md#1-start-in-isolation). Use an unprivileged account on private Linux with `ss`, curl, jq, a browser and the dashboard assets installed.

**Restrict the web listener to administrators.** Its management routes allow callers to disconnect clients, change subscriptions and clear retained messages. Both event streams disclose client details, Will data and retained values. Other local processes can reach loopback. For WebSocket users, expose only the required upgrade route through an authenticated proxy. Never forward the whole listener.

Inspect `mqttbroker/docs/examples/dashboard.conf`. It binds native MQTT to 127.0.0.1 port 18883 and HTTP to the same address on 18080. Check that both ports are free with `ss -ltn`. From the repository root in terminal 1 start the two listeners.

```bash
mqttbroker --config-file mqttbroker/docs/examples/dashboard.conf
```

In terminal 2 verify both loopback bindings with `ss -ltn`. Open `http://127.0.0.1:18080/` on the same host and leave it visible. If the page is absent, check the installed assets and `broker --html-root`. The page uses a server-sent event stream (SSE) to track changes.

MQTT credentials are accepted without an account lookup. The broker has no per-topic access control list. Separate clients with different privileges using enforced network boundaries. Test a rejected connection and a blocked management action before allowing remote use. Protect logs and snapshots even at Info.

## 2. Observe delivery

In terminal 2 request the same updates directly with curl. The Accept header selects the event stream. A normal page request can redirect to the dashboard.

```bash
curl -N -H 'Accept: text/event-stream' http://127.0.0.1:18080/api/mqtt/events
```

Leave the stream open after the initial snapshot. Start the `workshop/#` subscriber from [A live message has a moment](quickstart.md#2-a-live-message-has-a-moment) in terminal 3. After the grant send `34.8` from the same chapter in terminal 4. Terminal 3 receives the temperature. Terminal 2 may show the publisher arriving and leaving. Live delivery leaves retained data unchanged.

In terminal 4 publish the operating mode with retention so both observation paths have a change to report.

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
            --topic workshop/machine/mode \
            --message running \
            --retain=true
```

Compare the dashboard with `retained-message-set` in terminal 2. Look for `workshop/machine/mode` and size 7. Terminal 3 receives `running` live with `Retain: false`. Restart that subscriber and confirm `Retain: true`.

Before granting restricted access, test an attempted release from a foreign browser origin. Run this request in terminal 4 against the isolated broker. Only the local address receives traffic.

```bash
curl -sS -w '%{http_code}\n' \
    -H 'Origin: https://other.invalid' \
    -H 'Content-Type: application/json' \
    --data '{"topic":"workshop/machine/mode"}' \
    http://127.0.0.1:18080/api/mqtt/release
```

Expect HTTP 403. Stop curl with Ctrl+C and reopen the stream. Verify that `running` remains in the snapshot. A command-line client can omit Origin. On a private replica repeat the test without that header through the restricted account’s proxy. Require both a denial and unchanged state. See the [administration contract](reference/README.md#dashboard-administration).

A monitoring account should reach only its authorised event path. Deny all four POST routes. Test with a disposable client and retained topic. Check that the client stays connected, its filters stay intact and a fresh reader recovers the same value after each denial. The HTTP status alone establishes only the outcome of that request.

In terminal 4 clear the topic as in [Remove a snapshot](quickstart.md#4-remove-a-snapshot). Terminal 3 receives an empty publication and terminal 2 reports `retained-message-deleted`. A new subscriber waits. For binary values the stream can show a marker. Verify bytes with a binary-aware MQTT reader.

If curl keeps receiving updates while the page stalls, check proxy buffering and idle timeouts. Reopening provides a current snapshot without replaying missed events. Stop terminals 3 and 2, close the page and stop terminal 1 with Ctrl+C. Keep the shells open.

## 3. Rehearse a restart

To distinguish restored state from a publisher’s retry, publish only once. In terminal 1 create a private directory from the repository root and supply a shutdown file.

```bash
umask 077
mkdir -p ../mqtt-work
state_dir=$(mktemp -d "$PWD/../mqtt-work/broker.XXXXXXXX")
mqttbroker \
    --config-file mqttbroker/docs/examples/private.conf \
    broker \
        --mqtt-session-store "$state_dir/lab-session.json"
```

Run the chapter 2 mode publisher once in terminal 2. After it exits, stop the broker normally with Ctrl+C. Wait for the prompt. Stay in terminal 1 because that shell knows `state_dir`. Verify a nonempty file and retained tree before saving a closed copy.

```bash
test -s "$state_dir/lab-session.json"
jq -e 'has("retain_tree")' "$state_dir/lab-session.json"
cp -p "$state_dir/lab-session.json" "$state_dir/lab-session.backup"
```

Require `true` and jq exit status zero. On failure stop and inspect ownership, path, retain flag and shutdown log. Keep the backup separate. Startup consumes the working file once opened, even if parsing fails. A crash may leave no recent snapshot.

Repeat only the `mqttbroker` command ending in `lab-session.json`. Another `mktemp` would select a new directory. In terminal 3 subscribe as in [the retained mode exercise](quickstart.md#3-the-last-mode-is-remembered). Receiving `running` before any new publication verifies restoration. Stop the subscriber.

Next start the [archive reader](user-guide.md#3-decide-what-survives-a-disconnect) in terminal 3. After `r: 1` press Ctrl+C. While it is offline send the ordinary level 1 temperature `34.8` from terminal 2. Wait for `PUBACK received`. Shut down the broker normally and check all three structures before copying the file.

```bash
jq -e 'has("retain_tree") and has("subscription_tree")
       and has("session_store")' "$state_dir/lab-session.json"
cp -p "$state_dir/lab-session.json" "$state_dir/archive.backup"
```

Expect `true`. Restart the same broker and archive reader. Verify `Session present: 1` and `34.8` without a new publication. A different ID should miss the queued value. Stop the reader and then the broker.

To recover from failure, halt all clients and the broker, preserve any failed file and copy the matching backup to the working path. Test with the publisher disconnected. Restored requests may be stale. Review pending actions before reconnecting equipment.

## 4. Plan a site upgrade

Check bindings before changing binaries. HTTP and HTTPS IP listeners default to loopback, suitable for a local proxy. For a separate authenticated gateway explicitly set a private address under `in-http local --host` or its TLS or IPv6 equivalent. Permit only the gateway, deny administration there and verify the approved upgrade, a new reading and a blocked management call from the restricted side. Restrict Unix socket directories and disable unused listeners.

Record active configuration, binary versions, plugin locations and session count. Stop upstream publishers, wait for delivery to settle and allow ample shutdown time. Preserve the closed file with its ownership and rehearse isolated recovery from a copy before changing service paths.

Start the broker, then storage, bridges and transformation services, then writers. Compare a retained sample with a fresh event. Roll back binaries, plugins, configuration and matching state together. Reconcile later changes separately.

Use a dedicated account for the [supervised service](../../docs/guides/deployment.md#service-supervision). Grant read access to configuration, certificates, rules and web files and write access to private state. Prevent competing writers and suspend automatic restart during recovery. Recheck addresses after changes. Complete the [TLS exercise](../../docs/guides/deployment.md#configure-tls) before admitting remote clients.

Estimate offline queues from message rate and outage duration. Ten level 1 publications per second for an hour can leave 36,000 entries in one session. There is no configured count or byte cap here. Socket write limits apply later. Monitor memory, shutdown storage and catch-up time. If recovery lags, throttle input and reconnect the intended consumer before admitting more traffic. Clearing the session loses the backlog.

For sudden CPU or traffic increases inspect mapping and bridge routes. Stop the offending input first. Keep captures private. At Info, SNode.C can log payload bytes during matching and again for each recipient. At Debug, the MQTT WebSocket adapter can dump incoming frames including CONNECT credentials.

To restrict these three components to warnings and more serious events, repeat chapter 2 on the stopped test site using this launch in terminal 1.

```bash
mqttbroker \
    --config-file mqttbroker/docs/examples/dashboard.conf \
    --log-component-level=iot.mqtt.broker=3,iot.mqtt.session=3 \
    --log-component-level=iot.mqtt.websocket=3
```

Verify temperature delivery in terminal 3 and absence of byte dumps in terminal 1. Search for fragments of long messages too. Keep Trace off with real identities. Raw CONNECT packets can still expose credentials despite the three limits. Dashboard masking applies only to its events.
