"""Offline regression checks for the bootstrap guide. Run with Python 3 and Node.js."""

import html
import json
import re
import shlex
import subprocess
import tarfile
import unittest
import zipfile
from pathlib import Path

from jsonschema import Draft202012Validator
from socket_directory import socket_directory

MQTTMCP = Path(__file__).resolve().parents[1] / "mqttmcp"
GUIDE = MQTTMCP / "docs/bootstrap"
SCENARIOS = MQTTMCP / "bootstrap/scenarios"


class StartupScripts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        directory = socket_directory()
        cls.addClassCleanup(directory.cleanup)
        cls.root = Path(directory.name)
        subprocess.run(["unzip", "-q", GUIDE / "MQTTMCP-bootstrap.zip", "-d", cls.root], check=True)

    def test_published_scenarios(self):
        self.validator = Draft202012Validator(json.loads((SCENARIOS.parent / "deployment.schema.json").read_text()))
        setups = list(SCENARIOS.glob("**/setup.sh"))
        self.assertEqual(len(setups), 31)
        with zipfile.ZipFile(GUIDE / "MQTTMCP-bootstrap.zip") as bundle:
            for setup in setups:
                directory = setup.parent.relative_to(SCENARIOS)
                with self.subTest(directory=directory):
                    agent = directory.parts[1] == "agent"
                    self.assertTrue(agent or int(directory.parts[0]) <= 8)
                    files = sorted(setup.parent.glob("*.sh"))
                    terminals = sorted(setup.parent.glob("[0-9]*.sh"))
                    self.assertEqual(terminals[-1].name[3:], "codex-ui.sh")
                    self.assertEqual([int(f.name[:2]) for f in terminals], list(range(1, len(terminals) + 1)))
                    description = setup.with_name("deployment.json")
                    plan = json.loads(description.read_text())
                    self.validator.validate(plan)
                    scripts = self.root / "scenarios" / directory
                    commands = [subprocess.check_output([scripts / file.name, "--dry-run"], text=True)
                                for file in [setup, *terminals]]
                    words = [shlex.split(line) for output in commands for line in output.splitlines()]
                    native = [word for line in words for word in line]
                    self.assertEqual(native.count("--agent-config"), int(agent))
                    self.assertEqual(sum("--bridge-shared-control=true" in word for word in native), int(agent))
                    self.assertEqual(native.count("--allow-publish=test/out/#"), int(agent))
                    self.assertEqual("--subscribe=test/in" in native, not agent)
                    self.assertEqual(native.count("--url") + sum(native[i:i+2] == ["--transport", "stdio"] for i in range(len(native))), 1)
                    self.assertEqual("--url" in native, any(f.name.endswith("-mqttmcp.sh") for f in files))
                    self.assertIn(plan["codex-ui"]["command"], words[-1])
                    if agent:
                        self.assertEqual(json.loads(setup.with_name("agent.json").read_text())["allowSubscribe"], ["test/in/#"])
                    for file in files + [description] + ([setup.with_name("agent.json")] if agent else []):
                        name = "scenarios/" + file.relative_to(SCENARIOS).as_posix()
                        self.assertEqual(bundle.read(name), file.read_bytes())
                        if file.suffix == ".sh":
                            self.assertTrue(bundle.getinfo(name).external_attr >> 16 & 0o111)
            for name in ("bootstrap.sh", "deployment.jq", "deployment.schema.json", "deployment.json",
                         "deployment.controller.json", "deployment.codexui.json", "deployment.local.json",
                         "deployment.distributed.json"):
                self.assertEqual(bundle.read(name), (SCENARIOS.parent / name).read_bytes())

    def test_greenhouse_quickstart(self):
        example = MQTTMCP / "examples/greenhouse"
        plan = example / "provisioning/deployment.json"
        preview = subprocess.check_output([self.root / "bootstrap.sh", "mqttmcp", plan, "--dry-run"], text=True)
        topics = [arg.split("=", 1)[1] for arg in shlex.split(preview) if arg.startswith("--allow-publish=")]
        self.assertCountEqual(topics, [
            "greenhouse/assessment",
            "greenhouse/shade/east/set",
            "greenhouse/shade/west/set",
            "greenhouse/vent/roof/set",
            "greenhouse/shade/vent/set",
            "greenhouse/light/east/set",
            "greenhouse/light/west/set",
            "greenhouse/heating/infrared/set",
            "greenhouse/water/pot/set",
        ])

        with zipfile.ZipFile(GUIDE / "MQTTMCP-bootstrap.zip") as bundle:
            self.assertFalse(any("greenhouse/" in name for name in bundle.namelist()))
        inputs = json.loads(plan.with_name("agent.json").read_text())
        fields = ("temperature", "temperature_outside", "humidity", "soil_moisture",
                  "solar_east", "solar_west", "cloud_cover", "daylight")
        expected = ["greenhouse/measurements", *("greenhouse/sensor/" + field for field in fields)]
        self.assertCountEqual(inputs["allowSubscribe"], expected)
        self.assertCountEqual([c["filter"] for c in inputs["commissions"]], expected)
        self.assertEqual(len({c["source"] for c in inputs["commissions"]}), len(expected))
        self.assertTrue(all(c["qos"] == 1 and not c["retained"] for c in inputs["commissions"]))
        self.assertIn("mqttmcp/examples/greenhouse", (GUIDE / "MQTTMCP-bootstrap.html").read_text())

    def test_reference_archive(self):
        example = MQTTMCP / "examples/greenhouse"
        name = "AI-Driven-MQTT-Greenhouse"
        with tarfile.open(example / (name + ".tar.gz")) as archive:
            files = {}
            for entry in archive:
                path = Path(entry.name).relative_to(name)
                self.assertTrue(entry.isfile())
                self.assertNotIn("..", path.parts)
                self.assertNotIn(path, files)
                self.assertFalse({"runtime", "case", "node_modules"}.intersection(path.parts))
                self.assertFalse(entry.mode & 0o077)
                files[path] = archive.extractfile(entry).read()
                if path.suffix == ".sh":
                    self.assertTrue(entry.mode & 0o100)

        for path, contents in files.items():
            base = example
            if path.parts[0] == "bootstrap":
                base = MQTTMCP
            elif path.parts[0] in ("LICENSE-MIT", "mqttbroker"):
                base = MQTTMCP.parent
            with self.subTest(file=path):
                self.assertEqual(contents, (base / path).read_bytes())

        for file in ("start.sh", "setup.sh", "check.sh", "01-mqttbroker.sh", "02-mqttmcp.sh", "03-codex-ui.sh",
                     "environment.bash", "dashboard.conf", "bootstrap/bootstrap.sh", "bootstrap/deployment.jq",
                     "bootstrap/deployment.schema.json", "bootstrap/scenarios/common/thread.py",
                     "bootstrap/scenarios/common/session.bash", "bootstrap/scenarios/common/setup.bash",
                     "provisioning/base.md", "provisioning/developer.md", "provisioning/first-turn.md",
                     "provisioning/AGENTS.md", "provisioning/SKILL.md", "provisioning/agent.json",
                     "provisioning/deployment.json", "provisioning/mqttmcp.conf", "static/greenhouse/index.html",
                     "static/greenhouse/documentation.html", "static/greenhouse/documentation.pdf"):
            self.assertIn(Path(file), files)

        for dashboard in (MQTTMCP.parent / "mqttbroker/html").iterdir():
            self.assertEqual(files[Path("static") / dashboard.name], dashboard.read_bytes())
        self.assertIn(b'href="documentation.html"', files[Path("static/greenhouse/index.html")])
        handbook = files[Path("static/greenhouse/documentation.html")].decode()
        self.assertIn('href="documentation.pdf"', handbook)
        listings = [html.unescape(code) for code in re.findall(r"<pre[^>]*><code[^>]*>(.*?)</code></pre>", handbook, re.S)]
        for path, contents in files.items():
            if path.parts[0] == "provisioning":
                with self.subTest(template=path):
                    self.assertIn(contents.decode().rstrip(), listings)

    def test_interactive_application_examples(self):
        html = (GUIDE / "MQTTMCP-bootstrap.html").read_text()
        program = html.split("<script>", 1)[1].split("const byId =", 1)[0]
        checks = r"""
const assert = require("node:assert/strict");
const unit = defaults("09.1");
assert.equal(unit.root, "case-09.1");
assert.ok(!unit.root.startsWith("/"));
assert.ok(problems({...unit,root:"../escape"}).length);
assert.ok(problems({...unit,root:""}).length);
assert.equal(unit.output, "test/out/#");
for (const [policy, counter] of [["turn","started"], ["context","inserted"], ["display","displayed"]]) {
    const quiet = {...unit, policy, publish:false, edits:{"developer.md":"publish an answer"}};
    const generated = makeRecipe(quiet);
    const plan = JSON.parse(generated.files[quiet.directory + "/deployment.json"]);
    assert.ok(!plan.setup.approve && !plan.mqttmcp.mcp["allow-publish"]);
    assert.ok(!generated.texts["SKILL.md"].includes("authorized MQTT tool"));
    assert.ok(!generated.texts["developer.md"].includes("publish an answer"));
    const steps = checkGuide(quiet).join("\n");
    assert.ok(steps.includes("705 kPa to test/in/line1/pressure") && steps.includes(counter));
    assert.equal(instructions({...quiet,publish:true})["developer.md"], "publish an answer");
}
const persistent = {...unit, persistent: true};
const saved = config => JSON.parse(makeRecipe(config).files[config.directory + "/deployment.json"]).mqttmcp.session;
assert.equal(saved(persistent)["session-store"], "../protocol");
assert.equal(saved({...persistent,existing:true})["session-store"], "protocol-" + unit.key);
assert.equal(saved({...persistent,root:"/case"})["session-store"], "/case/protocol");
assert.deepEqual(problems(unit), []);
const simulation = makeRecipe(unit);
assert.deepEqual(simulation.order.map(step => step.file),
    ["01-mqttmcp.sh", "02-codex-ui.sh", "check.sh"]);
assert.ok(checkGuide(unit).join("\n").includes("test/in/line1/pressure"));
assert.ok(!checkGuide(unit).join("\n").includes("greenhouse/"));
unit.port = 28883;
unit.mqtts = true;
assert.ok(problems({...unit,brokerCA:""}).length);
assert.deepEqual(problems(unit), []);
const secured = makeRecipe(unit);
const mapped = JSON.parse(secured.files[unit.directory + "/deployment.json"]);
assert.equal(mapped.mqttbroker.security, "tls");
assert.equal(mapped.mqttbroker.sni, "localhost");
assert.equal(mapped.mqttbroker.ca, "broker-ca.pem");
assert.equal(mapped.mqttbroker.port, 28883);
console.log(JSON.stringify({files:simulation.files}));
"""
        result = json.loads(subprocess.check_output(["node"], input=program + checks, text=True))
        files = result["files"]
        sample = SCENARIOS / "09/agent"
        plan = json.loads(files["09/agent/deployment.json"])
        expected = json.loads((sample / "deployment.json").read_text())
        Draft202012Validator(json.loads((SCENARIOS.parent / "deployment.schema.json").read_text())).validate(plan)
        self.assertEqual(plan["mqttbroker"]["port"], expected["mqttbroker"]["port"])
        self.assertEqual(plan["mqttmcp"]["mcp"]["allow-publish"], expected["mqttmcp"]["mcp"]["allow-publish"])
        self.assertEqual(plan["mqttmcp"]["session"]["client-id"], "mm-09.1")
        agent = json.loads(files["09/agent/agent.json"])
        self.assertEqual(agent["allowSubscribe"], ["test/in/#"])
        for name in ("base.md", "developer.md", "AGENTS.md", "SKILL.md", "first-turn.md"):
            self.assertEqual(files["common/agent/" + name].strip(), (SCENARIOS / "common/agent" / name).read_text().strip())

    def test_generated_settings(self):
        common = SCENARIOS / "common"
        shared = {
            p.relative_to(common).as_posix(): p.read_text()
            for p in common.rglob("*")
            if p.suffix in (".md", ".py", ".bash")
        }
        program = "const shared = " + json.dumps(shared) + ";\n" + (GUIDE / "src/recipes.js").read_text()
        checks = r"""
const assert = require("node:assert/strict");
const config = defaults("08.1");
config.frontend = "wss6";
config.provider = "provider4";
config.https = true;
config.endpoint = "/sample";
config.commissions[0].filter = "factory/+/reading";
config.output = "factory/line/#";
assert.ok(problems(config).length);
config.output = "reports/#";
config.commissions.push({...defaultSource,filter:"other/#"});
assert.ok(problems(config).length);
config.commissions[1].source = 8;
config.edits["first-turn.md"] = "literal $mqtt-reading\n$(exit 1)\n";
config.edits["developer.md"] = "Review only.";
assert.deepEqual(problems(config), []);
const result = makeRecipe(config);
assert.equal(result.files["common/agent/first-turn.md"],config.edits["first-turn.md"]);
assert.equal(result.files["common/agent/developer.md"],config.edits["developer.md"]);
assert.deepEqual(result.steps.map(s => s.file),
    ["01-mqttmcp.sh","02-app-server.sh","03-codex-bridge.sh","04-codex-ui.sh"]);
const plan = JSON.parse(result.files["08/agent/deployment.json"]);
const agent = JSON.parse(result.files["08/agent/agent.json"]);
assert.deepEqual(agent.allowSubscribe,["factory/+/reading","other/#"]);
assert.equal(plan.bridge.endpoint,"/sample");
assert.equal(plan.mqttmcp.security,"tls");
assert.ok(result.selection.includes("Claim control"));
console.log(JSON.stringify(plan));
config.existing = true;
assert.ok(problems(config).length);
assert.deepEqual(makeRecipe(config).texts,{});
"""
        output = subprocess.check_output(["node"], input=program + checks, text=True)
        with socket_directory() as directory:
            deployment = Path(directory) / "deployment.json"
            deployment.write_text(output)

            def preview(role):
                return subprocess.check_output([SCENARIOS.parent / "bootstrap.sh", role, deployment, "--dry-run"], text=True)

            self.assertIn("agent-wss6", preview("mqttmcp"))
            self.assertIn("ws://127.0.0.1:4500", preview("app-server"))
            bridge = preview("bridge")
            self.assertIn("codex-bridge-wss-ipv6", bridge)
            self.assertIn("--bridge-shared-control=true", bridge)
            self.assertIn("codex-ui-wss-ipv6", preview("codex-ui"))


if __name__ == "__main__":
    unittest.main()
