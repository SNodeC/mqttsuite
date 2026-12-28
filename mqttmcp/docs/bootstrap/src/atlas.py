"""Generate the guide and executable presets in an empty TMPDIR. See mqttmcp/docs/README.md."""

import json
import re
import os
import subprocess
import textwrap
import zipfile
from pathlib import Path

from runbook import paper

src = Path(__file__).resolve().parent
scenarios = src.parents[2] / "bootstrap/scenarios"
out = Path(os.environ["TMPDIR"])
out.mkdir(parents=True, exist_ok=True)
stem = "MQTTMCP-bootstrap"
root = "./scenarios"
shared = {
    p.relative_to(scenarios / "common").as_posix(): p.read_text()
    for p in sorted((scenarios / "common").rglob("*"))
    if p.is_file() and p.suffix in (".md", ".py", ".bash")
}
launcher = {name: (scenarios.parent / name).read_text() for name in ("bootstrap.sh", "deployment.jq", "deployment.schema.json")}
greenhouse = {
    "greenhouse/" + name: (scenarios.parent / "greenhouse" / name).read_bytes()
    for name in ("deployment.json", "agent.json", "mqttbroker.conf", "mqttmcp.conf", "AGENTS.md", "SKILL.md",
                 "base.md", "developer.md", "first-turn.md")
}
program = "const launcher = " + json.dumps(launcher) + ";\nconst shared = " + json.dumps(shared, ensure_ascii=False) + ";\n" + (src / "recipes.js").read_text()
catalog = """
const recipes=[];
for (const t of topologies) {
    for (const suffix of t.owner === "mqtt" ? [".1"] : [".1",".2"]) {
        const id=t.number+suffix;
        for (const preset of ["",...presets[id] || []]) {
            const c=defaults(id,preset);
            const errors=problems(c);
            if (errors.length) {
                throw Error(c.key+" "+errors.join(", "));
            }
            const recipe=makeRecipe(c);
            recipes.push({...recipe,description:describe(recipe),figure:figure(recipe),checks:checkGuide(c)});
        }
    }
}
console.log(JSON.stringify({recipes,setupTexts,pressureReply}));
"""
data = json.loads(
    subprocess.run(["node"], input=program + catalog, capture_output=True, text=True, check=True).stdout
)
recipes = data["recipes"]
assert len(recipes) == 31
html = (
    (src / "page.html")
    .read_text()
    .replace("/* SOURCE */", (program + (src / "editor.js").read_text()).replace("</script", "<\\/script"))
)
(out / "diagrams").mkdir(exist_ok=True)


def block(kind, heading, text=""):
    return (kind, heading, text)


def heading(title):
    return block("heading", title)


def paragraph(text):
    return block("p", text)


def bash(title, cmd):
    subprocess.run(["bash", "--noprofile", "--norc", "-n"], input=cmd + "\n", text=True, check=True)

    return block("bash", title, cmd)


