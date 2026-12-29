<!-- snodec:begin page-header -->
<a id="banner"></a><a id="page-overview"></a>
<p><picture><source media="(max-width: 640px)" srcset="../../docs/media/nav/banner-mqttmcp-compact.svg"><img src="../../docs/media/nav/banner-mqttmcp.svg" alt="MQTTSuite — MQTTMCP" width="100%"></picture></p>
<p><a href="../README.md#banner" title="Up to MQTTMCP"><picture><source media="(prefers-color-scheme: dark)" srcset="../../docs/media/nav/up-mqttmcp-dark.svg"><img src="../../docs/media/nav/up-mqttmcp-light.svg" alt="Up to MQTTMCP" title="Up to MQTTMCP" width="160" height="28"></picture></a><a href="https://github.com/VolkerChristian#banner" title="Volker Christian account"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../docs/media/nav/account-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../docs/media/nav/account-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../docs/media/nav/account-dark.svg"><img align="right" src="../../docs/media/nav/account-light.svg" alt="Volker Christian account" title="Volker Christian account"></picture></a><a href="https://github.com/SNodeC#banner" title="SNode.C organization"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../docs/media/nav/organization-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../docs/media/nav/organization-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../docs/media/nav/organization-dark.svg"><img align="right" src="../../docs/media/nav/organization-light.svg" alt="SNode.C organization" title="SNode.C organization"></picture></a><a href="../../README.md#banner" title="MQTTSuite repository"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../docs/media/nav/repository-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../docs/media/nav/repository-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../docs/media/nav/repository-dark.svg"><img align="right" src="../../docs/media/nav/repository-light.svg" alt="MQTTSuite repository" title="MQTTSuite repository"></picture></a><br clear="all"></p>
<!-- snodec:end page-header -->

# MQTTMCP documentation

**For a first visit, open [A day in the tomato greenhouse](quickstart.md).** Mara wants to know why the agent has asked for water on a humid morning. You will send the measurements, follow the agent’s reasoning in CodexUI and watch the answer reach a separate MQTT subscriber.

