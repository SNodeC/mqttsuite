"""Private, process-level checks for the broker, dashboard and both MQTTCLI factories."""
import contextlib
import http.client
import itertools
import json
import os
from pathlib import Path
import shlex
import signal
import socket
import subprocess
import sys
import tempfile
import time
import traceback

from broker_smoke import DASHBOARD, TOPIC, broker, connect, dashboard, event, isolated, receive, retained, send, subscribe, text, websocket_env


REPO = Path(__file__).resolve().parents[1]
CLI = Path(sys.argv[2]).resolve()
EXAMPLES = REPO / "mqttcli/docs/examples"


def admin(port, action, data, status=200, origin=""):
    headers = {"Content-Type": "application/json"}
    if origin:
        headers["Origin"] = origin
    with contextlib.closing(http.client.HTTPConnection(DASHBOARD, port, timeout=3)) as connection:
        connection.request("POST", "/api/mqtt/" + action, json.dumps(data), headers)
        with connection.getresponse() as result:
            assert result.status == status, (action, result.status)
            assert "Access-Control-Allow-Origin" not in result.headers
            if status == 200:
                assert json.load(result)["success"]


def administration(root):
    with broker(root) as (publisher, port, web_port):
        send(publisher, 0x31, TOPIC + b"held")
        send(publisher, 0xc0, b"")
        assert receive(publisher) == (0xd0, b"")
        for path in ("/api/mqtt/events", "/sse"):
            with contextlib.closing(http.client.HTTPConnection(DASHBOARD, web_port, timeout=3)) as connection:
                connection.request("GET", path, headers={"Accept": "text/event-stream", "Origin": "https://other.invalid"})
                with connection.getresponse() as result:
                    assert result.status == 403 and "Access-Control-Allow-Origin" not in result.headers

        data = {"clientId": "screen", "topic": "snodec/ci/smoke", "qos": 0}
        with connect(port, "screen") as client:
            for action in ("disconnect", "subscribe", "unsubscribe", "release"):
                admin(web_port, action, data, 403, "https://other.invalid")
                admin(web_port, action, {}, 400)
            for qos in (-1, 3, 256, "1", None):
                admin(web_port, "subscribe", dict(data, qos=qos), 400)
            admin(web_port, "release", {"topic": "invalid/+"}, 400)
            admin(web_port, "disconnect", {"clientId": "absent"}, 404)

            send(client, 0xc0, b"")
            assert receive(client) == (0xd0, b"")
            admin(web_port, "subscribe", data, origin=f"http://{DASHBOARD}:{web_port}")
            assert receive(client) == (0x31, TOPIC + b"held")
            admin(web_port, "unsubscribe", data)
            admin(web_port, "release", data)
            send(client, 0xc0, b"")
            assert receive(client) == (0xd0, b"")

            # A late close on the original connection must leave its successor addressable.
            with connect(port, "screen") as replacement:
                admin(web_port, "subscribe", data)
                send(publisher, 0x30, TOPIC + b"replacement")
                assert receive(replacement) == (0x30, TOPIC + b"replacement")
                admin(web_port, "disconnect", data)
                assert replacement.recv(1) == b""
    print("Management isolation, invalid inputs, same-origin actions and client takeover passed")


