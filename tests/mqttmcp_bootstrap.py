"""Check the deployment authority at schema, normalization and launcher boundaries."""
import json
import os
from pathlib import Path
import shlex
import subprocess
import unittest

from jsonschema import Draft202012Validator
from socket_directory import socket_directory


BOOTSTRAP = Path(__file__).resolve().parents[1] / "mqttmcp/bootstrap"
SCHEMA = BOOTSTRAP / "deployment.schema.json"
GREENHOUSE = BOOTSTRAP.parent / "examples/greenhouse/provisioning/deployment.json"


class Bootstrap(unittest.TestCase):
    def setUp(self):
        temp = socket_directory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.path = self.root / "profile with spaces.json"
        self.schema = Draft202012Validator(json.loads(SCHEMA.read_text()))

    def test_shared_desk_in_separate_directories(self):
        guide = (BOOTSTRAP.parent / "docs/user-guide.md").read_text()
        desk = self.root / "desk"
        job = self.root / "devices/meter"
        desk.mkdir()
        (desk / "gateway.conf").write_text("mcp-http.socket.reuse-address=true\n")
        job.mkdir(parents=True)
        socket = desk / "bridge.sock"

        for role, marker, path, variables in (
            ("bridge", 'jq -Sn --indent 4 --arg run "$run_dir" --arg home',
             desk / "desk.json", ["--arg", "run", str(desk), "--arg", "home", str(desk / "profile")]),
            ("mqttmcp", 'jq -S --indent 4 --arg file "$job/agent.json"',
             job / "site.json", ["--arg", "file", str(job / "agent.json"), "--arg", "client", job.name,
                                 "--argjson", "rights", "{}"]),
        ):
            snippet = guide[guide.index(marker):].split(" > ", 1)[0]
            args = shlex.split(snippet.replace("\\\n", ""))
            program = args[-1] if role == "bridge" else args[-2]
            inputs = [] if role == "bridge" else [desk / "desk.json"]
            output = subprocess.run(["jq", *args[1:4], *variables, program, *inputs],
                                    capture_output=True, check=True, timeout=5)
            path.write_bytes(output.stdout)

            result = subprocess.run([BOOTSTRAP / "bootstrap.sh", role, path, "--dry-run"], cwd=self.root,
                                    text=True, capture_output=True, check=True, timeout=5)
            self.assertIn(str(socket), result.stdout)

    def normalize(self, profile, valid=True):
        self.path.write_text(json.dumps(profile))
        self.assertEqual(self.schema.is_valid(profile), valid, list(self.schema.iter_errors(profile)))
        result = subprocess.run(["jq", "-ces", "--arg", "directory", self.root, "--slurpfile", "schema", SCHEMA,
                                 "-f", BOOTSTRAP / "deployment.jq", "--args", "--"], input=self.path.read_text(),
                                capture_output=True, text=True, timeout=5)
        self.assertEqual(result.returncode == 0, valid, result.stderr)
        return json.loads(result.stdout) if valid else None

    def preview(self, role, valid=True):
        result = subprocess.run([BOOTSTRAP / "bootstrap.sh", role, self.path, "--dry-run"], cwd=self.root,
                                text=True, capture_output=True, timeout=10)
        self.assertEqual(result.returncode == 0, valid, result.stderr)
        return result.stdout.strip()

    def test_examples(self):
        Draft202012Validator.check_schema(self.schema.schema)
        for file in sorted(BOOTSTRAP.glob("deployment*.json")):
            if file != SCHEMA:
                with self.subTest(file=file.name):
                    profile = self.normalize(json.loads(file.read_text()))
                    bridge = self.preview("bridge")
                    if "controller" not in profile:
                        self.assertIn("CodexUI owns", bridge)
                        self.preview("controller", False)
                    else:
                        args = shlex.split(self.preview("controller").splitlines()[-1])
                        self.assertEqual(args[0], "codex-controller")
                        self.assertNotIn("--events", args)
                        self.assertIn("codex-controller", args[1:])
                        self.assertIn("codex-bridge", bridge)
                        if profile["bridge"]["transport"] != "stdio":
                            self.assertNotIn("--exec", args)
                            self.assertIn("codex-bridge", shlex.split(bridge.splitlines()[-1]))

    def test_sign_in_only_during_setup(self):
        plan = json.loads(GREENHOUSE.read_text())
        plan["setup"]["directory"] = str(self.root / "private")
        self.normalize(plan)
        for option in ("--device-auth", "--signed-in", "--with-api-key", "--with-access-token"):
            for role, extra, success in (("setup", [], True), ("setup", ["--signed-in"], False),
                                         ("mqttmcp", [], False), ("check", [], False)):
                with self.subTest(role=role, option=option, extra=extra):
                    result = subprocess.run([BOOTSTRAP / "bootstrap.sh", role, self.path, "--dry-run", option, *extra],
                                            input="private-test-input", capture_output=True, text=True, timeout=5)
                    self.assertEqual(result.returncode == 0, success, result.stderr)
                    self.assertNotIn("private-test-input", result.stdout + result.stderr)
                    self.assertFalse((self.root / "private").exists())

        result = subprocess.run([BOOTSTRAP / "bootstrap.sh", "setup", self.path, "--dry-run",
                                 "--with-api-key=unsafe-inline-value"], capture_output=True, text=True, timeout=5)
        self.assertNotEqual(result.returncode, 0)
        self.assertNotIn("unsafe-inline-value", result.stdout + result.stderr)

    def test_expanded_socket_limit_before_setup(self):
        for role in ("bridge", "app-server"):
            plan = json.loads(GREENHOUSE.read_text())
            # A regression in rejection must never launch an installed provider.
            for component in ("mqttmcp", "bridge", "app-server", "codex-ui"):
                plan[component]["command"] = "/bin/false"
            prefix = "dépôt partagé/"
            name = prefix + "x" * (107 - len(os.fsencode(self.root / prefix)) - 1)
            self.assertEqual(len(os.fsencode(self.root / name)), 107)
            plan[role].update(transport="unix", path=name)
            resolved = self.normalize(plan)
            self.assertEqual(resolved[role]["path"], str(self.root / name))
            self.preview("setup")

            plan[role]["path"] += "x"
            self.path.write_text(json.dumps(plan))
            for options in (["--dry-run"], []):
                with self.subTest(role=role, options=options):
                    result = subprocess.run([BOOTSTRAP / "bootstrap.sh", "setup", self.path, *options],
                                            cwd=self.root, capture_output=True, text=True, timeout=5)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn(f"{role} Unix socket path is 108 bytes", result.stderr)
                    self.assertEqual(list(self.root.iterdir()), [self.path])

    def test_existing_thread_never_falls_back_to_creation(self):
        plan = json.loads(GREENHOUSE.read_text())
        plan["app-server"]["codex-home"] = "dedicated"
        plan["setup"].update(workspace="work", thread="thread-01")
        self.normalize(plan)
        for thread in ("", "new", None):
            with self.subTest(thread=thread):
                plan["setup"]["thread"] = thread
                self.normalize(plan, False)
                self.preview("setup", False)

    def test_private_provider_choices(self):
        for provider in ({}, {"transport": "unix", "path": "/tmp/provider.sock"},
                         {"transport": "ws", "family": "ipv6", "security": "legacy", "port": 4221}):
            with self.subTest(provider=provider):
                child = """./bridge's "test" $name"""
                obj = {"mqttbroker": {}, "mqttmcp": {}, "app-server": provider,
                       "bridge": {"transport": "stdio", "command": child},
                       "controller": {"command": "./custom controller", "config": "my config.conf"}}
                normalized = self.normalize(obj)
                self.assertEqual(Path(normalized["controller"]["command"]), self.root / "custom controller")
                self.assertIn("codex-controller owns", self.preview("bridge"))
                command = shlex.split(self.preview("controller").splitlines()[-1])
                self.assertEqual(command[0], normalized["controller"]["command"])
                self.assertIn(str(self.root / "my config.conf"), command)
                self.assertIn("codex-controller-stdio", command)
                self.assertEqual(command.count("--exec"), 1)
                encoded = command[command.index("--exec") + 1]
                self.assertTrue(encoded.startswith(json.dumps(normalized["bridge"]["command"])))
                self.assertIn('"codex-bridge-stdio" "--disabled=false"', encoded)
                self.assertIn('"codex-bridge" "--disabled=true"', encoded)
                self.assertEqual('"--app-server-executable"' in encoded, not provider)
                if provider:
                    self.assertIn("codex-bridge-app-server-", encoded)

    def test_greenhouse_ownership_and_trace(self):
        plan = json.loads(GREENHOUSE.read_text())
        plan["setup"]["directory"] = str(self.root / "private")
        self.normalize(plan)
        gateway = shlex.split(self.preview("mqttmcp"))
        bridge = shlex.split(gateway[gateway.index("--exec") + 1])
        self.assertIn("codex-bridge-stdio", bridge)
        self.assertIn("--bridge-shared-control=true", bridge)
        ui = shlex.split(self.preview("codex-ui"))
        self.assertEqual(bridge[bridge.index("--sun-path") + 1], ui[ui.index("--sun-path") + 1])
        self.assertIn("mqttmcp owns", self.preview("bridge"))
        self.assertIn("mcp add mqtt", self.preview("setup"))
        self.assertFalse((self.root / "private").exists())
        plan["mqttmcp"].pop("agent")
        self.normalize(plan, False)
        self.preview("bridge", False)

    def test_private_provider_inherits_agent_listener(self):
        plan = {"mqttbroker": {}, "mqttmcp": {"agent": "agent.json"}, "app-server": {"command": "/bin/echo"},
                "bridge": {"transport": "unix", "path": "/tmp/desk.sock"}, "controller": {}}
        resolved = self.normalize(plan)
        result = subprocess.run([BOOTSTRAP / "bootstrap.sh", "app-server"], check=True,
                                env=dict(os.environ, MQTTMCP_BRIDGE_DEPLOYMENT=json.dumps(resolved)),
                                capture_output=True, text=True)
        self.assertIn('"agent-unix","remote","--sun-path","/tmp/desk.sock"', result.stdout)
        plan["bridge"]["owner"] = "mqttmcp"
        self.normalize(plan, False)

    def test_verbose_is_a_separate_inspection(self):
        executable = self.root / "fake gateway"
        executable.write_text("""#!/bin/bash
if [[ $3 == --command-line=standard ]]; then
    test "$2" = /dev/null || exit 7
    echo native-inspection
    exit 2
fi
printf 'service %s\n' "$2"
""")
        executable.chmod(0o700)
        config = self.root / "site.conf"
        config.write_text("session.password=private-test-value\n")
        self.normalize({"mqttbroker": {}, "mqttmcp": {"command": str(executable), "config": str(config),
                        "transport": "http", "security": "legacy"}, "bridge": {}, "app-server": {}, "controller": {}})
        for flags in ([], ["--verbose"]):
            result = subprocess.run([BOOTSTRAP / "bootstrap.sh", "mqttmcp", self.path, *flags],
                                    check=True, capture_output=True, text=True)
            self.assertEqual(result.stdout, "service " + str(config) + "\n")
            self.assertEqual(result.stderr.count("native-inspection"), len(flags))
            self.assertNotIn("private-test-value", result.stderr)
        self.assertNotIn("service ", self.preview("mqttmcp"))

    def test_socket_paths_follow_the_deployment(self):
        plan = {"mqttbroker": {}, "mqttmcp": {}, "controller": {},
                "bridge": {"transport": "unix", "path": "case/run/bridge.sock"},
                "app-server": {"transport": "unix", "path": "case/run/provider.sock"}}
        resolved = self.normalize(plan)
        for role in ("bridge", "app-server"):
            expected = str(self.root / plan[role]["path"])
            self.assertEqual(resolved[role]["path"], expected)
            for caller in (role, "controller" if role == "bridge" else "bridge"):
                command = subprocess.check_output([BOOTSTRAP / "bootstrap.sh", caller, self.path, "--dry-run"],
                                                  cwd=self.root.parent, text=True)
                self.assertIn(expected, command)

        for path in ("", None):
            plan["bridge"]["path"] = path
            self.normalize(plan, False)
            self.preview("controller", False)

    def test_invalid_ownership_and_endpoint(self):
        for endpoint in ({"transport": "unix", "path": "/tmp/bridge.sock"},
                         {"transport": "stdio", "port": 4510}):
            with self.subTest(endpoint=endpoint):
                self.normalize({"mqttbroker": {}, "mqttmcp": {}, "app-server": {}, "bridge": endpoint}, False)
                self.preview("controller", False)
                self.preview("bridge", False)


if __name__ == "__main__":
    unittest.main()
