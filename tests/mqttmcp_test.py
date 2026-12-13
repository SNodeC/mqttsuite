"""Run MQTTMCP against an isolated MQTTBroker and independent MQTT clients."""
import contextlib
import http.client
import json
import os
from pathlib import Path
import signal
import socket
import ssl
import subprocess
import sys
import tempfile
import time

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

    def submit(self, method, params=None, notify=False):
        self.sequence += 1
        args = dict(params or {})
        if self.revision == MODERN:
            args["_meta"] = {"io.modelcontextprotocol/protocolVersion": MODERN,
                             "io.modelcontextprotocol/clientCapabilities": {}}
        value = {"jsonrpc": "2.0", "method": method, "params": args}
        if not notify:
            value["id"] = self.sequence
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
        return self.sequence, connection

    def read(self, pending):
        number, connection = pending
        if connection:
            with contextlib.closing(connection), connection.getresponse() as response:
                assert response.status == 200, (response.status, response.read())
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
        if line.startswith(b"data: "):
            data = line[6:].strip()
    return json.loads(data)


@contextlib.contextmanager
def application(directory, broker_port, transport, revision, extra=()):
    config = directory / "mqttmcp.conf"
    config.touch()
    command = [sys.argv[2], "--config-file", str(config), "session", "--client-id", "mqttmcp-test",
               "in-mqtt", "remote", "--host", "127.0.0.1", "--port", str(broker_port),
               "mcp", "--transport", transport, *extra]
    port = tls = None
    if transport != "stdio":
        token = directory / "token"
        token.write_text("fixture\n")
        with socket.socket() as reservation:
            reservation.bind(("127.0.0.1", 0))
            port = reservation.getsockname()[1]
        command += ["--token-file", str(token), "mcp-" + transport, "local", "--port", str(port)]
        if transport == "https":
            cert, key = str(directory / "cert.pem"), str(directory / "key.pem")
            subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-subj", "/CN=localhost",
                            "-addext", "subjectAltName=DNS:localhost", "-keyout", key, "-out", cert, "-days", "1"],
                           check=True, capture_output=True)
            command += ["tls", "--cert", cert, "--cert-key", key]
            tls = ssl.create_default_context(cafile=cert)
    with tempfile.TemporaryFile() as log:
        process = subprocess.Popen(command, cwd=directory, stdin=subprocess.PIPE, stderr=log,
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
                client.submit("notifications/initialized", notify=True)
            yield client
            if port:
                process.terminate()
            else:
                process.stdin.close()
            status = process.wait(timeout=5)
            assert status == (256 - signal.SIGTERM if port else 0), status
            if not port:
                assert not process.stdout.read(), "non-protocol stdout"
        except BaseException:
            log.seek(0)
            sys.stderr.write(log.read().decode(errors="replace"))
            raise
        finally:
            if process.poll() is None:
                process.kill()
                process.wait()


def exercise(directory, transport, revision):
    with broker(directory) as (peer, port, _), application(directory, port, transport, revision) as client:
        tools = {item["name"] for item in client.call("tools/list")["tools"]}
        assert "mqtt_status" in tools
        until = time.monotonic() + 5
        while not client.tool("mqtt_status")["connected"]:
            assert time.monotonic() < until
            time.sleep(0.02)
        print(transport, revision, "authorized MCP and accepted MQTT session")


if __name__ == "__main__":
    signal.pthread_sigmask(signal.SIG_UNBLOCK, {signal.SIGTERM})
    with tempfile.TemporaryDirectory() as work:
        exercise(Path(work), *sys.argv[3:5])