def availability(root):
    with broker(root) as (monitor, port, http):
        with dashboard(http) as stream:
            subscribe(monitor)
            assert event(stream, "client-subscribed")["topic"] == "snodec/ci/smoke"
            for abrupt in (False, True):
                with connect(port, "source", 0x26, TOPIC + text("offline")) as sensor:
                    assert event(stream, "client-connected")["willRetain"]
                    send(sensor, 0x30, TOPIC + b"34.8")
                    assert receive(monitor) == (0x30, TOPIC + b"34.8")
                    send(sensor, 0x31, TOPIC + b"online")
                    assert receive(monitor) == (0x30, TOPIC + b"online")
                    retained(stream, b"online")
                    if not abrupt:
                        send(sensor, 0xe0, b"")
                if abrupt:
                    assert receive(monitor) == (0x30, TOPIC + b"offline")
                    retained(stream, b"offline")
                assert event(stream, "client-disconnected")["clientId"] == "source"

                expected = b"offline" if abrupt else b"online"
                with dashboard(http, "/sse") as reopened:
                    event(reopened, "client-subscribed")
                    retained(reopened, expected)
                with connect(port, "late") as reader:
                    subscribe(reader, expected)
                    send(reader, 0xe0, b"")
                event(stream, "client-connected")
                event(stream, "client-subscribed")
                event(stream, "client-disconnected")
    print("Transient reading, retained state, normal exit, retained Will, live and reopened streams passed")


def archive(root):
    with broker(root) as (sensor, port, http):
        with dashboard(http) as stream:
            with connect(port, "archive", 0) as reader:
                send(reader, 0x82, b"\x00\x01" + text("snodec/#") + b"\x00" + TOPIC + b"\x01")
                assert receive(reader) == (0x90, b"\x00\x01\x00\x01")
                send(sensor, 0x30, TOPIC + b"live")
                assert receive(reader) == (0x30, TOPIC + b"live")
                send(reader, 0xe0, b"")
            for kind in ("client-connected", "client-subscribed", "client-subscribed", "client-disconnected"):
                event(stream, kind)
            send(sensor, 0x30, TOPIC + b"drop")
            send(sensor, 0x32, TOPIC + b"\x00\x02" + b"queue")
            assert receive(sensor) == (0x40, b"\x00\x02")
            send(sensor, 0x31, text("independent") + b"saved")
            event(stream, "retained-message-set")
            send(sensor, 0xe0, b"")

    image = json.loads((root / "session.json").read_text())
    assert {"retain_tree", "session_store", "subscription_tree"} <= image.keys()

    with broker(root) as (_, port, _):
        with connect(port, "archive", 0, present=True) as reader:
            header, data = receive(reader)
            assert header == 0x32 and data.startswith(TOPIC) and data[len(TOPIC) + 2:] == b"queue"
            send(reader, 0x40, data[len(TOPIC):len(TOPIC) + 2])
            send(reader, 0xc0, b"")
            assert receive(reader) == (0xd0, b"")
            send(reader, 0xe0, b"")
        with connect(port, "other") as fresh:
            subscribe(fresh)
            send(fresh, 0xc0, b"")
            assert receive(fresh) == (0xd0, b"")
    print("Overlapping grants, QoS cap, offline queue, three-part shutdown image and resume passed")


def command(port, *options, transport="in-mqtt", log_format="text", config=""):
    host = DASHBOARD if transport in ("in-wsmqtt", "in-mqtts") else "127.0.0.1"

    return [str(CLI), "--config-file", str(config), "--log-level", "5", "--log-format", log_format,
            transport, "--disabled=false", "remote", "--host", host, "--port", str(port),
            "socket", "--retry=false", "--reconnect=false", *options]


def run(root, *args, success=True, **kwargs):
    result = subprocess.run(command(*args, **kwargs), env=websocket_env(root, CLI), cwd=root,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=5)
    assert result.returncode == (0 if success else 1), (kwargs.get("transport"), result.returncode)

    return result.stdout


