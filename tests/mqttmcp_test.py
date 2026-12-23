"""Run MQTTMCP against an isolated MQTTBroker and independent MQTT clients."""
import base64
import contextlib
import http.client
import json
import os
import select
from pathlib import Path
import signal
import socket
import ssl
import subprocess
import sys
import tempfile
import time
from urllib.parse import quote

from broker_smoke import broker, receive, send, text

MODERN = "2026-07-28"
LEGACY = "2025-11-25"


class Client:
    def __init__(self, process, port, tls, revision):
        self.process = process
        self.port = port
        self.tls = tls
        self.revision = revision
        self.session = None
        self.sequence = 0

    def http(self, message, token="fixture"):
        headers = {"Authorization": "Bearer " + token, "Accept": "application/json, text/event-stream",
                   "Content-Type": "application/json", "MCP-Protocol-Version": self.revision}
        if self.session:
            headers["Mcp-Session-Id"] = self.session
        if self.revision == MODERN:
            headers["Mcp-Method"] = message["method"]
            params = message["params"]
            if message["method"] in ("tools/call", "resources/read"):
                headers["Mcp-Name"] = params.get("name", params.get("uri"))
        if self.tls:
            connection = http.client.HTTPSConnection("localhost", self.port, context=self.tls, timeout=5)
        else:
            connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        if message:
            connection.request("POST", "/mcp", json.dumps(message), headers)
        else:
            headers["Accept"] = "text/event-stream"
            connection.request("GET", "/mcp", headers=headers)
        return connection

    def submit(self, method, params=None, notify=False, identifier=None):
        self.sequence += 1
        args = dict(params or {})
        if self.revision == MODERN:
            args["_meta"] = {"io.modelcontextprotocol/protocolVersion": MODERN,
                             "io.modelcontextprotocol/clientCapabilities": {}}
        value = {"jsonrpc": "2.0", "method": method, "params": args}
        if not notify:
            value["id"] = self.sequence if identifier is None else identifier
        connection = None
        if self.port:
            connection = self.http(value)
            if notify:
                with connection.getresponse() as response:
                    assert response.status == 202
                connection.close()
        else:
            self.process.stdin.write(json.dumps(value).encode() + b"\n")
            self.process.stdin.flush()
        return value.get("id"), connection

    def read(self, pending, status=200):
        number, connection = pending
        if connection:
            with contextlib.closing(connection), connection.getresponse() as response:
                assert response.status == status, (response.status, response.read())
                if response.getheader("Mcp-Session-Id"):
                    self.session = response.getheader("Mcp-Session-Id")
                if response.headers.get_content_type() == "text/event-stream":
                    result = event(response)
                else:
                    result = json.load(response)
        else:
            result = json.loads(self.process.stdout.readline())
        assert result.get("id") == number, result
        return result

    def call(self, method, params=None):
        response = self.read(self.submit(method, params))
        assert "result" in response, response
        return response["result"]

    def tool(self, name, **args):
        result = self.call("tools/call", {"name": name, "arguments": args})
        assert not result.get("isError"), result
        return result["structuredContent"]


def event(stream):
    data = b""
    while not data:
        line = stream.readline()
        assert line, "SSE channel closed"
        if line.startswith(b"data:"):
            data = line[5:].strip()
    return json.loads(data)


def certificate(directory):
    cert, key = str(directory / "cert.pem"), str(directory / "key.pem")
    subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-subj", "/CN=localhost",
                    "-addext", "subjectAltName=DNS:localhost,IP:127.0.0.1", "-keyout", key, "-out", cert, "-days", "1"],
                   check=True, capture_output=True)
    return cert, key


@contextlib.contextmanager
def application(directory, broker_port, transport, revision, extra=(), failure=False, stdin=subprocess.PIPE, pass_fds=(), log_path=None):
    config = directory / "mqttmcp.conf"
    config.touch()
    command = [sys.argv[2], "--config-file", str(config), "session", "--client-id", "mqttmcp-test",
               "in-mqtt", "remote", "--host", "127.0.0.1", "--port", str(broker_port),
               "mcp", "--transport", transport]
    port = tls = None
    if transport != "stdio":
        token = directory / "token"
        token.write_text("fixture\n")
        with socket.socket() as reservation:
            reservation.bind(("127.0.0.1", 0))
            port = reservation.getsockname()[1]
        command += ["--token-file", str(token)]
    command += extra
    if port:
        command += ["mcp-" + transport, "local", "--port", str(port)]
        if transport == "https":
            cert, key = certificate(directory)
            command += ["tls", "--cert", cert, "--cert-key", key]
            tls = ssl.create_default_context(cafile=cert)
    with (log_path.open("w+b") if log_path else tempfile.TemporaryFile()) as log:
        process = subprocess.Popen(command, cwd=directory, stdin=stdin, stderr=log, pass_fds=pass_fds,
                                   stdout=log if port else subprocess.PIPE,
                                   env=dict(os.environ, XDG_CONFIG_HOME=str(directory), XDG_STATE_HOME=str(directory)))
        try:
            client = Client(process, port, tls, revision)
            if port:
                until = time.monotonic() + 5
                ready = False
                while not ready and process.poll() is None and time.monotonic() < until:
                    try:
                        with contextlib.closing(client.http({"method": "tools/list", "params": {}}, "second")) as denied:
                            assert denied.getresponse().status == 401
                            ready = True
                    except ConnectionRefusedError:
                        time.sleep(0.03)
                assert ready, "MCP listener unavailable"
            if revision == LEGACY:
                result = client.call("initialize", {"protocolVersion": LEGACY, "capabilities": {},
                                                    "clientInfo": {"name": "mqttmcp-test", "version": "1"}})
                assert result["protocolVersion"] == LEGACY
                client.initialization = result
                client.submit("notifications/initialized", notify=True)
            yield client
            if port:
                if process.stdin:
                    process.stdin.close()
                process.terminate()
            elif process.stdin:
                process.stdin.close()
            status = process.wait(timeout=5)
            assert status == (1 if failure else 256 - signal.SIGTERM if port else 0), status
            if not port and not process.stdout.closed:
                assert not process.stdout.read(), "non-protocol stdout"
        except BaseException:
            log.seek(0)
            sys.stderr.write(log.read().decode(errors="replace"))
            raise
        finally:
            if process.poll() is None:
                process.kill()
                process.wait()


