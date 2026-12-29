"""Opt-in AISuite acceptance test. Only the bridge starts Codex. No account or real model."""
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import os
from pathlib import Path
import signal
import socket
import subprocess
import sys

from broker_smoke import broker, connect, receive, send, text
from socket_directory import socket_directory
from mqttmcp_test import wait_until


class Responses(BaseHTTPRequestHandler):
    def do_POST(self):
        assert self.path == "/v1/responses", self.path
        body = self.rfile.read(int(self.headers["Content-Length"]))
        request = json.loads(body)
        self.server.inputs = request["input"]
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.end_headers()
        def emit(event, **fields):
            data = {"type": event, **fields}
            self.wfile.write(f"event: {event}\ndata: {json.dumps(data)}\n\n".encode())

        output = []
        emit("response.created", response={"id": "resp_fixture", "output": output})
        if getattr(self.server, "publish", False):
            self.server.publish = False
            assert any(t.get("name") == "mcp__mqtt" and t["type"] == "namespace" for t in request["tools"])
            call = {"type": "function_call", "namespace": "mcp__mqtt", "name": "mqtt_publish", "id": "fc_1", "call_id": "act_1",
                    "arguments": json.dumps({"topic": "action", "payload": "lamp-on"})}
            emit("response.output_item.done", item=call, output_index=0)
            output.append(call)
        emit("response.completed", response={"id": "resp_fixture", "output": output})


def exercise(stream, peer, subscriber, model, directory):
    sequence = 0
    notifications = []

    def read():
        envelope = json.loads(stream.readline())
        if envelope["kind"] == "bridge.connection":
            assert envelope["role"] == "controller"
        if envelope["kind"] == "appserver":
            message = envelope["payload"]
            if "method" in message:
                assert "id" not in message, "unexpected provider request, no approvals granted"
                notifications.append(message)
        return envelope

    def request(method, **params):
        nonlocal sequence
        sequence += 1
        payload = {"jsonrpc": "2.0", "id": sequence, "method": method, "params": params}
        stream.write(json.dumps({"kind": "appserver", "payload": payload}).encode() + b"\n")
        stream.flush()
        return sequence

    def response(number, key="result"):
        message = read().get("payload", {})
        while "id" not in message:
            message = read().get("payload", {})
        assert message["id"] == number and key in message, message
        return message[key]

    def tool(name, **arguments):
        return request("mcpServer/tool/call", threadId=thread, server="mqtt", tool=name, arguments=arguments)

    def result(number):
        value = response(number)
        assert not value.get("isError"), value
        return value["structuredContent"]

    state = read()
    while state.get("state") != "ready":
        state = read()
    thread = response(request("thread/start", cwd=str(directory), ephemeral=True))["thread"]["id"]
    inventory = response(request("mcpServerStatus/list", threadId=thread, serverName="mqtt"))
    assert any(server["name"] == "mqtt" and "mqtt_wait" in server["tools"] for server in inventory["data"]), inventory
    denied = response(request("mcpServer/event/stream/start", threadId=thread, server="mqtt",
                              subscriptionId="local", name="fixture", arguments={}), "error")
    assert "only supported for hosted apps" in denied["message"], denied
    print("Ordinary MCP discovered, hosted event stream refused")

    wait_until(lambda: result(tool("mqtt_status"))["connected"])
    assert result(tool("mqtt_subscribe", filter="test/in"))["status"] == "acknowledged"
    # Losing controller authority bars new operations but cannot recall a consuming call.
    earlier = tool("mqtt_wait", filter="test/in", timeoutMs=5000)
    wait_until(lambda: result(tool("mqtt_status"))["waits"] == 1)
    stream.write(b'{"kind":"bridge.controller","action":"release"}\n')
    assert response(tool("mqtt_wait", filter="test/in", timeoutMs=30), "error")["code"] == -32001
    send(peer, 0x30, text("test/in") + b"stale")
    assert result(earlier)["message"]["payload"] == "stale"
    stream.write(b'{"kind":"bridge.controller","action":"claim"}\n')
    print("Observer denied, previous wait still completed and was discarded")
    assert result(tool("mqtt_wait", filter="test/in", timeoutMs=30))["status"] == "timeout"
    outputs = []
    for payload, encoding, encoded in [(b"probe-1738", "utf8", "probe-1738"), (b"\x00\xff", "base64", "AP8=")]:
        pending = tool("mqtt_wait", filter="test/in", timeoutMs=5000)
        wait_until(lambda: result(tool("mqtt_status"))["waits"] == 1)
        send(peer, 0x30, text("test/in") + payload)
        observed = result(pending)["message"]
        assert observed["topic"] == "test/in" and not observed["retained"]
        assert observed["payload"] == encoded and observed["encoding"] == encoding and observed["bytes"] == len(payload)
        outputs.append({"name": "mqtt_wait", "namespace": "mqtt", "output": json.dumps(observed)})
    assert result(tool("mqtt_peek"))["status"] == "empty"
    print("Idle asynchronous wait, independent status response, text and binary receipt confirmed")

    # This fixture authorizes context and a single turn for its own ephemeral thread.
    context = dict(outputs[0], type="function_call_output")
    response(request("thread/inject_items", threadId=thread, items=[context]))
    assert not any(n["method"] == "turn/started" for n in notifications)
    turn = response(request("turn/start", threadId=thread, input=[], toolOutput=outputs[1]))["turn"]
    while not any(n["method"] == "turn/started" for n in notifications):
        read()
    started = next(n["params"] for n in notifications if n["method"] == "turn/started")
    assert started["threadId"] == thread and started["turn"]["id"] == turn["id"]
    assert started["turn"]["status"] == "inProgress"
    # Hold the model response while the same connection receives during a turn.
    pending = tool("mqtt_wait", filter="test/in", timeoutMs=5000)
    wait_until(lambda: result(tool("mqtt_status"))["waits"] == 1)
    send(peer, 0x30, text("test/in") + b"active")
    assert result(pending)["message"]["payload"] == "active"
    assert not any(n["method"] == "turn/completed" for n in notifications)
    model.handle_request()
    external = [item for item in model.inputs if item.get("type") == "function_call_output"]
    assert len(external) == 2 and external[0]["id"] != external[1]["id"]
    roles = json.dumps([i for i in model.inputs if "role" in i or i.get("type") == "message"])
    for item, expected in zip(external, outputs):
        assert json.loads(expected["output"])["payload"] not in roles
        assert {k: item[k] for k in expected} == expected
        assert "call_id" not in item
    while not any(n["method"] == "turn/completed" for n in notifications):
        read()
    for method, status in [("turn/started", "inProgress"), ("turn/completed", "completed")]:
        matching = [n["params"] for n in notifications if n["method"] == method]
        assert len(matching) == 1 and matching[0]["threadId"] == thread
        assert matching[0]["turn"]["id"] == turn["id"] and matching[0]["turn"]["status"] == status
    print("Both external outputs reached the loopback Responses request in one explicit Codex turn")

    # Fixed host action, independent of the model endpoint and of publication contents.
    assert result(tool("mqtt_publish", topic="test/out", payload="ack", qos=1))["status"] == "acknowledged"
    assert receive(subscriber) == (0x30, text("test/out") + b"ack")
    assert result(tool("mqtt_unsubscribe", filter="test/in"))["status"] == "acknowledged"
    assert result(tool("mqtt_subscriptions"))["subscriptions"][0]["state"] == "inactive"
    print("Active reception, fixed host acknowledgement at subscriber and unsubscribe confirmed")