# Keep the sensor inputs identical across the three editions.
quickstart = (src.parents[1] / "quickstart.md").read_text()
quickstart_commands = re.findall(r"^```bash\n(.*?)\n```$", quickstart, re.M | re.S)
monitor, morning, recheck, afternoon, cloud, cool, drier = [
    cmd for cmd in quickstart_commands if "--topic 'greenhouse/#'" in cmd or 'publish_roof "$' in cmd
]
example = "Quickstart in the tomato greenhouse"
exercise = [
    paragraph("Mara gets a request for 50 mL of water while the air in her greenhouse is already humid. You will send the measurements, follow the decision in CodexUI and listen for the messages that reach her screen and four simulated controllers. Keep the broker isolated from equipment."),
    heading("Which files do I open?"),
    paragraph("Create a private folder named mqtt-work. Extract the complete ZIP there or copy the contents of mqttmcp/bootstrap/ into it. Find bootstrap.sh and greenhouse/. Open greenhouse/deployment.json in an editor. The unit converter in scenarios/09/agent uses the same startup order for the AI programs but has a different job."),
    paragraph("If you used Download ZIP in the browser editor, open START.txt in that download instead. It gives the commands for the private paths and ports you selected. Use Checks in the browser for the matching sensor commands."),
    paragraph("Open agent.json beside the deployment. The sensor commission selects greenhouse/measurements. Read SKILL.md for the watering rule. The two .conf files let the listeners reuse their addresses on restart."),
    heading("Prepare the greenhouse"),
    paragraph("For the supplied files use a Linux desktop with Bash, jq, OpenSSL and Python 3.11 or later. Check that the shell can find mqttbroker, mqttcli, an agent-enabled mqttmcp, snodec-mcp-client, codex-bridge, codex and codex-ui. Reserve local ports 18883 and 13337."),
    paragraph("Setup creates greenhouse/case beside the deployment. The bridge and CodexUI use case/run/bridge.sock there. Open five Bash terminals in mqtt-work. Keep the first one for setup and sensor readings."),
    bash("Setup terminal   /   create MQTT Greenhouse once", "./bootstrap.sh setup greenhouse/deployment.json"),
    paragraph("Sign in to the dedicated profile. Setup sends one real model request and saves the conversation ID. On restart use the saved profile and skip setup. If setup stops unexpectedly, inspect creation/id before doing anything else."),
    heading("Which copy should I check?"),
    paragraph("In your private directory, compare thread-id with the conversation in run/agent.json. Both should name the new thread. The agent reads this prepared copy on restart. A change to the original agent.json alone will leave the prepared copy intact."),
    paragraph("Setup copies SKILL.md to work/.agents/skills/mqtt-reading/SKILL.md. Check the soil threshold there. The dose depends on the probe in one test pot. The air humidity controls a different decision."),
]
start_garden = [
    heading("Start the services in order"),
    paragraph("Use the five terminals you opened beside bootstrap.sh. Leave the setup terminal free for status checks and for the sensor. Start each numbered terminal only after the previous step has reached its stated condition."),
    bash("Terminal 1   /   wait for the broker on 18883", "./bootstrap.sh mqttbroker greenhouse/deployment.json --verbose"),
    bash("Terminal 2   /   wait for HTTP on 13337 and the Unix listener", "./bootstrap.sh mqttmcp greenhouse/deployment.json --verbose"),
    paragraph("Leave both commands running. MQTTMCP starts the bridge, which starts the app-server. Closing the graphical window later will leave those programs available for the next measurement."),
    paragraph("If the gateway exits, read its last diagnostic first. A missing env.bash points to the chosen setup directory. A missing socket can mean the bridge never started. Confirm the saved paths and program names before repeating any setup step."),
    bash("Back in setup   /   find the saved conversation", "./bootstrap.sh check greenhouse/deployment.json"),
    paragraph("Look for connected, controller, providerReady and bindingReady to be true. Find greenhouse/measurements in the active subscriptions. Keep the conversation ID for the next step."),
    bash("Terminal 3   /   join the conversation in CodexUI", "./bootstrap.sh codex-ui greenhouse/deployment.json"),
    paragraph("Right-click MQTT Greenhouse in the sidebar and choose Copy thread ID. Compare it with the check result. Open that row and leave the message box empty. The next turn should come from the greenhouse."),
]
listening = [
    paragraph("Mara can read the advice in CodexUI. How will she know what a controller actually received? Use a second MQTT client to listen to the broker. It will play the part of all five recipients."),
    bash("Terminal 4   /   start the independent MQTTCLI subscriber", monitor),
    paragraph("Wait for the broker to accept the subscription. Leave this terminal open. Use the setup terminal for the readings that follow. You should see your report on greenhouse/measurements here before the replies arrive."),
    heading("Read the topic beside each value"),
    paragraph("On greenhouse/assessment, look for a short explanation for Mara. The other four messages carry numbers. Each shade receives the percentage to close on greenhouse/shade/east/set or greenhouse/shade/west/set. The roof vent reads greenhouse/vent/roof/set as the percentage to open."),
    paragraph("The test pot receives a dose in millilitres on greenhouse/water/pot/set. A value of 50 tells you that the subscriber saw a request for 50 mL. Only a separate measurement could tell Mara how much water reached the roots."),
    heading("If a message is missing"),
    paragraph("Wait for the turn to finish and compare all five replies with the current reading. Look for each mqtt_publish result in CodexUI. A missing message and a zero request mean different things. Never repeat an uncertain dose."),
]
morning_trials = [
    bash("1   Setup terminal   /   send the morning report", morning),
    paragraph("The east bed gets the stronger sunlight. Look for more shade in the east, a vent request of 80 and a dose of 50 mL. The probe reads 24%, below Mara’s threshold of 30%."),
    bash("2   Change only the soil reading", recheck),
    paragraph("At 38% soil moisture, expect a dose of 0. The air is still hot and humid, so the vent request should stay at 80."),
]
later_trials = [
    bash("3   Move the sunlight to the west bed", afternoon),
    paragraph("The west shade should now receive the larger number. The air and soil readings have stayed the same."),
    bash("4   Bring a cloud over both beds", cloud),
    paragraph("Both shades should receive 0. Look for 80 on the vent topic. The air under the glass is still hot and humid."),
    bash("5   Let the air cool to 21 °C", cool),
    paragraph("The humidity is still high. Mara expects the vent to stay partly open at 40%."),
    bash("6   Lower the humidity to 72%", drier),
    paragraph("Look for four explicit zeroes. They ask for open shades, a closed vent and no new water."),
    block("note", "Finish the shift", "In CodexUI choose Claim control. Ask why the agent requested water on a humid morning and ask it to answer without tools. Release control, then close the window. Stop the gateway, subscriber and broker in that order."),
]


