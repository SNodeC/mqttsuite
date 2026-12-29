"""Offline regression checks for the bootstrap guide. Run with Python 3 and Node.js."""

import json
import shlex
import shutil
import subprocess
import tempfile
import unittest
import zipfile
from pathlib import Path

from jsonschema import Draft202012Validator

MQTTMCP = Path(__file__).resolve().parents[1] / "mqttmcp"
GUIDE = MQTTMCP / "docs/bootstrap"
SCENARIOS = MQTTMCP / "bootstrap/scenarios"


class StartupScripts(unittest.TestCase):
    def test_published_scenarios(self):
        self.validator = Draft202012Validator(json.loads((SCENARIOS.parent / "deployment.schema.json").read_text()))
        setups = list(SCENARIOS.glob("**/setup.sh"))
        self.assertEqual(len(setups), 31)
        # Run the delivered scripts from a short private path. A long checkout
        # prefix can exceed the Linux socket limit even before setup starts.
        archive = GUIDE / "MQTTMCP-bootstrap.zip"
        root = Path(subprocess.check_output(["mktemp", "-d", "--tmpdir", "XXXXX"], text=True).strip())
        self.addCleanup(shutil.rmtree, root)
        subprocess.run(["unzip", "-q", archive, "-d", root], check=True)

        with zipfile.ZipFile(archive) as bundle:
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
                    scripts = root / "scenarios" / directory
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
        plan = SCENARIOS.parent / "greenhouse/deployment.json"
        preview = subprocess.check_output([SCENARIOS.parent / "bootstrap.sh", "mqttmcp", plan, "--dry-run"], text=True)
        topics = [arg.split("=", 1)[1] for arg in shlex.split(preview) if arg.startswith("--allow-publish=")]
        self.assertCountEqual(topics, [
            "greenhouse/assessment",
            "greenhouse/shade/east/set",
            "greenhouse/shade/west/set",
            "greenhouse/vent/roof/set",
            "greenhouse/water/pot/set",
        ])

        with zipfile.ZipFile(GUIDE / "MQTTMCP-bootstrap.zip") as bundle:
            for name in ("deployment.json", "agent.json", "mqttbroker.conf", "mqttmcp.conf", "base.md",
                         "developer.md", "AGENTS.md", "SKILL.md", "first-turn.md"):
                with self.subTest(file=name):
                    self.assertEqual(bundle.read("greenhouse/" + name), plan.with_name(name).read_bytes())

    def test_interactive_application_examples(self):
        html = (GUIDE / "MQTTMCP-bootstrap.html").read_text()
        program = html.split("<script>", 1)[1].split("const byId =", 1)[0]
        checks = r"""
const assert = require("node:assert/strict");
const unit = defaults("09.1");
const tomato = defaults("09.1", "", "greenhouse");
assert.notEqual(unit.key, tomato.key);
assert.notEqual(unit.root, tomato.root);
assert.equal(tomato.root, "case");
assert.ok(!unit.root.startsWith("/"));
assert.ok(problems({...tomato,root:"../escape"}).length);
assert.ok(problems({...tomato,root:""}).length);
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
const persistent = {...tomato, persistent: true};
const saved = config => JSON.parse(makeRecipe(config).files[config.directory + "/deployment.json"]).mqttmcp.session;
assert.equal(saved(persistent)["session-store"], "../protocol");
assert.equal(saved({...persistent,existing:true})["session-store"], "protocol-" + tomato.key);
assert.equal(saved({...persistent,root:"/case"})["session-store"], "/case/protocol");
assert.deepEqual(problems(tomato), []);
const simulation = makeRecipe(tomato);
assert.deepEqual(simulation.order.map(step => step.file),
    ["01-mqttbroker.sh", "02-mqttmcp.sh", "check.sh", "03-codex-ui.sh"]);
assert.ok(!checkGuide(unit).join("\n").includes("greenhouse/"));
assert.ok(checkGuide(tomato).join("\n").includes("publish_roof"));
tomato.port = 28883;
tomato.mqtts = true;
assert.ok(problems(tomato).length);
tomato.brokerConfig = "/private/broker.conf";
assert.deepEqual(problems(tomato), []);
const tls = checkGuide(tomato).filter(row => row.includes("mqttcli "));
assert.equal(tls.length, 2);
assert.ok(tls.every(command => command.includes("scenarios/" + tomato.directory + "/broker-ca.pem")));
console.log(JSON.stringify({files:simulation.files, tls}));
"""
        result = json.loads(subprocess.check_output(["node"], input=program + checks, text=True))
        files = result["files"]
        sample = SCENARIOS.parent / "greenhouse"
        plan = json.loads(files["09/agent/greenhouse/deployment.json"])
        expected = json.loads((sample / "deployment.json").read_text())
        Draft202012Validator(json.loads((SCENARIOS.parent / "deployment.schema.json").read_text())).validate(plan)
        self.assertEqual(plan["mqttbroker"]["port"], expected["mqttbroker"]["port"])
        self.assertEqual(plan["mqttmcp"]["mcp"]["allow-publish"], expected["mqttmcp"]["mcp"]["allow-publish"])
        self.assertEqual(plan["mqttmcp"]["session"]["client-id"], "greenhouse-agent")
        agent = json.loads(files["09/agent/greenhouse/agent.json"])
        self.assertEqual(agent["allowSubscribe"], ["greenhouse/measurements"])
        for name in ("base.md", "developer.md", "AGENTS.md", "SKILL.md", "first-turn.md"):
            self.assertEqual(files["common/greenhouse/" + name].strip(), (sample / name).read_text().strip())
        for command in result["tls"]:
            subprocess.run(["bash", "-n"], input=command, text=True, check=True)
            words = shlex.split(command.replace("\\\n", " "))
            self.assertIn("in-mqtts", words)
            self.assertEqual(words[words.index("--port") + 1], "28883")
            self.assertEqual(words[words.index("--sni") + 1:words.index("--sni") + 3], ["localhost", "session"])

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
        with tempfile.TemporaryDirectory() as directory:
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
