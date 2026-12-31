# MQTTCLI — Operator’s Guide

*Diagnose connections and run safe probes*

[Guide collection](README.md) · [Install MQTTCLI](../README.md#installation) · [Examples](examples/) · [Next · System Guide](system-guide.md)

Copyright © 2026 Volker Christian · [me@vchrist.at](mailto:me@vchrist.at)

A greenhouse display uses MQTT over WebSocket and has stopped showing measurements. Can a second reader on the same transport receive a known report? Start a native MQTT publisher and listen over WebSocket. The broker’s own dashboard uses a different channel for retained values. Its panel can remain unchanged while this ordinary report reaches the display.

Use a separate test host. You will need MQTTBroker with its dashboard, MQTTCLI with WebSocket support and the files from the [Quickstart](quickstart.md).

**Predict before you start.** When a scheduled job times out, what evidence would justify another attempt?

## 1. Compare transport paths

Open three terminals at the top of the repository. Stop the private demonstration broker if it is still running. In `mqttbroker/docs/examples/dashboard.conf` check the native listener on loopback port 18883 and the HTTP listener on loopback port 18080. Confirm both ports are free with `ss -ltn`.

**Keep this administration listener private.** Visitors who can reach the management routes can disconnect clients, change subscriptions and clear retained messages. The event streams expose client and message data. A remote MQTT client needs just the approved upgrade route. Test denial of the [management calls](../../mqttbroker/docs/reference/README.md#dashboard-administration) before exposing any proxy.

In terminal 1 start the broker as an unprivileged user. Look for `listener started` for `in-mqtt` and `in-http`. In terminal 2 confirm both addresses with `ss -ltn`.

```bash
mqttbroker --config-file mqttbroker/docs/examples/dashboard.conf
```

**Terminal 2.** Use the WebSocket reader below. It asks the HTTP listener to switch this connection to MQTT. Wait for `r: 0` before publishing. The reader is using the default level 0. If you see 128 the broker refused the subscription.

```bash
mqttcli \
    --config-file "" \
    in-wsmqtt \
        --disabled=false \
        remote \
            --host 127.0.0.1 \
            --port 18080 \
        http \
            --target /ws \
        sub \
            --topic 'greenhouse/#'
```

**Terminal 3.** Open [Send the morning report](quickstart.md#2-send-the-morning-report). Run both the assignment to `reading` and the MQTTCLI publication from the repository root. Terminal 2 should display the five numbers. Although the sender used native TCP and the reader used WebSocket, they reached the same broker.

If the web page opens but no reading arrives, look for a successful HTTP upgrade and the `mqtt` subprotocol. Check that the client and server both have their WebSocket plugins. A browser can fetch an ordinary page even when this upgrade fails.

The HTTP and HTTPS IP listeners default to loopback. A remote WebSocket deployment needs an approved gateway. See [the broker upgrade checks](../../mqttbroker/docs/operator-guide.md#4-plan-a-site-upgrade) before changing any binding. For IPv6 use a matching `in6-` instance and an explicit remote address such as `::1`. For Unix use `un-mqtt remote --sun-path` and a socket path in a private directory. Confirm the listener is enabled. The dashboard profile deliberately disables these alternatives.

## 2. Bound a scheduled probe

Suppose a scheduler starts the gauge every minute while the broker is unreachable. The previous job could still be trying to connect when the next one starts. Disabling reconnect prevents a new attempt after a disconnect. Disable initial retry separately. A slow connection can still overrun its time slot, so use GNU timeout to bound the job as a whole.

Leave the broker running in terminal 1. In terminal 2 stop the WebSocket reader with Ctrl+C and start the [factory reader](user-guide.md#1-read-one-level-at-a-time) on `factory/+`. Once the broker grants the subscription, run this job in terminal 3.

```bash
timeout -k 2s 10s mqttcli \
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
            --qos 0 \
        pub \
            --topic factory/pressure \
            --message '705 kPa'
```

In terminal 3 run `echo "$?"` immediately after the job. At QoS 0 a zero means MQTTCLI submitted the publication and the process returned normally. The broker sends no acknowledgement. Require `705 kPa` on `factory/pressure` in terminal 2 as independent evidence of receipt.

Try a control. Stop the reader and send `706 kPa`. The publisher can still exit with zero. Restart the reader, wait for `r: 0` and check that the ordinary `706 kPa` was missed. Send `707 kPa` to prove the reader is working. Then change `--qos 0` to `--qos 1` on the sender. Look for `PUBACK received`. That response comes from the broker, while the independent display still proves receipt.

A failed connection with retries disabled or a refused action should give a nonzero result. On a private host follow [Configure TLS](../../docs/guides/deployment.md#configure-tls) through [the two MQTTCLI issuer checks](../../docs/guides/deployment.md#confirm-mqtt-delivery-with-both-certificates). Leave the observer connected. For each wrong issuer require a certificate diagnostic, a nonzero publisher exit and no matching receipt. Restore both trust settings and send a fresh marker before stopping the test broker.

If the job exceeds ten seconds, GNU timeout normally returns 124. It can return 137 after a forced kill. A launch failure can return 126 or 127. The broker might already have accepted a timed-out request. Check the observer before sending again. Give each run a distinct value on a harmless test topic.

## 3. Separate credentials and evidence

Create a private working directory under `../mqtt-work` with `umask 077`. The dedicated service account should be the only reader of its configuration and private key. Store `in-mqtts.session.username` and `in-mqtts.session.password` in that file only where the receiving broker requires credentials. MQTTBroker itself has no username check or per-topic access control. Use distinct client IDs for the scheduled job and observer.

Follow the [TLS exercise](../../docs/guides/deployment.md#configure-tls). Select ports explicitly. For IPv4 and IPv6 MQTTCLI starts direct TLS at 1883 and MQTTBroker at 8883. The `--sni` option requests a server name without enforcing a certificate name match. A separate name check covers only its own connection. If the deployment requires hostname validation, enforce it on the actual data path. Rehearse a trusted client and a client signed by the wrong issuer before requiring mutual TLS.

Use `--command-line=active` only with a sanitized profile. Configuration displays can include secrets. MQTTCLI intentionally shows subscribed payloads. The broker can dump message bytes at Info. At Debug, incoming WebSocket frames can expose credentials on the broker and payloads on a client. Apply the [component limits](../../docs/guides/deployment.md#read-the-logs) and keep Trace off for real identities. Restrict access to logs, terminal recordings and backups. Compare timestamps only after checking clock alignment.

If output seems corrupted, compare original bytes in a storage consumer. The terminal formatter parses JSON, wraps text and adds log metadata. Parsing the log as the original JSON document is unreliable.

## 4. Restore an observer

Suppose the pressure display starts reconnecting every few seconds after a replacement display comes online. Check the client IDs first. If the two readers share an ID, each connection can displace the other. Stop the duplicate test reader, give it its own ID and wait for both subscriptions to settle.

Repeat the pressure publication in chapter 2. If both displays show the new value, you have checked live delivery. To check a reader that must also receive readings sent during a disconnection, follow [the session exercise](../../mqttbroker/docs/user-guide.md#3-decide-what-survives-a-disconnect).

Use a [supervisor](../../docs/guides/deployment.md#service-supervision) for a continuous observer. Record the grant and the age of the last known sample. Compare that age with the expected reporting interval. A live process can have a broken subscription. For one-shot publishers bound the job and avoid a restart policy that repeats an action after uncertain delivery.

Before an upgrade, stop the scheduled job, record versions, protect the configuration, trust files and test marker, then update the executable and its matching plugins together. MQTTCLI has no local session file to restore. The broker owns retained sessions. If the new observer fails to receive the marker, restore the matching executable, plugins and configuration as a set. Recheck the grant and a new marker before enabling jobs.

After a certificate rotation verify both a successful peer and a rejected test peer. After a library update test WebSocket separately from native TCP. When upgrading an automation script, inspect its effective settings, send a harmless marker and compare receiver output before enabling scheduled work. Stop the test clients first, then the private broker with Ctrl+C.
