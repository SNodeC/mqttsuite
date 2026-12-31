# MQTTCLI — Operator’s Guide

*Diagnose connections and run safe probes*

Copyright © 2026 Volker Christian · [me@vchrist.at](mailto:me@vchrist.at)

MQTTCLI can verify a delivery path independently of a dashboard. A native publisher and a WebSocket reader can share one broker. The dashboard tracks retained state over a separate channel, so its panel can stay unchanged during live traffic.

Use a separate test host with the MQTTBroker dashboard, MQTTCLI with WebSocket support and the [Quickstart](quickstart.md) files.

![Where does the trace stop?](figures/operator-guide.svg)

## 1. Compare transport paths

Open three terminals at the repository root. Stop the previous private broker. Check `mqttbroker/docs/examples/dashboard.conf` for native MQTT on loopback port 18883 and HTTP on loopback port 18080. Confirm both are free with `ss -ltn`.

**Keep administration private.** Management routes let callers disconnect clients, change subscriptions and clear saved values. Event streams expose client and message details. Forward only the approved WebSocket upgrade route for remote MQTT users. Verify denial of the [management calls](../../mqttbroker/docs/reference/README.md#dashboard-administration) before opening a proxy.

As an ordinary user start the broker in terminal 1.

```bash
mqttbroker --config-file mqttbroker/docs/examples/dashboard.conf
```

Check for `listener started` on `in-mqtt` and `in-http`. In terminal 2 verify both addresses with `ss -ltn`. Ask the HTTP listener to upgrade a connection to MQTT over WebSocket.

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
            --topic 'workshop/#'
```

Wait for `r: 0`, the default quality of service (QoS) grant. A reply of 128 is a refusal. In terminal 3 run the assignment to `reading` and the native publication in [Send the machine report](quickstart.md#2-send-the-machine-report). Seeing five numbers in terminal 2 verifies the path across transports.

A successful page fetch can coexist with a failed upgrade. Verify the upgrade, subprotocol `mqtt` and WebSocket plugins at both ends. HTTP and HTTPS IP bindings default to loopback. Use an approved gateway for remote clients and complete [the broker upgrade checks](../../mqttbroker/docs/operator-guide.md#4-plan-a-site-upgrade) before changing bindings.

For IPv6 pair the listener with its `in6-` instance and an explicit destination such as `::1`. For Unix sockets use `un-mqtt remote --sun-path` with a private directory. Enable the corresponding listener first. The dashboard profile disables both alternatives.

## 2. Bound a scheduled probe

A job scheduled every minute can overlap an earlier attempt if the broker is unreachable. Disable initial retry and reconnection separately. Bound the entire run with GNU timeout to cover slow connections too.

Keep terminal 1 running. Stop the WebSocket reader with Ctrl+C and start the [factory reader](user-guide.md#1-read-one-level-at-a-time) on `factory/+`. After its grant run the probe in terminal 3.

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

Immediately run `echo "$?"`. At QoS 0 a zero status indicates local submission and normal exit. The broker sends no acknowledgement. Verify `705 kPa` on `factory/pressure` in terminal 2.

Stop the reader and publish `706 kPa`. The publisher can still exit with zero. Restart the reader. After `r: 0` the missed reading should be absent. Send `707 kPa` and verify delivery. Switch the sender to `--qos 1` and check for `PUBACK received` from the broker as well as independent receipt.

Expect nonzero status on connection failure without retries or on refusal. On a private host follow [Configure TLS](../../docs/guides/deployment.md#configure-tls) through [the two MQTTCLI issuer checks](../../docs/guides/deployment.md#confirm-mqtt-delivery-with-both-certificates). Keep the observer connected. For each wrong issuer require a certificate diagnostic, nonzero publisher status and no receipt. Restore both trust settings and deliver a fresh marker before shutting down.

After ten seconds expect 124 on timeout or possibly 137 after a forced kill. Launch failures can return 126 or 127. Use a distinct value on a harmless topic for every run. The broker may have accepted a timed-out request, so check the observer before retrying.

## 3. Separate credentials and evidence

Create a private directory under `../mqtt-work` with `umask 077`. Only the service account should read its configuration and private key. Set `in-mqtts.session.username` and `in-mqtts.session.password` in that file only for brokers requiring them. MQTTBroker provides neither username checks nor per-topic permissions. Give the observer and job different client IDs.

Select ports explicitly as in the [TLS exercise](../../docs/guides/deployment.md#configure-tls). Direct TLS for IPv4 and IPv6 starts at 1883 for MQTTCLI and 8883 for MQTTBroker. The `--sni` option requests a name without enforcing a certificate name match. A separate name check verifies only its own connection. Enforce required hostname checks on the actual data path. Rehearse both a trusted client and one with the wrong issuer before requiring mutual TLS.

Use `--command-line=active` only with sanitised profiles because settings can disclose secrets. MQTTCLI displays payloads. Broker Info can include message bytes. At Debug, WebSocket frames can expose broker-side credentials and client-side payloads. Apply [component limits](../../docs/guides/deployment.md#read-the-logs), disable Trace for real identities and restrict logs, recordings and backups. Check clock alignment before comparing times.

For suspected corruption, compare original bytes in a storage consumer. The terminal can reformat JSON, wrap text and add metadata. Its log cannot reliably reproduce the original document.

## 4. Restore an observer

If reconnects begin after adding a display, compare IDs. Two readers can repeatedly displace each other. Stop the duplicate, assign a unique ID and wait for both grants. Repeat the pressure publication and check both displays. For offline recovery follow [the session exercise](../../mqttbroker/docs/user-guide.md#3-decide-what-survives-a-disconnect).

Run continuous observers under a [supervisor](../../docs/guides/deployment.md#service-supervision). Record the grant and compare sample age with the expected reporting interval. Process uptime alone cannot detect a broken subscription. Bound one-shot runs and avoid automatic restart after uncertain delivery.

Before upgrading, pause scheduled work, record versions and protect configuration, trust files and the test marker. Replace the executable and matching plugins together. The broker owns persistent sessions. MQTTCLI has no local session file to restore. On a missed marker restore the matching executable, plugins and configuration. Verify a new grant and marker before resuming.

After certificate rotation test acceptance and rejection. After library changes check native TCP and WebSocket separately. For a changed script, inspect effective settings and verify a harmless marker at the reader before scheduling. Stop test clients before the private broker with Ctrl+C.