def make_pages(recipe):
    c = recipe["c"]
    name = c["key"]
    link = recipe["link"]
    mcp = link["mcp"].upper()
    recipe["mode"] = "Autonomous agent" if c["agent"] else "Ordinary MCP tools"
    recipe["role"] = recipe["mode"] + "    /    MCP " + mcp
    variant = {
        "02.2": "MCP over " + mcp,
        "06.1": link["frontLabel"] + (" with MCP over HTTPS" if c["https"] else ""),
        "08.1": "App-server over " + link["providerLabel"],
        "09.1": "Unit converter",
    }.get(c["id"], "")
    recipe["variant"] = variant.replace("WSS /", "Secure WebSocket /").replace("WS /", "WebSocket /")
    folder = c["directory"]
    files = recipe["files"]
    path = root + "/" + folder
    opening = [
        block("fig", ""),
        block("intro", "2   Connections", recipe["description"]),
        heading("3   Command lines   /   " + folder),
        paragraph(
            "Use Linux desktop Bash, Python 3.11+, jq, OpenSSL, Codex, CodexUI, codex-bridge and "
            + ("agent-enabled " if c["agent"] else "")
            + "MQTTMCP. Start with a broker on 127.0.0.1 port 1883. "
            + ("Install snodec-mcp-client for the HTTP check. " if c["http"] and not c["https"] else "")
            + ("The session client needs Python websockets with its sync API. " if c["number"] == "11" else "")
            + "Check executable paths in deployment.json. The HTML generator lets you change them."
        ),
        paragraph(
            "Extract the complete ZIP into a private mqtt-work folder first. Start every new terminal there, beside bootstrap.sh. Keep the setup terminal in the scenario folder for the checks."
        ),
        bash("3.1   Setup terminal   /   once for this profile", "cd " + path + "\n./setup.sh"),
        block(
            "warn",
            "One real opening turn",
            "Sign in and wait for the saved ID. Setup creates MQTT "
            + name
            + " before registering mqtt. No running CodexUI or prior ID is needed. If interrupted, inspect creation/id before doing anything else. Never repeat an uncertain thread creation.",
        ),
    ]
    terminals = [heading("4   Runtime terminals   /   start in order")]
    for number, step in enumerate(recipe["steps"], 1):
        terminals.append(bash("4." + str(number) + "   Terminal " + str(number), path + "/" + step["file"]))
        terminals.append(paragraph(step["wait"]))
    separate = len(recipe["steps"]) == 4
    groups = [(c["title"], opening if separate else opening + terminals)]
    settings = (terminals if separate else []) + [
        heading("5   Confirm the active conversation"),
        bash("Back in the setup terminal", "./check.sh"),
        *[block("json", "Expected pressure conversion", row) if row == data["pressureReply"] else paragraph(row) for row in recipe["checks"]],
    ]
    if c["agent"] or separate:
        groups.append(
            (
                "Runtime terminals and verification" if separate else "Verify the conversation and the reply",
                settings,
            )
        )
        settings = []
    settings.extend(
        [
            heading("6   Instructions for this profile"),
            paragraph(
                "Setup reads the files from common/"
                + ("agent" if c["agent"] else "tools")
                + " before it creates the thread. Use the HTML editor to change them in a private download."
            ),
        ]
    )
    for file, text in recipe["texts"].items():
        if file != "SKILL.md":
            settings.append(block("text", file, "\n".join(textwrap.wrap(text, 93))))
    if "SKILL.md" in recipe["texts"]:
        for filename, explanation in data["setupTexts"].items():
            settings.extend([heading(filename), paragraph(explanation)])
    groups.append(
        (
            "Review the instructions and first turn"
            if c["agent"]
            else "Verify the result and review the first turn",
            settings,
        )
    )
    deployment = files[folder + "/deployment.json"].strip()
    groups.append(("How the processes find each other", [
        paragraph("Find bridge in the file below. Its owner starts it through private pipes (stdio). Other clients use the listening address. If there is no owner, start the bridge separately. The app-server and MCP connections default to stdio."),
        block("json", "deployment.json   /   keep beside the numbered scripts", deployment),
        paragraph("Setup writes the profile and runtime data in the private directory above. Relative file names start at the deployment file. Keep this bundle intact when moving it."),
    ]))
    runtime = []
    if c["agent"]:
        runtime.extend([
            paragraph("Open agent.json beside setup.sh. The list under allowSubscribe says what the agent may watch. The filter under commissions says what it will watch. Setup adds the saved conversation ID and the bridge connection to the private copy in run/agent.json."),
            block("json", "agent.json   /   input for setup", files[folder + "/agent.json"].strip()),
        ])
        runtime.extend([
            heading("Before sending the first reading"),
            paragraph("In the private directory, open thread-id and run/agent.json. The value of conversation should match the saved ID. In CodexUI, right-click the conversation title and choose Copy thread ID. Open the matching row."),
            paragraph("Check that the broker has accepted the input filter and the provider is ready. Start the subscriber before you send a reading. Wait for the reply before sending another. A new reading can replace one that is still waiting."),
        ])
        groups.append(("How the observation reaches the conversation", runtime))
        runtime = []
    here = "../" * (len(folder.split("/")) + 1)
    runtime.extend([
        paragraph("If you already ran the numbered scripts, use this page to see what they did. To run the launcher by hand instead, open the scenario folder in each terminal. Run setup only for a new conversation."),
        bash("Setup", here + "bootstrap.sh setup deployment.json"),
    ])
    for index, step in enumerate(recipe["steps"], 1):
        runtime.append(bash("Terminal " + str(index) + "   /   " + step["file"], here + "bootstrap.sh " + step["role"] + " deployment.json"))
    runtime.extend([
        bash("Back in setup", here + "bootstrap.sh check deployment.json"),
        paragraph("Use --verbose to see the launch. Use --dry-run to inspect the plan without starting anything. Close the UI first, then stop the remaining foreground roles in reverse order. Keep the profile. On restart skip setup."),
        paragraph("For device sign-in add --device-auth to setup. After a successful login but before any thread creation you can use --signed-in. Preserve any creation record and investigate an interrupted opening turn."),
    ])
    groups.append(("Launch directly with bootstrap.sh", runtime))
    recipe["groups"] = groups