def submissions(root):
    with broker(root) as (reader, port, http):
        subscribe(reader)
        publication = ["pub", "--topic", "snodec/ci/smoke", "--message", "discard"]
        for suffix in ("##", "##0x", "##1x", "##-1", "##+2", "##02", "##3", "##99"):
            run(root, port, "pub", "--topic", "invalid" + suffix, "--message", "discard", success=False)
            run(root, port, "sub", "--topic", "invalid" + suffix, *publication, success=False)
        run(root, port, "session", "--qos", "1", "pub", "--topic", "invalid/+", "--message", "discard", success=False)
        run(root, port, "sub", "--topic", "a/#/b", *publication, success=False)
        run(root, port, "sub", "--topic", "#", "pub", "--topic", "+", "--message", "discard", success=False)
        run(root, port, "session", "--will-message", "missing-topic", *publication, success=False)
        profile = subprocess.run([CLI, "--config-file", "", "--help"], cwd=root, env=websocket_env(root, CLI),
                                 capture_output=True, timeout=3)
        if b"in-mqtts" in profile.stdout:
            run(root, http, *publication, transport="in-mqtts", success=False)
        for qos, cue in enumerate((b"PUBLISH submitted", b"PUBACK received", b"PUBCOMP received")):
            output = run(root, port, "pub", "--topic", f"snodec/ci/smoke##{qos}", "--message", str(qos))
            assert cue in output
            receipt = output.split(b"PUBLISH submitted", 1)[1].split(b"Bytes:", 1)[0]
            assert b'Topic: "snodec/ci/smoke"' in receipt and f"QoS: {qos}".encode() in receipt
            assert b"Retain: false" in receipt and b"DUP: false" in receipt
            assert (b"Packet ID: 0x" in receipt) == bool(qos)
            assert receive(reader) == (0x30, TOPIC + str(qos).encode())
    with socket.socket() as endpoint:
        endpoint.bind(("127.0.0.1", 0))
        endpoint.listen()
        endpoint.settimeout(4)
        cmd = command(endpoint.getsockname()[1], "sub", "--topic", "test/#", log_format="json")
        with tempfile.TemporaryFile() as logs, subprocess.Popen(cmd, cwd=root, env=websocket_env(root, CLI),
                                                               stdout=logs, stderr=logs) as process:
            try:
                peer, _ = endpoint.accept()
                with peer:
                    peer.settimeout(3)
                    assert receive(peer)[0] == 0x10
                    send(peer, 0x20, b"\0\0")
                    header, body = receive(peer)
                    assert header == 0x82
                    send(peer, 0x90, body[:2] + b"\0")
                    for number, payload in enumerate((b"alpha   beta", b"", b"\xff\x80\0B"), 1):
                        identifier = number.to_bytes(2, "big")
                        send(peer, 0x33, text("test/two  spaces") + identifier + payload)
                        assert receive(peer) == (0x40, identifier)
                assert process.wait(timeout=4) == 0
            finally:
                if process.poll() is None:
                    process.kill()
                    process.wait()
            logs.seek(0)
            rows = [row for row in map(json.loads, logs) if row["component"] == "mqttsuite.cli"
                    and row["message"].startswith("PUBLISH received")]
            assert len(rows) == 3 and all(row["instance"] == "in-mqtt" and row["connection"] for row in rows)
            messages = [row["message"] for row in rows]
            assert all('Topic: "test/two  spaces"' in msg and "Retain: true" in msg for msg in messages)
            assert '"alpha   beta"' in messages[0] and "empty (0 bytes)" in messages[1]
            assert "binary (4 bytes)" in messages[2] and "ff 80 00 42" in messages[2].lower()

    print("Malformed suffixes, invalid filters, invalid destination, TLS refusal and QoS 0/1/2 receipts passed")


def reconstruct(root, cmd, mode):
    inspection = subprocess.run([*cmd[:3], "--command-line=" + mode, *cmd[3:]], cwd=root, env=websocket_env(root, CLI),
                                capture_output=True, text=True, timeout=4)
    assert inspection.returncode == 2 and not inspection.stderr
    formatted = inspection.stdout[inspection.stdout.index(str(CLI)):].replace("\\\n", " ")
    parsed = shlex.split(formatted)

    return parsed


