# MQTTMCP documentation

For a first installation with AISuite 4, start with **Quickstart**. To select a process layout or generate launch scripts, open **Bootstrap**. **System** explains what happens between an MQTT publication, a conversation turn and a reply.

| Guide | What it covers | Read | Figures |
| --- | --- | --- | --- |
| Quickstart | Follow one temperature reading through scenario 09.1 | [Markdown](quickstart.md) · [PDF](quickstart.pdf) | In the guide |
| User | Inspect messages, follow a conversation and verify replies | [Markdown](user-guide.md) · [PDF](user-guide.pdf) | [Gallery](user-guide-figures.md) |
| Operator | Choose a role, configure access and verify an installation | [Markdown](operator-guide.md) · [PDF](operator-guide.pdf) | [Gallery](operator-guide-figures.md) |
| System | Trace ownership, message flow, permissions and recovery | [Markdown](system-guide.md) · [PDF](system-guide.pdf) | [Gallery](system-guide-figures.md) |
| Bootstrap | Choose a topology, configure the conversation and start processes in order | [Markdown](bootstrap/MQTTMCP-bootstrap.md) · [PDF](bootstrap/MQTTMCP-bootstrap.pdf) | [Interactive edition](bootstrap/MQTTMCP-bootstrap.html) |

**Edition note.** Quickstart opens with a current AISuite 4 procedure. Its older chapters describe the previous controller. Use the User’s Guide for current hands-on examples. Use Operator for commissioning and maintenance, System for architecture and Bootstrap for launch commands. The interactive controller no longer takes event options.

Download [Bootstrap with scripts](bootstrap/MQTTMCP-bootstrap.zip) or save the [HTML file](bootstrap/MQTTMCP-bootstrap.html) and open it locally. Choose **Generate scripts** to edit the paths, transports, permissions, instructions and first turn. The editor works offline. The [command lines](bootstrap/MQTTMCP-command-lines.md) and [ready-made scripts](bootstrap/README.md#terminal-order) follow the same scenario numbers.

## Current references

- [Tools and transports](reference/tools.md) covers the standalone build, MQTT settings, stdio and HTTP(S), tool arguments, inbox behavior and latest-value resources.
- [Agent configuration](reference/agent.md) covers the agent-enabled build, JSON configuration, credentials, subscription grants, authority, readiness and recovery.
- [Deployment profiles](deployment.md) explains the role launcher and the relationship between a private bridge, a listening bridge and its clients.

## Rebuild all five guides

Run the following from the MQTTSuite root. The build creates a new directory outside the checkout. Choose a fresh name for each build. It renders documentation and checks shell syntax without starting a broker, signing in or running a scenario.

```bash
build_parent=/tmp/codex/build/mqttsuite
mkdir -p "$build_parent"
guide_output="$build_parent/guides"
./mqttmcp/docs/build.sh "$guide_output"
```

The [build script](build.sh) needs Bash, GNU coreutils, sed, Inkscape, Pandoc, XeLaTeX, Node.js and Python 3 with Pycairo and pypdf. Install Arimo, Liberation Mono, Inter and DejaVu Sans Mono. The SVGs request Arial with a sans-serif fallback. The reference build resolves Arial to Arimo. XeLaTeX needs the Pandoc template dependencies and the packages listed in [header.tex](src/header.tex), including `titlesec`, `fvextra` and `tcolorbox`.

The verified Linux toolchain used Pandoc 3.14, TeX Live 2026, Inkscape 1.4.3, Node.js 24.24.0, Pycairo 1.29.2 and pypdf 7.3.1. Use the same tool and font versions for byte comparisons. The build fixes the PDF timestamp and ZIP metadata so the build date and file permissions do not determine the result.

### What to edit

- For Quickstart, User, Operator and System, edit the linked Markdown manuscripts and [SVG artwork](figures/). The galleries are reading aids. The [Pandoc filter](src/layout.lua) loads the matching guide’s Lua file for figure widths and pagination. [Contents](src/contents.lua), [print styling](src/header.tex) and [HTML styling](src/theme.css) are shared. Inkscape converts the SVGs, then XeLaTeX runs twice for cross-references.
- For Bootstrap, edit [the recipes](bootstrap/src/recipes.js), [HTML template](bootstrap/src/page.html), [editor](bootstrap/src/editor.js), [edition generator](bootstrap/src/atlas.py) or [PDF layout](bootstrap/src/runbook.py). The generator reads the [shared script and instruction files](../bootstrap/scenarios/common/) directly. Each file has one source in the checkout.

### What to check

The four narrative PDFs and HTML previews appear at the output root. Their TeX files, logs and intermediate figures are in `work/`. The `bootstrap/` output contains the scenario index, PDF, interactive HTML, Markdown, command reference, diagrams, ZIP and scenario tree. Keep the two Markdown files and the diagrams together.

Compare the generated files before updating published copies. From the same shell run

```bash
set -e
for guide in quickstart user-guide operator-guide system-guide; do
    cmp "$guide_output/$guide.pdf" "mqttmcp/docs/$guide.pdf"
done
for file in README.md MQTTMCP-bootstrap.{md,pdf,html,zip} MQTTMCP-command-lines.md; do
    cmp "$guide_output/bootstrap/$file" "mqttmcp/docs/bootstrap/$file"
done
diff -qr "$guide_output/bootstrap/diagrams" mqttmcp/docs/bootstrap/diagrams
diff -qr "$guide_output/bootstrap/scenarios" mqttmcp/bootstrap/scenarios
python3 -B tests/mqttmcp_scenarios.py
```

When a source changes, review the affected output and update its corresponding checked-in file. Keep the four HTML previews, intermediates and logs in the build directory. Never edit generated guides or numbered launch scripts by hand.

## Background records

The [comparative study](comparative-study/README.md), [qualification record](qualification-agent.md) and [design notes](design/README.md) document specific revisions, experiments and proposals.
