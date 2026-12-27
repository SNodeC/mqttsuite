"""Offline regression checks for the bootstrap guide. Run with Python 3 and Node.js."""

import json
import subprocess
import unittest
import zipfile
from pathlib import Path

MQTTMCP = Path(__file__).resolve().parents[1] / "mqttmcp"
GUIDE = MQTTMCP / "docs/bootstrap"
SCENARIOS = MQTTMCP / "bootstrap/scenarios"


class StartupScripts(unittest.TestCase):
    def test_published_scenarios(self):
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
                    script = "\n".join(f.read_text() for f in files)
                    self.assertEqual(script.count("--agent-config"), int(agent))
                    self.assertEqual(script.count("--bridge-shared-control=true"), int(agent))
                    self.assertEqual(script.count("--allow-publish"), int(agent))
                    self.assertEqual("--subscribe 'test/in'" in script, not agent)
                    self.assertEqual(script.count("--transport stdio") + script.count("mcp add mqtt --url"), 1)
                    self.assertEqual(
                        "--transport stdio" in script, not any(f.name.endswith("-mqttmcp.sh") for f in files)
                    )
                    for file in files:
                        name = "scenarios/" + file.relative_to(SCENARIOS).as_posix()
                        self.assertEqual(bundle.read(name), file.read_bytes())
                        self.assertTrue(bundle.getinfo(name).external_attr >> 16 & 0o111)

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
const setup = result.files["08/agent/setup.sh"];
const agent = JSON.parse(setup.split("<<'JSON'\n")[1].split("\nJSON")[0]);
assert.deepEqual(agent.allowSubscribe,["factory/+/reading","other/#"]);
assert.equal(agent.transport,"wss6");
assert.equal(agent.endpoint,"/sample");
assert.match(setup,/issue_certificate/);
assert.match(result.steps[0].body,/agent-wss6/);
assert.match(result.steps[1].body,/ws:\/\/127\.0\.0\.1:4500/);
assert.match(result.steps[2].body,/codex-bridge-wss-ipv6/);
assert.match(result.steps[2].body,/--bridge-shared-control=true/);
assert.match(result.steps[3].body,/Claim control/);
assert.match(result.steps[3].body,/codex-ui-wss-ipv6/);
config.existing = true;
assert.ok(problems(config).length);
assert.deepEqual(makeRecipe(config).texts,{});
"""
        subprocess.run(["node"], input=program + checks, text=True, check=True)


if __name__ == "__main__":
    unittest.main()