def wait_until(predicate):
    until = time.monotonic() + 6
    while not predicate():
        assert time.monotonic() < until, "state transition timed out"
        time.sleep(0.02)


def deadlines(directory):
    with socket.socket() as offline:
        offline.bind(("127.0.0.1", 0))
        port = offline.getsockname()[1]
        with application(directory, port, "stdio", MODERN, ["--deadline-ms", "120"]) as client:
            response = client.call("tools/call", {"name": "mqtt_wait", "arguments": {"timeoutMs": 4000}})
            assert response["isError"] and "deadline" in response["content"][0]["text"].lower()
            assert client.tool("mqtt_status")["waits"] == 0
            client.submit("tools/call", {"name": "mqtt_wait"})
            assert client.tool("mqtt_status")["waits"] == 1


def controlled(directory):
    # Hold, reject and reorder acknowledgements at the MQTT wire boundary.
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        listener.listen()
        listener.settimeout(7)
        with application(directory, listener.getsockname()[1], "stdio", MODERN,
                         ["--allow-subscribe", "in/#", "--allow-publish", "out", "--ack-timeout-ms", "500"]) as client:
            def accept():
                peer, _ = listener.accept()
                peer.settimeout(3)
                assert receive(peer)[0] == 0x10
                return peer

            with accept() as peer:
                send(peer, 0x20, b"\0\x05")
                wait_until(lambda: client.tool("mqtt_status")["rejection"] == 5)
            with accept() as peer:
                send(peer, 0x20, b"\0\0")
                wait_until(lambda: client.tool("mqtt_status")["connected"])
                request = client.submit("tools/call", {"name": "mqtt_subscribe", "arguments": {"filter": "in/#"}})
                header, packet = receive(peer)
                assert header == 0x82
                assert client.tool("mqtt_subscriptions")["subscriptions"][0]["state"] == "pending"
                send(peer, 0x90, packet[:2] + b"\x80")
                assert client.read(request)["result"]["isError"]
                assert client.tool("mqtt_subscriptions")["subscriptions"][0]["state"] == "rejected"

                def publish():
                    request = client.submit("tools/call", {"name": "mqtt_publish", "arguments": {
                        "topic": "out", "qos": 1, "payload": "ack"}})
                    header, packet = receive(peer)
                    assert header == 0x32 and packet.startswith(text("out"))
                    return request, packet[5:7]

                a, b = publish(), publish()
                assert a[1] != b[1]
                for request, identifier in (b, a):
                    send(peer, 0x40, identifier)
                    assert client.read(request)["result"]["structuredContent"] == {
                        "status": "acknowledged", "packetId": int.from_bytes(identifier, "big")}
                request, identifier = publish()
                assert client.read(request)["result"]["structuredContent"]["status"] == "timeout_unknown"
                assert client.tool("mqtt_status")["pending"] == 1
                send(peer, 0x40, identifier)
                wait_until(lambda: client.tool("mqtt_status")["pending"] == 0)
                waiting = client.submit("tools/call", {"name": "mqtt_wait"})
                assert client.tool("mqtt_status")["waits"] == 1
                cancelled, _ = publish()
                client.submit("notifications/cancelled", {"requestId": cancelled[0]}, notify=True)
                outstanding = {}
                for _ in range(2):
                    request, identifier = publish()
                    outstanding[request[0]] = int.from_bytes(identifier, "big")
                assert client.tool("mqtt_status")["pending"] == 3
            while outstanding:
                response = json.loads(client.process.stdout.readline())
                assert response["result"]["structuredContent"] == {
                    "status": "disconnected_unknown", "packetId": outstanding.pop(response["id"])}
            with accept() as peer:
                send(peer, 0x20, b"\0\0")
                header, packet = receive(peer)
                assert header == 0x82 and packet[2:] == text("in/#") + b"\0"
                send(peer, 0x30, text("other/private") + b"secret")
                send(peer, 0x31, text("in/retained") + b"before")
                send(peer, 0x90, packet[:2] + b"\0")
                early = client.read(waiting)["result"]["structuredContent"]["message"]
                wait_until(lambda: client.tool("mqtt_subscriptions")["subscriptions"][0]["state"] == "active")
                assert early["retained"] and early["payload"] == "before"


def store_failure(directory):
    store = directory / "state" / "client.json"
    options = ["session", "--retain-session", "--session-store", str(store)]
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        listener.listen()
        listener.settimeout(4)
        port = listener.getsockname()[1]
        with application(directory, port, "stdio", MODERN, options, failure=True) as client:
            assert client.process.wait(timeout=3) == 1
        store.parent.mkdir()
        for record in (None, "invalid", '{"publish_ma":[{"packet_identifier":5}]}'):
            resumed = record is not None
            if resumed:
                store.write_text(record)
            with application(directory, port, "stdio", MODERN, options, failure=True) as client:
                peer, _ = listener.accept()
                with peer:
                    peer.settimeout(3)
                    assert receive(peer)[0] == 0x10
                    send(peer, 0x20, bytes([int(resumed), 0]))
                    if not resumed:
                        wait_until(lambda: client.tool("mqtt_status")["connected"])
                        # Make saving impossible after valid first use.
                        store.mkdir()
                assert client.process.wait(timeout=4) == 1
            if not resumed:
                store.rmdir()
            else:
                assert store.read_text() == record


