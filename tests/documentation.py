"""Verify what readers can navigate, copy and compare in the distributed editions."""

import json
import re
import shlex
import subprocess
import unittest
from pathlib import Path

from pypdf import PdfReader


root = Path(__file__).resolve().parents[1]
guides = root / "mqttmcp/docs"
handbook = root / "mqttmcp/examples/greenhouse/static/greenhouse/documentation.pdf"
study = guides / "comparative-study/MQTT-and-AI-Agent-Integration"


def extract(pdf):
    return subprocess.check_output(["pdftotext", "-layout", pdf, "-"], text=True)


class ReadingEditions(unittest.TestCase):
    def test_tagged_and_navigable(self):
        editions = [*root.glob("mqtt*/docs/*.pdf"), *guides.glob("*/*.pdf"), handbook]
        self.assertEqual(len(editions), 27)
        for pdf in editions:
            with self.subTest(pdf=pdf.relative_to(root)):
                book = PdfReader(pdf)
                self.assertIn("/StructTreeRoot", book.root_object)
                self.assertTrue(book.outline)
                self.assertTrue(book.pages[-1].extract_text().strip())
                self.assertNotIn("↪", extract(pdf))

    def test_launch_diagrams_have_accessible_descriptions(self):
        reader = PdfReader(guides / "bootstrap/MQTTMCP-bootstrap.pdf")
        tree = reader.root_object["/StructTreeRoot"]
        figures = 0
        numbers = tree["/ParentTree"]["/Nums"]
        parents = dict(zip(numbers[::2], numbers[1::2], strict=True))
        for page in reader.pages:
            tags = []
            for operands, operation in page.get_contents().operations:
                if operation == b"BDC":
                    tags.append(operands[1]["/MCID"])
                elif operation == b"EMC":
                    tags.pop()
                elif operation == b"Do":
                    with self.subTest(page=page.page_number + 1):
                        self.assertTrue(tags, "Image outside marked content")
                        node = parents[page["/StructParents"]].get_object()[tags[-1]].get_object()
                        self.assertEqual(node["/S"], "/Figure")
                        self.assertEqual(node["/Pg"].indirect_reference, page.indirect_reference)
                        self.assertEqual(node["/K"], tags[-1])
                        self.assertIn("codex", node["/Alt"].lower())
                        figures += 1
        self.assertEqual(figures, 31)

    def test_build_command_survives_copy(self):
        pdf = guides / "operator-guide.pdf"
        book = PdfReader(pdf)
        first = 'cmake -S . -B "$suite"'
        last = 'cmake --build "$suite"'

        def arguments(text):
            command = text[text.index(first):text.index(last)].strip()
            physical = command.splitlines()
            self.assertTrue(all(line.endswith("\\") for line in physical[:-1]), command)

            return shlex.split(command.replace("\\\n", ""))

        expected = arguments(pdf.with_suffix(".md").read_text())
        for text in [extract(pdf), "\n".join(page.extract_text() for page in book.pages[:8])]:
            self.assertEqual(arguments(text), expected)

    def test_study_distinguishes_the_two_experiments(self):
        deployment = json.loads((root / "mqttmcp/examples/greenhouse/provisioning/deployment.json").read_text())
        destinations = deployment["mqttmcp"]["mcp"]["allow-publish"]
        self.assertEqual(sum(name.endswith("/set") for name in destinations), 8)
        self.assertIn("greenhouse/assessment", destinations)
        for text in [study.with_name("README.md").read_text(), study.with_suffix(".md").read_text(),
                     study.with_suffix(".html").read_text(), extract(study.with_suffix(".pdf"))]:
            words = " ".join(text.lower().split())
            self.assertRegex(words, r"three[- ](output|publication)")
            self.assertRegex(words, r"eight commands and (one|an) assessment")
            self.assertNotRegex(words, r"five[- ]output")

    def test_printed_contents(self):
        reader = PdfReader(handbook)
        contents = extract(handbook).split("\f")[0]
        rows = re.findall(r"^\s*(\d+)\. (.*?)\s+(\d+)\s*$", contents, re.M)
        self.assertEqual([int(row[0]) for row in rows], list(range(1, 20)))
        for number, title, page in rows:
            with self.subTest(section=number):
                text = " ".join(reader.pages[int(page) - 1].extract_text().split())
                self.assertIn(f"{number}. {title}", text)


if __name__ == "__main__":
    unittest.main()
