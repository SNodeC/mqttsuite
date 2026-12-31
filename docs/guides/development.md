<!-- snodec:begin page-header -->
<a id="banner"></a><a id="page-overview"></a>
<p><picture><source media="(max-width: 640px)" srcset="../media/nav/banner-guides-compact.svg"><img src="../media/nav/banner-guides.svg" alt="MQTTSuite — Guides" width="100%"></picture></p>
<p><a href="README.md#banner" title="Up to Guides"><picture><source media="(prefers-color-scheme: dark)" srcset="../media/nav/up-guides-dark.svg"><img src="../media/nav/up-guides-light.svg" alt="Up to Guides" title="Up to Guides" width="160" height="28"></picture></a><a href="https://github.com/VolkerChristian#banner" title="Volker Christian account"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../media/nav/account-icon-dark.svg"><source media="(max-width: 640px)" srcset="../media/nav/account-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../media/nav/account-dark.svg"><img align="right" src="../media/nav/account-light.svg" alt="Volker Christian account" title="Volker Christian account"></picture></a><a href="https://github.com/SNodeC#banner" title="SNode.C organization"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../media/nav/organization-icon-dark.svg"><source media="(max-width: 640px)" srcset="../media/nav/organization-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../media/nav/organization-dark.svg"><img align="right" src="../media/nav/organization-light.svg" alt="SNode.C organization" title="SNode.C organization"></picture></a><a href="../../README.md#banner" title="MQTTSuite repository"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../media/nav/repository-icon-dark.svg"><source media="(max-width: 640px)" srcset="../media/nav/repository-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../media/nav/repository-dark.svg"><img align="right" src="../media/nav/repository-light.svg" alt="MQTTSuite repository" title="MQTTSuite repository"></picture></a><br clear="all"></p>
<!-- snodec:end page-header -->

# Develop, test and rebuild the guides