def admission(directory):
    options = ["--allow-publish", "out", "session", "--retain-session",
               "--session-store", str(directory / "sender.json")]
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        listener.listen()
        listener.settimeout(6)
        port = listener.getsockname()[1]
        packets = []
        args = {"name": "mqtt_publish", "arguments": {"topic": "out", "payload": "held", "qos": 1}}
        for resumed in (False, True):
            with application(directory, port, "stdio", MODERN, options) as client:
                peer, _ = listener.accept()
                with peer:
                    peer.settimeout(4)
                    assert receive(peer)[0] == 0x10
                    send(peer, 0x20, bytes([int(resumed), 0]))
                    wait_until(lambda: client.tool("mqtt_status")["connected"])
                    if resumed:
                        for packet in packets:
                            assert receive(peer) == (0x3a, packet)
                    else:
                        for _ in range(128):
                            request, _ = client.submit("tools/call", args)
                            header, packet = receive(peer)
                            assert header == 0x32 and packet.startswith(text("out"))
                            packets.append(packet)
                            client.submit("notifications/cancelled", {"requestId": request}, notify=True)
                    assert client.tool("mqtt_status")["pending"] == 128
                    busy = client.call("tools/call", args)
                    assert busy["isError"] and "transaction" in busy["content"][0]["text"]
                    assert client.tool("mqtt_publish", topic="out", payload="free")["status"] == "submitted"
                    assert receive(peer) == (0x30, text("out") + b"free")
                    if resumed:
                        send(peer, 0x40, packets[0][5:7])
                        wait_until(lambda: client.tool("mqtt_status")["pending"] == 127)
                        request = client.submit("tools/call", args)
                        header, packet = receive(peer)
                        assert header == 0x32
                        send(peer, 0x40, packet[5:7])
                        assert client.read(request)["result"]["structuredContent"]["status"] == "acknowledged"
                wait_until(lambda: not client.tool("mqtt_status")["connected"])
                assert client.tool("mqtt_status")["pending"] == 0

        options = ["--allow-publish", "out", "in-mqtt", "connection", "--write-block-size", "1",
                   "--maximum-write-queue-bytes", "1024"]
        with application(directory, port, "stdio", MODERN, options) as client:
            peer, _ = listener.accept()
            with peer:
                peer.settimeout(5)
                assert receive(peer)[0] == 0x10
                send(peer, 0x20, b"\0\0")
                wait_until(lambda: client.tool("mqtt_status")["connected"])
                payload = "x" * 32768
                first = client.submit("tools/call", {"name": "mqtt_publish", "arguments": {"topic": "out", "payload": payload}})
                second = client.submit("tools/call", {"name": "mqtt_publish", "arguments": {"topic": "out", "payload": "busy"}})
                assert client.read(first)["result"]["structuredContent"]["status"] == "submitted"
                busy = client.read(second)["result"]
                assert busy["isError"] and "writer" in busy["content"][0]["text"]
                assert receive(peer) == (0x30, text("out") + payload.encode())
                assert client.tool("mqtt_publish", topic="out", payload="ready")["status"] == "submitted"
                assert receive(peer) == (0x30, text("out") + b"ready")


def incoming_session(directory, revision=MODERN):
    options = ["--subscribe", "resume", "--resource", "resume", "session", "--retain-session",
               "--session-store", str(directory / "incoming.json"), "--qos", "2"]
    if revision == LEGACY:
        options[0:0] = ["--claude-channel", "resume", "--claude-min-interval-ms", "100"]
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        listener.listen()
        listener.settimeout(6)
        with application(directory, listener.getsockname()[1], "stdio", revision, options) as client:
            for index, resumed in enumerate((False, True, False)):
                peer, _ = listener.accept()
                with peer:
                    peer.settimeout(3)
                    header, connect = receive(peer)
                    assert header == 0x10 and not connect[7] & 2
                    send(peer, 0x20, bytes([int(resumed), 0]))
                    if not resumed:
                        header, packet = receive(peer)
                        assert header == 0x82 and packet[2:] == text("resume") + b"\x02"
                        send(peer, 0x90, packet[:2] + b"\x02")

                    def publish(value):
                        send(peer, 0x34, text("resume") + b"\0\x08" + value)
                        assert receive(peer) == (0x50, b"\0\x08")

                    if index == 2:
                        publish(b"current")
                    if index:
                        send(peer, 0x62, b"\0\x08")
                        assert receive(peer) == (0x70, b"\0\x08")
                        event_message = channel_event(client) if revision == LEGACY else None
                        message = client.tool("mqtt_wait", timeoutMs=0)["message"]
                        if revision == LEGACY:
                            assert event_message == message
                        assert message["payload"] == ("original" if resumed else "current"), message
                        snapshot = client.call("resources/read", {"uri": "mqtt://latest/topic-resume"})
                        assert json.loads(snapshot["contents"][0]["text"])["message"] == message
                    if index == 2 and revision == LEGACY:
                        # Bypass broker-side filtering. Even a late packet acknowledged by
                        # MQTT must be invisible to all three application delivery paths.
                        request = client.submit("tools/call", {"name": "mqtt_unsubscribe", "arguments": {"filter": "resume"}})
                        header, packet = receive(peer)
                        assert header == 0xa2 and packet[2:] == text("resume")
                        send(peer, 0xb0, packet[:2])
                        assert client.read(request)["result"]["structuredContent"]["status"] == "acknowledged"
                        assert client.tool("mqtt_subscriptions")["subscriptions"][0]["state"] == "inactive"
                        send(peer, 0x32, text("resume") + b"\0\x09late")
                        assert receive(peer) == (0x40, b"\0\x09")
                        assert client.tool("mqtt_peek")["status"] == "empty"
                        assert client.tool("mqtt_status")["claudeRejected"] == 0
                        snapshot = client.call("resources/read", {"uri": "mqtt://latest/topic-resume"})
                        assert json.loads(snapshot["contents"][0]["text"])["message"] == message
                    if index < 2:
                        publish(b"obsolete" if index else b"original")
                        assert client.tool("mqtt_peek")["status"] == "empty"


def subscription_restart(directory):
    options = ["--allow-subscribe", "dynamic", "--subscribe", "configured",
               "session", "--retain-session", "--session-store", str(directory / "persistent.json")]
    with broker(directory) as (peer, port, dashboard):
        # The broker snapshot sends all subscriptions before retained messages.
        send(peer, 0x31, text("end-of-snapshot") + b"marker")
        send(peer, 0xc0, b"")
        assert receive(peer) == (0xd0, b"")

        def subscriptions():
            with contextlib.closing(http.client.HTTPConnection("127.0.0.1", dashboard, timeout=4)) as connection:
                connection.request("GET", "/api/mqtt/events", headers={"Accept": "text/event-stream"})
                with connection.getresponse() as stream:
                    assert stream.status == 200
                    active = {}
                    entry = event(stream)
                    while entry.get("topic") != "end-of-snapshot":
                        if entry.get("clientId") == "mqttmcp-test" and "topic" in entry:
                            active[entry["topic"]] = entry["qos"]
                        entry = event(stream)
            return active

        with application(directory, port, "stdio", MODERN, options) as client:
            wait_until(lambda: client.tool("mqtt_status")["connected"])
            assert client.tool("mqtt_subscribe", filter="dynamic", qos=2)["grantedQos"] == 2
            assert subscriptions() == {"dynamic": 2, "configured": 0}
        assert subscriptions() == {"dynamic": 2, "configured": 0}
        with application(directory, port, "stdio", MODERN, options) as client:
            wait_until(lambda: client.tool("mqtt_status")["connected"])
            wait_until(lambda: client.tool("mqtt_status")["pending"] == 0)
            entries = {item["filter"]: item for item in client.tool("mqtt_subscriptions")["subscriptions"]}
            assert entries["dynamic"]["state"] == "inactive" and not entries["dynamic"]["desired"]
            assert entries["configured"]["state"] == "active"
            assert subscriptions() == {"configured": 0}


