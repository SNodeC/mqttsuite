"""Check the deployment authority at schema, normalization and launcher boundaries."""
import json
from pathlib import Path
import shlex
import subprocess
import tempfile
import unittest

from jsonschema import Draft202012Validator


BOOTSTRAP = Path(__file__).resolve().parents[1] / "mqttmcp/bootstrap"
SCHEMA = BOOTSTRAP / "deployment.schema.json"


class Bootstrap(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.path = self.root / "profile with spaces.json"
        self.schema = Draft202012Validator(json.loads(SCHEMA.read_text()))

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

    def test_invalid_ownership_and_endpoint(self):
        for endpoint in ({"transport": "unix", "path": "/tmp/bridge.sock"},
                         {"transport": "stdio", "port": 4510}):
            with self.subTest(endpoint=endpoint):
                self.normalize({"mqttbroker": {}, "mqttmcp": {}, "app-server": {}, "bridge": endpoint}, False)
                self.preview("controller", False)
                self.preview("bridge", False)


if __name__ == "__main__":
    unittest.main()