def run(directory, peer, port, model):
    mcp, bridge, codex = [str(Path(path).resolve(strict=True)) for path in sys.argv[2:5]]
    args = ["--config-file", "/dev/null", "in-mqtt", "remote", "--host", "127.0.0.1", "--port", str(port),
            "mcp", "--allow-subscribe", "test/in", "--allow-publish", "test/out"]
    home = directory / "codex"
    home.mkdir()
    (home / "config.toml").write_text(f"""
model = "gpt-5"
model_provider = "fixture"
[model_providers.fixture]
name = "fixture"
base_url = "http://127.0.0.1:{model.server_port}/v1"
wire_api = "responses"
requires_openai_auth = false
supports_websockets = false
[analytics]
enabled = false
[mcp_servers.mqtt]
command = {json.dumps(mcp)}
args = {json.dumps(args)}
tool_timeout_sec = 15
""")
    env = dict(PATH="/usr/bin:/bin", HOME=str(directory), XDG_RUNTIME_DIR=str(directory), TMPDIR=str(directory),
               XDG_CONFIG_HOME=str(directory), XDG_STATE_HOME=str(directory), CODEX_HOME=str(home))
    cmd = [bridge, "--config-file", "/dev/null", "codex", "--app-server-executable", codex, "--codex-home", str(home)]
    endpoint = directory / "codex-bridge.sock"
    with connect(port, "fixture-subscriber") as subscriber, socket.socket(socket.AF_UNIX) as frontend:
        send(subscriber, 0x82, b"\0\1" + text("test/out") + b"\0")
        assert receive(subscriber) == (0x90, b"\0\1\0")
        process = subprocess.Popen(cmd, cwd=directory, env=env)
        try:
            wait_until(endpoint.exists)
            frontend.settimeout(15)
            frontend.connect(str(endpoint))
            with frontend.makefile("rwb") as stream:
                exercise(stream, peer, subscriber, model, directory)
        finally:
            frontend.close()
            process.terminate()
            process.wait(timeout=6)


if __name__ == "__main__":
    signal.pthread_sigmask(signal.SIG_UNBLOCK, {signal.SIGTERM})
    with socket_directory() as work, HTTPServer(("127.0.0.1", 0), Responses) as server:
        server.timeout = 10
        with broker(Path(work)) as (publisher, broker_port, _):
            run(Path(work), publisher, broker_port, server)
