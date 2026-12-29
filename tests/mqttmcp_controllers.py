"""Opt-in production controller acceptance with a disposable profile and loopback Responses fixture."""
import base64
import json
import os
from pathlib import Path
import unittest
from contextlib import ExitStack
import select
import signal
import socket
import subprocess
import sys
import tempfile
from http.server import HTTPServer

from broker_smoke import broker, receive, send, text
from socket_directory import socket_directory
from mqttmcp_aisuite import Responses
from mqttmcp_test import Client, MODERN, application, certificate, wait_until


def configure(directory, broker_port, model, endpoint, native=False, publish=False):
    workspace = directory.parent / (directory.name + "-workspace")
    workspace.mkdir(mode=0o700)
    (directory / "token").write_text("fixture\n")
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
""")
    if endpoint:
        with (home / "config.toml").open("a") as profile:
            profile.write(f'[mcp_servers.mqtt]\nurl = "{endpoint}"\nbearer_token_env_var = "FIXTURE_MCP"\ntool_timeout_sec = 15\n')
    if publish:
        with (home / "config.toml").open("a") as profile:
            profile.write('[mcp_servers.mqtt.tools.mqtt_publish]\napproval_mode = "approve"\n')
    env = dict(PATH=f"{Path(sys.argv[2]).resolve().parent}:{Path(sys.argv[3]).resolve().parent}:/usr/bin:/bin",
               HOME=str(directory), XDG_CONFIG_HOME=str(directory), XDG_STATE_HOME=str(directory),
               XDG_RUNTIME_DIR=str(directory / "run"), TMPDIR=str(directory), CODEX_HOME=str(home),
               FIXTURE_MCP="agent")
    (directory / "run").mkdir(mode=0o700)

    def save(name, file, *args):
        process = subprocess.run([name, "-w", str(directory / file), *args], env=env, cwd=directory,
                                 capture_output=True, timeout=6)
        assert process.returncode == 2, (name, process.stderr)
        assert (directory / file).is_file()

    provider = []
    if native:
        env["ANTHROPIC_API_KEY"] = "local-fixture"
        provider = ["--model-provider", "anthropic", "--model", "aisuite-fixture-model",
                    "--anthropic-base-url", f"http://127.0.0.1:{model.server_port}"]
    save("codex-bridge", "bridge.conf", "codex", "--codex-home", str(home),
         "--app-server-executable", str(Path(sys.argv[4]).resolve(strict=True)), "--bridge-first-frontend-controller=false", *provider)
    return env


class Model(Responses):
    """Serve the existing Responses fixture or capture the native Messages request."""
    def do_POST(self):
        if self.path == "/v1/responses":
            super().do_POST()
        else:
            assert self.path == "/v1/messages" and self.headers["x-api-key"] == "local-fixture"
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            self.server.system = body["system"]
            self.server.inputs = [block for message in body["messages"] for block in message["content"]]
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.end_headers()
            for item in [
                {"type": "message_start", "message": {"type": "message", "id": "local", "role": "assistant",
                 "model": body["model"], "content": [], "usage": {"input_tokens": 1, "output_tokens": 0}}},
                {"type": "content_block_start", "index": 0, "content_block": {"type": "text", "text": ""}},
                {"type": "content_block_delta", "index": 0, "delta": {"type": "text_delta", "text": "fixture"}},
                {"type": "content_block_stop", "index": 0},
                {"type": "message_delta", "delta": {"stop_reason": "end_turn"}, "usage": {"output_tokens": 1}},
                {"type": "message_stop"},
            ]:
                self.wfile.write(f'event: {item["type"]}\ndata: {json.dumps(item)}\n\n'.encode())


class Integration(unittest.TestCase):
    def test_stdio_shared_bridge(self):
        self.stdio_agent(False)

    def test_stdio_child_bridge(self):
        self.stdio_agent(True)

    def test_interactive_and_agent_on_child_bridge(self):
        self.stdio_agent(True, shared=True)

    def stdio_agent(self, private, shared=False):
        # The fixture owns the MCP pipes. No second registration in the provider profile.
        with ExitStack() as stack:
            root = Path(stack.enter_context(socket_directory()))
            directory = root / "operator"
            directory.mkdir(mode=0o700)
            server = stack.enter_context(HTTPServer(("127.0.0.1", 0), Model))
            server.timeout = 10
            publisher, port, _ = stack.enter_context(broker(root))
            env = configure(directory, port, server, None)
            config = directory / "agent.json"
            config.write_text(json.dumps(dict(transport="stdio" if private else "unix", policy="turn", startupMs=-1,
                conversation="new", workspace=str(root / "operator-workspace"), allowSubscribe=["test/in"],
                commissions=[dict(source=1, name="sensor", filter="test/in")])))
            frontend = root / "frontend.sock"
            bridge = [str(Path(sys.argv[3]).resolve()), "--config-file", "/dev/null", "codex",
                      "--bridge-first-frontend-controller=false"]
            if shared:
                bridge.append("--bridge-shared-control=true")
            args = ["--agent-config", str(config)]
            if private:
                provider = root / "provider.sock"
                command = [sys.argv[4], "app-server", "--listen", "unix://" + str(provider)]
                bridge += ["--app-server-transport", "unix", "codex-bridge-app-server-unix", "remote",
                           "--sun-path", str(provider)]
            else:
                bridge += ["--app-server-executable", sys.argv[4], "--codex-home", env["CODEX_HOME"]]
            bridge += ["codex-bridge", "local", "--sun-path", str(frontend), "codex-bridge-stdio", "--disabled=false"]
            if private:
                args += ["agent-stdio", "remote", "--exec", " ".join(map(json.dumps, bridge))]
            else:
                command = bridge
                args += ["agent-unix", "remote", "--sun-path", str(frontend)]
            process = stack.enter_context(subprocess.Popen(command, cwd=directory, env=env, stdin=subprocess.PIPE,
                                                          stdout=subprocess.PIPE, bufsize=0, stderr=stack.enter_context(tempfile.TemporaryFile())))
            stack.callback(process.terminate)
            wait_until((provider if private else frontend).exists)
            with application(directory, port, "stdio", MODERN, args) as agent:
                def status():
                    return agent.tool("mqtt_status")["agent"]

                wait_until(lambda: status()["bindingReady"] and
                           agent.tool("mqtt_subscriptions")["subscriptions"][0]["state"] == "active")
                self.assertTrue(status()["controller"])
                self.assertTrue(status()["conversation"] not in ("", "new"))
                if private:
                    ui = stack.enter_context(socket.socket(socket.AF_UNIX))
                    ui.settimeout(4)
                    ui.connect(str(frontend))
                    events = stack.enter_context(ui.makefile("rb", buffering=0))
                else:
                    events = process.stdout
                opened = json.loads(events.readline())
                self.assertEqual(opened["role"], "observer")
                if shared:
                    def control(action, owner):
                        ui.sendall(json.dumps({"kind": "bridge.controller", "action": action}).encode() + b"\n")
                        event = {}
                        while event.get("kind") != "bridge.controller" or event.get("controllerConnectionId") != owner:
                            event = json.loads(events.readline())
                        self.assertEqual(len(event["autonomousConnectionIds"]), 1)

                    generation = status()["generation"]
                    control("claim", opened["connectionId"])
                send(publisher, 0x30, text("test/in") + b"stdio-turn")
                server.handle_request()
                item, = [i for i in server.inputs if i.get("name") == "sensor"]
                self.assertEqual(json.loads(item["output"])["payload"], "stdio-turn")
                wait_until(lambda: status()["completed"] == 1)
                self.assertEqual(status()["started"], 1)
                for method in ("turn/started", "turn/completed"):
                    event = {}
                    while event.get("method") != method:
                        self.assertTrue(select.select([events], [], [], 4)[0], method)
                        event = json.loads(events.readline()).get("payload", {})
                    self.assertEqual(event["params"]["threadId"], status()["conversation"])
                if shared:
                    control("release", None)
                    self.assertTrue(status()["controller"] and status()["bindingReady"])
                    self.assertEqual(status()["generation"], generation)
            self.assertIsNone(process.poll())

    def test_responses(self):
        self.exercise(False, False)

    def test_anthropic(self):
        self.exercise(True, True)

    def test_tls(self):
        self.exercise(False, False, "tls4")

    def test_websocket(self):
        self.exercise(False, False, "wss4")

    def exercise(self, native, private, transport="unix"):
        with ExitStack() as stack:
            root = Path(stack.enter_context(socket_directory()))
            directory = root / "operator"
            directory.mkdir(mode=0o700)
            server = stack.enter_context(HTTPServer(("127.0.0.1", 0), Model))
            server.timeout = 10
            publisher, broker_port, _ = stack.enter_context(broker(root))
            with socket.socket() as reservation:
                reservation.bind(("127.0.0.1", 0))
                port = reservation.getsockname()[1]
            publish = not native and transport != "tls4"
            env = configure(directory, broker_port, server, f"http://127.0.0.1:{port}/mcp", native, publish)
            agent = directory / "agent"
            agent.write_text("agent\n")
            instructions = directory / "instructions"
            instructions.write_text("Keep commissioned documents separate. PROC_8712")
            settings = dict(conversation="new", workspace=str(root / "operator-workspace"), instructionsFile=str(instructions),
                            policy="context", transport="stdio" if private else transport, intervalMs=100, maxBytes=65536,
                            allowSubscribe=["test/in", "test/up"], commissions=[
                                dict(filter="test/in", name="greenhouse", source=7),
                                dict(filter="test/up", name="pump", source=8)])
            config = directory / "agent.json"
            log = directory / "log"
            out = stack.enter_context(log.open("w"))
            bridge = [str(Path(sys.argv[3]).resolve()), "--config-file", str(directory / "bridge.conf")]
            cmd = [str(Path(sys.argv[2]).resolve()), "--config-file", "/dev/null", "in-mqtt", "remote", "--port", str(broker_port),
                   "mcp", "--transport", "http", "--token-file", str(directory / "token"), "--agent-token-file", str(agent),
                   "--agent-config", str(config), "--subscribe", "test/+", "--resource", "test/in", "--allow-publish", "action",
                   "mcp-http", "socket", "--reuse-address", "local", "--port", str(port)]
            if transport != "unix":
                with socket.socket() as remote:
                    remote.bind(("127.0.0.1", 0))
                    bridge_port = str(remote.getsockname()[1])
                cert, key = certificate(directory)
                instance = "codex-bridge-" + transport[:-1] + "-ipv4"
                bridge.extend(["codex-bridge", "--disabled=true", instance, "--disabled=false", "local", "--port", bridge_port,
                               "tls", "--cert", cert, "--cert-key", key])
                cmd.extend(["agent-" + transport, "remote", "--port", bridge_port, "tls", "--ca-cert", cert])
            if private:
                bridge.extend(["codex-bridge", "--disabled=true", "codex-bridge-stdio", "--disabled=false"])
                cmd.extend(["agent-stdio", "remote", "--exec", " ".join(map(json.dumps, bridge))])

            def stop(child):
                if child.poll() is None:
                    child.terminate()
                    child.wait(timeout=12)

            def launch(args):
                child = subprocess.Popen(args, env=env, cwd=directory, stdin=subprocess.DEVNULL, stdout=out, stderr=out)
                stack.callback(stop, child)
                return child

            client = Client(None, port, None, MODERN)

            def status():
                return client.tool("mqtt_status")["agent"]

            def start():
                config.write_text(json.dumps(settings))
                child = launch(cmd)
                wait_until(lambda: child.poll() is not None or log.read_text().count("MCP ready") == run)
                assert child.poll() is None
                if not private and run == 1:
                    launch(bridge)
                wait_until(lambda: status()["bindingReady"] and client.tool("mqtt_subscriptions")["subscriptions"][0]["state"] == "active")
                return child

            expected = []
            labels = []

            def observe(topic, data, size, counter, count):
                waiting = client.submit("tools/call", {"name": "mqtt_wait"})
                wait_until(lambda: client.tool("mqtt_status")["waits"] == 1)
                send(publisher, 0x30, text(topic) + data)
                item = client.read(waiting)["result"]["structuredContent"]["message"]
                raw = base64.b64decode(item["payload"], validate=True) if item["encoding"] == "base64" else item["payload"].encode()
                assert raw == data and item["bytes"] == len(raw)
                document = json.dumps(item, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
                assert len(document.encode()) == size, (len(document.encode()), size)
                wait_until(lambda: status()[counter] == count)
                assert client.tool("mqtt_status")["waits"] == 0
                if counter != "rejected":
                    expected.append(document)
                    labels.append("greenhouse" if topic == "test/in" else "pump")

            def verify(turn):
                act = turn == 3 and not native
                if act:
                    send(publisher, 0x82, b"\0\x01" + text("action") + b"\0")
                    assert receive(publisher) == (0x90, b"\0\x01\0")
                server.publish = act
                server.inputs = None
                server.handle_request()
                assert server.inputs is not None
                if native:
                    assert instructions.read_text() in str(server.system)
                    items = [i for i in server.inputs if i["type"] == "document"]
                    assert [i["title"] for i in items] == ["External data from mqttmcp." + label for label in labels]
                    assert all(i["source"]["media_type"] == "text/plain" and "tool_use_id" not in i for i in items)
                    documents = [i["source"]["data"] for i in items]
                else:
                    assert any(instructions.read_text() in str(i) and i.get("role") == "developer" for i in server.inputs)
                    items = [i for i in server.inputs if i["type"] == "function_call_output"]
                    assert [i["name"] for i in items] == labels
                    assert all(i["namespace"] == "mqttmcp" and "call_id" not in i for i in items)
                    documents = [i["output"] for i in items]
                assert documents == expected, ([len(d.encode()) for d in documents], [len(d.encode()) for d in expected])
                rest = json.dumps([i for i in server.inputs if i not in items], ensure_ascii=False)
                for document in expected:
                    if native:
                        assert json.loads(document)["payload"] not in str(server.system)
                    assert json.dumps(json.loads(document)["payload"], ensure_ascii=False)[1:-1] not in rest
                    assert json.dumps(document, ensure_ascii=False)[1:-1] not in rest
                if act:
                    server.inputs = None
                    server.handle_request()
                    assert server.inputs is not None
                    result = next(i for i in server.inputs if i.get("call_id") == "act_1" and i["type"] == "function_call_output")
                    if publish:
                        assert "submitted" in str(result), str(result)[:500]
                        assert receive(publisher) == (0x30, text("action") + b"lamp-on")
                    else:
                        assert "rejected MCP tool call" in str(result)
                    assert not select.select([publisher], [], [], 0.1)[0]
                wait_until(lambda: status()["completed"] == turn)

            try:
                run = 1
                child = start()
                binary = bytes(range(256)) * 23 + bytes(range(154))
                utf8 = "測".encode() * 2686
                escaped = b'"\\' * 2014 + b"ab"
                observe("test/in", utf8, 8192, "inserted", 1)
                observe("test/up", binary, 8192, "inserted", 2)
                observe("test/in", b"x" * 8059, 8193, "rejected", 1)
                observe("test/in", b"x" * 11866, 12001, "rejected", 2)
                assert status()["started"] == 0
                settings.update(policy="turn", conversation=status()["conversation"])
                del settings["instructionsFile"]
                stop(child)
                run = 2
                child = start()
                observe("test/in", b"y" * 8059, 8193, "rejected", 1)
                observe("test/in", escaped, 8192, "started", 1)
                verify(1)
                observe("test/up", binary[::-1], 8192, "started", 2)
                verify(2)
                observe("test/in", utf8, 8192, "started", 3)
                verify(3)
            except BaseException:
                print(log.read_text()[-2700:], file=sys.stderr)
                raise


if __name__ == "__main__":
    signal.pthread_sigmask(signal.SIG_UNBLOCK, {signal.SIGTERM})
    unittest.main(argv=[sys.argv[0], *sys.argv[5:]])
