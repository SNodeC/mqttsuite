# MQTT and AI Agent Integration

Engineering study for IT professionals · 15 December 2026

Volker Christian wrote this comparison and contributes to MQTTMCP and AISuite. The sample covers different ways to handle a measurement. It does not measure market share. See [the selection method](MQTT-and-AI-Agent-Integration.md#p7) and the [evaluated revisions](MQTT-and-AI-Agent-Integration.md#p47) before using the rankings.

This experiment uses the [three-output recipe](https://github.com/SNodeC/mqttsuite/tree/d4aab171db3cd2f494c07a3dc1fda5d276e6f59c/mqttmcp), [MQTTMCP source](https://github.com/SNodeC/mqttsuite/tree/6498b7d4385903369e48fd8f10944dfbc81e8641/mqttmcp) and [AISuite controller](https://github.com/SNodeC/AISuite/tree/dd9983fd359f9ebaa5e887d37e3a67cd746811f6). That controller waits on an MQTT tool call. Count the assessment and two shade targets. The [current Quickstart](../quickstart.md) dispatches observations independently. A complete report calls for eight commands and one assessment. A partial report can produce fewer replies. Keep the study’s three-publication test separate.

Open **[the PDF](MQTT-and-AI-Agent-Integration.pdf)** for the 48-page reading edition. The bookmarks follow the chapters. Page 8 shows the standalone MQTTMCP server. Page 16 adds the AISuite observation controller, bridge and Codex. The two rankings begin on pages 15 and 39.

Open **[the HTML edition](MQTT-and-AI-Agent-Integration.html)** in a browser to explore the evidence. It contains the figures and the scoring data. Reading and recalculation work offline. Following an external source link requires access to the relevant site.

- Select a diagram to enlarge it and inspect every source marker.
- Select a rating on page 15 or 39 for its rationale and links.
- Open the scoring worksheet, select a profile and change the weights. Changes affect only the open worksheet. Select a preset to return to its original weights.
- Open the [figure atlas](atlas.html) for a separate view of the architecture diagrams.

## Editing the study

Edit the [Markdown manuscript](MQTT-and-AI-Agent-Integration.md) and its [20 SVGs](figures/). Each page begins with its numbered anchor. The [builder](src/build.py) renders these pages into the [offline HTML template](src/page.html), embeds the evidence and scoring tables from the CSV files, then prints the same pages with Chrome and adds PDF bookmarks. Preserve the page anchors so that links from the worksheet and contents still work.

Run the following from the MQTTSuite root with Python 3, `markdown-it-py`, `pypdf`, Google Chrome, Arimo and Liberation Mono. The reference build uses markdown-it-py 4.3.0, pypdf 7.3.1 and Chrome 159. Choose a fresh output directory outside the checkout.

```bash
study=mqttmcp/docs/comparative-study
edition=MQTT-and-AI-Agent-Integration
umask 077
output="$PWD/../mqtt-work/study"
mkdir -p "$(dirname "$output")"
python3 -B "$study/src/build.py" "$output"
cmp "$output/$edition.html" "$study/$edition.html"
cmp "$output/$edition.pdf" "$study/$edition.pdf"
```

Use the same browser and font versions for byte comparisons. Check the two worked JSON examples on pages 5 and 31, the worksheet and the figure links. From the study directory run `sha256sum -c SHA256SUMS` to check the distributed files.

## Checking the calculations

The CSV files use UTF-8, commas and a header row. Open them with your spreadsheet's CSV import command.

| File | Contents |
| --- | --- |
| [scores.csv](scores.csv) | One row per project and criterion with the score, rubric, rationale and references. Zero means neither defined level was established in the selected path. |
| [weights.csv](weights.csv) | One weight per group, profile and criterion. |
| [rankings.csv](rankings.csv) | Totals, maximum scores and ranks for the four profiles per group. |
| [figure-sources.csv](figure-sources.csv) | One row per link behind a figure marker. A letter can have several sources. |

Select one group and profile. Join the weights to the ratings by group and criterion. Multiply each rating by its weight, then sum by project. The maximum is twice the sum of the weights for that profile. A project’s rank is one plus the number of higher totals. Ties share a rank. The worksheet needs at least one positive weight. A zero score records a limit of the evidence. It need not imply absence from a different deployment.

The source review follows the revisions linked in the text, including the implementation baseline specified by the Quickstart. Product documentation can change independently. The proposed acceptance checks use synthetic examples. No common live trial of these systems was conducted.
