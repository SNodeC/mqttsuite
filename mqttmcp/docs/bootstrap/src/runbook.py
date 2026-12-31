"""A4 pages for the same recipes as the browser and the shell bundles."""

import io

import cairo
from pypdf import PdfReader, PdfWriter
from pypdf.annotations import Link
from pypdf.generic import DictionaryObject, NameObject, NumberObject, TextStringObject

PAGE_W, PAGE_H = 595.276, 841.89
margin = 29
span = PAGE_W - 2 * margin
navy = "#102e43"
teal = "#006958"
muted = "#465f73"
blue = "#20589f"
pale = "#f1f5f8"
mint = "#e5f4ed"
amber = "#97480c"
sand = "#fff2df"
white = "#ffffff"
rule = "#cedde6"


def color(hex):
    ctx.set_source_rgb(*[int(hex[i : i + 2], 16) / 255 for i in [1, 3, 5]])


def box(x, y, w, h, tint):
    ctx.rectangle(x, y, w, h)
    color(tint)
    ctx.fill()


def font(size, bold=False, mono=False):
    ctx.select_font_face(
        "DejaVu Sans Mono" if mono else "Inter",
        cairo.FONT_SLANT_NORMAL,
        cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL,
    )
    ctx.set_font_size(size)


def width(t):
    return ctx.text_extents(t).x_advance


def line(x, y, v, size=10, tint=navy, bold=False, mono=False, align=False, cap=span, role="P"):
    font(size, bold, mono)
    if width(v) > cap:
        size *= cap / width(v)
        font(size, bold, mono)
    assert size >= 8.05, (size, v)
    color(tint)
    ctx.move_to(x - width(v) if align else x, y)
    tag = "Code" if mono else role
    ctx.tag_begin(tag, "")
    ctx.show_text(v)
    ctx.tag_end(tag)


def wrap(v, maxwidth, size):
    font(size)
    lines = [""]
    for word in v.split():
        trial = (lines[-1] + " " + word).strip()
        if width(trial) > maxwidth:
            lines.append(word)
        else:
            lines[-1] = trial
    return lines


def titlebar(left, right, title):
    box(margin, 23, span, 1.8, teal)
    line(margin, 39, left, 8.6, teal, True, cap=370)
    line(PAGE_W - margin, 39, right, 8.5, muted, True, align=True, cap=150)
    line(margin, 65, title, 19.5, navy, True, role="H1" if title == "MQTTMCP bootstrap" else "H2")


def footer(key, total, pg):
    box(margin, 804, span, 0.7, rule)
    line(margin, 822, "MQTTMCP     /     " + key + "     •     " + total, 8.6, muted, True)
    line(PAGE_W - margin, 822, "Index     /     " + str(pg).zfill(3), 8.6, teal, True, align=True)


def pagebody(r, blocks, sz):
    y = 80
    for kind, h, v in blocks:
        if kind == "heading":
            line(margin, y + 12, h, 11.3, teal, True, role="H3")
            y += 21
        elif kind == "fig":
            line(margin, y + 10, "1   Launch diagram", 10.7, teal, True, role="H3")
            y += 16
            fig = cairo.ImageSurface.create_from_png(str(r["fig"]))
            scale = span / fig.get_width()
            ctx.save()
            ctx.translate(margin, y)
            ctx.scale(scale, scale)
            ctx.set_source_surface(fig, 0, 0)
            ctx.tag_begin("Figure", "")
            ctx.paint()
            ctx.tag_end("Figure")
            ctx.restore()
            y += scale * fig.get_height() + 5
        elif kind in ("p", "intro"):
            if kind == "intro":
                line(margin, y + 10, h, 10.7, teal, True, role="H3")
                y += 15
            for q in wrap(h if kind == "p" else v, span, 10.1):
                line(margin, y + 10, q, 10.1, muted if kind == "p" else navy)
                y += 13.35
            y += 7.5
        elif kind in ("warn", "note"):
            lines = wrap(v, span - 20, 10)
            col = amber if kind == "warn" else teal
            box(margin, y, span, 28 + 13.5 * len(lines), sand if kind == "warn" else mint)
            line(margin + 10, y + 15, h, 10.4, col, True, role="H3")
            y += 20
            for q in lines:
                line(margin + 10, y + 11, q, 10, navy)
                y += 13.5
            y += 18
        else:
            rows = v.splitlines()
            line(margin, y + 11, h, 10.65, teal, True, cap=span - 58, role="H3")
            line(PAGE_W - margin, y + 11, kind.upper(), 8.4, muted, True, align=True)
            y += 17
            gap = sz * 1.27
            box(margin, y, span, len(rows) * gap + 13, pale)
            box(margin, y, 1.6, len(rows) * gap + 13, blue)
            y += 6
            for row in rows:
                line(margin + 8, y + sz, row, sz, navy, False, True, cap=span - 16)
                y += gap
            y += 18
    return y