written = set()
sections = []
for recipe in recipes:
    config = recipe["c"]
    figure = out / "diagrams" / (config["key"] + ".png")
    recipe["fig"] = figure
    subprocess.run(
        [
            "inkscape",
            "--pipe",
            "--export-type=png",
            "--export-background=white",
            "--export-filename=" + str(figure),
        ],
        input=recipe["figure"],
        text=True,
        check=True,
    )
    for path, body in recipe["files"].items():
        target = out / "scenarios" / path
        if target not in written:
            written.add(target)
            target.parent.mkdir(exist_ok=True, parents=True)
            target.write_text(body)
            if path.endswith((".sh", ".bash")):
                subprocess.run(["bash", "-n", target], check=True)
            if path.endswith(".sh"):
                target.chmod(0o755)
        else:
            assert target.read_text() == body
    make_pages(recipe)
    sections.append(recipe)
    if config["key"] == "09.1":
        garden = dict(recipe, variant="Tomato greenhouse", groups=[
            (example, exercise),
            ("Bring the greenhouse online", start_garden),
            ("Listen for the five replies", listening),
            ("Why water a plant in humid air?", morning_trials),
            ("Follow the moving shadow", later_trials),
        ])
        sections.append(garden)


def reference_pages():
    profile = [
        heading("What reaches the model"),
        paragraph(
            "The profile belongs to the app-server behind your selected bridge. A thread ID selects a conversation. It cannot carry live instruction overrides between app-server processes."
        ),
    ]
    for file, hint in data["setupTexts"].items():
        profile.extend([heading(file), paragraph(hint)])
    profile.extend(
        [
            heading("Existing conversation"),
            paragraph(
                "In the HTML edition choose Generate scripts, then Conversation and paths. Enable Use an existing conversation. In CodexUI right-click the intended row and choose Copy thread ID. Supply its dedicated signed-in CODEX_HOME and original workspace. The setup client uses thread/read to check both."
            ),
            paragraph(
                "This registers mqtt in that isolated profile. If the profile already has an mqtt entry, inspect it instead of overwriting it. Verify the instructions and output grant separately. The existing thread receives no setup turn."
            ),
            heading("Change instructions in CodexUI"),
            paragraph(
                "With control and an idle thread, right-click the row. For a loaded conversation choose Change developer instructions. For an unloaded one choose Resume with options. Checked fields replace the complete text, including an empty field. Leave other fields unchecked. Release control again for an agent."
            ),
            block(
                "note",
                "Agent creation versus setup",
                "These recipes create or verify the conversation before registration. Agent JSON instructionsFile applies only when conversation is new. Never attach it to the saved ID.",
            ),
        ]
    )
    skill = [
        paragraph(
            "The default agent skill lives in the private workspace. This is the file included with the scripts."
        )
    ]
    for part in shared["agent/SKILL.md"].split("\n\n"):
        if part.startswith("---"):
            skill.append(
                block(
                    "text",
                    "SKILL.md   /   header",
                    "---\nname: mqtt-reading\n"
                    + textwrap.fill(part.splitlines()[2], 88, subsequent_indent="  ")
                    + "\n---",
                )
            )
        elif part.startswith("|"):
            skill.append(block("text", "Conversions", part))
        elif part.startswith("```json"):
            skill.append(block("json", "Reply payload", part.removeprefix("```json\n").removesuffix("\n```")))
        else:
            skill.append(paragraph(part.strip("# \n")))
    skill.extend(
        [
            heading("What to expect on the broker"),
            paragraph(
                "Reserve test/in/# and test/out/# for this example. With a subscriber on test/out/#, send a single fresh non-retained reading to the input tree. Check both the conversation and the corresponding output."
            ),
            block(
                "text",
                "Examples",
                "test/in/line1/pressure    705 kPa    test/out/line1/pressure    7.05 bar\ntest/in/room2/temperature 20 °C      test/out/room2/temperature 68 °F\ntest/in/board/supply      3.3 V      test/out/board/supply      3300 mV",
            ),
            paragraph(
                "The tool accepts a JSON string containing reading and equivalent. The grant belongs to the entire server. The model chooses whether to call the tool and a tool call requires approval. Invalid inputs should receive an explanation in the conversation without publication."
            ),
        ]
    )
    tls = [
        paragraph(
            "For HTTPS, TLS or WSS, setup creates a local issuer. This excerpt from common/setup.bash shows the checks inside the private run directory. Setup then combines the system CA bundle with ca.pem in trust.pem for the local clients."
        ),
        bash(
            "Issue and verify the loopback credentials",
            shared["setup.bash"].split("issue_certificate() {")[1].split('cd "$RUNTIME_DIR"')[1].split("        run cat ")[0].strip("\n"),
        ),
        heading("MQTT broker TLS"),
        paragraph(
            "Broker encryption is a separate choice. In the generator enable MQTT TLS, supply a CA file trusted for the broker and set the SNI name. The client uses in-mqtts with --broker mqtts. A loopback certificate for the MCP listener cannot authenticate your broker."
        ),
        block(
            "note",
            "Keep credentials private",
            "For MQTT credentials set the path to a private SNode.C configuration file containing only session credentials. Verbose output displays the path. Do not put secret values in instructions, commands or the ZIP.",
        ),
    ]
    transport = [
        heading("Frontend and provider listeners"),
        paragraph(
            "Choose 6.1 for TCP, TLS, WS and WSS bridge examples on IPv4 or IPv6. In 8.1 the provider examples use WS on port 4500. HTTPS is shown in 2.2 and 6.1. Use Connections and TLS in the HTML edition to combine supported links. Loopback listeners keep these desktop examples local."
        ),
        paragraph(
            "The bridge listener is shared by the connecting frontends. When a frontend owns the bridge it uses stdio. Other clients still need a separate socket. An independent app-server listens for the bridge over WebSocket. A bridge-owned app-server uses stdio."
        ),
        heading("Observe from a terminal"),
        paragraph(
            "To join the 6.1 Unix bridge with a terminal client, add an empty controller object to a copy of the deployment. Set its command if the controller is outside PATH. Start it alongside the UI and stay an observer."
        ),
        bash(
            "From scenarios/06/agent   /   keep the copy beside the original",
            "set -C\njq -S --indent 4 '.controller={}' deployment.json > desk.json\n../../../bootstrap.sh controller desk.json",
        ),
        paragraph(
            "For a network listener the launcher selects the matching controller transport, trust and WebSocket endpoint. The same bridge can serve several observers."
        ),
        heading("Other launch paths"),
        paragraph(
            "Every numbered terminal uses bootstrap.sh with the deployment file beside the script. To see the native command without starting a second process, preview one role. A child bridge identifies its parent. Preview the parent to see the child command."
        ),
        bash(
            "Preview a role",
            "./bootstrap.sh bridge deployment.json --dry-run",
        ),
        block(
            "note",
            "Why there are eleven topologies",
            "If the bridge starts the app-server, the app-server starts MQTTMCP and MQTTMCP starts that same bridge, there is no independent starting process. Chapter 11 avoids that cycle by starting the app-server separately.",
        ),
    ]
    recovery = [
        heading("Check the right process"),
        paragraph(
            "A private MCP stdio child belongs to the app-server session that launched it. Discovery or another conversation may have a separate child. Never start a second copy to inspect the first. HTTP(S) uses an independent listener with separate ordinary and agent credentials."
        ),
        paragraph(
            "For HTTP, check.sh calls mqtt_status and mqtt_subscriptions with the selected bearer. For HTTPS the agent check reads the ready file. For stdio the check shows the saved thread. Use the actual MCP session to verify subscription coverage."
        ),
        heading("If nothing happens"),
        paragraph(
            "Compare the full ID from check.sh with Copy thread ID in the CodexUI sidebar. Confirm the selected bridge, app-server profile and active broker coverage. For an agent also confirm controller, providerReady, bindingReady and agent.conversation. If another frontend holds control, release it after resuming the saved thread."
        ),
        paragraph(
            "With startupMs set to -1, a recoverable provider loss can delay the broker connection until the binding is ready. Start the remaining terminals as soon as the preceding listener is available. Look for an explicit startup failure if the binding is refused."
        ),
        heading("If a reading arrives without a response"),
        paragraph(
            "Check the exact commission and publication grant. Retained snapshots are skipped by default. A message may exceed the raw payload or serialized document limit. Several commissions need distinct sources and disjoint filters. Publication grants must never overlap an input."
        ),
        paragraph(
            "The turn policy starts inference. Context only appends an observation. Display writes to the local log. Ordinary tools wait for a user prompt. Confirm mqtt_publish is available and approved before expecting an output."
        ),
        block(
            "warn",
            "Preserve uncertain outcomes",
            "Never repeat an uncertain thread creation, observation or publication. Inspect the saved receipt and conversation and reconcile with the actual outcome. Keep persistent MQTT protocol state and the matching .commissions file together.",
        ),
    ]
    return [
        ("Profile, instructions and thread selection", profile),
        ("Sensor skill and reply examples", skill),
        ("Certificates and private credentials", tls),
        ("Transport and terminal observers", transport),
        ("Readiness, recovery and delivery", recovery),
    ]


