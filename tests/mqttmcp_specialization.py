"""Opt-in controller tests with the same four executable arguments as mqttmcp_controllers.py."""
import json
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

from mqttmcp_controllers import Client, MODERN, Model, broker, configure, report, send, text, wait_until


BOOTSTRAP = Path(__file__).resolve().parents[1] / "mqttmcp/bootstrap/bootstrap.sh"


def available_port():
    with socket.socket() as reservation:
        reservation.bind(("127.0.0.1", 0))
        port = reservation.getsockname()[1]
    return port


class Procedures(unittest.TestCase):
    def test_controller_owned(self):
        self.exercise(True, False)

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
            env["MCP_BEARER_TOKEN"] = "fixture"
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
            config.write_text(config.read_text().replace('event-policy="turn"', 'event-policy="context"') +
                              f'\ncodex-controller.instructions-file="{procedure}"\n')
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

            launch("mqttmcp", "--config-file", str(directory / "mqttmcp.conf"))
            peer = Client(None, port, None, MODERN)
            if external:
                app = launch(BOOTSTRAP, "app-server", profile)
                wait_until(lambda: "listening" in diagnostics.read_text().lower() or app.poll() is not None)
                self.assertIsNone(app.poll(), diagnostics.read_text()[-800:])
            if not private:
                listener = launch(BOOTSTRAP, "bridge", profile)
                wait_until(lambda: Path(bridge["path"]).is_socket() or listener.poll() is not None)
                self.assertIsNone(listener.poll(), diagnostics.read_text()[-800:])
            controller = launch(BOOTSTRAP, "controller", profile, interactive=True)

            def command(line):
                print(line, file=controller.stdin, flush=True)

            def ready():
                return report(log).get("state") == "receiving" or controller.poll() is not None

            try:
                wait_until(ready)
                self.assertIsNone(controller.poll())
                status = report(log)
                self.assertTrue(all(status[k] for k in ("specialized", "controller", "providerReady", "connected")))
                thread = status["conversation"]
                self.assertNotEqual(thread, "new")
                wait_until(lambda: peer.tool("mqtt_status")["waits"] == 1)
                send(publisher, 0x30, text("test/in") + b"reading-721")
                wait_until(lambda: report(log).get("inserted") == 1)
                self.assertEqual(report(log)["started"], 0)
                data = peer.call("resources/read", {"uri": "mqtt://latest/topic-test%2Fin"})
                expected = json.loads(data["contents"][0]["text"])["message"]
                self.assertFalse(select.select([server], [], [], 0.1)[0], "inference before the question")
                print("One inserted observation, no model request before the question")
                if private and not external:
                    command("quit")
                    controller.stdin.close()
                    self.assertEqual(controller.wait(timeout=10), 0)
                    config.write_text(config.read_text().replace('event-thread="new"', f'event-thread="{thread}"'))
                    procedure.write_text("# Grow\nGROW_6172\n")
                    output.seek(0)
                    output.truncate()
                    controller = launch(BOOTSTRAP, "controller", profile, interactive=True)
                    wait_until(ready)
                    self.assertIsNone(controller.poll())
                    self.assertEqual(report(log)["conversation"], thread)
                    self.assertFalse(report(log)["specialized"])
                    self.assertFalse(select.select([server], [], [], 0.1)[0])
                    print("Cold resume by ID with changed procedure and no preliminary inference")
                command("watch on")
                command(f"turn {thread} --skill review-probe -- Check reading-721?")
                server.inputs = None
                server.handle_request()
                self.assertIsNotNone(server.inputs)
                docs = [item for item in server.inputs if item.get("type") == "function_call_output"]
                self.assertEqual(len(docs), 1)
                self.assertEqual((docs[0]["namespace"], docs[0]["name"]), ("mqtt", "mqtt_wait"))
                self.assertEqual(json.loads(docs[0]["output"]), expected)
                self.assertTrue(any("TECH_8291" in str(i) and i.get("role") == "developer" for i in server.inputs))
                self.assertTrue(any("SKILL_0219" in str(i) and i.get("role") == "user" for i in server.inputs))
                self.assertNotIn("GROW_6172", str(server.inputs))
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
                self.assertEqual(report(log)["conversation"], thread)
                for marker in ["TECH_8291", "GROW_6172"]:
                    self.assertNotIn(marker, log.read_text() + diagnostics.read_text())
                command("events disable")
                command("quit")
                controller.stdin.close()
                self.assertEqual(controller.wait(timeout=10), 0)
                if external:
                    self.assertIsNone(app.poll())
                if not private:
                    self.assertIsNone(listener.poll())
                print("Independent grower, no cross-thread context, external ownership preserved")
            except Exception:
                print("Controller state", report(log), "exit", controller.poll(), file=sys.stderr)
                print(diagnostics.read_text()[-1000:], file=sys.stderr)
                raise


if __name__ == "__main__":
    signal.pthread_sigmask(signal.SIG_UNBLOCK, {signal.SIGTERM})
    unittest.main(argv=[sys.argv[0], *sys.argv[5:]])
