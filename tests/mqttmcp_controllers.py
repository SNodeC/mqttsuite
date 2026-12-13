"""Opt-in production controller acceptance with a disposable profile and loopback Responses fixture."""
import json
import os
from pathlib import Path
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

    ready()
    thread = latest()["conversation"]
    assert thread and thread != "new"
    assert len(client.call("tools/list")["tools"]) == 8
    wait_until(lambda: latest().get("timeouts", 0) > 0)
    ready()
    publish(b"first")
    wait_until(lambda: latest().get("started") == 1)
    ready()
    publish(b"\0\xff")
    wait_until(lambda: latest().get("deferred") == 1)
    assert client.tool("mqtt_status")["waits"] == 0
    complete("first")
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
    if len(sys.argv) > 5:
        manager, shell = [str(Path(p).resolve(strict=True)) for p in sys.argv[5:7]]
        ui_env = dict(env, CODEXUI_OBSERVATION_SHELL=shell, CODEXUI_OBSERVATION_THREAD=thread,
                      QT_QPA_PLATFORM="offscreen", QT_SCALE_FACTOR_ROUNDING_POLICY="PassThrough", LANG="C.UTF-8")
        for key in ["DISPLAY", "XAUTHORITY", "QT_SCALE_FACTOR", "CODEXUI_OBSERVATION_LARGE", "CODEXUI_OBSERVATION_CAPTURES"]:
            if key in os.environ:
                ui_env[key] = os.environ[key]
        ui_log = directory / "ui.log"
        with ui_log.open("w") as output:
            ui = subprocess.Popen([manager, "observationHandover"], env=ui_env, cwd=directory, stdout=output, stderr=output)
            try:
                wait_until(lambda: "interactive ready" in ui_log.read_text() or ui.poll() is not None)
                assert ui.poll() is None
                wait_until(lambda: client.tool("mqtt_status")["waits"] == 1)
                os.kill(process.pid, signal.SIGUSR2)
                wait_until(lambda: "controller restart failed" in log.read_text())
                assert process.poll() is None and "controller exited before readiness (1)" in log.read_text()
                publish(b"interactive-input")
                wait_until(lambda: "interactive released" in ui_log.read_text() or ui.poll() is not None)
                assert ui.poll() is None
                wait_until(lambda: client.tool("mqtt_status")["waits"] == 1)
                publish(b"discard-interactive")
                assert ui.wait(timeout=20) == 0
                assert "discard-interactive" not in ui_log.read_text()
            finally:
                if ui.poll() is None:
                    ui.terminate()
                    ui.wait(timeout=5)
                print(ui_log.read_text()[:6000])
        wait_until(lambda: client.tool("mqtt_status")["waits"] == 0)
    config = directory / "client.conf"
    config.write_text(config.read_text().replace('event-thread="new"', 'event-thread="' + thread + '"'))
    assert thread in config.read_text()
    os.kill(process.pid, signal.SIGUSR2)
    wait_until(lambda: log.read_text().count("controller ready") == 2)
    ready()
    assert latest()["conversation"] == thread
    print("Controller restart on the same thread and running bridge")
    if len(sys.argv) > 5:
        publish(b"after-handover")
        complete("after-handover")
        assert "interactive-input" in json.dumps(model.inputs) and "discard-" not in json.dumps(model.inputs)
        wait_until(lambda: latest().get("completed") == 1)
        ready()
        print("Inserted interactive context reached the next request without revoked content")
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
