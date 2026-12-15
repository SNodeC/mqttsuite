# MQTT and AI Agent Integration

Engineering study for IT professionals · 15 December 2026

Open **[the PDF](MQTT-and-AI-Agent-Integration.pdf)** for the 48-page reading edition. The bookmarks follow the chapters. Page 8 shows the standalone MQTTMCP server. Page 16 adds the AISuite observation controller, bridge and Codex. The two rankings begin on pages 15 and 39.

Open **[the HTML edition](MQTT-and-AI-Agent-Integration.html)** in a browser to explore the evidence. It contains the figures and the scoring data. Reading and recalculation work offline. Following an external source link requires access to the relevant site.

- Select a diagram to enlarge it and inspect every source marker.
- Select a rating on page 15 or 39 for its rationale and links.
- Open the scoring worksheet, select a profile and change the weights. Changes affect only the open worksheet. Select a preset to return to its original weights.
- Open the [figure atlas](atlas.html) for a separate view of the architecture diagrams.

## Editing the study

The [Markdown manuscript](MQTT-and-AI-Agent-Integration.md) refers to the 20 SVGs in `figures/`. Keep that directory beside it. The PDF and HTML are finished editions. Editing a local copy of the manuscript or the CSV files leaves those editions unchanged.

## Checking the calculations

The CSV files use UTF-8, commas and a header row. Open them with your spreadsheet's CSV import command.

| File | Contents |
| --- | --- |
| [scores.csv](scores.csv) | One row per project and criterion with the score, rubric, rationale and references. Zero means neither defined level was established in the selected path. |
| [weights.csv](weights.csv) | One weight per group, profile and criterion. |
| [rankings.csv](rankings.csv) | Totals, maximum scores and ranks for the four profiles per group. |
| [figure-sources.csv](figure-sources.csv) | One row per link behind a figure marker. A letter can have several sources. |

Select one group and profile. Join the weights to the ratings by group and criterion. Multiply each rating by its weight, then sum by project. The maximum is twice the sum of the weights for that profile. A project's rank is one plus the number of higher totals.

The source review follows the revisions linked in the text, including the implementation baseline specified by the Quickstart. Product documentation can change independently. The proposed acceptance checks use synthetic examples. No common live trial of these systems was conducted.
