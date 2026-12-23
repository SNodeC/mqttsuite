"""Configuration must fail before any MQTT CONNECT or bridge launch."""
import json
import os
import select
from pathlib import Path
import signal
import socket
import subprocess
import sys
import tempfile
import unittest

from mqttmcp_agent import options, send, receive, application, MODERN, role, wait_until


class Boundary(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = root = Path(temp.name)
        self.env = dict(os.environ, HOME=temp.name, XDG_RUNTIME_DIR=temp.name,
                        XDG_CONFIG_HOME=temp.name, XDG_STATE_HOME=temp.name)
        self.env.pop("CODEX_HOME", None)
        self.config = root / "profile" / "mqtt.conf"
        self.config.parent.mkdir()
        self.config.touch()
        self.project = root / "project"
        self.project.mkdir()
        self.token = root / "token"
        self.token.write_text("ordinary")
        self.base = ["mcp", "--transport", "http", "--token-file", str(self.token)]
        self.args = options(root, wait=0)

    def rejected(self, args, cause, fds=(), config=None):
        with socket.socket() as mqtt:
            mqtt.bind(("127.0.0.1", 0))
            mqtt.listen()
            mqtt.settimeout(0.1)
            cmd = [sys.argv[2], "--config-file", str(config or self.config), "in-mqtt", "remote",
                   "--port", str(mqtt.getsockname()[1]), *self.base, *args]
            with subprocess.Popen(cmd, cwd=self.root, env=self.env, pass_fds=fds, stdout=subprocess.PIPE,
                                  stderr=subprocess.STDOUT) as proc:
                try:
                    output = proc.communicate(timeout=2)[0]
                except subprocess.TimeoutExpired:
                    proc.terminate()
                    output = proc.communicate(timeout=4)[0]
                self.assertNotEqual(proc.returncode, 0)
                self.assertIn(cause.encode(), output, output[-500:])
                self.assertRaises(TimeoutError, mqtt.accept)

    def test_standalone(self):
        for config, cli in (("mcp.agent-policy=turn\nagent-unix.disabled=false\n", []),
                            ("[agent-unix.remote]\nsun-path=/unused\n", []),
                            ("mcp.mqtt-wait-for-inference-ms=0\n", []),
                            ("", ["--agent-policy", "turn"]), ("", ["agent-unix", "--disabled=false"])):
            with self.subTest(config=config, cli=cli):
                self.config.write_text(config)
                self.rejected(cli, "built without agent support")
        help_text = subprocess.run([sys.argv[2], "--config-file", "/dev/null", "mcp", "--help"],
                                   cwd=self.root, env=self.env, capture_output=True)
        self.assertNotIn(b"--agent-", help_text.stdout + help_text.stderr)

    def test_store(self):
        data = b'{"source":1,"filter":"dynamic","namespace":"n","name":"a","qos":0}'
        store = self.root / "state.commissions"
        args = [*self.args, "session", "--client-id", "test", "--retain-session", "--session-store", str(self.root / "state")]
        for value in (b"[]\x00garbage", b"[]\x00", b"[" + data[:-1] + b',"qos":1}]', b"[" + data, b"[] trailing"):
            with self.subTest(value=value):
                store.write_bytes(value)
                self.rejected(args, "Malformed commission store " + str(store))
                self.assertEqual(value, store.read_bytes())

    def test_descriptor(self):
        read, write = os.pipe()
        self.addCleanup(os.close, read)
        self.addCleanup(os.close, write)
        for fd, inherit in ((3, ()), (read, (read,)), (1, ()), (2, ()), (0, ())):
            with self.subTest(fd=fd, inherit=inherit):
                self.rejected(["--agent-ready-fd", str(fd), *self.args], "invalid ready descriptor", inherit)

    def test_workspace(self):
        root = self.root
        private = root / "private"
        private.mkdir()
        target = private / "config"
        target.touch()
        config = self.config.with_name("link")
        config.symlink_to(target)
        child = private / "child"
        child.mkdir()
        alias = root / "alias"
        alias.symlink_to(private)
        runtime = root / "run"
        runtime.mkdir(mode=0o700)
        self.env["XDG_RUNTIME_DIR"] = str(runtime)
        (root / ".codex").mkdir()
        (root / "home").mkdir()
        self.args[self.args.index("alpha")] = "new"
        for path in (root, private, child, alias, alias / ".." / "profile", runtime, root / ".codex", ".", "missing", None):
            with self.subTest(path=path):
                args = ["--agent-workspace", str(path)] if path else []
                self.rejected([*args, *self.args], "workspace", config=config)
        self.env["CODEX_HOME"] = "home"
        self.rejected(["--agent-workspace", str(root / "home"), *self.args], "workspace")
        for token in (self.token, root / "agent-token"):
            with self.subTest(token=token):
                token.rename(self.project / token.name)
                token.symlink_to(self.project / token.name)
                self.rejected(["--agent-workspace", str(self.project), *self.args], "workspace")
                token.unlink()
                (self.project / token.name).rename(token)
        self.rejected(["--agent-workspace", str(self.project), *self.args, "session", "--client-id", "test",
                       "--retain-session", "--session-store", "project/state"], "workspace")
        self.args[self.args.index("new")] = "alpha"
        self.rejected(["--agent-workspace", str(private), *self.args], "workspace", config=config)

    def test_workspace_at_binding(self):
        for case in ("config gone", "read", "resume", "cold", "separate"):
            with self.subTest(case=case), tempfile.TemporaryDirectory() as work, socket.socket(socket.AF_UNIX) as bridge, socket.socket() as mqtt:
                profile = Path(work)
                base = profile / "alias"
                base.symlink_to(self.config)
                (profile / "mqttmcp.conf").symlink_to(base)
                bridge.bind(str(profile / "bridge"))
                bridge.listen()
                bridge.settimeout(4)
                mqtt.bind(("127.0.0.1", 0))
                mqtt.listen()
                mqtt.settimeout(3)
                args = options(profile, wait=-1)
                if case in ("config gone", "separate"):
                    args[args.index("alpha")] = "new"
                    args[:0] = ["--agent-workspace", str(self.project)]
                with application(profile, mqtt.getsockname()[1], "http", MODERN, args, failure=case != "separate") as client:
                    with bridge.accept()[0] as peer, peer.makefile("rwb", buffering=0) as stream:
                        peer.settimeout(4)

                        def frame(**data):
                            stream.write(json.dumps(data).encode() + b"\n")

                        if case == "config gone":
                            frame(kind="bridge.connection", event="opened", connectionId="agent", role="observer")
                            frame(kind="bridge.controller", controllerConnectionId=None)
                            self.assertEqual(json.loads(stream.readline())["action"], "claim")
                            base.unlink()
                            frame(kind="bridge.controller", controllerConnectionId="agent")
                            frame(kind="bridge.provider", state="ready", providerGeneration=1)
                        else:
                            frame(kind="bridge.connection", event="opened", connectionId="agent", role="controller")
                            frame(kind="bridge.provider", state="ready", providerGeneration=1)
                            request = json.loads(stream.readline())["payload"]
                            if case == "separate":
                                assert request["method"] == "thread/start" and request["params"]["cwd"] == str(self.project)
                            else:
                                assert request["method"] == "thread/read"
                            if case == "resume":
                                frame(kind="appserver", payload={"id": request["id"], "result": {
                                    "thread": {"id": "alpha", "status": {"type": "notLoaded"}}}})
                                request = json.loads(stream.readline())["payload"]
                                assert request["method"] == "thread/resume"
                            cwd = self.project if case == "separate" else self.config.parent
                            frame(kind="appserver", payload={"id": request["id"], "result": {
                                "thread": {"id": "alpha", "cwd": str(cwd), "status": {"type": "notLoaded" if case == "cold" else "idle"}}}})
                        if case == "separate":
                            with mqtt.accept()[0] as broker:
                                assert receive(broker)[0] == 0x10
                        else:
                            self.assertEqual(client.process.wait(timeout=4), 1)
                            if case == "config gone":
                                self.assertNotIn(b"thread/start", stream.read())
                            if case == "cold":
                                self.assertNotIn(b"thread/resume", stream.read())
                            self.assertFalse(select.select([mqtt], [], [], 0.1)[0])

    def test_aliases(self):
        self.args[self.args.index("alpha")] = "new"
        args = ["--agent-workspace", str(self.project), *self.args]
        for token in (self.token, self.root / "agent-token", self.config):
            with self.subTest(token=token):
                link = self.project / token.name
                link.hardlink_to(token)
                self.rejected(args, "workspace")
                link.unlink()
        (self.root / "session.commissions").symlink_to(self.project / "store")
        self.rejected([*args, "session", "--client-id", "test", "--retain-session", "--session-store", "session"], "workspace")

    def test_short(self):
        first = self.args.index("--agent-commission")
        second = self.args.index("--agent-commission", first + 1)
        for n, pos in enumerate((first, second), 1):
            for count in ((0,) if n == 1 else (0, 7)):
                with self.subTest(n=n, count=count):
                    self.rejected([*self.args[:pos + count + 1], "agent-unix", "--disabled=false"],
                                  f"--agent-commission #{n} requires eight fields")

        self.config.write_text('mcp.agent-commission=["in" 7 "mqttmcp" "greenhouse" 0 false 1]\n')
        self.rejected([*self.args[:first], "agent-unix", "--disabled=false"], "--agent-commission #1 requires eight fields")

    def test_groups(self):
        args = options(self.root, wait=0, grants=("plant/in", "only"), commissions=())
        args = args[:args.index("--allow-publish")]
        first = ["plant/in", "7", "mqttmcp", "sensor", "1", "false", "4096", "8192"]
        second = ["only", "8", "mqttmcp", "pump", "0", "false", "4096", "8192"]
        bridge = ["agent-unix", "--disabled=false", "remote", "--sun-path", str(self.root / "bridge")]
        for n, groups in ((1, [first[:4], first[4:]]), (2, [first, second[:5], second[5:]]),
                          (1, [first + second]), (2, [first, second + ["extra"]]),
                          (2, [first, ["[" + ",".join(second) + "]"]])):
            with self.subTest(groups=groups):
                cli = [arg for fields in groups for arg in ["--agent-commission", *fields]]
                self.rejected([*args, *cli, *bridge], f"--agent-commission #{n} requires eight fields")

        config = self.root / "mqttmcp.conf"
        fields = 'mcp.agent-commission=["plant/in" 7 "mqttmcp" "sensor" 1 false 4096 8192 "only" 8 "mqttmcp" "pump" 0 false 4096'
        config.write_text(fields + "]\n")
        self.rejected([*args, *bridge], "--agent-commission #2 requires eight fields", config=config)
        config.write_text(fields + " 8192]\n")
        with socket.socket() as mqtt:
            mqtt.bind(("127.0.0.1", 0))
            mqtt.listen()
            with application(self.root, mqtt.getsockname()[1], "http", MODERN, [*args, *bridge]) as client:
                entries = role(client).tool("mqtt_subscriptions")["subscriptions"]
                self.assertEqual({e["filter"]: e["source"] for e in entries}, {"plant/in": 7, "only": 8})

    def test_commission(self):
        for count in range(1, 8):
            with self.subTest(fields=count):
                pos = self.args.index("--agent-commission")
                self.rejected([*self.args[:pos + count + 1], "agent-unix", "--disabled=false"],
                              "--agent-commission #1 requires eight fields")
        for field in ("greenhouse", "mqttmcp"):
            with self.subTest(field=field):
                args = self.args.copy()
                args[args.index(field)] = b"\xff"
                self.rejected(args, "source")
        for data in (b"", b" \t\n", b"a\0b", b"\xff"):
            with self.subTest(instructions=data):
                file = self.root / "procedure"
                file.write_bytes(data)
                args = self.args.copy()
                args[args.index("alpha")] = "new"
                self.rejected(["--agent-workspace", str(self.project), "--agent-instructions-file", str(file), *args], "agent")

    def test_source(self):
        args = options(self.root, wait=0, commissions=[("in", 2**64 - 2, "large")])
        with socket.socket() as mqtt:
            mqtt.bind(("127.0.0.1", 0))
            mqtt.listen()
            mqtt.settimeout(4)
            with application(self.root, mqtt.getsockname()[1], "http", MODERN, args) as client, mqtt.accept()[0] as peer:
                peer.settimeout(4)
                self.assertEqual(receive(peer)[0], 0x10)
                send(peer, 0x20, b"\0\0")
                send(peer, 0x90, receive(peer)[1][:2] + b"\0")
                wait_until(lambda: client.tool("mqtt_status")["pending"] == 0)
                agent = role(client)
                call = agent.submit("tools/call", {"name": "mqtt_subscribe", "arguments": {"filter": "dynamic"}})
                send(peer, 0x90, receive(peer)[1][:2] + b"\0")
                self.assertFalse(agent.read(call)["result"].get("isError"))
                self.assertEqual(next(s for s in agent.tool("mqtt_subscriptions")["subscriptions"]
                                      if s["filter"] == "dynamic")["source"], 1)


if __name__ == "__main__":
    signal.pthread_sigmask(signal.SIG_UNBLOCK, {signal.SIGTERM})
    cases = ["Boundary.test_" + name for name in ("descriptor", "workspace", "workspace_at_binding", "aliases", "store", "short", "groups", "commission", "source")]
    unittest.main(argv=[sys.argv[0], "-v", *(cases if sys.argv[1] == "agent" else ["Boundary.test_standalone"])])
