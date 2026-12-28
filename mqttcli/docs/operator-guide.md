# MQTTCLI — Operator’s Guide

*Diagnose connections and run safe probes*

Copyright © 2026 Volker Christian · [me@vchrist.at](mailto:me@vchrist.at)

A dashboard opens in the browser, but its MQTT readings never change. The web page and the readings may reach it by different routes. Send a known measurement over a plain MQTT connection and listen for it over WebSocket. That one exchange tells you more than repeatedly refreshing the page.

Use a separate test host. You will need MQTTBroker with its dashboard, MQTTCLI with WebSocket support and the files from the [Quickstart](quickstart.md).

![Where does the trace stop?](figures/operator-guide.svg)

## 1. Compare transport paths

Open three terminals at the top of the repository. Stop the private demonstration broker if it is still running. In terminal 1 start the dashboard configuration. The same broker will now accept a native MQTT connection on port 18883 and a WebSocket connection on port 18080.

```bash
mqttbroker --config-file mqttbroker/docs/examples/dashboard.conf
```

**Terminal 2.** Use the WebSocket reader below. It asks the HTTP listener to switch this connection to MQTT. Wait for the broker to accept the subscription before you open the publisher terminal.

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

For IPv6 use a matching `in6-` instance and an explicit remote address such as `::1`. For Unix use `un-mqtt remote --sun-path` and a socket path in a private directory. Confirm the listener is enabled. The dashboard profile deliberately disables these alternatives.

## 2. Bound a scheduled probe

Suppose a scheduler starts the gauge every minute while the broker is unreachable. The previous job could still be trying to connect when the next one starts. Disabling reconnect prevents a new attempt after a disconnect. The first connection can still retry, so this example uses GNU timeout to limit the entire job.

Leave the broker running in terminal 1. In terminal 2 stop the WebSocket reader with Ctrl+C and start the [factory reader](user-guide.md#1-read-one-level-at-a-time) on `factory/+`. Once the broker grants the subscription, run this job in terminal 3.

```bash
timeout 10s mqttcli \
    --config-file "" \
    in-mqtt \
        --disabled=false \
        remote \
            --host 127.0.0.1 \
            --port 18883 \
        socket \
            --reconnect=false \
        session \
            --qos 0 \
        pub \
            --topic factory/pressure \
            --message '705 kPa'
```

Look for `705 kPa` on `factory/pressure` in terminal 2. In terminal 3 run `echo "$?"` immediately after the job. A zero tells you the job finished successfully. At QoS 0 the sender receives no publication acknowledgement, so the reader is your evidence of delivery.

If the job reaches its time limit, GNU timeout normally returns 124. The broker could already have received the message. Check the reader before you decide whether to send it again. A scheduled health check is easier to interpret if each run sends a distinct number on a test topic.

## 3. Separate credentials and evidence

Prepare a private configuration with `umask 077`. Store `in-mqtts.session.username` and `in-mqtts.session.password` only in the protected file where required. Restrict its parent directory too. Use the [TLS exercise](../../docs/guides/deployment.md#configure-tls) for certificate chain, trust and listener isolation.

Read `--command-line=active` only on a sanitized profile. Debug logs and command output can contain payloads or credentials. Capture a bounded interval and restrict the file. Compare the timestamp at the producer with the timestamp at the observer. Network and application delays are both in that difference.

If output seems corrupted, compare original bytes in a storage consumer. The terminal formatter parses JSON, wraps text and adds log metadata. Parsing the log as the original JSON document is unreliable.

## 4. Restore an observer

Suppose the pressure display starts reconnecting every few seconds after a replacement display comes online. Check the client IDs first. If the two readers share an ID, each connection can displace the other. Stop the duplicate test reader, give it its own ID and wait for both subscriptions to settle.

Repeat the pressure publication in chapter 2. If both displays show the new value, you have checked live delivery. To check a reader that must also receive readings sent during a disconnection, follow [the session exercise](../../mqttbroker/docs/user-guide.md#3-decide-what-survives-a-disconnect).

After a certificate rotation verify both a successful peer and a rejected test peer. After a library update test WebSocket separately from native TCP. When upgrading an automation script, inspect its effective settings, send a harmless marker and compare receiver output before enabling scheduled work.
