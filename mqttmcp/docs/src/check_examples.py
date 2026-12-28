"""Keep the Operator’s Guide examples and option tables tied to the launcher inputs."""

import argparse
import json
import re
from pathlib import Path

from jsonschema import Draft202012Validator

docs = Path(__file__).resolve().parents[1]
bootstrap = docs.parent / "bootstrap"
schema = json.loads((bootstrap / "deployment.schema.json").read_text())
guide = docs / "operator-guide.md"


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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--refresh", action="store_true", help="Update embedded examples from bootstrap/")
    args = parser.parse_args()
    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(schema)
    text = guide.read_text()
    sources = set()

    def include(match):
        source = bootstrap / match["path"]
        if not source.resolve().is_relative_to(bootstrap.resolve()):
            raise ValueError(f"Expected a bootstrap source: {source}")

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
    required = set(bootstrap.glob("deployment*.json"))
    required.update(path for path in (bootstrap / "greenhouse").iterdir() if path.is_file())
    required.update((bootstrap / "scenarios/common/agent").glob("*.md"))
    required.update((bootstrap / "scenarios/09/agent").glob("*.json"))
    if required - sources:
        raise SystemExit(f"Missing deployment examples: {sorted(required - sources)}")

    check_tables(updated)
    for book, names in {
        "quickstart.md": ("deployment.json", "agent.json", "mqttbroker.conf", "mqttmcp.conf"),
        "user-guide.md": ("deployment.json",),
    }.items():
        manuscript = (docs / book).read_text()
        for name in names:
            if (bootstrap / "greenhouse" / name).read_text() not in manuscript:
                raise SystemExit(f"Review greenhouse/{name} in {book}")

    if updated != text:
        if not args.refresh:
            raise SystemExit("Stale deployment examples. Run mqttmcp/docs/src/check_examples.py --refresh with Python.")

        guide.write_text(updated)


if __name__ == "__main__":
    main()