def session_policy(root):
    with broker(root) as (reader, port, _):
        subscribe(reader)
        publication = ["pub", "--topic", "snodec/ci/smoke", "--message", "active"]
        for options in (["--retain-session"], ["--retain-session=true", "--client-id", ""]):
            failure = subprocess.run(command(port, "session", *options, *publication), cwd=root, env=websocket_env(root, CLI),
                                     capture_output=True, timeout=3)
            assert failure.returncode and b"--retain-session requires --client-id" in failure.stderr + failure.stdout

        for identity in ([], ["--retain-session=true", "--client-id", "resuming"]):
            cmd = command(port, "session", "--qos", "1", *identity, *publication)
            parsed = reconstruct(root, cmd, "active")
            assert ("--retain-session=true" if identity else "--retain-session=false") in parsed
            result = subprocess.run([*cmd[:3], *parsed[1:]], cwd=root, env=websocket_env(root, CLI), capture_output=True, timeout=4)
            assert result.returncode == 0 and b"PUBACK received" in result.stderr + result.stdout
            assert receive(reader) == (0x30, TOPIC + b"active")
    print("Both active session profiles replayed, persistent sessions rejected absent or empty identities")


def acknowledgments(root):
    with socket.socket() as endpoint:
        endpoint.bind(("127.0.0.1", 0))
        endpoint.listen()
        endpoint.settimeout(4)
        port = endpoint.getsockname()[1]
        for mode in ("reject", "no-grant", "grant-only", "puback-first", "suback-first", "partial"):
            cmd = command(port, "sub", "--topic", "test##1", "other##0",
                          "pub", "--topic", "test##1", "--message", "hello")
            parsed = reconstruct(root, cmd, "standard")
            assert "other##0" in parsed and "test##1" in parsed
            process = subprocess.Popen([*cmd[:3], *parsed[1:]], cwd=root, env=websocket_env(root, CLI),
                                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            try:
                connection, _ = endpoint.accept()
                with connection:
                    connection.settimeout(3)
                    assert receive(connection)[0] == 0x10
                    if mode == "reject":
                        send(connection, 0x20, b"\x00\x05")
                    else:
                        send(connection, 0x20, b"\x00\x00")
                        sub, filters = receive(connection)
                        pub, publication = receive(connection)
                        assert sub == 0x82 and pub == 0x32
                        pub_id = publication[len(text("test")):len(text("test")) + 2]
                        grants = {"no-grant": b"\x80\x80", "partial": b"\x01\x80"}.get(mode, b"\x01\x00")
                        if mode == "puback-first":
                            send(connection, 0x40, pub_id)
                        send(connection, 0x90, filters[:2] + grants)
                        if mode not in ("grant-only", "puback-first"):
                            send(connection, 0x40, pub_id)
                        if mode in ("puback-first", "suback-first", "partial"):
                            for number, payload in enumerate((b"1e5000", b'{"humidity":82}', b"reading-arrived"), 1):
                                packet_id = number.to_bytes(2, "big")
                                send(connection, 0x32, text("test") + packet_id + payload)
                                assert receive(connection) == (0x40, packet_id)
                        if mode == "no-grant":
                            assert receive(connection) == (0xe0, b"")
                    if mode in ("no-grant", "reject"):
                        assert connection.recv(1) == b""
                output, _ = process.communicate(timeout=4)
                if mode in ("puback-first", "suback-first"):
                    assert output.index(b"r: 1") < output.index(b"r: 0")
                    assert b'Request: "test##1"  Granted QoS (r: 1)' in output
                    assert b'Request: "other##0"  Granted QoS (r: 0)' in output
                    assert b"1e5000" in output and b'"humidity": 82' in output and b"reading-arrived" in output
                    assert process.returncode == 0, process.returncode
                else:
                    assert process.returncode > 0, mode
            finally:
                if process.poll() is None:
                    process.kill()
                    process.wait()
    print("CONNACK refusal, mixed SUBACK/PUBACK order, refused and partial grants, missing PUBACK passed")


def scheduled(root):
    mapping = json.loads((REPO / "mqttintegrator/docs/examples/mapping.json").read_text())
    rule = mapping["mapping"]["topic_level"]["topic_level"]["subscription"]["static"]
    rule.update(mapped_topic="snodec/ci/smoke", delay=0.4)
    path = root / "rules.json"
    executable = Path(sys.argv[1]).resolve()
    for expected in (b"Cannot open the requested mapping file", b"Invalid mapping JSON"):
        result = subprocess.run([executable, "--config-file", str(REPO / "mqttbroker/docs/examples/private.conf"),
                                 "broker", "--mqtt-mapping-file", str(path)], cwd=root, env=isolated(root),
                                capture_output=True, timeout=3)
        assert result.returncode > 0 and expected in result.stderr + result.stdout
        path.write_text("{bad")
    path.write_text(json.dumps(mapping))
    with broker(root, mapping=path) as (reader, port, http):
        subscribe(reader)
        for transport, address in (("in-mqtt", port), ("in-wsmqtt", http)):
            start = time.monotonic()
            output = run(root, address, "pub", "--topic", "devices/button##1", "--message", "pressed",
                         transport=transport)
            assert b"PUBACK received" in output
            assert receive(reader) == (0x30, TOPIC + b"on")
            assert time.monotonic() - start >= 0.35
        with connect(port, "held") as source:
            send(source, 0x30, text("devices/button") + b"released")
            assert receive(reader) == (0x30, TOPIC + b"off")
            send(source, 0xe0, b"")

        with connect(port, "will", 0x06, text("devices/button") + text("pressed")):
            pass
        time.sleep(0.55)
        send(reader, 0xc0, b"")
        assert receive(reader) == (0xd0, b"")
    print("Missing/malformed mappings rejected, delayed output survived native and WebSocket exit, Will excluded")


def assert_private(output, markers):
    # A 28-character marker can wrap across the 16-byte rows of a packet dump.
    width = 12
    assert output
    for marker in markers:
        assert len(marker) >= width
        for start in range(len(marker) - width + 1):
            assert marker[start:start + width].encode() not in output


def diagnostics(root):
    for log_format, protected_debug in itertools.product(("text", "json"), (False, True)):
        options = ["--log-format", log_format]
        if protected_debug:
            options += ["--log-level", "5", "--log-component-level=iot.mqtt.broker=3,iot.mqtt.session=3",
                        "--log-component-level=iot.mqtt.websocket=3"]

        for active in (False, True):
            (root / "session.json").unlink(missing_ok=True)
            logs = bytearray()
            broker_markers = []
            with broker(root, log_options=options, output=logs) as (sensor, port, http):
                context = dashboard(http) if active else contextlib.nullcontext()
                with context as stream:
                    subscribe(sensor)
                    if active:
                        event(stream, "client-subscribed")
                    for transport, address in (("in-mqtt", port), ("in-wsmqtt", http)):
                        markers = [os.urandom(14).hex() for _ in range(4)]
                        config = root / "cli.conf"
                        fields = ("username", "password", "will-message")
                        config.write_text("".join(f'{transport}.session.{name}="{value}"\n'
                                                  for name, value in zip(fields, markers)))
                        output = run(root, address, "session", "--will-topic", "snodec/ci/will",
                                     "pub", "--topic", "snodec/ci/smoke##1", "--retain=true",
                                     "--message", markers[3], transport=transport, config=config, log_format=log_format)
                        assert b"PUBACK received" in output
                        assert_private(output, markers)
                        assert receive(sensor) == (0x30, TOPIC + markers[3].encode())
                        if active:
                            client = event(stream, "client-connected")
                            assert client["username"] == markers[0] and client["password"] == "********"
                            assert client["willMessage"] == markers[2]
                            retained(stream, markers[3].encode(), 1)
                            event(stream, "client-disconnected")
                        config.unlink()
                        # At default Info the framework can dump the publication, never the CONNECT fields.
                        broker_markers.extend(markers if protected_debug else markers[:3])
                    send(sensor, 0xe0, b"")
            assert_private(logs, broker_markers)
            if log_format == "json":
                assert any(line.startswith(b"{") and json.loads(line) for line in logs.splitlines())
    print("Broker CONNECT fields private at default Info, all markers private with documented Debug limits")


def documentation(root):
    script = EXAMPLES / "publish-reading.sh"
    assert script.read_text().split("\n", 1)[1] in (EXAMPLES.parent / "user-guide.md").read_text()


def validation(root):
    script = EXAMPLES / "publish-reading.sh"
    approved = json.loads((EXAMPLES / "morning.json").read_text())
    stub = root / "mqttcli"
    stub.write_text('#!/bin/sh\nprintf "%s" "$@" > arguments\nexit "${RESULT:-0}"\n')
    stub.chmod(0o700)
    env = dict(isolated(root), PATH=str(root) + os.pathsep + os.environ["PATH"])
    sample = root / "sample.json"
    recorded = root / "arguments"
    good = json.dumps(approved)
    invalid = ["", "not-json", "null", "{}", good + good, '{"temperature":0,' + good[1:]]
    for field, value in (("humidity", 101), ("soil_moisture", -1), ("solar_east", -1),
                         ("solar_west", -1), ("temperature", "21"), ("temperature", None)):
        invalid.append(json.dumps(dict(approved, **{field: value})))
    for bad in invalid:
        sample.write_text(bad)
        result = subprocess.run(["bash", script, sample], cwd=root, env=env, capture_output=True, timeout=4)
        assert result.returncode == 65 and not recorded.exists(), result.returncode
    sample.unlink()
    assert subprocess.run(["bash", script, sample], cwd=root, env=env, capture_output=True, timeout=4).returncode == 66
    sample.write_text(good)
    for code in (0, 1, 124, 126, 127):
        result = subprocess.run(["bash", script, sample], cwd=root, env=dict(env, RESULT=str(code)),
                                capture_output=True, timeout=4)
        assert result.returncode == code
        assert json.loads(recorded.read_text().split("--message")[1]) == approved
    # Exercise the published script against this process's broker. Only change its peer port.
    with broker(root) as (observer, port, _):
        topic = text("greenhouse/measurements")
        send(observer, 0x82, b"\x00\x01" + topic + b"\x00")
        assert receive(observer) == (0x90, b"\x00\x01\x00")
        stub.write_text("""#!/usr/bin/env bash
args=("$@")
for ((i=0; i < $#; ++i)); do
    if [[ ${args[i]} == --port && ${args[i+1]} == 18883 ]]; then
        args[i+1]=$BROKER_PORT
    fi
done
exec "$MQTTCLI" "${args[@]}"
""")
        result = subprocess.run(["bash", script, sample], cwd=root,
                                env=dict(env, BROKER_PORT=str(port), MQTTCLI=str(CLI)), capture_output=True, timeout=15)
        assert result.returncode == 0 and b"PUBACK received" in result.stderr + result.stdout
        header, payload = receive(observer)
        assert header == 0x30 and payload.startswith(topic) and json.loads(payload[len(topic):]) == approved
    print("Measurement validation, malformed/missing/duplicate inputs, ranges, status propagation and actual receipt passed")


if __name__ == "__main__":
    if hasattr(signal, "pthread_sigmask"):
        signal.pthread_sigmask(signal.SIG_UNBLOCK, {signal.SIGTERM, signal.SIGINT})
    failures = []
    packaging = (administration, availability, archive, submissions, session_policy, acknowledgments, diagnostics, validation)
    development = (scheduled, documentation)
    cases = {"packaging": packaging, "development": development}
    for case in cases[sys.argv[3]] if len(sys.argv) > 3 else packaging + development:
        try:
            with tempfile.TemporaryDirectory() as test_dir:
                case(Path(test_dir))
        except Exception as error:
            # Never include captured data or command arguments in a CI failure report.
            failures.append(case.__name__)
            print(case.__name__, type(error).__name__,
                  [(frame.name, frame.lineno) for frame in traceback.extract_tb(error.__traceback__)])
    assert not failures, failures
