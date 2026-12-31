"""Print tagged A4 editions and derive the contents locators from actual PDF destinations."""

import io
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright
from pypdf import PdfReader, PdfWriter
from pypdf.generic import DictionaryObject, NameObject


def render(page):
    data = page.pdf(prefer_css_page_size=True, print_background=True, tagged=True, outline=True)
    reader = PdfReader(io.BytesIO(data))
    assert "/StructTreeRoot" in reader.root_object and reader.outline
    destinations = {key.lstrip("/"): reader.get_destination_page_number(value) + 1
                    for key, value in reader.named_destinations.items()}

    return reader, destinations


def publish(page, path):
    page.goto(path.resolve().as_uri())
    page.emulate_media(media="print")
    page.evaluate(r"""() => {
        for (const link of document.querySelectorAll('a[data-print]')) {
            link.href = link.dataset.print
        }
        for (const pre of document.querySelectorAll('pre')) {
            const lines = pre.innerText.split('\n')
            pre.classList.toggle('long', lines.some(line => line.length > 87))
            if (pre.matches('.json') && lines.some(line => line.startsWith('    "$defs":'))) {
                const index = document.createElement('p')
                index.id = 'schema-index'
                index.textContent = 'Definitions by starting line · '
                pre.before(index)
                for (let start = 0; start < lines.length; start += 36) {
                    const chunk = lines.slice(start, start + 36)
                    const section = document.createElement('section')
                    section.id = 'schema-' + (start + 1)
                    section.className = 'listing'
                    const label = document.createElement('h4')
                    label.textContent = 'Lines ' + (start + 1) + '–' + (start + chunk.length)
                    const back = document.createElement('a')
                    back.href = '#schema-index'
                    back.textContent = 'Definitions'
                    label.append(back)
                    const panel = pre.cloneNode(false)
                    const code = document.createElement('code')
                    code.textContent = chunk.join('\n')
                    panel.append(code)
                    section.append(label, panel)
                    pre.before(section)
                    chunk.forEach((line, offset) => {
                        const field = line.match(/^(?: {8}"(\w+)"| {4}"(properties)"| {16}"(session|mcp)"): \{$/)
                        if (field) {
                            const link = document.createElement('a')
                            link.href = '#' + section.id
                            link.textContent = (field[1] || field[2] || 'mqttmcp.' + field[3]) + ' ' + (start + offset + 1)
                            index.append(link, '  ')
                        }
                    })
                }
                pre.remove()
            }
        }
        const nav = document.querySelector('#TOC')
        if (nav) {
            document.querySelector('h2').before(nav)
        }
    }""")

    _, pages = render(page)
    page.evaluate("""pages => {
        for (const a of document.querySelectorAll('nav > ul > li > ul > li > a, #schema-index a')) {
            const id = decodeURIComponent(a.hash.slice(1))
            if (!pages[id]) {
                throw new Error('Missing PDF destination ' + id)
            }
            a.dataset.page = pages[id]
            const target = document.getElementById(id)
            if (target.hasAttribute('data-group')) {
                a.dataset.group = target.dataset.group
            }
        }
    }""", pages)
    reader, final = render(page)
    assert final == pages, f"Contents shifted in {path}"
    output = PdfWriter(clone_from=reader)
    output.pdf_header = "%PDF-1.7"
    roles = DictionaryObject({NameObject(tag): NameObject("/Span") for tag in ("/Em", "/Strong")})
    output.root_object["/StructTreeRoot"][NameObject("/RoleMap")] = roles
    output.metadata = {key: value for key, value in reader.metadata.items()
                       if key not in ("/CreationDate", "/ModDate")}
    output.write(path.with_suffix(".pdf"))
    print(path.name, len(reader.pages), "pages")


with sync_playwright() as playwright:
    browser = playwright.chromium.launch(channel="chrome")
    tab = browser.new_page()
    tab.route("https://**/*", lambda route: route.abort())
    for name in sys.argv[1:]:
        publish(tab, Path(name))
    browser.close()