reference = {
    "c": {"number": "Ref", "key": "Reference", "id": "Reference", "title": "Operator reference"},
    "role": "Operator reference",
    "variant": "",
    "groups": reference_pages(),
}
sections.append(reference)
paper(sections, out / (stem + ".pdf"))


def markdown(name, blocks, level="###"):
    parts = [level + " " + name]
    for kind, title, text in blocks:
        if kind == "fig":
            parts[0] = level + " 1   Launch diagram"
            parts.append("![Launch diagram](diagrams/" + recipe["c"]["key"] + ".png)")
        elif kind == "p":
            parts.append(title)
        elif kind == "heading":
            parts.append(level + "# " + title)
        elif kind in ("intro", "note", "warn"):
            parts.append("**" + title + "**\n\n" + text)
        else:
            parts.extend(["**" + title + "**", "```" + kind + "\n" + text + "\n```"])

    return "\n\n".join(parts)


intro = [
    "# MQTTMCP bootstrap",
    "[Interactive guide and script generator](" + stem + ".html) · [A4 guide](" + stem + ".pdf)",
    "For your first agent, open [Quickstart in the tomato greenhouse](#quickstart-in-the-tomato-greenhouse). You will send a sensor reading and see why a pot can need water even when the air is humid. The other application under 9.1 is a unit converter with its own conversation and broker settings.",
    "To explore the drawings offline, open `MQTTMCP-bootstrap.html` beside this file in a browser. On GitHub, choose **Download raw file** first. Select **9** under **Startup topology**, then **Tomato greenhouse** under **Application example**. The heading should show **9.1** and the name of the greenhouse. Open **Checks** below the diagram to find the readings.",
    "For a different arrangement, first decide which program should keep running when you close the window. Choose that startup arrangement below. Use a number ending in `.1` to let an agent respond to incoming readings. Choose `.2` where available to ask for a reading yourself. The transport choices under each entry describe how the programs connect.",
]
index = []
readme = [
    "# MQTTMCP bootstrap scenarios",
    "[Interactive guide and script generator](MQTTMCP-bootstrap.html) · [PDF](MQTTMCP-bootstrap.pdf) · [Markdown](MQTTMCP-bootstrap.md) · [Download all scripts and guides](MQTTMCP-bootstrap.zip)",
    "Which example would you like to try? In the greenhouse, a reading can prompt the agent to recommend water for a plant. In the unit converter, you send a pressure reading and listen for its equivalent in bar. Both are in section 9.1 because MQTTMCP starts the bridge and the bridge starts the app-server in each case.",
    "To open the creator on GitHub, follow the interactive guide link above and choose **Download raw file**. Open the saved `MQTTMCP-bootstrap.html` in a browser. If you downloaded the complete ZIP, extract it and open the HTML file beside `bootstrap.sh`. You can explore the choices offline.",
    "For an explanation of every field open [the deployment tables](../operator-guide.md#which-settings-belong-together). To trace the settings into a running conversation open [the greenhouse files](../operator-guide.md#take-over-maras-installation).",
    "## Greenhouse Quickstart · 9.1",
    "For a guided first run open [A day in the tomato greenhouse](../quickstart.md). The [greenhouse commands](MQTTMCP-bootstrap.md#quickstart-in-the-tomato-greenhouse) use [greenhouse/deployment.json](../../bootstrap/greenhouse/deployment.json) beside the instructions. The private broker listens on 18883, the tool server on 13337. Look for **MQTT Greenhouse** in CodexUI.",
    "To prepare your own paths, select **9** under **Startup topology** and **Tomato greenhouse** under **Application example**. Choose **Generate scripts**, open **Conversation and paths** and check the private directory and executables. Select **Download ZIP**. Extract this smaller archive and open `START.txt` for your commands. Return to **Checks** in the browser to follow the six readings.",
    "## Try the unit converter instead",
    "For this exercise select **Unit converter** in 9.1. Open `scenarios/09/agent/deployment.json` under `mqttmcp/bootstrap/` or in the complete ZIP. Check the executable paths. You need a Linux desktop, Bash, Python 3.11+, jq, OpenSSL, an agent-enabled MQTTMCP, Codex, the bridge, CodexUI, MQTTCLI, snodec-mcp-client and a test broker at `127.0.0.1:1883`.",
    "Run setup.sh once. It creates a private profile, signs in, sends one opening turn, saves the new thread ID and registers mqtt. The first turn says Ready without publishing. For device login use --device-auth. Never repeat an uncertain thread creation. Keep the saved directory and skip setup on restart.",
    "Extract the complete ZIP into a private `mqtt-work` directory or copy the contents of `mqttmcp/bootstrap/` there. Start each terminal beside `bootstrap.sh`. Keep the setup terminal in `scenarios/09/agent/` for the checks. For a preview, add `--dry-run`. Add `--verbose` to trace a launch.",
    "```bash\ncd " + root + "/09/agent\n./setup.sh\n```",
    "In terminal 1 run",
    "```bash\n" + root + "/09/agent/01-mqttmcp.sh\n```",
    "When the bridge is listening, in terminal 2 run",
    "```bash\n" + root + "/09/agent/02-codex-ui.sh\n```",
    "Run `./check.sh` in the setup terminal. Right-click **MQTT 09.1** in CodexUI, choose **Copy thread ID** and compare it with the saved ID. Select that row. Claim control to answer prompts while MQTTMCP runs. Verify the broker and subscription as well as agent.controller, providerReady, bindingReady and agent.conversation.",
    "## What triggers a reply",
    "In the unit converter, a fresh measurement on `test/in/#` can start a turn. The server allows publication only on `test/out/#` and the private profile preapproves mqtt_publish. Reserve both trees for the example. Several sessions on the same filter can each answer. The model chooses the tool call. Confirm the actual result in the conversation and on the broker.",
    "Subscribe to `test/out/#` first. Publish `705 kPa` to `test/in/line1/pressure` at QoS 1 without retain. Compare the reply on `test/out/line1/pressure` with this example.",
    "```json\n" + data["pressureReply"] + "\n```",
    "The [skill](../../bootstrap/scenarios/common/agent/SKILL.md) also covers temperature and voltage. Invalid readings should get an explanation without a publication.",
    "In **.2** publish to `test/in`, then ask CodexUI to use mqtt_peek with that filter. Ordinary tools grant no publication rights. Chapters 9 to 11 require the agent to start the bridge.",
    "## Terminal order",
    "Open the folder for the number you chose. Each script calls `bootstrap.sh` with the local `deployment.json`. Use one foreground terminal per numbered script. Wait for the listener before starting its client. For MCP over stdio let the app-server launch its child. In 11.1 the session client requires Python websockets with its sync API. Run it only if the provider has yet to open the saved conversation. Stop in reverse order.",
    "| Topology and mode | Setup | Runtime terminals in order | Inspect |\n|---|---|---|---|",
]
guide = []
commands = []
for recipe in sections:
    c = recipe["c"]
    name = c["key"]
    link = "start-" + name.replace(".", "-") + ("-greenhouse" if recipe is garden else "")
    variant = recipe["variant"]
    head = ""
    if name == c["id"] and recipe is not garden:
        title = name.removeprefix("0") + " · " + c["title"]
        index.append(f"- [{title}](#{link})")
        head = f'<a id="{link}"></a>\n\n## {title}\n\n'
        link += "-default"
    if variant:
        index.append(f"  - [{variant}](#{link})")
        head += f'<a id="{link}"></a>\n\n### {name.removeprefix("0")} · {variant}\n\n'
    head += "**" + recipe["role"] + "**"
    guide.append(head)
    commands.append(head)
    for section, blocks in recipe["groups"]:
        content = markdown(section, blocks, "####" if variant else "###")
        guide.append(content)
        if section not in (
            "Verify the conversation and the reply",
            "Review the instructions and first turn",
            "Verify the result and review the first turn",
        ):
            commands.append(content)