To try the tools without signing in to a model provider, go straight to [the private test bench](user-guide.md#prepare-a-private-test-bench) in chapter 13 of the User’s Guide. If you are preparing an installation for someone else, begin with [Selecting a deployment](operator-guide.md#2-selecting-a-deployment).

| Guide | What it covers | Read | Figures |
| --- | --- | --- | --- |
| Quickstart | Start a complete local greenhouse with `bootstrap.sh` | [Markdown](quickstart.md) · [PDF](quickstart.pdf) | In the guide |
| User | Trace deployment settings to native commands, follow a conversation and verify replies | [Markdown](user-guide.md) · [PDF](user-guide.pdf) | [Gallery](user-guide-figures.md) |
| Operator | Choose a role, configure access and verify an installation | [Markdown](operator-guide.md) · [PDF](operator-guide.pdf) | [Gallery](operator-guide-figures.md) |
| System | Trace ownership, message flow, permissions and recovery | [Markdown](system-guide.md) · [PDF](system-guide.pdf) | [Gallery](system-guide-figures.md) |
| Bootstrap | Choose a topology, configure the conversation and start processes in order | [Markdown](bootstrap/MQTTMCP-bootstrap.md) · [PDF](bootstrap/MQTTMCP-bootstrap.pdf) | [Interactive edition](bootstrap/MQTTMCP-bootstrap.html) |

If someone handed you a `deployment.json` file, open [Reading a deployment description](operator-guide.md#reading-a-deployment-description) with the file beside you. Use the [field tables](operator-guide.md#which-settings-belong-together) to make a change, then follow [the greenhouse installation](operator-guide.md#take-over-maras-installation) to see which files setup writes. The [complete schema](operator-guide.md#complete-deploymentschemajson) closes the Operator’s Guide. For a reading that never produced a reply, [follow the implementation](system-guide.md#17-following-the-implementation) through MQTTMCP and AISuite.

## Open the interactive guide

On GitHub, open [MQTTMCP-bootstrap.html](bootstrap/MQTTMCP-bootstrap.html), choose **Download raw file** and open the saved file in a browser. Or extract the [complete ZIP](bootstrap/MQTTMCP-bootstrap.zip) and open `MQTTMCP-bootstrap.html` beside `bootstrap.sh`. The creator works offline.

For Mara’s example, select **9** in **Startup topology** and **Tomato greenhouse** in **Application example**. Check that the diagram says **9.1** and **Tomato greenhouse**. Under **Startup scripts**, choose **Checks** to see the readings. The [illustrated walkthrough](../README.md#open-the-greenhouse-in-the-scenario-creator) explains how to change the program paths and get your own scripts.

For the other arrangements, the [command lines](bootstrap/MQTTMCP-command-lines.md) and [ready-made scripts](bootstrap/README.md#terminal-order) follow the numbers in the guide.

To run the example, follow [Prepare the desktop](quickstart.md#3-prepare-the-desktop). Copy the contents of [mqttmcp/bootstrap](../bootstrap/) or extract the complete ZIP into a private `mqtt-work` folder. Open the [greenhouse deployment](../bootstrap/greenhouse/deployment.json) in that working copy. Start each terminal beside `bootstrap.sh`. The [User’s Guide](user-guide.md#9-see-what-bootstrapsh-does) shows which commands the [launcher](../bootstrap/bootstrap.sh) prepares for each program.

Compare [reading a meter in CodexUI](user-guide.md#ask-the-evening-question) with [publishing a report for an operator](user-guide.md#report-a-power-shortfall-to-an-operator). The second exercise uses an independent MQTTCLI subscriber and checks that the gateway refuses a simulated equipment command.

## Current references

- [Tools and transports](reference/tools.md) covers the standalone build, MQTT settings, stdio and HTTP(S), tool arguments, inbox behavior and latest-value resources.
- [Agent configuration](reference/agent.md) covers the agent-enabled build, JSON configuration, credentials, subscription grants, authority, readiness and recovery.
- [Deployment profiles](deployment.md) explains the role launcher and the relationship between a private bridge, a listening bridge and its clients.

## Rebuild all five guides

Run the following from the MQTTSuite root. The build creates a new directory outside the checkout. Choose a fresh name for each build. It renders documentation and checks shell syntax without starting a broker, signing in or running a scenario.

```bash
umask 077
build_parent="$PWD/../mqtt-work"
mkdir -p "$build_parent"
guide_output="$build_parent/guides"
./mqttmcp/docs/build.sh "$guide_output"
```

The [build script](build.sh) calls the [shared renderer](../../docs/build.sh), which needs Bash, GNU coreutils, sed, Inkscape, Pandoc, XeLaTeX, Node.js and Python 3 with Pycairo and pypdf. The scenario checks also require jq and Python’s jsonschema package. Install Arimo, Liberation Mono, Inter and DejaVu Sans Mono. The SVGs request Arial with a sans-serif fallback. The reference build resolves Arial to Arimo. XeLaTeX needs the Pandoc template dependencies and the packages listed in [header.tex](../../docs/src/header.tex), including `titlesec`, `fvextra` and `tcolorbox`.

The reference Linux toolchain uses Pandoc 3.14, TeX Live 2026, Inkscape 1.4.3, Node.js 24.24.0, Pycairo 1.29.2 and pypdf 7.3.1. Use the same tool and font versions for byte comparisons. The build fixes the PDF timestamp and ZIP metadata so the build date and file permissions do not determine the result.

### What to edit

- For Quickstart, User, Operator and System, edit the linked Markdown manuscripts and [SVG artwork](figures/). The galleries are reading aids. The [Pandoc filter](../../docs/src/layout.lua) loads the matching guide’s Lua file for figure widths and pagination. [Contents](../../docs/src/contents.lua), [print styling](../../docs/src/header.tex) and [HTML styling](../../docs/src/theme.css) are shared. Inkscape converts the SVGs, then XeLaTeX runs twice for cross-references.
- For Bootstrap, edit [the recipes](bootstrap/src/recipes.js), [HTML template](bootstrap/src/page.html), [editor](bootstrap/src/editor.js), [edition generator](bootstrap/src/atlas.py) or [PDF layout](bootstrap/src/runbook.py). The generator packages [bootstrap.sh](../bootstrap/bootstrap.sh), its schema and jq resolver and reads the [shared script and instruction files](../bootstrap/scenarios/common/) directly. The 9.1 greenhouse example takes the MQTTCLI commands from [Quickstart](quickstart.md) and packages the [greenhouse files](../bootstrap/greenhouse/) with the launcher. Keep the six readings in chronological order. The reply shown for 705 kPa comes from the [unit converter skill](../bootstrap/scenarios/common/agent/SKILL.md).
- For the [comparative study](comparative-study/README.md#editing-the-study), rebuild its offline worksheet and print edition from the study manuscript, figures and scoring tables.

Format standalone JSON, configuration files and substantial readings with `nlohmann::json::dump(4)`. Sort object keys, keep array order and indent each level with four spaces. Use `jq -S --indent 4` when writing a configuration file.

In shell examples, keep short arguments such as `--arguments '{"timeoutMs":0}'` inline. Use `jq -c` to read a payload from a file and `jq -cn` to construct one from shell values. When readers need to compare individual fields, put the expanded object in a single-quoted assignment and pass it as one argument, as in `publish_roof "$cool"`.

### Keep the deployment examples current

The shared builder verifies figure descriptions, chapter placement and order against the galleries. For MQTTMCP it runs [the example check](src/check_examples.py) with Python 3 and `jsonschema` supporting Draft 2020-12. It compares the field tables with the launcher schema, validates the complete embedded deployments and checks the marked examples against the files under `mqttmcp/bootstrap/`. It also checks the greenhouse listings in the Quickstart and User’s Guide. Review those listings in place if the inputs change. The Markdown contains one complete schema listing. The Operator’s Guide layout divides that listing into numbered panels only for print.

When an input changes, update the explanations and table entries, then refresh the marked listings from the repository root. Read the resulting diff before rebuilding. Run without the switch for a read-only check.

```bash
python3 -B mqttmcp/docs/src/check_examples.py --refresh
git diff -- mqttmcp/docs/operator-guide.md
```

### What to check

The four narrative PDFs and HTML previews appear at the output root. Their TeX files, logs and intermediate figures are in `work/`. The `bootstrap/` output contains the scenario index, PDF, interactive HTML, Markdown, command reference, diagrams, ZIP and scenario tree. Keep the two Markdown files and the diagrams together.

Compare **all** the results before updating the reading copies. From the same Bash shell run

```bash
(
    set -eu
    changes="$guide_output/changed"
    : > "$changes"
    for file in {quickstart,user-guide,operator-guide,system-guide}.pdf \
        bootstrap/{README.md,MQTTMCP-bootstrap.{md,pdf,html,zip},MQTTMCP-command-lines.md,diagrams,scenarios}; do
        original="mqttmcp/docs/$file"
        if [[ $file == bootstrap/scenarios ]]; then
            original="mqttmcp/$file"
        fi
        diff -qr "$original" "$guide_output/$file" >> "$changes" || test "$?" -eq 1
    done
    cat "$changes"
)
```

An unchanged build should give an empty `changed` file. For an intentional edit, use the list to check the affected pages, scripts and downloads. After updating the reading copies run the following from the repository root. You need Linux, GNU `mktemp`, `unzip`, Bash, jq and Node.js in addition to the Python dependencies. Use a short private temporary directory. The test extracts the actual archive there and checks the executable scripts. A socket name over 107 bytes fails even in a preview.

```bash
python3 -B tests/mqttmcp_bootstrap.py
python3 -B tests/mqttmcp_scenarios.py
```

When a source changes, review the affected output and update its corresponding checked-in file. Keep the four HTML previews, intermediates and logs in the build directory. Never edit generated guides or numbered launch scripts by hand.

## Integration and verification

The [comparative study](comparative-study/README.md) evaluates a separate waiting controller and three publications. For the independent observation path and five greenhouse outputs follow the [Quickstart](quickstart.md).

[Qualification checklist](qualification-agent.md) · [Design boundaries](design/README.md)

## Unit converter exercise

Use the [scenario scripts](../bootstrap/scenarios/README.md) with the [measurement procedure](../bootstrap/scenarios/common/agent/SKILL.md). Review the [terminal arrangement](figures/terminals.svg), [room temperature conversion](figures/event-driven-inference.svg) and [boundary cases](figures/mqtt-triggered-inference.svg).
