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
root = "/home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap/scenarios"
shared = {
    p.relative_to(scenarios / "common").as_posix(): p.read_text()
    for p in sorted((scenarios / "common").rglob("*"))
    if p.is_file() and p.suffix in (".md", ".py", ".bash")
}
program = "const shared = " + json.dumps(shared, ensure_ascii=False) + ";\n" + (src / "recipes.js").read_text()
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
console.log(JSON.stringify({recipes,setupTexts}));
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
(out / (stem + ".html")).write_text(html)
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
    mode = "Autonomous agent" if c["agent"] else "Ordinary MCP tools"
    recipe["role"] = mode + "    /    MCP " + recipe["link"]["mcp"].upper()
    recipe["variant"] = name.split("-", 1)[-1].upper()
    if name != c["id"]:
        recipe["role"] += "    /    " + recipe["variant"]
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
            + "Check executable paths in setup.sh. The HTML generator lets you change them."
        ),
        bash("3.1   Setup terminal   /   once for this profile", "cd " + path + "\n./setup.sh"),
        paragraph(
            "These commands use the canonical checkout. With the guide ZIP, enter scenarios/"
            + folder
            + " inside the extracted folder. Keep common/ alongside the numbered directories."
        ),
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
        *[paragraph(row) for row in recipe["checks"]],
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
    setup = files[folder + "/setup.sh"].strip()
    first, registration = setup.split("activity='registering mqtt'")
    groups.append(
        (
            "Setup commands and binding",
            [
                paragraph(
                    "The following pages show what the scripts run. Use the numbered launch commands for execution. The scripts log expanded arguments and stop on error."
                ),
                bash("setup.sh   /   profile and preparation", first.rstrip()),
                paragraph(
                    "prepare_profile loads common/setup.bash and common/thread.py. The app-server returns the thread ID. Setup saves it in "
                    + c["root"]
                    + "/thread-id."
                ),
                paragraph(
                    "For device authorization use ./setup.sh --device-auth. If you have already signed in to this new profile, use ./setup.sh --signed-in before thread creation."
                ),
                block(
                    "note",
                    "Private files",
                    "Keep the profile, tokens, keys and runtime files private. Setup refuses a second creation attempt. Preserve the directory for restarts.",
                ),
            ],
        )
    )
    runtime = [bash("setup.sh   /   finish registration", registration.strip())]
    for index, step in enumerate(recipe["steps"], 1):
        body = step["body"]
        if body.startswith("printf "):
            body = body.split("\n", 1)[1]
        item = bash("Terminal " + str(index) + "   /   " + step["file"], body)
        if sum(len(b[2].splitlines()) + 4 for b in runtime) + len(body.splitlines()) > 49:
            groups.append(("Registration and runtime commands", runtime))
            runtime = []
        runtime.append(item)
    runtime.append(
        paragraph(
            "Every terminal sources common/session.bash and calls use_thread to load the saved env.bash before these commands. run logs the expanded command. use_token reads a private file into the app-server environment."
        )
    )
    groups.append(
        (
            "Runtime command lines"
            if groups[-1][0] == "Registration and runtime commands"
            else "Registration and runtime commands",
            runtime,
        )
    )
    recipe["groups"] = groups