for recipe in recipes:
    folder = "../../bootstrap/scenarios/" + recipe["c"]["directory"]
    name = recipe["c"]["key"].removeprefix("0")
    order = " → ".join(f"[{step['file']}]({folder}/{step['file']})" for step in recipe["steps"])
    readme[-1] += f"\n| [{name}]({folder}/) | [setup]({folder}/setup.sh) | {order} | [check]({folder}/check.sh) |"

readme.extend(
    [
        "## Profiles and control",
        "Scenario 9.1 uses folder 09/agent and the saved name MQTT 09.1. Start in `mqtt-work` beside `bootstrap.sh`. The scripts find the programs on PATH. Setup creates `case-09.1` beside `deployment.json`. Other modes and transport presets have their own directories. To keep an existing conversation, select **Use an existing conversation** in the HTML generator. It requires a dedicated signed-in profile with no mqtt registration and checks the saved ID and workspace.",
        "The agent recipes enable shared control. In 1.1, 3.1, 5.1 and 7.1 claim control in CodexUI and select the row to resume. You can keep control while the agent runs. Check each request before answering. Release control when you leave. Without an interactive owner the bridge refuses prompts. For ordinary tools retain control in CodexUI. Confirm coverage with mqtt_status and mqtt_subscriptions on the same server. A readiness file only confirms the agent binding.",
        "For secure local links setup creates and verifies a 30-day server certificate covering localhost, 127.0.0.1 and ::1. The default broker still uses plain MQTT. Loopback ports are 3337 for HTTP, 3338 for HTTPS, 4600 for IP frontends and 4500 for IP providers.",
        "See [Rebuild all five guides](../README.md#rebuild-all-five-guides) for the documentation sources and build command.",
    ]
)
(out / "README.md").write_text("\n\n".join(readme) + "\n")
(out / "scenarios/README.md").write_text(
    "# MQTTMCP bootstrap scripts\n\n"
    "[Setup and terminal order](../../docs/bootstrap/README.md) · [All MQTTMCP guides](../../docs/README.md)\n"
)
(out / (stem + ".md")).write_text(
    "\n\n".join([*intro, "[Command reference](MQTTMCP-command-lines.md)", "\n".join(index), *guide]) + "\n"
)
(out / "MQTTMCP-command-lines.md").write_text(
    "\n\n".join(
        [
            "# MQTTMCP command lines",
            "[Bootstrap guide](MQTTMCP-bootstrap.md)",
            *intro[1:],
            "\n".join(index),
            *commands,
        ]
    )
    + "\n"
)


