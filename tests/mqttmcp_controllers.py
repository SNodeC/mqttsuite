"""Opt-in production controller acceptance with a disposable profile and loopback Responses fixture."""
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


def configure(directory, broker_port, model, endpoint):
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
    save("codex-bridge", "bridge.conf", "codex", "--codex-home", str(home),
         "--app-server-executable", str(Path(sys.argv[4]).resolve(strict=True)), "--bridge-first-frontend-controller=false")
    save("codex-bridge-client", "client.conf", "codex-client", "--json", "--events",
         "--event-server", "mqtt", "--event-topic", "test/in", "--event-thread", "new",
         "--event-policy", "turn", "--event-wait-ms", "2000", "--event-interval-ms", "200")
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


def exercise(directory, peer, model, port, log, process, env):
    runtime = directory / "run"
    client = Client(None, port, None, MODERN)

    def messages():
        records = [json.loads(line) for line in log.read_text().splitlines() if line.startswith("{") and line.endswith("}")]
        return [r for r in records if r.get("kind") == "client.observations"]

    def latest():
        assert process.poll() is None, "launcher terminated"
        return (messages() or [{}])[-1]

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
        owner = subprocess.Popen(["codex-bridge-client", "--config-file", str(context)], env=env, cwd=directory,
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
            assert '"reason":"controller released"' in secondary.read_text()[before:]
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
    duplicate = subprocess.run(["codex-bridge-client", "--config-file", str(config)], stdin=subprocess.DEVNULL,
                               env=env, cwd=directory, capture_output=True, timeout=6)
    assert duplicate.returncode and b"controller" in duplicate.stdout + duplicate.stderr, duplicate
    assert client.tool("mqtt_status")["waits"] == 1
    print("Second controller denied without displacing the current owner")
    os.kill(process.pid, signal.SIGUSR1)
    wait_until(lambda: log.read_text().count("controller stopped") >= 2)
    wait_until(lambda: client.tool("mqtt_status")["waits"] == 0)
    with (directory / "headless.log").open("w") as out:
        detached = subprocess.Popen(["codex-bridge-client", "--config-file", str(config)], stdin=subprocess.DEVNULL,
                                    env=env, cwd=directory, stdout=out, stderr=out)
        try:
            wait_until(lambda: client.tool("mqtt_status")["waits"] == 1)
            assert detached.poll() is None and process.poll() is None
        finally:
            detached.terminate()
            detached.wait(timeout=5)
    print("Independent stop by signal and authorized restart without a terminal")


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
    with tempfile.TemporaryDirectory() as work, HTTPServer(("127.0.0.1", 0), Responses) as server:
        server.timeout = 6
        with broker(Path(work)) as (publisher, broker_port, _):
            run(Path(work), publisher, broker_port, server)
