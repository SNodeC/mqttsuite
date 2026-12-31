"""Check the guides and greenhouse handbook against the files used by the launcher."""

import argparse
import json
import re
from pathlib import Path

from jsonschema import Draft202012Validator

docs = Path(__file__).resolve().parents[1]
bootstrap = docs.parent / "bootstrap"
schema = json.loads((bootstrap / "deployment.schema.json").read_text())


def fields(node):
    """Expand alternatives at this level, leaving nested objects for their own tables."""
    names = set(node.get("properties", {}))
    if "$ref" in node:
        names.update(fields(schema["$defs"][node["$ref"].split("/")[-1]]))
    for key in ("oneOf", "allOf", "anyOf"):
        for alternative in node.get(key, []):
            names.update(fields(alternative))

    return names


def check_tables(text):
    expected = {"Root": fields(schema)}
    for name, spec in schema["properties"].items():
        if "$ref" in spec:
            expected[name] = fields(spec)

    for name in ("session", "mcp"):
        expected[f"mqttmcp.{name}"] = fields(schema["$defs"]["mqttmcp"]["properties"][name])

    actual = {}
    for table in re.finditer(r"^\| (Root|`[^`]+`) field \|.*\n((?:\|.*\n)+)", text, re.M):
        group = table[1].strip("`")
        actual.setdefault(group, set()).update(re.findall(r"^\| `([^`]+)` \|", table[2], re.M))

    for name in expected.keys() | actual.keys():
        difference = expected.get(name, set()) ^ actual.get(name, set())
        if difference:
            raise SystemExit(f"Review {name} field table: {sorted(difference)}")


def check_gallery(book):
    """Match gallery groups, figure order and the actual SVG descriptions."""
    manuscript = (docs / f"{book}-guide.md").read_text()
    gallery = (docs / f"{book}-guide-figures.md").read_text()
    groups = {}
    if book == "operator":
        layout = (docs / "src/operator-guide.lua").read_text()
        groups = dict(re.findall(r'\[(\d+)\] = "(.+?)"', layout))

    def figures(text, is_gallery):
        section = None
        sequence = []
        for line in text.splitlines():
            if line.startswith("## "):
                title = line[3:]
                if groups:
                    section = title if is_gallery else groups.get(title.split(".")[0], section)
                else:
                    section = int(re.match(r"\d+", title)[0])

            match = re.search(r"!\[(.*)\]\((figures/[^)]+\.svg)\)", line)
            if match:
                sequence.append((section, match[2]))
                if is_gallery:
                    description = re.search(r"<desc[^>]*>(.*?)</desc>", (docs / match[2]).read_text(), re.S)
                    source = (docs / f"{book}-guide.md").read_text()
                    if not description or (description[1] != match[1] and match[0] not in source):
                        raise SystemExit(f"Review gallery description for {match[2]}")

        return sequence

    if figures(manuscript, False) != figures(gallery, True):
        raise SystemExit(f"Review {book} gallery order and chapter placement")


def check_listings(guide, directory, required, validator, refresh):
    text = guide.read_text()
    sources = set()

    def include(match):
        source = directory / match["path"]
        if source not in required or not source.resolve().is_relative_to(directory.resolve()):
            raise ValueError(f"Unexpected example source: {source}")

        sources.add(source)
        literal = source.read_text().rstrip()
        if source.suffix == ".sh":
            literal = literal.split("\n", 1)[1]

        if source.name.startswith("deployment.") and source.name != "deployment.schema.json":
            validator.validate(json.loads(literal))

        if match["kind"] == "quote":
            # Keep the skill header visible. Pandoc treats bare delimiters as document metadata.
            if literal.startswith("---\n"):
                header, body = literal.split("\n---\n", 1)
                header = header.replace("---", "`---`").replace("\n", "\\\n")
                literal = header + "\\\n`---`\n" + body

            literal = "\n".join("> " + line if line else ">" for line in literal.splitlines()).replace("> # ", "> \\# ")

        return match["opening"] + literal

    listing = r"(?P<opening><!-- (?P<kind>file|quote): (?P<path>[\w./-]+) -->\n(?:```\w*\n)?).*?(?=\n```|\n<!-- end -->)"
    updated = re.sub(listing, include, text, flags=re.S)
    if required - sources:
        raise SystemExit(f"Missing examples in {guide}: {sorted(required - sources)}")

    if updated != text:
        if not refresh:
            raise SystemExit(f"Stale examples in {guide}. Run mqttmcp/docs/src/check_examples.py --refresh with Python.")

        guide.write_text(updated)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--refresh", action="store_true", help="Update embedded examples from the launcher and greenhouse templates")
    args = parser.parse_args()
    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(schema)

    operator = docs / "operator-guide.md"
    required = set(bootstrap.glob("deployment*.json"))
    required.update((bootstrap / "scenarios/common/agent").glob("*.md"))
    required.update((bootstrap / "scenarios/09/agent").glob("*.json"))
    required.add(bootstrap / "scenarios/09/agent/01-mqttmcp.sh")
    check_tables(operator.read_text())
    check_listings(operator, bootstrap, required, validator, args.refresh)
    for name in ("user", "operator", "system"):
        check_gallery(name)

    example = docs.parent / "examples/greenhouse/provisioning"
    templates = {example / name for name in (
        "base.md", "developer.md", "AGENTS.md", "SKILL.md", "first-turn.md",
        "agent.json", "deployment.json", "mqttmcp.conf",
    )}
    check_listings(example.parent / "docs/greenhouse.md", example, templates, validator, args.refresh)
    deployment = (example / "deployment.json").read_text()
    if deployment.strip() not in (docs / "user-guide.md").read_text():
        raise SystemExit("Review the reference deployment in the User Guide")
    for book in ("operator", "system"):
        if "greenhouse" in (docs / f"{book}-guide.md").read_text().lower():
            raise SystemExit(f"Use application-neutral examples in the {book} guide")


if __name__ == "__main__":
    main()