Start with the [source build](build-from-source.md#native-linux-build). Keep application changes with the instance, protocol handler or shared library that owns the behavior. A change to a mapping rule can affect both broker and integrator. A change to a WebSocket plugin can leave plain MQTT working. Reproduce the problem with the smallest pair of programs and inspect the actual destination.

## Test at the interface

Use `ctest --test-dir "$suite" -N` to see which tests the selected build provides. Run `ctest --test-dir "$suite" -R 'smoke_broker_pubsub|smoke_.*web_ui|broker_cli|routing' --output-on-failure` for a broker or management change. For deployment examples run `python3 -B tests/mqttmcp_scenarios.py` from the repository root with Bash, Node, jq and Python jsonschema available. Keep test accounts, paths, ports, database state and credentials isolated. The [CI notes](../../ci/README.md) describe packaging and the [engineering instructions](../../AGENTS.md) cover local conventions.

Use the [issue tracker](https://github.com/SNodeC/mqttsuite/issues) with the revision, toolchain, selected transport, smallest sanitized configuration and observed and expected results. Include a regression test with a proposed fix. Inspect the complete diff and `git diff --check`. Exclude build trees, keys, tokens and real measurements.

## Identify the code you tested

Read [VERSION](../../VERSION) and record `git rev-parse HEAD`, `git status --short` and `git submodule status --recursive`. Classify any release by what an existing consumer must do. A rebuild and link changes the first component, relinking alone changes the second and neither changes the third. The most demanding consumer determines the choice. Review the [version policy](../../AGENTS.md) before proposing a release. Building a candidate gives no permission to tag or publish it.

## API documentation

For a revision-specific API reference install Doxygen and Graphviz and inspect the sibling directory `mqttsuite-doc` first. The `doc` target replaces its HTML subdirectories. Only proceed if that location is disposable and contains no work to preserve. The build configures [Doxygen.in](../Doxygen.in) and uses the repository’s shared styling.

```bash
cd "$workspace"
cmake -S mqttsuite -B "$suite" -DBUILD_DOCUMENTATION=ON
cmake --build "$suite" --target doc
test -s mqttsuite-doc/html/index.html
```

Read an application’s System Guide alongside its source. Use the schema and the corresponding application version together. Doxygen does not show which optional instances a particular binary contains.

## Rebuild the reading editions

Each application owns its four Markdown manuscripts, examples and original SVGs. Edit the manuscripts, then run [the shared builder](../build.sh) from the repository root. See [tool versions and fonts](../../mqttmcp/docs/README.md#rebuild-all-five-guides). Use a new directory outside the checkout. The MQTTMCP wrapper builds its additional Bootstrap editions and archive.

The builders use `master` for repository links in published editions. To build for a release, use the matching source tree and export `MQTTSUITE_DOC_REF` with its exact `vA.B.C` tag before building the guides and the study. The setting changes link destinations and the printed edition label. It does not check out a revision or change the study’s pinned evidence.

Start by deciding what you want to measure. For an **unchanged checkout**, every comparison should agree in the reference toolchain. After an **intentional edit**, inventory every difference before replacing anything. Run the entire loop in Bash. A build failure is an error in either case. An entry in `changed` is a request to review a file.

```bash
umask 077
mkdir -p ../mqtt-build
output=$(mktemp -d "$PWD/../mqtt-build/guides.XXXXXXXX")
(
    set -eu
    failed=0
    : > "$output/changed"
    for application in mqttbroker mqttcli mqttintegrator mqttbridge mqttstore mqttmcp; do
        if ./docs/build.sh "$application" "$output/$application"; then
            for guide in quickstart user-guide operator-guide system-guide; do
                pdf="$application/docs/$guide.pdf"
                built="$output/$application/$guide.pdf"
                pdfinfo "$built" > "$built.info"
                if ! cmp -s "$built" "$pdf"; then
                    printf '%s\n' "$pdf" >> "$output/changed"
                fi
            done
        else
            printf 'Build failed for %s\n' "$application" >&2
            failed=1
        fi
    done
    cat "$output/changed"
    exit "$failed"
)
```

For the unchanged baseline require `test ! -s "$output/changed"` as well as a successful loop. For edited manuscripts, keep the list and compare the affected pages with `pdftoppm`. Check the [Bootstrap bundle and gallery checks](../../mqttmcp/docs/README.md#rebuild-all-five-guides) and rebuild the [study](../../mqttmcp/docs/comparative-study/README.md#editing-the-study) separately. Run again in a new directory and compare the two generated editions. In each application’s output `edition.txt` records the base revision, tool versions, fonts and the source and output checksums. Share that manifest with the matching checkout and PDFs. Uncommitted files must travel with the source snapshot.

A changed manuscript should change the corresponding PDF. Review both rendered pages and the HTML preview before replacing the PDF. Check figure captions, outline destinations, running heads and copyable commands. Keep numbered level-two chapters short enough for their running title. The shared [contents filter](../src/contents.lua), [layout](../src/layout.lua), [header](../src/header.tex) and [theme](../src/theme.css) own presentation. MQTTMCP retains its chapter labels and individual figure widths.

## Navigation ownership

The organization’s `navigation/plan.yml` supplies page paths, labels and parents. The [navigation patch](../src/navigation.patch) records the changes from the previous plan for review. The [shared plan](https://github.com/SNodeC/.github/blob/main/navigation/plan.yml) remains the source for regeneration. Use its `tools/snodec_sync page-headers --repo CHECKOUT --check` and `docs-audit --repo CHECKOUT` with the coordinated plan. Never edit generated blocks by hand. Manuscripts feed the print and standalone HTML editions. Their index and application README provide the repository navigation.

## Shared artwork

For an overview of all six applications, use the repository banner and the message flow below. The full PNG logo exports carry only three application names. Reserve these for material about that subset. Use the [suite mark](../media/mqttsuite-mark.svg) and the [organisation artwork](../assets/Logo/) for documentation. The [README export](../assets/README/Logo-New-Full.png) and the [full](../assets/Logo/Logo-Full.png) and [alternate](../assets/Logo/Logo-New-Full.png) exports have editable sources in the logo directory. Keep both [desktop](../media/message-flow.svg) and [mobile](../media/message-flow-mobile.svg) paths aligned.
