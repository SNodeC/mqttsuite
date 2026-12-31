"""Generate the guide and executable presets in an empty TMPDIR. See mqttmcp/docs/README.md."""

import json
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
ref = subprocess.check_output([src.parents[3] / "docs/src/publication-ref"], text=True).strip()
distribution = f"https://github.com/SNodeC/mqttsuite/raw/{ref}/mqttmcp/docs/bootstrap/{stem}.zip"
root = "./scenarios"
shared = {
    p.relative_to(scenarios / "common").as_posix(): p.read_text()
    for p in sorted((scenarios / "common").rglob("*"))
    if p.is_file() and p.suffix in (".md", ".py", ".bash")
}
launcher = {name: (scenarios.parent / name).read_text() for name in ("bootstrap.sh", "deployment.jq", "deployment.schema.json")}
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
    .replace("@edition@", ref[:12])
    .replace("@distribution@", distribution)
    .replace("@reference@", f"https://github.com/SNodeC/mqttsuite/tree/{ref}/mqttmcp/examples/greenhouse")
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
            "Extract the ZIP into a private folder called mqtt-work. Start new terminals beside bootstrap.sh. Preview setup with --dry-run. Linux socket paths must fit in 107 bytes."
        ),
        block(
            "warn",
            "One real opening turn",
            "With a dedicated account, setup signs in to a private profile and sends a potentially billable opening turn for MQTT "
            + name
            + " before registering mqtt. If interrupted, check creation/id and the account. Never repeat an uncertain creation.",
        ),
        bash("3.1   Setup terminal   /   once for this profile", "cd " + path + "\n./setup.sh"),
    ]
    terminals = [heading("4   Runtime terminals   /   start in order")]
    for number, step in enumerate(recipe["steps"], 1):
        terminals.append(bash("4." + str(number) + "   Terminal " + str(number), path + "/" + step["file"]))
        terminals.append(paragraph(step["wait"]))
    separate = len(recipe["steps"]) == 4 or c["number"] == "11"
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
        paragraph("If you already ran the numbered scripts, use this page to see what they did. To run the launcher by hand instead, open the scenario folder in each terminal. For a new profile only, setup signs in with a dedicated account, sends a real provider turn and registers mqtt. This can incur charges. Never repeat an uncertain creation. Inspect creation/id and the account first."),
        bash("Setup", here + "bootstrap.sh setup deployment.json"),
    ])
    for index, step in enumerate(recipe["steps"], 1):
        runtime.append(bash("Terminal " + str(index) + "   /   " + step["file"], here + "bootstrap.sh " + step["role"] + " deployment.json"))
    runtime.extend([
        bash("Back in setup", here + "bootstrap.sh check deployment.json"),
        paragraph("Use --verbose to see the launch. Use --dry-run to inspect the plan without starting anything. Close the UI first, then stop the remaining foreground roles in reverse order. Keep the profile. On restart skip setup."),
        paragraph("Use --device-auth for a device code. With --with-api-key or --with-access-token, supply the secret on stdin. Use --signed-in only before thread creation. Preserve any creation record."),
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
            "Preview a role from the folder containing bootstrap.sh",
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
paper(sections, out / (stem + ".pdf"), distribution, ref)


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
        elif kind == "intro":
            parts.append(level + "# " + title + "\n\n" + text)
        elif kind in ("note", "warn"):
            parts.append("**" + title + "**\n\n" + text)
        else:
            parts.extend(["**" + title + "**", "```" + kind + "\n" + text + "\n```"])

    return "\n\n".join(parts)


intro = [
    "# MQTTMCP bootstrap",
    "[Interactive guide and script generator](" + stem + ".html) · [A4 guide](" + stem + ".pdf)",
    f"Start with the [9.1 unit converter](#start-09-1-default). For the complete [AI-Driven MQTT Greenhouse](https://github.com/SNodeC/mqttsuite/tree/{ref}/mqttmcp/examples/greenhouse) use the separate application package.",
    "For an offline preview open `MQTTMCP-bootstrap.html`. On GitHub choose **Download raw file** first. Choose **Open unit converter 9.1** to inspect the autonomous agent.",
    "For a different arrangement, first decide which program should keep running when you close the window. Choose that startup arrangement below. Use a number ending in `.1` to let an agent respond to incoming readings. Choose `.2` where available to ask for a reading yourself. The transport choices under each entry describe how the programs connect.",
]
index = []
readme = [
    "# MQTTMCP bootstrap scenarios",
    "[Interactive guide and script generator](MQTTMCP-bootstrap.html) · [PDF](MQTTMCP-bootstrap.pdf) · [Markdown](MQTTMCP-bootstrap.md) · [Download all scripts and guides](MQTTMCP-bootstrap.zip)",
    "Run the unit converter to see how a pressure reading starts a turn, then compare the same connection arrangement in the [AI-Driven MQTT Greenhouse](../../examples/greenhouse/README.md).",
    "To open the creator on GitHub, follow the interactive guide link above and choose **Download raw file**. Open the saved `MQTTMCP-bootstrap.html` in a browser. If you downloaded the complete ZIP, extract it and open the HTML file beside `bootstrap.sh`. You can explore the choices offline.",
    "For the fields and their effects, see the [deployment tables](../operator-guide.md#which-settings-belong-together).",
    "For an operational task, [match procedures A–G to these numbers](../operator-guide.md#2-selecting-a-deployment). To compare two profiles, keep the same mode and follow one connection at a time.",
    "| Compare | What changes | What to check |\n| --- | --- | --- |\n| 2.2 HTTP and HTTPS | App-server to MQTTMCP | Verify client trust and the MCP URL. |\n| 6.1 TCP, TLS, WS and WSS | CodexUI to the listening bridge | Match the transport and IP family at both ends. Check trust for TLS and WSS. |\n| 8.1 Unix and IPv4 or IPv6 | Bridge to the app-server | Start the independent app-server before connecting the bridge. |\n| 9.1 and 10.1 | Owner of the app-server | In 9.1 the bridge starts it. In 10.1 start the listener separately. |",
    "## Unit converter · 9.1",
    "### Prepare the example",
    "Open the saved creator and choose **Open unit converter 9.1**. Confirm topology 9, Autonomous agent and the MQTTMCP-owned bridge. The default catalogue still opens at 1.1. Open `scenarios/09/agent/deployment.json` under `mqttmcp/bootstrap/` or in the complete ZIP. Check the executable paths. You need a Linux desktop, Bash, Python 3.11+, jq, OpenSSL, an agent-enabled MQTTMCP, Codex, the bridge, CodexUI, MQTTCLI, snodec-mcp-client and a test broker at `127.0.0.1:1883`.",
    "Extract the complete ZIP into a private `mqtt-work` directory or copy the contents of `mqttmcp/bootstrap/` there. Start each terminal beside `bootstrap.sh`. Reserve the setup terminal for the scenario folder and checks.",
    "On the isolated host check `ss -H -ltn 'sport = :1883'`. If a service is already listening, stop here unless you started it as your private test broker.",
    "In the **setup terminal**, first run `cd scenarios/09/agent`.",
    "Preview `./setup.sh --dry-run` after extraction. On Linux the resolved socket name must fit in 107 bytes. Use a short private directory. Use a dedicated test account. The provider may charge for the opening turn. If setup is interrupted, inspect `creation/id` and the account before retrying. Never repeat an uncertain creation.",
    "Run setup.sh once. It creates a private profile, signs in, sends one opening turn, saves the new thread ID and registers mqtt. The first turn says Ready without publishing. For device login use --device-auth. With --with-api-key or --with-access-token, pass the secret on standard input. Never repeat an uncertain thread creation. Keep the saved directory and skip setup on restart.",
    "```bash\n./setup.sh\n```",
    "If you need a broker, now run the following in a separate **broker terminal** beside `bootstrap.sh`. This deployment uses the saved setup directory, so the launcher checks the conversation even for the broker role. Leave the broker running until the clients have stopped.",
    "```bash\n./bootstrap.sh mqttbroker scenarios/09/agent/deployment.json\n```",
    "In terminal 1 run",
    "```bash\n" + root + "/09/agent/01-mqttmcp.sh\n```",
    "When the bridge is listening, in terminal 2 run",
    "```bash\n" + root + "/09/agent/02-codex-ui.sh\n```",
    "Run `./check.sh` in the setup terminal. Right-click **MQTT 09.1** in CodexUI, choose **Copy thread ID** and compare it with the saved ID. Select that row. Claim control to answer prompts while MQTTMCP runs. Verify the broker and subscription as well as agent.controller, providerReady, bindingReady and agent.conversation.",
    "## What triggers a reply",
    "In the unit converter, a fresh measurement on `test/in/#` can start a turn. The server allows publication only on `test/out/#` and the private profile preapproves mqtt_publish. Reserve both trees for the example. Several sessions on the same filter can each answer. The model chooses the tool call. Confirm the actual result in the conversation and on the broker.",
    "Open a **monitor terminal**. Subscribe before sending the reading so you can see a live answer even if it arrives immediately.",
    r"""```bash
mqttcli \
    --config-file "" \
    in-mqtt \
        --disabled=false \
        remote \
            --host 127.0.0.1 \
            --port 1883 \
        session \
            --qos 1 \
        sub \
            --topic 'test/out/#'
```""",
    "Wait for `r: 1`. In the **setup terminal** send one pressure reading at QoS 1 without retain.",
    r"""```bash
mqttcli \
    --config-file "" \
    in-mqtt \
        --disabled=false \
        remote \
            --host 127.0.0.1 \
            --port 1883 \
        socket \
            --reconnect=false \
        session \
            --qos 1 \
        pub \
            --topic test/in/line1/pressure \
            --message '705 kPa'
```""",
    "Compare the monitor’s reply on `test/out/line1/pressure` with this example. If the conversation explains the conversion but the monitor stays quiet, inspect the tool outcome and output grant before sending anything else.",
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
    link = "start-" + name.replace(".", "-")
    variant = recipe["variant"]
    head = ""
    if name == c["id"]:
        title = name.removeprefix("0") + " · " + c["title"]
        index.append(f"- [{title}](#{link})")
        head = f'<a id="{link}"></a>\n\n## {title}\n\n'
        link += "-default"
    if not variant and link.endswith("-default"):
        link = link.removesuffix("-default")
    if variant:
        index.append(f"  - [{variant}](#{link})")
        head += f'<a id="{link}"></a>\n\n### {name.removeprefix("0")} · {variant}\n\n'
    head += "**" + recipe["role"] + "**"
    guide.append(head)
    commands.append(head)
    for section, blocks in recipe["groups"]:
        content = markdown(section, blocks, "####" if variant else "###")
        guide.append(content)
        if recipe is reference:
            commands.append(content)
        elif section == recipe["groups"][0][0]:
            commands.append(content)
        elif any(title.startswith(("4   Runtime", "5   Confirm")) for _, title, _ in blocks):
            end = next((i for i, (_, title, _) in enumerate(blocks) if title.startswith("6   Instructions")), len(blocks))
            commands.append(markdown("Check the running profile", blocks[:end], "####" if variant else "###"))
    if recipe is not reference:
        commands.append(f"[Open the full profile and instructions](MQTTMCP-bootstrap.md#{link})")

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
        for name, body in {**launcher, **files}.items():
            entry = zipfile.ZipInfo(name)
            entry.external_attr = (0o100755 if name.endswith(".sh") else 0o100644) << 16
            archive.writestr(entry, body, compress_type=zipfile.ZIP_DEFLATED)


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