def payload_budgets(directory):
    options = ["--subscribe", "in", "--allow-publish", "out/#", "--max-incoming-payload-bytes", "80000",
               "--max-outgoing-payload-bytes", "800000", "--maximum-message-bytes", "1200000",
               "mcp-http", "http", "parser", "--maximum-body-bytes", "1200000"]
    with broker(directory) as (peer, port, _), application(directory, port, "http", LEGACY, options) as client:
        wait_until(lambda: client.tool("mqtt_subscriptions")["subscriptions"][0]["state"] == "active")
        for payload in (b"\0" * 65536, b"\xff" * 80000):
            send(peer, 0x30, text("in") + payload)
            result = client.tool("mqtt_wait")
            message = result["message"]
            actual = message["payload"].encode() if message["encoding"] == "utf8" else base64.b64decode(message["payload"])
            assert actual == payload and message["bytes"] == len(payload)
        send(peer, 0x30, text("in") + b"x" * 80001)
        wait_until(lambda: client.tool("mqtt_status")["dropped"] == 1)
        send(peer, 0x82, b"\0\1" + text("out/#") + b"\0")
        assert receive(peer) == (0x90, b"\0\1\0")
        topic = "out/" + "π" * 300
        payload = b"\xff" * 800000
        # The encoded input exceeds the old 1 MiB JSON-RPC default.
        args = {"topic": topic, "payload": base64.b64encode(payload).decode(), "encoding": "base64"}
        assert client.tool("mqtt_publish", **args)["status"] == "submitted"
        assert receive(peer) == (0x30, text(topic) + payload)
        args["payload"] = base64.b64encode(payload + b"x").decode()
        refused = client.call("tools/call", {"name": "mqtt_publish", "arguments": args})
        assert refused["isError"] and "outgoing byte limit" in refused["content"][0]["text"]