def paper(sections, output, distribution, ref):
    global ctx
    pages = []
    chapters = {}
    for recipe in sections:
        config = recipe["c"]
        recipe["page"] = len(pages) + 1
        chapters.setdefault(config["number"].removeprefix("0"), []).append(recipe)
        for part, (title, blocks) in enumerate(recipe["groups"], 1):
            pages.append((recipe, part, title, blocks))

    data = io.BytesIO()
    surface = cairo.PDFSurface(data, PAGE_W, PAGE_H)
    ctx = cairo.Context(surface)
    ctx.tag_begin("Document", "")
    titlebar("SNODE.C     /     BOOTSTRAP GUIDE", "11 TOPOLOGIES     /     19 SETUPS", "MQTTMCP bootstrap")
    line(
        margin,
        91,
        "Try the unit converter in 9.1. The AI-Driven MQTT Greenhouse uses the same topology.",
        10.8,
        muted,
    )
    line(
        margin,
        108,
        "To try another arrangement, find who starts the programs and choose Agent or Tools.",
        10.4,
        muted,
    )
    links = []
    ctx.tag_begin("Table", "")
    top = 124
    for index, (number, group) in enumerate(chapters.items()):
        y = top + index * 39
        if index == 0:
            box(margin, y, span, 25, navy)
            ctx.tag_begin("TR", "")
            for x, text in [(8, "STARTUP TOPOLOGY"), (309, "MCP"), (378, "AGENT"), (467, "TOOLS")]:
                line(margin + x, y + 17, text, 9.3, white, True, role="TH")
            ctx.tag_end("TR")
        y += 25
        if index % 2 == 0:
            box(margin, y, span, 39, pale)
        first = group[0]
        if number == "Ref":
            ctx.tag_end("Table")
        else:
            ctx.tag_begin("TR", "")
        if number == "Ref":
            line(
                margin + 9,
                y + 24,
                "Reference    /    Instructions, transport, credentials and recovery",
                10.3,
                navy,
                True,
            )
            line(PAGE_W - margin - 10, y + 24, str(first["page"] + 1), 10.4, blue, True, align=True)
            links.append((0, (margin, PAGE_H - y - 39, PAGE_W - margin, PAGE_H - y), first["page"]))
        else:
            ctx.tag_begin("TD", "")
            line(margin + 9, y + 24, number, 11.4, teal, True)
            for n, text in enumerate(wrap(first["c"]["title"], 253, 10)):
                line(
                    margin + 36,
                    y + (23 if len(wrap(first["c"]["title"], 253, 10)) == 1 else 16) + 13 * n,
                    text,
                    10,
                    navy,
                )
            ctx.tag_end("TD")
            line(margin + 309, y + 24, "HTTP(S)" if first["c"]["http"] else "stdio", 9.4, muted, role="TD")
            for j in range(2):
                x = margin + 378 + j * 89
                match = next((r for r in group if r["c"]["agent"] == (j == 0)), None)
                if match:
                    line(x, y + 24, match["c"]["id"].removeprefix("0") + "   /   " + str(match["page"] + 1), 10.1, blue, True, role="TD")
                    links.append((0, (x - 6, PAGE_H - y - 37, x + 68, PAGE_H - y - 2), match["page"]))
                else:
                    line(x, y + 24, "—", 10, muted, role="TD")
            ctx.tag_end("TR")
    line(margin, 640, "Reference application   /   mqttmcp/examples/greenhouse", 11, teal, True)
    line(margin, 664, "Transport examples", 12, teal, True)
    options = [r for r in sections if r["c"]["id"] != r["c"]["key"]]
    for i, recipe in enumerate(options):
        x = margin + (i % 4) * 134
        y = 683 + 17 * (i // 4)
        line(x, y, recipe["c"]["key"].removeprefix("0") + "   /   " + str(recipe["page"] + 1), 9, blue, True)
        links.append((0, (x, PAGE_H - y - 4, x + 126, PAGE_H - y + 12), recipe["page"]))
    for i, text in enumerate(
        [
            "The number after the slash is the page. Select Index in any footer to return here.",
            "In .1 the agent handles observations. In .2 you request a tool call in CodexUI.",
            "In chapters 9 to 11 MQTTMCP needs its agent to start the bridge.",
            f"Get MQTTMCP-bootstrap.zip for this edition · {ref}",
            "Setup signs in to an isolated Codex profile and sends one real model turn.",
        ]
    ):
        line(margin, 738 + 14 * i, text, 9.5, muted)
    footer("Contents", "Startup order and command lines", 1)
    ctx.show_page()

    for pg, (recipe, part, title, blocks) in enumerate(pages, 1):
        config = recipe["c"]
        label = config["key"].removeprefix("0")
        size = 9.6
        # Measure off-page so clipped trial text never enters the reading order.
        paper_context = ctx
        ctx = cairo.Context(cairo.RecordingSurface(cairo.CONTENT_COLOR_ALPHA, None))
        height = pagebody(recipe, blocks, size)
        while height > 795 and size > 8.3:
            size -= 0.15
            height = pagebody(recipe, blocks, size)
        ctx = paper_context
        assert height <= 795, (config["key"], title, height)
        titlebar(
            "MQTTMCP    /    " + label + "    •    " + (recipe["variant"] or recipe["role"]).upper(),
            f"PART {part} OF " + str(len(recipe["groups"])),
            title,
        )
        pagebody(recipe, blocks, size)
        footer(label, recipe["role"], pg + 1)
        links.append((pg, (447, 8, 569, 39), 0))
        if pg == len(pages):
            ctx.tag_end("Document")
        ctx.show_page()
    surface.finish()

    doc = PdfWriter(clone_from=PdfReader(data))
    doc.pdf_header = "%PDF-1.7"
    doc.root_object[NameObject("/Lang")] = TextStringObject("en")
    structure = doc.root_object["/StructTreeRoot"]
    document = structure["/K"][0].get_object()
    numbers = structure["/ParentTree"]["/Nums"]
    parents = dict(zip(numbers[::2], numbers[1::2], strict=True))
    figures = [node.get_object() for node in document["/K"] if node.get_object()["/S"] == "/Figure"]
    for figure, recipe in zip(figures, sections[:-1], strict=True):
        figure[NameObject("/Alt")] = TextStringObject(recipe["description"])

        # Cairo marks text, but leaves raster paint outside its Figure node.
        page = doc.pages[recipe["page"]]
        entries = parents[page["/StructParents"]].get_object()
        identifier = NumberObject(len(entries))
        entries.append(figure.indirect_reference)
        figure[NameObject("/Pg")] = page.indirect_reference
        figure[NameObject("/K")] = identifier

        content = page.get_contents()
        operations = content.operations
        image, = (i for i, (_, op) in enumerate(operations) if op == b"Do")
        properties = DictionaryObject({NameObject("/MCID"): identifier})
        operations.insert(image, ([NameObject("/Figure"), properties], b"BDC"))
        operations.insert(image + 2, ([], b"EMC"))
        content.operations = operations
        page.replace_contents(content)
    doc.metadata = None
    doc.add_metadata({"/Title": "MQTTMCP bootstrap | Startup scripts and command lines", "/Author": "SNode.C"})
    doc.page_mode = "/UseOutlines"
    doc.add_outline_item("Contents", 0)
    for number, group in chapters.items():
        chapter = doc.add_outline_item(number + "   " + group[0]["c"]["title"], group[0]["page"])
        modes = {}
        for recipe in group:
            setup = recipe["c"]["id"].removeprefix("0")
            if setup not in modes:
                mode = recipe["mode"] if recipe["variant"] else recipe["role"]
                modes[setup] = doc.add_outline_item(setup + "   " + mode, recipe["page"], parent=chapter, is_open=False)
            target = modes[setup]
            if recipe["variant"]:
                target = doc.add_outline_item(recipe["variant"], recipe["page"], parent=target, is_open=False)
            for offset, (title, _) in enumerate(recipe["groups"]):
                doc.add_outline_item(title, recipe["page"] + offset, parent=target)
    doc.add_annotation(0, Link(rect=(margin, PAGE_H - 784, PAGE_W - margin, PAGE_H - 768),
                               url=distribution))
    for page, rect, to in links:
        doc.add_annotation(page, Link(rect=rect, target_page_index=to))
    with output.open("wb") as stream:
        doc.write(stream)
    print(len(doc.pages), "A4 pages")