def package(destination, files):
    # Fixed archive metadata keeps the downloads independent of date and umask.
    with zipfile.ZipFile(destination, "w") as archive:
        for name, body in {**launcher, **greenhouse, **files}.items():
            entry = zipfile.ZipInfo(name)
            entry.external_attr = (0o100755 if name.endswith(".sh") else 0o100644) << 16
            archive.writestr(entry, body, compress_type=zipfile.ZIP_DEFLATED)


# The interactive recipe consumes the same instructions and readings as the printed exercise.
garden_files = {Path(name).name: body.decode() for name, body in greenhouse.items()}
garden_data = {
    "plan": json.loads(garden_files.pop("deployment.json")),
    "agent": json.loads(garden_files.pop("agent.json")),
    "files": garden_files,
    "checks": [part for kind, title, value in listening + morning_trials + later_trials for part in (title, value) if part],
}
html = html.replace("/* EXAMPLE */", "const garden = " + json.dumps(garden_data, ensure_ascii=False).replace("</", "<\\/") + ";")
(out / (stem + ".html")).write_text(html)
publications = [out / (stem + ext) for ext in (".pdf", ".html", ".md")]
publications.append(out / "MQTTMCP-command-lines.md")
examples = ("deployment.json", "deployment.controller.json", "deployment.codexui.json",
            "deployment.local.json", "deployment.distributed.json")
package(out / (stem + ".zip"), {
    **{name: (scenarios.parent / name).read_bytes() for name in examples},
    **{path.relative_to(out).as_posix(): path.read_bytes()
       for path in publications + [r["fig"] for r in recipes] + sorted(written)},
})
