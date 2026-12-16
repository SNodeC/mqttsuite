"""Opt-in production controller acceptance with a disposable profile and loopback Responses fixture."""
import base64
import json
import os
from pathlib import Path
import re
import signal
import socket
import subprocess
import sys
import tempfile
from http.server import HTTPServer

from broker_smoke import broker, send, text
from mqttmcp_aisuite import Responses
from mqttmcp_test import Client, MODERN, wait_until


def configure(directory, broker_port, model, endpoint, native=False):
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
[mcp_servers.mqtt]
url = "{endpoint}"
bearer_token_env_var = "FIXTURE_MCP"
tool_timeout_sec = 15
""")
    env = dict(PATH=f"{Path(sys.argv[2]).resolve().parent}:{Path(sys.argv[3]).resolve().parent}:/usr/bin:/bin",
               HOME=str(directory), XDG_CONFIG_HOME=str(directory), XDG_STATE_HOME=str(directory),
               XDG_RUNTIME_DIR=str(directory / "run"), TMPDIR=str(directory), CODEX_HOME=str(home),
               FIXTURE_MCP="fixture")
    (directory / "run").mkdir(mode=0o700)

    def save(name, file, *args):
        process = subprocess.run([name, "-w", str(directory / file), *args], env=env, cwd=directory,
                                 capture_output=True, timeout=6)
        assert process.returncode == 2, (name, process.stderr)
        assert (directory / file).is_file()

    save("mqttmcp", "mqttmcp.conf", "in-mqtt", "remote", "--port", str(broker_port), "mcp",
         "--transport", "http", "--token-file", str(directory / "token"), "--allow-subscribe", "test/in",
         "--resource", "test/in", "mcp-http", "local", "--port", endpoint.split(":")[-1].split("/")[0])
    provider = []
    if native:
        env["ANTHROPIC_API_KEY"] = "local-fixture"
        provider = ["--model-provider", "anthropic", "--model", "aisuite-fixture-model",
                    "--anthropic-base-url", f"http://127.0.0.1:{model.server_port}"]
    save("codex-bridge", "bridge.conf", "codex", "--codex-home", str(home),
         "--app-server-executable", str(Path(sys.argv[4]).resolve(strict=True)), "--bridge-first-frontend-controller=false", *provider)
    save("codex-controller", "client.conf", "codex-controller", "--json", "--events",
         "--event-server", "mqtt", "--event-topic", "test/in", "--event-thread", "new",
         "--event-workspace", str(workspace), "--event-max-bytes", "65536", "--event-policy", "turn",
         "--event-wait-ms", "2000", "--event-interval-ms", "200")
    return env


def generic_ui(directory, env, log, process):
    # The unmodified UI is a generic peer. Exercise an explicit bridge transfer
    # without any observation configuration, conversation selection or UI hooks.
    endpoint = str(directory / "run" / "codex-bridge.sock")
    command = [str(Path(sys.argv[5]).resolve(strict=True)), "--config-file", "/dev/null",
               "codex-ui-unix", "--disabled=false", "remote", "--sun-path", endpoint]
    ui_env = dict(env, QT_QPA_PLATFORM="offscreen", LANG="C.UTF-8")
    ui_log = directory / "ui.log"
    with socket.socket(socket.AF_UNIX) as peer, peer.makefile("rb") as stream, ui_log.open("w") as output:
        peer.settimeout(8)
        peer.connect(endpoint)

        def controller():
            event = json.loads(stream.readline())
            while event["kind"] != "bridge.controller":
                event = json.loads(stream.readline())
            return event["controllerConnectionId"]

        owner = json.loads(stream.readline())
        assert owner["role"] == "observer" and controller() is None
        peer.sendall(b'{"kind":"bridge.controller","action":"claim"}\n')
        assert controller() == owner["connectionId"]
        start = len(log.read_text())
        ui = subprocess.Popen(command, env=ui_env, cwd=directory, stdout=output, stderr=output)
        try:
            def connections():
                return re.findall(r"frontend connected connection=(frontend-\d+)", log.read_text()[start:])

            wait_until(lambda: connections() or ui.poll() is not None)
            assert ui.poll() is None, ui_log.read_text()[-1500:]
            assert controller() == owner["connectionId"]  # The UI joined as an observer.
            target, = connections()
            peer.sendall(json.dumps({"kind": "bridge.controller", "action": "transfer",
                                     "targetConnectionId": target}).encode() + b"\n")
            assert controller() == target
            os.kill(process.pid, signal.SIGUSR2)
            wait_until(lambda: "controller restart failed" in log.read_text()[start:])
            assert "controller exited before readiness (1)" in log.read_text()[start:]
            assert controller() == target and process.poll() is None and ui.poll() is None
        finally:
            if ui.poll() is None:
                ui.terminate()
            ui.wait(timeout=8)
        assert controller() is None and "discard-" not in ui_log.read_text()
    print("Explicit transfer to generic CodexUI, occupied restart refused and control released on disconnect")


def records(log):
    return [json.loads(line) for line in log.read_text().splitlines() if line.startswith("{") and line.endswith("}")]


def report(log):
    return next((r for r in reversed(records(log)) if r.get("kind") == "client.observations"), {})


def exercise(directory, peer, model, port, log, process, env):
    runtime = directory / "run"
    client = Client(None, port, None, MODERN)

    def latest():
        assert process.poll() is None, "launcher terminated"
        return report(log)

    def command(line):
        with (runtime / "commands").open("w") as pipe:
            pipe.write(line + "\n")

    def ready():
        wait_until(lambda: latest().get("state") == "receiving")
        wait_until(lambda: client.tool("mqtt_status")["waits"] == 1)

    def publish(payload):
        send(peer, 0x30, text("test/in") + payload)

    def complete(payload):
        model.inputs = None
        model.handle_request()
        assert model.inputs is not None, "no model request"
        outputs = [i for i in model.inputs if i.get("type") == "function_call_output"]
        event = json.loads(outputs[-1]["output"])
        assert outputs[-1]["name"] == "mqtt_wait" and outputs[-1]["namespace"] == "mqtt"
        assert event["topic"] == "test/in" and event["payload"] == payload and "call_id" not in outputs[-1]
        assert (event["encoding"], event["bytes"]) == (("base64", 2) if payload == "AP8=" else ("utf8", len(payload)))
        assert all(payload not in json.dumps(item) for item in model.inputs if "role" in item)

    ready()
    thread = latest()["conversation"]
    assert thread and thread != "new"
    command("raw " + json.dumps({"jsonrpc": "2.0", "id": "cwd-test", "method": "thread/read", "params": {"threadId": thread}}))

    def workspace():
        replies = (r.get("payload") for r in records(log))
        return next((r["result"]["thread"]["cwd"] for r in replies if isinstance(r, dict) and r.get("id") == "cwd-test"), None)

    wait_until(workspace)
    assert Path(workspace()) == directory.parent / (directory.name + "-workspace")
    print("New Codex conversation uses its authorized workspace outside the service profile")
    assert len(client.call("tools/list")["tools"]) == 8
    wait_until(lambda: latest().get("timeouts", 0) > 0)
    ready()
    publish(b"first-7291")
    wait_until(lambda: latest().get("started") == 1)
    ready()
    publish(b"\0\xff")
    wait_until(lambda: latest().get("deferred") == 1)
    assert client.tool("mqtt_status")["waits"] == 0
    complete("first-7291")
    complete("AP8=")
    wait_until(lambda: latest().get("completed") == 2)
    assert client.tool("mqtt_peek")["status"] == "empty"
    resource = client.call("resources/read", {"uri": "mqtt://latest/topic-test%2Fin"})
    assert json.loads(resource["contents"][0]["text"])["message"]["payload"] == "AP8="
    print("Two separate turns, active deferral, binary-safe tool output and independent latest value")
    ready()
    command("events suspend")
    wait_until(lambda: latest().get("state") == "suspended")
    publish(b"discard-suspended")
    wait_until(lambda: latest().get("stale") == 1)
    command("events resume")
    ready()
    command("release")
    wait_until(lambda: latest().get("state") == "suspended")
    publish(b"discard-revoked")
    wait_until(lambda: latest().get("stale") == 2)
    before = len(log.read_text())
    command("acquire")
    wait_until(lambda: '"controllerConnectionId":"frontend-' in log.read_text()[before:])
    command("events enable")
    ready()
    assert latest()["conversation"] == thread and latest()["started"] == 2
    command("events disable")
    wait_until(lambda: latest().get("state") == "disabled")
    command("events status")
    command("threads")
    wait_until(lambda: '"kind":"appserver"' in log.read_text())
    command("quit")
    wait_until(lambda: "controller stopped" in log.read_text())
    assert process.poll() is None and (runtime / "codex-bridge.sock").is_socket()
    wait_until(lambda: client.tool("mqtt_status")["waits"] == 0)
    assert "discard-" not in log.read_text() and "AP8=" not in log.read_text()
    print("Suspension, revocation, stale consumption, reauthorization and independent controller stop")
    config = directory / "client.conf"
    config.write_text(config.read_text().replace('event-thread="new"', 'event-thread="' + thread + '"'))
    assert thread in config.read_text()
    # A new client needs its own grant, even for the same conversation.
    context = directory / "context.conf"
    context.write_text(config.read_text().replace('event-policy="turn"', 'event-policy="context"'))
    secondary = directory / "context.log"
    with secondary.open("w") as output:
        owner = subprocess.Popen(["codex-controller", "--config-file", str(context)], env=env, cwd=directory,
                                 stdin=subprocess.PIPE, stdout=output, stderr=output, text=True)
        try:
            wait_until(lambda: client.tool("mqtt_status")["waits"] == 1)
            assert thread in secondary.read_text() and '"policy":"context"' in secondary.read_text()
            os.kill(process.pid, signal.SIGUSR2)
            wait_until(lambda: "controller restart failed" in log.read_text())
            assert process.poll() is None and "controller exited before readiness (1)" in log.read_text()
            publish(b"context-input")
            wait_until(lambda: '"inserted":1' in secondary.read_text())
            wait_until(lambda: client.tool("mqtt_status")["waits"] == 1)
            before = len(secondary.read_text())
            owner.stdin.write("release\n")
            owner.stdin.flush()
            wait_until(lambda: '"controllerConnectionId":null' in secondary.read_text()[before:])
            wait_until(lambda: report(secondary).get("state") == "suspended")
            revoked = report(secondary)
            assert revoked["reason"] == "controller lost" and not revoked["controller"]
            assert revoked["conversation"] == thread and revoked["inserted"] == 1
            assert client.tool("mqtt_status")["waits"] == 1
            publish(b"discard-context")
            wait_until(lambda: '"stale":1' in secondary.read_text())
            assert "discard-" not in secondary.read_text() and '"started":1' not in secondary.read_text()
        finally:
            owner.stdin.close()
            owner.terminate()
            owner.wait(timeout=5)
    wait_until(lambda: client.tool("mqtt_status")["waits"] == 0)
    if len(sys.argv) > 5:
        generic_ui(directory, env, log, process)
        assert client.tool("mqtt_status")["waits"] == 0
    os.kill(process.pid, signal.SIGUSR2)
    wait_until(lambda: log.read_text().count("controller ready") == 2)
    ready()
    assert latest()["conversation"] == thread
    print("Controller restart on the same thread and running bridge")
    publish(b"after-handover")
    complete("after-handover")
    assert "discard-" not in json.dumps(model.inputs)
    context_items = [item for item in model.inputs if "context-input" in json.dumps(item)]
    assert len(context_items) == 1 and context_items[0]["type"] == "function_call_output"
    assert context_items[0]["name"] == "mqtt_wait" and "call_id" not in context_items[0]
    wait_until(lambda: latest().get("completed") == 1)
    ready()
    print("Inserted CLI context reached the next request without revoked content")
    duplicate = subprocess.run(["codex-controller", "--config-file", str(config)], stdin=subprocess.DEVNULL,
                               env=env, cwd=directory, capture_output=True, timeout=6)
    assert duplicate.returncode and b"controller" in duplicate.stdout + duplicate.stderr, duplicate
    assert client.tool("mqtt_status")["waits"] == 1
    print("Second controller denied without displacing the current owner")
    os.kill(process.pid, signal.SIGUSR1)
    wait_until(lambda: log.read_text().count("controller stopped") >= 2)
    wait_until(lambda: client.tool("mqtt_status")["waits"] == 0)
    with (directory / "headless.log").open("w") as out:
        detached = subprocess.Popen(["codex-controller", "--config-file", str(config)], stdin=subprocess.DEVNULL,
                                    env=env, cwd=directory, stdout=out, stderr=out)
        try:
            wait_until(lambda: client.tool("mqtt_status")["waits"] == 1)
            assert detached.poll() is None and process.poll() is None
        finally:
            detached.terminate()
            detached.wait(timeout=5)
    print("Independent stop by signal and authorized restart without a terminal")


class Model(Responses):
    """Serve the existing Responses fixture or capture the native Messages request."""
    def do_POST(self):
        if self.path == "/v1/responses":
            super().do_POST()
        else:
            assert self.path == "/v1/messages" and self.headers["x-api-key"] == "local-fixture"
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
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


def integrity(directory, peer, broker_port, model, native):
    with socket.socket() as reservation:
        reservation.bind(("127.0.0.1", 0))
        port = reservation.getsockname()[1]
    endpoint = f"http://127.0.0.1:{port}/mcp"
    env = configure(directory, broker_port, model, endpoint, native)
    config = directory / "client.conf"
    config.write_text(config.read_text().replace('event-policy="turn"', 'event-policy="context"'))
    client = Client(None, port, None, MODERN)
    log = directory / "integrity.log"
    expected = []

    def observe(payload, size, counter, value):
        wait_until(lambda: client.tool("mqtt_status")["waits"] == 1)
        send(peer, 0x30, text("test/in") + payload)
        wait_until(lambda: report(log).get(counter) == value or report(log)["state"] == "suspended")
        assert report(log)[counter] == value, report(log)
        resource = client.call("resources/read", {"uri": "mqtt://latest/topic-test%2Fin"})
        message = json.loads(resource["contents"][0]["text"])["message"]
        original = (base64.b64decode(message["payload"], validate=True) if message["encoding"] == "base64"
                    else message["payload"].encode())
        assert original == payload and message["bytes"] == len(payload)
        document = json.dumps(message, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
        assert len(document.encode()) == size, (len(document.encode()), size)
        if counter == "dropped":
            assert report(log)["reason"] == "Codex document limit"
        else:
            expected.append(document)

    def verify(turn):
        model.inputs = None
        model.handle_request()
        assert model.inputs is not None, "no model request"
        if native:
            items = [i for i in model.inputs if i["type"] == "document"]
            assert all(i["title"] == "External data from mqtt.mqtt_wait" and i["source"]["media_type"] == "text/plain"
                       and "tool_use_id" not in i for i in items)
            documents = [i["source"]["data"] for i in items]
        else:
            items = [i for i in model.inputs if i["type"] == "function_call_output"]
            assert all(i["namespace"] == "mqtt" and i["name"] == "mqtt_wait" and "call_id" not in i for i in items)
            documents = [i["output"] for i in items]
        assert documents == expected, ([len(d.encode()) for d in documents], [len(d.encode()) for d in expected])
        rest = json.dumps([i for i in model.inputs if i not in items], ensure_ascii=False)
        for document in expected:
            payload = json.loads(document)["payload"]
            assert json.dumps(payload, ensure_ascii=False)[1:-1] not in rest
            assert json.dumps(document, ensure_ascii=False)[1:-1] not in rest
        print(directory.name, "request", turn, "matched ordered document sizes", [len(d.encode()) for d in documents])
        wait_until(lambda: report(log)["completed"] == turn)

    command = [str(Path(sys.argv[3]).resolve()), str(directory), endpoint]
    with log.open("w") as out:
        child = subprocess.Popen(command, env=env, cwd=directory, stdout=out, stderr=out)
        try:
            wait_until(lambda: "controller ready" in log.read_text() or child.poll() is not None)
            assert child.poll() is None
            thread = report(log)["conversation"]
            # The compact publication envelope is 134 (UTF-8) or 136 (Base64) bytes for these IDs.
            binary = bytes(range(256)) * 23 + bytes(range(154))
            utf8 = "測".encode() * 2686
            escaped = b'"\\' * 2014 + b"ab"
            observe(utf8, 8192, "inserted", 1)
            observe(binary, 8192, "inserted", 2)
            observe(b"x" * 8059, 8193, "dropped", 1)
            observe(b"x" * 11866, 12001, "dropped", 2)
            assert report(log)["inserted"] == 2 and report(log)["started"] == 0
            child.send_signal(signal.SIGUSR1)
            wait_until(lambda: "controller stopped" in log.read_text())
            wait_until(lambda: client.tool("mqtt_status")["waits"] == 0)
            config.write_text(config.read_text().replace('event-thread="new"', f'event-thread="{thread}"')
                              .replace('event-policy="context"', 'event-policy="turn"'))
            child.send_signal(signal.SIGUSR2)
            wait_until(lambda: log.read_text().count("controller ready") == 2)
            observe(b"y" * 8059, 8193, "dropped", 1)
            assert report(log)["started"] == 0
            observe(escaped, 8192, "started", 1)
            verify(1)
            observe(binary[::-1], 8192, "started", 2)
            verify(2)
            observe(utf8, 8192, "started", 3)
            verify(3)
            print(directory.name, "exact context and turn equality through three requests, 8192 bytes accepted, 8193 rejected")
        except BaseException:
            print(log.read_text()[-2200:], file=sys.stderr)
            raise
        finally:
            child.terminate()
            child.wait(timeout=12)


def launcher_stops(directory, broker_port, model):
    # Hold the real client before provider readiness. Only the HTTP service is launcher-owned.
    with socket.socket() as reservation, socket.socket(socket.AF_UNIX) as listener:
        reservation.bind(("127.0.0.1", 0))
        port = reservation.getsockname()[1]
        endpoint = f"http://127.0.0.1:{port}/mcp"
        env = configure(directory, broker_port, model, endpoint)
        runtime = directory / "run"
        path = runtime / "codex-bridge.sock"
        listener.bind(str(path))
        listener.listen(1)
        listener.settimeout(7)
        reservation.close()
        for terminate in ("restart", "initial"):
            command = [str(Path(sys.argv[3]).resolve()), str(directory), endpoint, "external"]
            log = directory / "supervisor.log"
            with log.open("w") as out:
                child = subprocess.Popen(command, env=env, cwd=directory, stdout=out, stderr=out)
                try:
                    for step in (range(3) if terminate == "restart" else range(1)):
                        if step:
                            child.send_signal(signal.SIGUSR2)
                        connection, _ = listener.accept()
                        with connection:
                            connection.settimeout(4)
                            if terminate == "restart" and step < 2:
                                child.send_signal(signal.SIGUSR1)
                                assert connection.recv(1) == b"", "controller survived stop during readiness"
                                wait_until(lambda: log.read_text().count("controller stopped") == step + 1)
                                assert child.poll() is None
                                assert Client(None, port, None, MODERN).tool("mqtt_status")["connected"]
                            else:
                                child.terminate()
                                assert connection.recv(1) == b""
                    assert child.wait(timeout=12) == 0
                except BaseException:
                    print("launcher phase", terminate, step, child.poll(), log.read_text()[-1500:], file=sys.stderr)
                    raise
                finally:
                    if child.poll() is None:
                        child.terminate()
                        child.wait(timeout=12)
                assert path.is_socket() and not (runtime / "commands").exists() and not (runtime / "ready").exists()
                with socket.socket() as probe:
                    assert probe.connect_ex(("127.0.0.1", port)) != 0
    print("USR1 and TERM before initial and restarted readiness, owned MQTTMCP cleanup and external socket preservation")


def run(directory, peer, broker_port, model):
    with socket.socket() as reservation:
        reservation.bind(("127.0.0.1", 0))
        port = reservation.getsockname()[1]
    endpoint = f"http://127.0.0.1:{port}/mcp"
    env = configure(directory, broker_port, model, endpoint)
    cmd = [str(Path(sys.argv[3]).resolve(strict=True)), str(directory), endpoint]
    log = directory / "run.log"
    with log.open("w") as output:
        process = subprocess.Popen(cmd, cwd=directory, env=env, stdout=output, stderr=output)
        try:
            wait_until(lambda: "controller ready" in log.read_text() or process.poll() is not None)
            assert process.poll() is None
            duplicate = subprocess.run(cmd, cwd=directory, env=env, capture_output=True, timeout=5)
            assert duplicate.returncode and b"already supervised" in duplicate.stderr
            exercise(directory, peer, model, port, log, process, env)
        except BaseException:
            print(log.read_text()[-4000:], file=sys.stderr)
            raise
        finally:
            process.terminate()
            process.wait(timeout=12)
        assert process.returncode == 0, process.returncode
        assert not (directory / "run" / "codex-bridge.sock").exists()
        with socket.socket() as probe:
            assert probe.connect_ex(("127.0.0.1", port)) != 0
        # Reuse the exact conversation after an app-server restart. Codex alone owns stdio.
        profile = directory / "codex" / "config.toml"
        args = ["--config-file", "/dev/null", "in-mqtt", "remote", "--port", str(broker_port),
                "mcp", "--allow-subscribe", "test/in"]
        profile.write_text(profile.read_text().split("[mcp_servers.mqtt]")[0] +
                           f'[mcp_servers.mqtt]\ncommand = {json.dumps(str(Path(sys.argv[2]).resolve()))}\n'
                           f'args = {json.dumps(args)}\ntool_timeout_sec = 15\n')
        config = directory / "client.conf"
        config.write_text(config.read_text().replace('event-policy="turn"', 'event-policy="display"'))
        stdio = directory / "stdio.log"
        with stdio.open("w") as stream:
            child = subprocess.Popen([*cmd[:2], "stdio"], cwd=directory, env=env, stdout=stream, stderr=stream)
            try:
                wait_until(lambda: "controller ready" in stdio.read_text() or child.poll() is not None)
                assert child.poll() is None, stdio.read_text()[-1500:]
                send(peer, 0x30, text("test/in") + b"stdio-display")
                wait_until(lambda: '"payload":"stdio-display"' in stdio.read_text())
                assert '"started":1' not in stdio.read_text()
                with socket.socket() as probe:
                    assert probe.connect_ex(("127.0.0.1", port)) != 0
            finally:
                child.terminate()
                child.wait(timeout=12)
        assert child.returncode == 0
        print("Resumed the explicit ID on Codex-owned stdio with display-only disposition")
        (directory / "bridge.conf").write_text("[codex]\nunknown-option=invalid\n")
        failed = subprocess.run(cmd, cwd=directory, env=env, capture_output=True, timeout=15)
        assert failed.returncode and b"bridge" in failed.stderr, failed
        print("Owned services stopped and failed bridge startup reported")


if __name__ == "__main__":
    signal.pthread_sigmask(signal.SIG_UNBLOCK, {signal.SIGTERM})
    with tempfile.TemporaryDirectory() as work, HTTPServer(("127.0.0.1", 0), Model) as server:
        server.timeout = 6
        with broker(Path(work)) as (publisher, broker_port, _):
            profile = Path(work) / "profile"
            profile.mkdir(mode=0o700)
            run(profile, publisher, broker_port, server)
            supervisor = Path(work) / "supervisor"
            supervisor.mkdir(mode=0o700)
            launcher_stops(supervisor, broker_port, server)
            for backend in ("responses", "anthropic"):
                target = Path(work) / backend
                target.mkdir(mode=0o700)
                integrity(target, publisher, broker_port, server, backend == "anthropic")