def result_capacity(directory, transport, revision, topic, payload, encoding):
    def compact(value):
        return json.dumps(value, ensure_ascii=False, separators=(",", ":"))

    uri = "mqtt://latest/topic-" + quote(topic, safe="")
    data = payload.decode() if encoding == "utf8" else base64.b64encode(payload).decode()
    # One-digit observation IDs throughout. Measure both representations with an independent serializer.
    sample = dict(id=1, topic=topic, bytes=len(payload), encoding=encoding, payload=data,
                  qos=0, retained=False, dup=False, receivedMs=time.time_ns() // 1000000)
    content = compact(sample)
    boundary = 512 + len(compact(content).encode()) + max(len(content.encode()), len(uri))
    with broker(directory) as (peer, port, _):
        for margin in (1, 0, -1):
            limit = boundary + margin
            options = ["--subscribe", "#", "--resource", topic, "--maximum-output-bytes", str(limit)]
            with application(directory, port, transport, revision, options) as client:
                wait_until(lambda: client.tool("mqtt_subscriptions")["subscriptions"][0]["state"] == "active")

                def observed():
                    status = client.tool("mqtt_status")
                    return status["buffered"] + status["dropped"] > 0

                def latest():
                    read = client.submit("resources/read", {"uri": uri}, identifier="r" * 62)
                    return json.loads(client.read(read)["result"]["contents"][0]["text"])["message"]

                if margin == 0:
                    resource_update(client, peer, uri, topic, payload)
                else:
                    send(peer, 0x30, text(topic) + payload)
                wait_until(observed)
                status = client.tool("mqtt_status")
                if margin < 0:
                    assert (status["buffered"], status["bytes"], status["dropped"]) == (0, 0, 1), status
                    assert latest() is None
                    send(peer, 0x30, text(topic) + b"ok")
                    wait_until(lambda: client.tool("mqtt_status")["buffered"] == 1)
                else:
                    assert (status["buffered"], status["bytes"], status["dropped"]) == (1, len(content.encode()), 0), status

                # Exercise a 64-byte serialized request ID, including its quotes.
                reply = client.read(client.submit("tools/call", {"name": "mqtt_peek"}, identifier="p" * 62))
                peek = reply["result"]["structuredContent"]
                assert json.loads(reply["result"]["content"][0]["text"]) == peek
                assert peek["message"]["payload"] == (data if margin >= 0 else "ok")
                assert peek["dropped"] == int(margin < 0)
                assert client.tool("mqtt_wait", timeoutMs=0) == peek
                assert client.tool("mqtt_status")["bytes"] == 0
                assert latest() == peek["message"]
                if margin < 0:
                    pending = client.submit("tools/call", {"name": "mqtt_wait"})
                    wait_until(lambda: client.tool("mqtt_status")["waits"] == 1)
                    send(peer, 0x30, text(topic) + payload)
                    send(peer, 0x30, text(topic) + b"next")
                    received = client.read(pending)["result"]["structuredContent"]
                    assert received["message"]["payload"] == "next" and received["dropped"] == 2
                    assert latest() == received["message"]
                    assert client.tool("mqtt_peek") == {"status": "empty", "dropped": 2}
    print(transport, revision, encoding, "retrieval boundary", boundary, "URI bytes", len(uri))


def result_acceptance(directory, transport, revision):
    options = ["--subscribe", "in", "--maximum-output-bytes", "16384"]
    with broker(directory) as (peer, port, _), application(directory, port, transport, revision, options) as client:
        wait_until(lambda: client.tool("mqtt_subscriptions")["subscriptions"][0]["state"] == "active")
        for timeout in (0, 4000):
            # Only the actual response with the long request id exceeds the limit.
            payload = str(timeout).encode().ljust(4096, b"x")
            if not timeout:
                send(peer, 0x30, text("in") + payload)
                wait_until(lambda: client.tool("mqtt_status")["buffered"] == 1)
            request = client.submit("tools/call", {"name": "mqtt_wait", "arguments": {"timeoutMs": timeout}}, identifier="r" * 10000)
            if timeout:
                wait_until(lambda: client.tool("mqtt_status")["waits"] == 1)
                send(peer, 0x30, text("in") + payload)
            status = 500 if client.port and revision == LEGACY else 200
            assert client.read(request, status)["error"]["code"] == -32603
            result = client.tool("mqtt_wait", timeoutMs=0)
            assert result["dropped"] == 0 and result["message"]["payload"] == payload.decode()
            assert client.tool("mqtt_status")["buffered"] == 0

        if client.port:
            # Even the correlated error would exceed the output budget.
            request = client.submit("tools/call", {"name": "mqtt_status"}, identifier="z" * 16384)
            with contextlib.closing(request[1]) as connection:
                if revision == LEGACY:
                    with connection.getresponse() as response:
                        assert response.status == 500 and response.read() == b""
                else:
                    try:
                        with connection.getresponse() as response:
                            assert response.headers.get_content_type() == "text/event-stream"
                            assert response.read() == b""
                    except http.client.IncompleteRead as error:
                        assert error.partial == b""
                    except http.client.RemoteDisconnected:
                        pass
            assert client.tool("mqtt_status")["dropped"] == 0


def stdio_lifecycle(directory):
    with broker(directory) as (_, port, _):
        for option in ("--maximum-output-bytes", "--maximum-message-bytes"):
            with application(directory, port, "stdio", MODERN, [option, "1024"], failure=True) as client:
                client.submit("tools/call", {"name": "mqtt_status"}, identifier="z" * 1024)
                assert client.process.wait(timeout=5) == 1
        with application(directory, port, "stdio", MODERN, ["--maximum-output-bytes", "1024"], failure=True) as client:
            frames = [json.dumps({"jsonrpc": "2.0", "method": "ping", "id": c * 600}).encode() + b"\n" for c in "ab"]
            client.process.stdin.write(b"".join(frames))
            client.process.stdin.flush()
            assert client.process.wait(timeout=5) == 1
        if sys.platform.startswith("linux"):
            # A Linux PTY master reads EIO after its slave closes.
            master, slave = os.openpty()
            with os.fdopen(master, "rb") as source, os.fdopen(slave, "wb") as peer:
                with application(directory, port, "stdio", MODERN, failure=True, stdin=source) as client:
                    peer.write(b'{"jsonrpc":"2.0","id":1,"method":"ping"}\n')
                    peer.flush()
                    assert select.select([client.process.stdout], [], [], 5)[0]
                    client.read((1, None))
                    peer.close()
                    assert client.process.wait(timeout=5) == 1
        with application(directory, port, "stdio", MODERN) as client:
            # Close the host pipes during a reply larger than the pipe buffer.
            client.submit("tools/call", {"name": "mqtt_status"}, identifier="p" * 262144)
            assert select.select([client.process.stdout], [], [], 5)[0]
            assert client.process.stdout.read(1) == b"{"
            client.process.stdout.close()
            client.process.stdin.close()


def tls_session(directory):
    cert, key = certificate(directory)
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(cert, key)
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        listener.listen()
        listener.settimeout(7)
        port = listener.getsockname()[1]
        saved = directory / "mqttmcp.conf"
        store = directory / "session.json"
        args = [sys.argv[2], "--config-file", str(saved), "-w", str(saved), "session", "--client-id", "mqttmcp-test",
                "--retain-session", "--session-store", str(store), "--username", "fixture", "--password", "example",
                "mcp", "--broker", "mqtts", "--subscribe", "resume", "--allow-publish", "out", "--allow-retain",
                "--max-incoming-payload-bytes", "90001", "--max-outgoing-payload-bytes", "90002",
                "in-mqtts", "remote", "--host", "127.0.0.1", "--port", str(port),
                "tls", "--ca-cert", cert, "--sni", "localhost"]
        result = subprocess.run(args, capture_output=True, timeout=4)
        assert result.returncode == 2 and "resume" in saved.read_text(), result
        assert "90001" in saved.read_text() and "90002" in saved.read_text()
        with application(directory, port, "stdio", MODERN) as client:
            publish = next(t for t in client.call("tools/list")["tools"] if t["name"] == "mqtt_publish")
            assert "90002" in publish["description"]
            assert "Allowed" in publish["inputSchema"]["properties"]["retain"]["description"]
            for resumed in (False, True):
                peer, _ = listener.accept()
                peer.settimeout(5)
                with context.wrap_socket(peer, server_side=True) as secure:
                    header, packet = receive(secure)
                    assert header == 0x10 and packet[7] == 0xc0
                    assert packet.endswith(text("mqttmcp-test") + text("fixture") + text("example"))
                    send(secure, 0x20, bytes([int(resumed), 0]))
                    if not resumed:
                        header, packet = receive(secure)
                        assert header == 0x82 and packet[2:] == text("resume") + b"\0"
                        send(secure, 0x90, packet[:2] + b"\0")
                    wait_until(lambda: client.tool("mqtt_subscriptions")["subscriptions"][0]["state"] == "active")
                    assert client.tool("mqtt_publish", topic="out", payload="latest", retain=True)["status"] == "submitted"
                    assert receive(secure) == (0x31, text("out") + b"latest")


def resource_update(client, peer, uri, topic, payload):
    with contextlib.ExitStack() as stack:
        if client.revision == MODERN:
            watch, channel = client.submit("subscriptions/listen", {"notifications": {"resourceSubscriptions": [uri]}})
        else:
            client.call("resources/subscribe", {"uri": uri})
            channel = client.http(None) if client.port else None
        if channel:
            stack.callback(channel.close)
            stream = stack.enter_context(channel.getresponse())
            assert stream.status == 200

        def notice():
            return event(stream) if channel else json.loads(client.process.stdout.readline())

        if client.revision == MODERN:
            assert notice()["method"] == "notifications/subscriptions/acknowledged"
        send(peer, 0x30, text(topic) + payload)
        update = notice()
        assert update["method"] == "notifications/resources/updated" and update["params"]["uri"] == uri
        if client.revision == MODERN:
            assert update["params"]["_meta"]["io.modelcontextprotocol/subscriptionId"] == watch
        else:
            client.call("resources/unsubscribe", {"uri": uri})
        if not client.port and client.revision == MODERN:
            client.submit("notifications/cancelled", {"requestId": watch}, notify=True)


def resources(client, peer):
    uri = "mqtt://latest/topic-in%2F%2F%25%3F%20%C3%A4"
    items = client.call("resources/list")["resources"]
    assert {item["uri"] for item in items} == {uri, "mqtt://latest/topic-in%2F%25%3F%20%C3%A4"}, items
    templates = client.call("resources/templates/list")["resourceTemplates"]
    assert templates[0]["uriTemplate"] == "mqtt://latest/topic-{topic}"
    denied = client.read(client.submit("resources/read", {"uri": "mqtt://latest/topic-other"}), 400)
    assert denied["error"]["code"] == (-32602 if client.revision == MODERN else -32002)

    def latest():
        result = client.call("resources/read", {"uri": uri})
        return json.loads(result["contents"][0]["text"])

    assert latest()["message"] is None
    resource_update(client, peer, uri, "in//%? ä", b"\x80\0")
    message = client.tool("mqtt_wait", timeoutMs=0)["message"]
    assert client.tool("mqtt_peek")["status"] == "empty"
    snapshot = latest()
    assert snapshot["message"] == message and snapshot["ageMs"] >= 0
    assert base64.b64decode(message["payload"]) == b"\x80\0"


def channel_event(client, expected_size=None):
    notice = json.loads(client.process.stdout.readline())
    assert notice["jsonrpc"] == "2.0" and "id" not in notice
    assert notice["method"] == "notifications/claude/channel", notice
    params = notice["params"]
    assert isinstance(params["content"], str) and "<" not in params["content"]
    if expected_size is not None:
        assert len(params["content"].encode()) == expected_size
    message = json.loads(params["content"])
    assert params["meta"] == {"event_id": str(message["id"])}
    return message


def channels(directory):
    topic = "in//%? ä"
    uri = "mqtt://latest/topic-in%2F%2F%25%3F%20%C3%A4"
    options = ["--subscribe", "in/#", "--resource", topic, "--allow-publish", "out",
               "--claude-channel", topic, "--claude-channel", "in/next", "--claude-min-interval-ms", "500"]
    with broker(directory) as (peer, port, _):
        send(peer, 0x33, text(topic) + b"\0\1initial")
        assert receive(peer) == (0x40, b"\0\1")
        with application(directory, port, "stdio", LEGACY, options) as client:
            info = client.initialization
            assert info["capabilities"]["experimental"] == {"claude/channel": {}}
            assert "untrusted" in info["instructions"]
            retained = client.tool("mqtt_wait")["message"]
            assert retained["retained"] and retained["payload"] == "initial"
            send(peer, 0x30, text("in/other") + b"normal")
            assert client.tool("mqtt_wait")["message"]["payload"] == "normal"
            assert client.tool("mqtt_status")["claudeRejected"] == 0
            client.call("resources/subscribe", {"uri": uri})
            send(peer, 0x30, text(topic) + b"\0\xff")
            send(peer, 0x30, text("in/next") + b"burst")
            update = json.loads(client.process.stdout.readline())
            assert update["method"] == "notifications/resources/updated" and update["params"]["uri"] == uri
            observed = channel_event(client)
            assert observed["topic"] == topic and observed["encoding"] == "base64" and observed["bytes"] == 2
            assert base64.b64decode(observed["payload"]) == b"\0\xff"
            assert client.tool("mqtt_wait", timeoutMs=0)["message"] == observed
            snapshot = client.call("resources/read", {"uri": uri})
            assert json.loads(snapshot["contents"][0]["text"])["message"] == observed
            client.call("resources/unsubscribe", {"uri": uri})
            assert client.tool("mqtt_wait")["message"]["payload"] == "burst"
            assert client.tool("mqtt_status")["claudeRejected"] == 1

            # Reinitialization invalidates the previous sender until the new writer is ready.
            client.call("initialize", {"protocolVersion": LEGACY, "capabilities": {},
                                       "clientInfo": {"name": "replacement", "version": "1"}})
            time.sleep(0.55)
            send(peer, 0x30, text(topic) + b"no recipient")
            assert client.tool("mqtt_wait")["message"]["payload"] == "no recipient"
            assert client.tool("mqtt_status")["claudeRejected"] == 2
            # A refused handoff still spends the process-wide offer interval.
            time.sleep(0.55)
            client.submit("notifications/initialized", notify=True)
            send(peer, 0x30, text(topic) + b"x" * 8192)
            assert client.tool("mqtt_wait")["message"]["bytes"] == 8192
            assert client.tool("mqtt_status")["claudeRejected"] == 3
            pending = client.submit("tools/call", {"name": "mqtt_wait"})
            wait_until(lambda: client.tool("mqtt_status")["waits"] == 1)
            send(peer, 0x30, text("in/next") + b"</channel>\0")
            consumed = client.read(pending)["result"]["structuredContent"]["message"]
            barrier = client.submit("tools/call", {"name": "mqtt_status"})
            assert consumed["payload"] == "</channel>\0" and consumed == channel_event(client)
            assert client.read(barrier)["result"]["structuredContent"]["claudeRejected"] == 3
            assert client.tool("mqtt_peek")["status"] == "empty"
            assert client.tool("mqtt_status")["dropped"] == 0
            time.sleep(0.55)
            send(peer, 0x30, text("in/next") + b"</channel>\0")
            repeated = channel_event(client)
            assert repeated["payload"] == consumed["payload"] and repeated["id"] > consumed["id"]
            assert client.tool("mqtt_wait", timeoutMs=0)["message"] == repeated
            send(peer, 0x82, b"\0\2" + text("out") + b"\0")
            assert receive(peer) == (0x90, b"\0\2\0")
            assert client.call("tools/call", {"name": "mqtt_publish", "arguments": {
                "topic": topic, "payload": "loop"}})["isError"]
            assert client.tool("mqtt_publish", topic="out", payload="ack", qos=1)["status"] == "acknowledged"
            assert receive(peer) == (0x30, text("out") + b"ack")
            assert client.tool("mqtt_unsubscribe", filter="in/#")["status"] == "acknowledged"
            send(peer, 0x30, text(topic) + b"inactive")
            assert client.tool("mqtt_wait", timeoutMs=100)["status"] == "timeout"

        with application(directory, port, "stdio", MODERN, options) as client:
            caps = client.call("server/discover")["capabilities"]
            assert "experimental" not in caps and "claude/channel" not in caps["extensions"]
            assert client.tool("mqtt_wait")["message"]["retained"]
            send(peer, 0x30, text(topic) + b"per request")
            assert client.tool("mqtt_wait")["message"]["payload"] == "per request"
            assert client.tool("mqtt_status")["claudeRejected"] == 1

        # A local rejection, before or after escaping, leaves the next offer eligible.
        # A valid body refused by the actual writer spends the same interval as a successful offer.
        limits = options[:-1] + ["60000", "--allow-subscribe", topic]
        # Isolate the message limit and the output limit. Both observations must fit retrieval.
        for payload, bound in [(b"x" * 8192, None), (b"<" * 1500, None),
                               (b"x" * 2500, "--maximum-message-bytes"), (b"<" * 400, "--maximum-output-bytes")]:
            refused = bound is not None
            extra = [bound, "2048"] if refused else []
            with application(directory, port, "stdio", LEGACY, limits + extra) as client:
                assert client.tool("mqtt_wait")["message"]["retained"]
                if bound == "--maximum-output-bytes":
                    # Retrieval rejection precedes the channel offer and leaves the interval available.
                    send(peer, 0x30, text("in/next") + b"x" * 2500)
                    wait_until(lambda: client.tool("mqtt_status")["dropped"] == 1)
                    status = client.tool("mqtt_status")
                    assert status["buffered"] == status["claudeRejected"] == 0
                send(peer, 0x30, text("in/next") + payload)
                wait_until(lambda: client.tool("mqtt_status")["claudeRejected"] == 1)
                assert client.tool("mqtt_status")["buffered"] == 1
                followup = b"eligible"
                if not refused:
                    message = client.tool("mqtt_wait", timeoutMs=0)["message"]
                    assert message["payload"] == payload.decode()
                    body = json.dumps(message, separators=(",", ":"))
                    assert (len(body) <= 8192) == (b"<" in payload)
                    assert len(body.replace("<", "\\u003c")) > 8192
                    # Keep the byte-count field four digits wide. The following
                    # publication must fit exactly, including UTF-8 and escaping.
                    prefix = payload[:1]
                    sample = dict(message, topic=topic, payload=prefix.decode(), bytes=1000)
                    escaped = json.dumps(sample, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
                    followup = prefix + b"x" * (8192 - len(escaped.encode()))
                pending = client.submit("tools/call", {"name": "mqtt_wait", "arguments": {"filter": topic}})
                wait_until(lambda: client.tool("mqtt_status")["waits"] == 1)
                send(peer, 0x30, text(topic) + followup)
                actual = client.read(pending)["result"]["structuredContent"]["message"]
                assert actual["payload"] == followup.decode()
                barrier = client.submit("tools/call", {"name": "mqtt_status"})
                if not refused:
                    assert channel_event(client, expected_size=8192) == actual
                status = client.read(barrier)["result"]["structuredContent"]
                assert status["claudeRejected"] == 1 + refused and status["buffered"] == int(refused)
                snapshot = client.call("resources/read", {"uri": uri})
                assert json.loads(snapshot["contents"][0]["text"])["message"] == actual

    for extra in [["--claude-channel", "private"], ["--claude-channel", "in/+"],
                  ["--claude-channel", "in/a", "--transport", "http"],
                  ["--claude-channel", "in/a"] * 65]:
        result = subprocess.run([sys.argv[2], "--config-file", "/dev/null", "mcp", "--subscribe", "in/#", *extra],
                                cwd=directory, input=b"", capture_output=True, timeout=5)
        assert result.returncode == 1 and b"Claude channels require" in result.stderr, result.stderr
    print("Claude channel admission, readiness, lifecycle, budgets, resources, inbox and reply verified")


def exercise(directory, transport, revision):
    options = ["--max-messages", "2", "--max-bytes", "768", "--resource", "in//%? ä", "--resource", "in/%? ä",
               "--max-wait-ms", "15432", "--subscribe", "in//+", "--subscribe", "start", "--allow-subscribe", "in/+", "--allow-publish", "out/#"]
    with broker(directory) as (peer, port, _), application(directory, port, transport, revision, options) as client:
        if revision == LEGACY:
            assert "claude/channel" not in client.initialization["capabilities"].get("experimental", {})
        assert "claudeRejected" not in client.tool("mqtt_status")
        tools = {item["name"]: item for item in client.call("tools/list")["tools"]}
        assert set(tools) == {"mqtt_status", "mqtt_publish", "mqtt_subscribe", "mqtt_unsubscribe", "mqtt_subscriptions",
                              "mqtt_peek", "mqtt_wait"}
        publish_args = tools["mqtt_publish"]["inputSchema"]["properties"]
        assert [publish_args[key]["default"] for key in ("encoding", "qos", "retain")] == ["utf8", 0, False]
        assert "disabled" in publish_args["retain"]["description"]
        assert tools["mqtt_subscribe"]["inputSchema"]["properties"]["qos"]["default"] == 0
        assert "qos" not in tools["mqtt_unsubscribe"]["inputSchema"]["properties"]
        timeout = tools["mqtt_wait"]["inputSchema"]["properties"]["timeoutMs"]
        assert timeout["minimum"] == 0
        assert timeout["default"] == timeout["maximum"] == 15432
        assert tools["mqtt_peek"]["annotations"]["readOnlyHint"]
        assert tools["mqtt_wait"]["annotations"]["destructiveHint"]
        outcomes = {"acknowledged", "timeout_unknown", "disconnected_unknown"}
        for tool in ("mqtt_subscribe", "mqtt_unsubscribe", "mqtt_publish"):
            statuses = tools[tool]["outputSchema"]["properties"]["status"]["enum"]
            assert set(statuses) == outcomes | {"submitted"} | ({"committed", "rejected"} if tool != "mqtt_publish" else set())
        items = tools["mqtt_subscriptions"]["outputSchema"]["properties"]["subscriptions"]["items"]
        assert set(items["properties"]["state"]["enum"]) == {"unavailable", "pending", "pending-timeout", "rejected", "active", "inactive"}

        def state(topic):
            return next(s["state"] for s in client.tool("mqtt_subscriptions")["subscriptions"] if s["filter"] == topic)

        wait_until(lambda: state("start") == "active")
        assert client.tool("mqtt_status")["connected"]
        for name, args in [("mqtt_subscribe", {"filter": "in/#"}), ("mqtt_publish", {"topic": "private", "payload": ""}),
                           ("mqtt_publish", {"topic": "out/x", "payload": "!", "encoding": "base64"}),
                           ("mqtt_publish", {"topic": "out/x", "payload": "", "retain": True})]:
            assert client.call("tools/call", {"name": name, "arguments": args})["isError"]
        assert client.tool("mqtt_subscribe", filter="in/+", qos=1)["grantedQos"] == 1
        assert state("in/+") == "active"
        if client.port:
            for method, params in [("resources/read", {"uri": "mqtt://latest/topic-in%2F%25%3F%20%C3%A4"}),
                                   ("tools/call", {"name": "mqtt_unsubscribe", "arguments": {"filter": "in/+"}})]:
                with contextlib.closing(client.http({"method": method, "params": params}, "second")) as denied:
                    assert denied.getresponse().status == 401

        send(peer, 0x82, b"\0\1" + text("out/#") + b"\0")
        assert receive(peer) == (0x90, b"\0\1\0")
        for qos, data in enumerate((b"hello", b"\0\xff", bytes(range(256)))):
            result = client.tool("mqtt_publish", topic="out/x", qos=qos, encoding="base64" if qos else "utf8",
                                 payload=base64.b64encode(data).decode() if qos else data.decode())
            assert result["status"] == ("acknowledged" if qos else "submitted")
            assert receive(peer) == (0x30, text("out/x") + data)
        assert client.tool("mqtt_wait", timeoutMs=0)["status"] == "empty"
        assert client.tool("mqtt_wait", timeoutMs=30)["status"] == "timeout"

        def wait():
            return client.submit("tools/call", {"name": "mqtt_wait", "arguments": {"filter": "in/+"}})

        def publish(data):
            send(peer, 0x30, text("in/x") + data)

        if not client.port:
            cancelled = wait()
            client.submit("notifications/cancelled", {"requestId": cancelled[0]}, notify=True)
            assert client.tool("mqtt_status")["waits"] == 0
        else:
            _, abandoned = wait()
            wait_until(lambda: client.tool("mqtt_status")["waits"] == 1)
            abandoned.close()
            wait_until(lambda: client.tool("mqtt_status")["waits"] == 0)
        if transport == "http" and revision == LEGACY:
            _, lost = wait()
            wait_until(lambda: client.tool("mqtt_status")["waits"] == 1)
            lost.sock.shutdown(socket.SHUT_WR)
            assert lost.sock.recv(1) == b""
            lost.close()
            # Publish at EOF without first polling for cancellation.
            publish(b"survives")
            wait_until(lambda: client.tool("mqtt_status")["buffered"] == 1)
            assert client.tool("mqtt_wait", timeoutMs=0)["message"]["payload"] == "survives"
        first = wait()
        wait_until(lambda: client.tool("mqtt_status")["waits"] == 1)
        second = wait()
        wait_until(lambda: client.tool("mqtt_status")["waits"] == 2)
        publish("Grüße\0".encode())
        publish(b"\0\xff")
        message = client.read(first)["result"]["structuredContent"]["message"]
        assert message["payload"] == "Grüße\0" and message["encoding"] == "utf8" and message["bytes"] == 8
        binary = client.read(second)["result"]["structuredContent"]["message"]
        assert binary["id"] > message["id"] and binary["encoding"] == "base64" and binary["bytes"] == 2
        assert base64.b64decode(binary["payload"]) == b"\0\xff"
        client.tool("mqtt_publish", topic="out/x", encoding="base64", payload=binary["payload"], qos=2)
        assert receive(peer) == (0x30, text("out/x") + b"\0\xff")

        for payload in (b"old", b"one", b"two", b"x" * 800):
            publish(payload)
        wait_until(lambda: client.tool("mqtt_status")["dropped"] == 2)
        assert client.tool("mqtt_status")["buffered"] == 2
        peek = client.tool("mqtt_peek")
        assert peek["message"]["payload"] == "one" and peek == client.tool("mqtt_wait", timeoutMs=0)
        assert client.tool("mqtt_wait")["message"]["payload"] == "two"
        assert client.tool("mqtt_status")["bytes"] == 0
        resources(client, peer)
        assert client.tool("mqtt_unsubscribe", filter="in/+")["status"] == "acknowledged"
        assert state("in/+") == "inactive"
        assert next(s for s in client.tool("mqtt_subscriptions")["subscriptions"] if s["filter"] == "in/+")["qos"] == 1
        print(transport, revision, "bidirectional text and binary, QoS 0/1/2, concurrent waits and overflow")


if __name__ == "__main__":
    signal.pthread_sigmask(signal.SIG_UNBLOCK, {signal.SIGTERM})
    with tempfile.TemporaryDirectory() as work:
        if sys.argv[3] == "channels":
            channels(Path(work))
            incoming_session(Path(work), LEGACY)
        elif sys.argv[3] == "controlled":
            deadlines(Path(work))
            controlled(Path(work))
            incoming_session(Path(work))
            admission(Path(work))
            store_failure(Path(work))
            tls_session(Path(work))
        else:
            exercise(Path(work), *sys.argv[3:5])
            if sys.argv[3] in ("stdio", "http"):
                result_capacity(Path(work), *sys.argv[3:5], 'in/ä"\\', ('sample "ß"\\\n' + "\x01" * 96).encode(), "utf8")
                result_capacity(Path(work), *sys.argv[3:5], "in/binary", b"\xff" * 463, "base64")
                result_capacity(Path(work), *sys.argv[3:5], "%" * 256, b"plain", "utf8")
            result_acceptance(Path(work), *sys.argv[3:5])
            if sys.argv[3:5] == ["http", LEGACY]:
                payload_budgets(Path(work))
            if sys.argv[3:5] == ["stdio", MODERN]:
                stdio_lifecycle(Path(work))
                subscription_restart(Path(work))
