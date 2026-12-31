"""Build the comparative study from its paginated manuscript, SVGs and worksheet tables."""
import base64
import csv
import json
import re
import subprocess
import sys
import tempfile
from itertools import groupby
from pathlib import Path

from markdown_it import MarkdownIt
from pypdf import PdfReader, PdfWriter

source = Path(__file__).resolve().parent
study = source.parent
ref = subprocess.check_output([source.parents[3] / "docs/src/publication-ref"], text=True).strip()
quickstart = f"https://github.com/SNodeC/mqttsuite/blob/{ref}/mqttmcp/docs/quickstart.md"
stem = "MQTT-and-AI-Agent-Integration"
output = Path(sys.argv[1]).resolve()
output.mkdir()
markdown = MarkdownIt().enable("table")


def records(name):
    with (study / name).open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.reader(stream))[1:]

    return rows


def evidence(url):
    path, _, location = url.partition("#L")
    title = "Documentation"

    if location:
        title = Path(path).name + " · " + location.replace("-L", "–")

    return [title, url]


# Keep worksheet columns and links in the order used by the source tables.
data = []
for title, scores in groupby(records("scores.csv"), key=lambda row: row[0]):
    columns = {}
    projects = []
    for project, ratings in groupby(scores, key=lambda row: row[2]):
        points = ""
        notes = []
        for _, figure, _, key, question, score, two, one, reason, references in ratings:
            columns[key] = [key, question, two, one]
            points += score
            notes.append([reason, [evidence(url) for url in references.split()]])
        projects.append([project, figure, points, notes])

    weights = {}
    for group, profile, criterion, weight in records("weights.csv"):
        if group == title:
            weights.setdefault(profile, {})[criterion] = int(weight)
    data.append(dict(title=title, cols=list(columns.values()), weights={
        profile: [values[key] for key in columns] for profile, values in weights.items()
    }, rows=projects))

sources = {}
for figure, marker, note, repo, _, path, first, last, url in records("figure-sources.csv"):
    links = sources.setdefault(figure, {}).setdefault(marker, [note, []])[1]
    links.append([f"{repo} · {path} · {first}–{last}", url])


def illustration(match):
    name, alt, caption, markers = match.groups()
    markers = markers.replace("</a>  <a", "</a> <a")
    svg = base64.b64encode((study / "figures" / (name + ".svg")).read_bytes()).decode()
    image = (f'<img alt="{alt}" data-figure="{name}" role="button" src="data:image/svg+xml;base64,{svg}" '
             'tabindex="0" title="Enlarge figure and inspect all sources"/>')

    return f'<figure>{image}<figcaption>{caption}</figcaption><p class="markers">{markers} · <a href="#p47">Source index, pp. 47–48</a></p></figure>\n\n'


def table(match):
    body = match[1]
    labels = re.findall(r"<th>(.*?)</th>", body)
    style = "plain"
    if labels[0] == "Criterion":
        style = "rubric"
    elif labels[0] == "Implementation":
        style = "weighted"
        if labels[-1] == "Total":
            style = "matrix"
            group = next(i for i, item in enumerate(data) if [c[0] for c in item["cols"]] == labels[1:-1])
            for project, _, ratings, _ in data[group]["rows"]:
                cells = [f"<td>{project}</td>"]
                for index, rating in enumerate(ratings):
                    key = json.dumps([group, project, index])
                    cells.append(f"""<td class="s{rating}" data-note='{key}' role="button" tabindex="0" """
                                 f'title="View evidence for {project} · {labels[index + 1]}">{rating}</td>')
                original = "\n".join([cells[0]] + [f"<td>{rating}</td>" for rating in ratings])
                assert body.count(original) == 1, project
                body = body.replace(original, "\n".join(cells))

    return f'<table class="{style}">{body}</table>'


sections = {4: "Introduction", 8: "Part I · MQTT servers",
            16: "Part II · Agent paths", 34: "Part III · Decisions", 45: "References"}
section = "Introduction"
pages = []
titles = []
manuscript = (study / (stem + ".md")).read_text()
for number, page in enumerate(manuscript.strip().split("\n\n---\n\n"), 1):
    anchor, text = page.split("\n\n", 1)
    assert anchor == f'<a id="p{number}"></a>'
    titles.append(text.splitlines()[0].lstrip("# "))
    section = sections.get(number, section)
    header = "Distributed AI systems with MQTT and MCP" if number == 1 else section
    content = markdown.render(text).strip().replace('href="../quickstart.md"', f'href="{quickstart}"')
    content = re.sub(r'<p><img src="figures/(\w+)\.svg" alt="([^"]*)" /></p>\n<p>(.*?)</p>\n<p>(Source markers.*?)</p>', illustration, content)
    content = re.sub(r"<table>(.*?)</table>", table, content, flags=re.S)
    pages.append(f'<article class="page" id="p{number}"><header><a href="#p3">MQTTMCP</a> '
                 f'<b> / &nbsp;Comparative study</b><span>{header}</span></header><main>{content}</main>'
                 f'<footer>SNode.C &nbsp;/&nbsp; MQTTSuite · {ref[:12]}<a href="#p3">{number}</a></footer></article>')

template = (source / "page.html").read_text()
values = "const data=" + json.dumps(data, ensure_ascii=False) + ", sources=" + json.dumps(sources, ensure_ascii=False)
html = template.replace("<!-- PAGES -->", "".join(pages)).replace("/* STUDY DATA */", values.replace("</", "<\\/"))
assert html.count("<figure>") == len(sources) and len(pages) == 48
document = output / (stem + ".html")
document.write_text(html)


# Print the same offline page that readers open, with no external assets or account.
with tempfile.TemporaryDirectory(dir=output) as directory:
    printed = Path(directory) / "study.pdf"
    subprocess.run([
        "google-chrome", "--headless", "--no-first-run", "--no-default-browser-check",
        "--disable-background-networking", "--disable-sync", "--user-data-dir=" + directory,
        "--no-pdf-header-footer", "--print-to-pdf=" + str(printed), document.as_uri()
    ], check=True)

    reader = PdfReader(printed)
    assert len(reader.pages) == len(pages)
    pdf = PdfWriter(clone_from=reader)
    pdf.pdf_header = "%PDF-1.7"
    # Use the manuscript date so two prints of this edition agree.
    pdf.add_metadata({"/CreationDate": "D:20261215000000Z", "/ModDate": "D:20261215000000Z"})
    pdf.page_mode = "/UseOutlines"
    parent = None
    for number, title in enumerate(titles, 1):
        if number in sections:
            parent = pdf.add_outline_item(title=sections[number].removeprefix("Part "), page_number=number - 1)
        pdf.add_outline_item(title=title, page_number=number - 1, parent=parent)
    pdf.write(output / (stem + ".pdf"))
