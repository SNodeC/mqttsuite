"""Opt-in controller tests with the same four executable arguments as mqttmcp_controllers.py."""
import json
import os
from pathlib import Path
import select
import signal
import socket
import subprocess
import sys
import tempfile
import unittest
from contextlib import ExitStack
from http.server import HTTPServer

from mqttmcp_controllers import Client, MODERN, Model, broker, configure, send, text, wait_until


BOOTSTRAP = Path(__file__).resolve().parents[1] / "mqttmcp/bootstrap/bootstrap.sh"


def available_port():
    with socket.socket() as reservation:
        reservation.bind(("127.0.0.1", 0))
        port = reservation.getsockname()[1]
    return port


class Procedures(unittest.TestCase):
    def test_controller_owned(self):
        self.exercise(True, False)

    @unittest.skipIf(os.getenv("MQTTMCP_TEST_WS") == "0", "no provider WebSocket")
    def test_external_provider(self):
        self.exercise(True, True)

    def test_shared_bridge(self):
        self.exercise(False, False)

    def exercise(self, private, external):
        with ExitStack() as stack:
            root = Path(stack.enter_context(tempfile.TemporaryDirectory()))
            directory = root / "operator"
            directory.mkdir(mode=0o700)
            server = stack.enter_context(HTTPServer(("127.0.0.1", 0), Model))
            server.timeout = 10
            publisher, broker_port, _ = stack.enter_context(broker(root))
            port = available_port()
            env = configure(directory, broker_port, server, f"http://127.0.0.1:{port}/mcp")
            env["MCP_BEARER_TOKEN"] = "agent"
            cwd = root / "operator-workspace"
            home = directory / "codex/config.toml"
            home.write_text(home.read_text().split("[mcp_servers.mqtt]")[0] +
                            f'\n[projects."{cwd}"]\ntrust_level="trusted"\n')
            skill = cwd / ".agents/skills/review-probe/SKILL.md"
            skill.parent.mkdir(parents=True)
            skill.write_text("---\nname: review-probe\ndescription: Check probe readings.\n---\nSKILL_0219\n")
            procedure = directory / "review-probe.md"
            procedure.write_text("# Review\nTECH_8291\n")
            config = directory / "client.conf"
            config.write_text(f'codex-controller.instructions-file="{procedure}"\ncodex-controller.json=true\n')
            token = directory / "agent-token"
            token.write_text("agent\n")
            provider = {"command": str(Path(sys.argv[4]).resolve()), "codex-home": "codex"}
            if external:
                provider.update(transport="ws", host="127.0.0.1", security="legacy", port=available_port())
            bridge = {"transport": "stdio"} if private else {"transport": "unix", "path": str(root / "bridge.sock")}
            name = """bridge's "program" $literal"""
            (directory / name).symlink_to(Path(sys.argv[3]).resolve().with_name("codex-bridge"))
            deployment = {"mqttbroker": {"security": "legacy", "port": broker_port},
                          "mqttmcp": {"transport": "http", "security": "legacy", "port": port},
                          "app-server": provider, "bridge": dict(bridge, command="./" + name),
                          "controller": {"config": "client.conf"}}
            profile = directory / "deployment.json"
            profile.write_text(json.dumps(deployment))
            log = directory / "events.jsonl"
            output = stack.enter_context(log.open("w"))
            diagnostics = directory / "diagnostics"
            errors = stack.enter_context(diagnostics.open("w"))

            def stop(child):
                if child.poll() is None:
                    child.terminate()
                    child.wait(timeout=12)

            def launch(*args, interactive=False):
                child = subprocess.Popen(args, env=env, cwd=directory, text=True, stderr=errors,
                                         stdin=subprocess.PIPE if interactive else subprocess.DEVNULL,
                                         stdout=output if interactive else errors)
                if child.stdin:
                    stack.callback(child.stdin.close)
                stack.callback(stop, child)
                return child

            command_line = ["mqttmcp", "--config-file", "/dev/null", "in-mqtt", "remote", "--port", str(broker_port),
                    "mcp", "--transport", "http", "--token-file", str(directory / "token"), "--agent-token-file", str(token),
                    "--agent-policy", "context", "--agent-conversation", "new", "--agent-workspace", str(cwd),
                    "--agent-instructions-file", str(procedure), "--agent-allow-subscribe", "test/in",
                    "--agent-commission", "test/in", "1", "mqttmcp", "procedure", "0", "false", "8192", "8192",
                    "--subscribe", "test/in", "--resource", "test/in",
                    "mcp-http", "socket", "--reuse-address", "local", "--port", str(port)]
            if private:
                args = [str(directory / name), "--config-file", "/dev/null", "codex"]
                if external:
                    args += ["--app-server-transport", "websocket-ipv4", "codex-bridge-app-server-websocket-ipv4",
                             "remote", "--host", "127.0.0.1", "--port", str(provider["port"])]
                else:
                    args += ["--app-server-executable", provider["command"], "--codex-home", str(directory / "codex")]
                args += ["codex-bridge", "--disabled=true", "codex-bridge-stdio", "--disabled=false"]
                command_line += ["agent-stdio", "--disabled=false", "remote", "--exec", " ".join(map(json.dumps, args))]
            else:
                command_line += ["agent-unix", "--disabled=false", "remote", "--sun-path", bridge["path"]]

            peer = Client(None, port, None, MODERN)
            if external:
                app = launch(BOOTSTRAP, "app-server", profile)
                wait_until(lambda: "listening" in diagnostics.read_text().lower() or app.poll() is not None)
                self.assertIsNone(app.poll(), diagnostics.read_text()[-800:])
            if not private:
                listener = launch(BOOTSTRAP, "bridge", profile)
                wait_until(lambda: Path(bridge["path"]).is_socket() or listener.poll() is not None)
                self.assertIsNone(listener.poll(), diagnostics.read_text()[-800:])
                other = stack.enter_context(socket.socket(socket.AF_UNIX))
                other.settimeout(5)
                other.connect(bridge["path"])
                stream = stack.enter_context(other.makefile("rwb", buffering=0))

                def control(action, **arguments):
                    stream.write(json.dumps(dict(kind="bridge.controller", action=action, **arguments)).encode() + b"\n")

                def until(key, value):
                    message = json.loads(stream.readline())
                    while message.get(key) != value:
                        message = json.loads(stream.readline())
                    return message

                owner = until("kind", "bridge.connection")["connectionId"]
                control("claim")
                until("controllerConnectionId", owner)

            process = launch(*command_line)
            wait_until(lambda: "MCP ready" in diagnostics.read_text() or process.poll() is not None)
            self.assertIsNone(process.poll(), diagnostics.read_text()[-800:])
            def report():
                return peer.tool("mqtt_status")["agent"]

            def command(line):
                print(line, file=controller.stdin, flush=True)

            def ready():
                return report()["bindingReady"] and peer.tool("mqtt_subscriptions")["subscriptions"][0]["state"] == "active"

            try:
                if not private:
                    until("controllerConnectionId", owner)
                    wait_until(lambda: report()["providerReady"])
                    self.assertFalse(report()["controller"] or report()["bindingReady"])
                    control("transfer", targetConnectionId="frontend-2")
                    until("controllerConnectionId", "frontend-2")
                    control("claim")
                    until("code", "controller-claim-rejected")
                wait_until(ready)
                self.assertIsNone(process.poll())
                status = report()
                self.assertTrue(all(status[k] for k in ("specialized", "controller", "providerReady")))
                thread = status["conversation"]
                self.assertNotEqual(thread, "new")
                self.assertEqual(peer.tool("mqtt_status")["waits"], 0)
                send(publisher, 0x30, text("test/in") + b"reading-721")
                wait_until(lambda: report().get("inserted") == 1)
                self.assertEqual(report()["started"], 0)
                data = peer.call("resources/read", {"uri": "mqtt://latest/topic-test%2Fin"})
                expected = json.loads(data["contents"][0]["text"])["message"]
                self.assertFalse(select.select([server], [], [], 0.1)[0], "inference before the question")
                print("One inserted observation, no model request before the question")
                stop(process)
                if private and not external:
                    procedure.write_text("# Grow\nGROW_6172\n")
                    cold = command_line.copy()
                    start = cold.index("--agent-policy")
                    cold[start:cold.index("--agent-allow-subscribe")] = ["--agent-policy", "display", "--agent-conversation", thread]
                    restarted = launch(*cold)
                    wait_until(lambda: diagnostics.read_text().count("MCP ready") == 2 or restarted.poll() is not None)
                    self.assertIsNone(restarted.poll(), diagnostics.read_text()[-800:])
                    wait_until(ready)
                    self.assertEqual(report()["conversation"], thread)
                    self.assertFalse(report()["specialized"])
                    send(publisher, 0x30, text("test/in") + b"DISPLAY_ONLY_671")
                    wait_until(lambda: report()["displayed"] == 1)
                    self.assertEqual(report()["started"] + report()["inserted"], 0)
                    self.assertIn("DISPLAY_ONLY_671", diagnostics.read_text())
                    self.assertFalse(select.select([server], [], [], 0.1)[0])
                    stop(restarted)
                controller = launch(BOOTSTRAP, "controller", profile, interactive=True)
                wait_until(lambda: '"bridge.provider"' in log.read_text() and '"ready"' in log.read_text())
                if not private:
                    command("acquire")
                    wait_until(lambda: '"role":"controller"' in log.read_text() or '"controllerConnectionId":"frontend-3"' in log.read_text())
                command(f"resume {thread}")
                wait_until(lambda: any(json.loads(line).get("payload", {}).get("result", {}).get("thread", {}).get("id") == thread
                                       for line in log.read_text().splitlines() if line.endswith("}")))
                self.assertFalse(select.select([server], [], [], 0.1)[0])
                command("watch on")
                command(f"turn {thread} --skill review-probe -- Check reading-721?")
                server.inputs = None
                server.handle_request()
                self.assertIsNotNone(server.inputs)
                docs = [item for item in server.inputs if item.get("type") == "function_call_output"]
                self.assertEqual(len(docs), 1)
                self.assertEqual((docs[0]["namespace"], docs[0]["name"]), ("mqttmcp", "procedure"))
                self.assertEqual(json.loads(docs[0]["output"]), expected)
                self.assertTrue(any("TECH_8291" in str(i) and i.get("role") == "developer" for i in server.inputs))
                self.assertTrue(any("SKILL_0219" in str(i) and i.get("role") == "user" for i in server.inputs))
                self.assertNotIn("GROW_6172", str(server.inputs))
                self.assertNotIn("DISPLAY_ONLY_671", str(server.inputs))
                wait_until(lambda: '"turn/completed"' in log.read_text())
                self.assertFalse(select.select([server], [], [], 0.1)[0])
                print("One request with exact MQTT document, procedure and explicit user skill")
                if not private or external:
                    procedure.write_text("# Grow\nGROW_6172\n")
                command(f"new --cwd {cwd} -- Check shade conditions")
                server.inputs = None
                server.handle_request()
                self.assertIsNotNone(server.inputs)
                self.assertTrue(any("GROW_6172" in str(i) and i.get("role") == "developer" for i in server.inputs))
                for marker in ["TECH_8291", "SKILL_0219", "reading-721"]:
                    self.assertNotIn(marker, str(server.inputs))
                wait_until(lambda: log.read_text().count('"turn/completed"') >= 2)
                self.assertFalse(select.select([server], [], [], 0.1)[0])
                for marker in ["TECH_8291", "GROW_6172"]:
                    self.assertNotIn(marker, log.read_text() + diagnostics.read_text())
                command("quit")
                controller.stdin.close()
                self.assertEqual(controller.wait(timeout=10), 0)
                if external:
                    self.assertIsNone(app.poll())
                if not private:
                    self.assertIsNone(listener.poll())
                print("Independent grower, no cross-thread context, external ownership preserved")
            except Exception:
                print("Controller state", log.read_text()[-700:], file=sys.stderr)
                print(diagnostics.read_text()[-1000:], file=sys.stderr)
                raise


if __name__ == "__main__":
    signal.pthread_sigmask(signal.SIG_UNBLOCK, {signal.SIGTERM})
    unittest.main(argv=[sys.argv[0], *sys.argv[5:]])
