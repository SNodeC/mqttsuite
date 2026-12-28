# MQTTCLI — Operator’s Guide

*Diagnose connections and run safe probes*

Copyright © 2026 Volker Christian · [me@vchrist.at](mailto:me@vchrist.at)

Use MQTTCLI to locate the first failing boundary. A DNS failure, an HTTP upgrade refusal, a rejected MQTT session and a mismatched topic can all look like an empty terminal.

![Where does the trace stop?](figures/operator-guide.svg)

## 1. Compare transport paths

Stop any previous demonstration broker. Start the dashboard configuration from the repository root.

```bash
mqttbroker --config-file mqttbroker/docs/examples/dashboard.conf
```

In a second terminal subscribe over WebSocket.

```bash
mqttcli \
    --config-file /dev/null \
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

Use the Quickstart publisher over native TCP in terminal 3. Both connections reach the same broker. Expect the measurement in the WebSocket reader. A working browser page only proves HTTP; check upgrade support, client and server plugins and the `mqtt` subprotocol when this test fails.

For IPv6 use a matching `in6-` instance and an explicit remote address such as `::1`. For Unix use `un-mqtt remote --sun-path` and a socket path in a private directory. Confirm the listener is enabled. The dashboard profile deliberately disables these alternatives.

## 2. Bound a scheduled probe

For a one-shot publisher disable reconnect. The initial connect may still retry. A scheduler can impose a deadline with GNU timeout. In a private test shell use this example only with an observer on `factory/+` and a broker on 18883.

```bash
timeout 10s mqttcli \
    --config-file /dev/null \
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

A timeout usually returns 124. Read stderr and the observer together. The broker may have accepted the publication before the deadline. Classify that case as uncertain. Never retry a consequential command based only on the process exit code. For a health check prefer a synthetic value with a unique correlation ID on a reserved topic.

## 3. Separate credentials and evidence

Prepare a private configuration with `umask 077`. Store `in-mqtts.session.username` and `in-mqtts.session.password` only in the protected file where required. Restrict its parent directory too. Use the [TLS exercise](../../docs/guides/deployment.md#configure-tls) for certificate chain, trust and listener isolation.

Read `--command-line=active` only on a sanitized profile. Debug logs and command output can contain payloads or credentials. Capture a bounded interval and restrict the file. Compare the timestamp at the producer with the timestamp at the observer. Network and application delays are both in that difference.

If output seems corrupted, compare original bytes in a storage consumer. The terminal formatter parses JSON, wraps text and adds log metadata. Parsing the log as the original JSON document is unreliable.

## 4. Restore an observer

On reconnect inspect the returned session state and grants. Two running readers with the same client ID can disconnect each other repeatedly. Stop only the duplicate you own, assign distinct IDs and repeat the subscription.

After a certificate rotation verify both a successful peer and a rejected test peer. After a library update test WebSocket separately from native TCP. When upgrading an automation script, inspect its effective settings, send a harmless marker and compare receiver output before enabling scheduled work.