written = set()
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
            "Use an HTTPS preset for the MCP listener or TLS / WSS for the bridge. The following function in common/setup.bash runs once per secure setup. Only the local client processes receive the combined trust bundle."
        ),
        bash(
            "Issue and verify the loopback credentials",
            "issue_certificate() {"
            + shared["setup.bash"].split("issue_certificate() {")[1].split("create_tokens()")[0].rstrip(),
        ),
        heading("MQTT broker TLS"),
        paragraph(
            "Broker encryption is a separate choice. In the generator enable MQTT TLS, supply a CA file trusted for the broker and set the SNI name. The client uses in-mqtts with --broker mqtts. A loopback certificate for the MCP listener cannot authenticate your broker."
        ),
        block(
            "note",
            "Keep credentials private",
            "For MQTT credentials set the path to a private SNode.C configuration file containing only session credentials. The command log records the path. Do not put secret values in instructions, commands or the ZIP.",
        ),
    ]
    transport = [
        heading("Frontend and provider listeners"),
        paragraph(
            "Choose 06.1 for TCP, TLS, WS and WSS bridge examples on IPv4 or IPv6. In 08.1 the provider examples use WS on port 4500. HTTPS is shown in 02.2 and 06.1. Use Connections and TLS in the HTML edition to combine supported links. Loopback listeners keep these desktop examples local."
        ),
        paragraph(
            "The bridge listener is shared by the connecting frontends. When a frontend owns the bridge it uses stdio. Other clients still need a separate socket. An independent app-server listens for the bridge over WebSocket. A bridge-owned app-server uses stdio."
        ),
        heading("Observe from a terminal"),
        paragraph(
            "This example joins the 06.1 Unix bridge after setup. Run the Bash block, then type the commands at the controller prompt. Stay an observer to leave interactive control available."
        ),
        bash(
            "Bash   /   print the saved ID and connect to the bridge",
            "source "
            + next(r["c"]["root"] for r in recipes if r["c"]["key"] == "06.1")
            + "/env.bash\n"
            + "printf 'threads\\nread %s\\n' \"$THREAD_ID\"\n"
            + '/home/voc/projects/snodec/build/codex/AISuite/agent-v4/sdk/bin/codex-controller \\\n  --config-file /dev/null codex-controller-unix remote --sun-path "$BRIDGE_SOCKET"',
        ),
        paragraph(
            "For IP use the same remote and tls arguments as in the matching CodexUI example. Replace the codex-ui instance prefix with codex-controller and keep the same WebSocket endpoint."
        ),
        heading("Other launch paths"),
        paragraph(
            "The separate bootstrap.sh role launcher reads deployment.json. It can start one configured role at a time. The numbered recipes also cover a UI or an MQTTMCP that owns the bridge. Inspect a role without starting it as follows."
        ),
        bash(
            "Preview a role",
            "cd /home/voc/projects/snodec/mqttsuite/mqttmcp/bootstrap\n./bootstrap.sh bridge deployment.json --dry-run",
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
    "groups": reference_pages(),
}
paper(recipes, reference, out / (stem + ".pdf"))


def markdown(name, blocks):
    parts = ["### " + name]
    for kind, title, text in blocks:
        if kind == "fig":
            parts[0] = "### 1   Launch diagram"
            parts.append("![Launch diagram](diagrams/" + recipe["c"]["key"] + ".png)")
        elif kind == "p":
            parts.append(title)
        elif kind == "heading":
            parts.append("#### " + title)
        elif kind in ("intro", "note", "warn"):
            parts.append("**" + title + "**\n\n" + text)
        else:
            parts.extend(["**" + title + "**", "```" + kind + "\n" + text + "\n```"])

    return "\n\n".join(parts)


intro = [
    "# MQTTMCP bootstrap",
    "[Interactive guide and script generator](" + stem + ".html) · [A4 guide](" + stem + ".pdf)",
    "Choose a topology and mode. Each .1 section runs the autonomous agent. Each .2 section provides ordinary MCP tools. Transport examples stay with their parent sections. Use the scripts from the checkout or extract the guide ZIP and open scenarios/.",
]
index = []
readme = [
    "# MQTTMCP bootstrap scenarios",
    "[Interactive guide and script generator](MQTTMCP-bootstrap.html) · [PDF](MQTTMCP-bootstrap.pdf) · [Markdown](MQTTMCP-bootstrap.md) · [Download all scripts and guides](MQTTMCP-bootstrap.zip)",
    "Download the HTML file and open it locally. Select the topology and mode, then choose **Generate scripts** to edit the settings and instructions. The browser builds a ZIP offline. In the checkout you can run the defaults directly.",
    "## Start one scenario",
    "Use Linux desktop Bash, Python 3.11+, jq, OpenSSL and an existing MQTT broker on 127.0.0.1 port 1883. Check the executable paths in setup.sh. Use snodec-mcp-client for the HTTP check and Python websockets with its sync API for the optional session client in 11.1.",
    "Run setup.sh once. It creates a private profile, signs in, sends one opening turn, saves the new thread ID and registers mqtt. The first turn says Ready without publishing. For device login use --device-auth. Never repeat an uncertain thread creation. Keep the saved directory and skip setup on restart.",
    "For example, in **09.1** MQTTMCP starts the bridge and the bridge starts the app-server. In the setup terminal run",
    "```bash\ncd " + root + "/09/agent\n./setup.sh\n```",
    "In terminal 1 run",
    "```bash\n" + root + "/09/agent/01-mqttmcp.sh\n```",
    "When the bridge is listening, in terminal 2 run",
    "```bash\n" + root + "/09/agent/02-codex-ui.sh\n```",
    "Run `./check.sh` in the setup terminal. Right-click **MQTT 09.1** in CodexUI, choose **Copy thread ID** and compare it with the saved ID. Select that row. Claim control to answer prompts while MQTTMCP runs. Verify the broker and subscription as well as agent.controller, providerReady, bindingReady and agent.conversation.",
    "## What triggers a reply",
    "In **.1** the agent starts turns for eligible observations on `test/in/#`. The server allows publication only on `test/out/#` and the private profile preapproves mqtt_publish. Reserve both trees for the example. Several sessions on the same filter can each answer. The model chooses the tool call. Confirm the actual result in the conversation and on the broker.",
    'Subscribe to `test/out/#` first. Publish `705 kPa` to `test/in/line1/pressure` at QoS 1 without retain. Look for `{"reading":"705 kPa","equivalent":"7.05 bar"}` on `test/out/line1/pressure`. The [skill](../../bootstrap/scenarios/common/agent/SKILL.md) also covers temperature and voltage. Invalid readings should get an explanation without a publication.',
    "In **.2** publish to `test/in`, then ask CodexUI to use mqtt_peek with that filter. Ordinary tools grant no publication rights. Chapters 09 to 11 require the agent to start the bridge.",
    "## Terminal order",
    "Use one foreground terminal per numbered script. Wait for the listener before starting its client. For MCP over stdio let the app-server launch its child. In 11.1 run the session client only if the provider has yet to open the saved conversation. Stop in reverse order.",
    "| Topology and mode | Setup | Runtime terminals in order | Inspect |\n|---|---|---|---|",
]
guide = []
commands = []
for recipe in recipes + [reference]:
    c = recipe["c"]
    name = c["key"]
    title = name + " · " + c["title"]
    link = "start-" + name.replace(".", "-")
    index.append("- [" + title + "](#" + link + ")")
    head = '<a id="' + link + '"></a>\n\n## ' + title + "\n\n**" + recipe["role"] + "**"
    guide.append(head)
    commands.append(head)
    for pos, (section, blocks) in enumerate(recipe["groups"]):
        if recipe is reference or section not in (
            "Setup commands and binding",
            "Registration and runtime commands",
            "Runtime command lines",
        ):
            guide.append(markdown(section, blocks))
        if (
            recipe is reference
            or pos == 0
            or section
            in (
                "Runtime terminals and verification",
                "Setup commands and binding",
                "Registration and runtime commands",
                "Runtime command lines",
            )
        ):
            commands.append(markdown(section, blocks))
    if recipe is not reference:
        folder = "../../bootstrap/scenarios/" + c["directory"]
        order = " → ".join("[" + s["file"] + "](" + folder + "/" + s["file"] + ")" for s in recipe["steps"])
        readme[-1] += (
            "\n| ["
            + name
            + "]("
            + folder
            + "/) | [setup]("
            + folder
            + "/setup.sh) | "
            + order
            + " | [check]("
            + folder
            + "/check.sh) |"
        )
readme.extend(
    [
        "## Profiles and control",
        "The scripts use the desktop builds shown in setup.sh. Private state goes into `/home/voc/projects/snodec/build/codex/mqttsuite/operator/` under the numbered mode and optional transport suffix. Profiles created under the old names stay untouched. To keep an existing conversation, select **Use an existing conversation** in the HTML generator. It requires a dedicated signed-in profile with no mqtt registration and checks the saved ID and workspace.",
        "The agent recipes enable shared control. In 01.1, 03.1, 05.1 and 07.1 claim control in CodexUI and select the row to resume. You can keep control while the agent runs. Check each request before answering. Release control when you leave. Without an interactive owner the bridge refuses prompts. For ordinary tools retain control in CodexUI. Confirm coverage with mqtt_status and mqtt_subscriptions on the same server. A readiness file only confirms the agent binding.",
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
with zipfile.ZipFile(out / (stem + ".zip"), "w") as archive:
    publications = [out / (stem + ext) for ext in (".pdf", ".html", ".md")]
    publications.append(out / "MQTTMCP-command-lines.md")
    for path in publications + [r["fig"] for r in recipes] + sorted(written):
        # Fix archive metadata so regeneration is independent of time and umask.
        entry = zipfile.ZipInfo(path.relative_to(out).as_posix())
        entry.external_attr = (0o100755 if path.suffix == ".sh" else 0o100644) << 16
        archive.writestr(entry, path.read_bytes(), compress_type=zipfile.ZIP_DEFLATED)
