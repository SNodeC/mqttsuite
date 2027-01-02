import json
import math
import subprocess as sp
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

from paths import BUILD, INPUTS, RECORDING, read_json

S = RECORDING / "media/stills"
P = BUILD / "plates"
E = RECORDING / "evidence"
F = RECORDING / "media/fonts"
bg = "#f5f5ee"
ink = "#143c33"
minor = "#456758"
amber = "#ac762d"
sage = "#dceae0"
edge = "#b6cabb"
paper = "#fcfdf7"
dark = "#152825"


def ft(size, style="r"):
    return ImageFont.truetype(
        str(
            F
            / {
                "r": "Inter-Regular.otf",
                "b": "Inter-SemiBold.otf",
                "h": "Inter-Bold.otf",
                "m": "Hack-Regular.ttf",
            }[style]
        ),
        size,
    )


def write(im, x, y, s, size=34, style="r", color=ink, anchor="lt"):
    ImageDraw.Draw(im).text((x, y), str(s), font=ft(size, style), fill=color, anchor=anchor)


def para(im, x, y, s, width, size=34, style="r", color=ink, leading=1.38):
    fo = ft(size, style)
    for paragraph in s.split("\n"):
        line = ""
        for word in paragraph.split():
            test = (line + " " + word).strip()
            if line and fo.getlength(test) > width:
                write(im, x, y, line, size, style, color)
                y += round(size * leading)
                line = word
            else:
                line = test
        if line:
            write(im, x, y, line, size, style, color)
        y += round(size * leading)
    return y


def frame(title=None):
    im = Image.new("RGB", (1920, 1080), bg)
    if title:
        write(im, 76, 64, title, 64, "h")
    return im


def card(im, b, fill=paper):
    ImageDraw.Draw(im).rounded_rectangle(b, 24, fill=fill, outline=edge, width=2)


def insert(im, p, b, crop=None, cover=False):
    a = Image.open(p).convert("RGB") if isinstance(p, (Path, str)) else p
    if crop:
        a = a.crop(crop)
    x, y, X, Y = b
    if cover:
        a = ImageOps.fit(a, (X - x, Y - y), method=Image.Resampling.LANCZOS)
    else:
        a = ImageOps.contain(a, (X - x, Y - y), method=Image.Resampling.LANCZOS)
    im.paste(a, (round((X + x - a.width) / 2), round((Y + y - a.height) / 2)))


def save(im, key):
    im.save(P / (key + ".png"), compress_level=3)


def plot(k):
    return S / (k + "-plot.jpg")


def row(im, x, y, label, value, unit="", wide=680):
    write(im, x, y, label, 32, "r", minor)
    write(im, x + wide, y, str(value) + unit, 42, "b", ink, "rt")
    ImageDraw.Draw(im).line((x, y + 64, x + wide, y + 64), fill=edge, width=2)


def plant(key, k, items, title=None, source=""):
    im = frame(title)
    insert(im, plot(k), (35, 155, 1080, 1000), crop=(8, 62, 860, 562))
    y = 300 if len(items) <= 3 else 225
    if source:
        write(im, 1135, y - 80, source, 26, "m", minor)
    for label, v, unit in items:
        row(im, 1135, y, label, v, unit, 690)
        y += 115
    save(im, key)


def sourcepage(key, filename, selection, k):
    im = frame(filename)
    insert(im, plot(k), (48, 172, 927, 1002), crop=(58, 72, 820, 563))
    card(im, (962, 178, 1843, 970))
    y = 248
    for s in selection:
        y = para(im, 1018, y, s, 770, 36) + 40
    save(im, key)


def node(im, b, title, note=""):
    card(im, b, sage)
    x, y, X, Y = b
    write(im, (X + x) / 2, (y + Y) / 2 - (18 if note else 0), title, 38, "b", ink, "mm")
    if note:
        write(im, (X + x) / 2, (y + Y) / 2 + 34, note, 25, "r", minor, "mm")


def arrow(im, start, end, color=minor):
    d = ImageDraw.Draw(im)
    x, y = start
    X, Y = end
    l = math.hypot(X - x, Y - y)
    a, b = (X - x) / l, (Y - y) / l
    d.line([start, end], fill=color, width=5)
    d.polygon(
        [
            (X, Y),
            (X - 20 * a - 9 * b, Y - 20 * b + 9 * a),
            (X - 20 * a + 9 * b, Y - 20 * b - 9 * a),
        ],
        fill=color,
    )


def architecture():
    ns = {"s": "http://www.w3.org/2000/svg"}
    ET.register_namespace("", ns["s"])
    presets = [
        (
            "route-mqtt",
            {"greenhouse", "broker", "mqttcli", "gateway"},
            ["measurement-ws", "independent-reader", "observation"],
        ),
        (
            "route-turn",
            {"greenhouse", "broker", "mqttcli", "gateway", "codex-bridge", "app-server", "model"},
            [
                "measurement-ws",
                "observation",
                "gateway-turn",
                "bridge-turn",
                "model-request",
                "model-response",
                "independent-reader",
            ],
        ),
        (
            "route-bridge",
            {
                "greenhouse",
                "broker",
                "mqttcli",
                "gateway",
                "codex-bridge",
                "app-server",
                "model",
                "codexui",
            },
            [
                "observation",
                "gateway-turn",
                "bridge-turn",
                "operator-monitor",
                "model-request",
                "model-response",
                "independent-reader",
            ],
        ),
        (
            "route-return",
            {
                "greenhouse",
                "broker",
                "mqttcli",
                "gateway",
                "codex-bridge",
                "app-server",
                "model",
                "codexui",
            },
            [
                "measurement-ws",
                "observation",
                "gateway-turn",
                "bridge-turn",
                "operator-monitor",
                "model-request",
                "model-response",
                "tool-call",
                "tool-result",
                "publish",
                "actuator-command",
                "independent-reader",
            ],
        ),
    ]
    titles = [
        "greenhouse/sensor/daylight",
        "An observation starts a turn",
        "The shared conversation",
        "The tool call and its result",
    ]
    labels = [
        ["MQTT / WS", "MQTT"],
        ["MQTT / WS", "MQTT", "stdio", "stdio · inference", "Model request", "Model response"],
        ["MQTT", "Unix socket", "stdio", "stdio · inference", "Model request", "Model response"],
        None,
    ]
    motions = {}
    for i, (key, cards, ids) in enumerate(presets):
        root = ET.parse(INPUTS / "architecture.svg").getroot()
        for child in list(root):
            if child.tag.split("}")[-1] in ("text", "path"):
                root.remove(child)
        for group in root.findall("s:g", ns):
            for el in list(group):
                tag = el.tag.split("}")[-1]
                name = el.get("id", "")
                if (
                    tag == "line"
                    and name not in ids
                    or tag == "g"
                    and name.removeprefix("card-") not in cards
                    or tag == "text"
                    and (
                        el.text == "Flow reading"
                        or labels[i] is not None
                        and el.text not in labels[i]
                    )
                ):
                    group.remove(el)
        if (E / "store-ready-before-agent.json").exists():
            tag = lambda n: "{" + ns["s"] + "}" + n
            branch = ET.SubElement(root, tag("g"))
            ET.SubElement(
                branch,
                tag("line"),
                {
                    "id": "archive-delivery",
                    "class": "edge observer",
                    "x1": "538",
                    "y1": "692",
                    "x2": "270",
                    "y2": "831",
                },
            )
            ET.SubElement(
                branch,
                tag("line"),
                {
                    "id": "archive-write",
                    "class": "edge observer",
                    "x1": "194",
                    "y1": "954",
                    "x2": "194",
                    "y2": "994",
                },
            )
            route = ET.SubElement(
                branch,
                tag("text"),
                {
                    "transform": "translate(342 766) rotate(-27.4)",
                    "class": "observer-label",
                    "font-size": "21",
                },
            )
            route.text = "MQTT"
            for y, h, heading, detail in [
                (839, 109, "MQTTStore", "Persistent subscriber"),
                (1001, 61, "MariaDB", None),
            ]:
                ET.SubElement(
                    branch,
                    tag("rect"),
                    {
                        "x": "64",
                        "y": str(y),
                        "width": "260",
                        "height": str(h),
                        "rx": "16",
                        "class": "card",
                    },
                )
                caption = ET.SubElement(
                    branch,
                    tag("text"),
                    {
                        "x": "194",
                        "y": str(y + (47 if detail else 40)),
                        "text-anchor": "middle",
                        "class": "node",
                    },
                )
                caption.text = heading
                if detail:
                    label = ET.SubElement(
                        branch,
                        tag("text"),
                        {"x": "194", "y": str(y + 83), "text-anchor": "middle", "class": "detail"},
                    )
                    label.text = detail
        title = ET.SubElement(
            root,
            "{" + ns["s"] + "}text",
            {"x": "76", "y": "115", "style": "font-size:58px;font-weight:700;"},
        )
        title.text = titles[i]
        f = P / (key + ".svg")
        ET.ElementTree(root).write(f, encoding="utf-8")
        sp.run(
            ["inkscape", str(f), "--export-filename=" + str(P / (key + ".png"))],
            check=True,
            stdout=sp.DEVNULL,
            stderr=sp.DEVNULL,
        )
        moves = [
            ["measurement-ws", "observation", "independent-reader"],
            ["gateway-turn", "bridge-turn", "model-request", "model-response"],
            ["operator-monitor", "bridge-turn", "model-request", "model-response"],
            ["tool-call", "publish", "actuator-command", "independent-reader", "tool-result"],
        ][i]
        if i == 0:
            moves = [
                "measurement-ws",
                "independent-reader",
                "archive-delivery",
                "archive-write",
                "observation",
            ]
        elif i == 3:
            moves += ["archive-delivery", "archive-write"]
        motions[key] = [
            [
                float(root.find(".//s:line[@id='" + name + "']", ns).get(a))
                for a in ("x1", "y1", "x2", "y2")
            ]
            for name in moves
        ]
    mqtt_svg = (P / "route-mqtt.svg").read_bytes()
    for name in ("route-existing", "route-mqtt", "archive-path"):
        svg = ET.ElementTree(ET.fromstring(mqtt_svg))
        for group in svg.getroot().findall("s:g", ns):
            group.set("transform", "translate(107 -511) scale(1.43)")
            if name in ("route-existing", "archive-path"):
                for el in list(group):
                    if el.get("id") in ("card-gateway", "observation") or el.get("x") == "806":
                        group.remove(el)
        if name == "archive-path":
            svg.getroot().findall("s:text", ns)[-1].text = "The persistent record"
        f = P / (name + ".svg")
        svg.write(f, encoding="utf-8")
        sp.run(
            ["inkscape", str(f), "--export-filename=" + str(P / (name + ".png"))],
            check=True,
            capture_output=True,
        )
    motions["route-mqtt"] = [
        [x * 1.43 + (107 if i % 2 == 0 else -511) for i, x in enumerate(line)]
        for line in motions["route-mqtt"]
    ]
    motions["route-existing"] = []
    motions["archive-path"] = motions["route-mqtt"][2:4]
    snapshot = json.loads((E / "sunset.json").read_text())
    target = "greenhouse/light/east/set"
    command = next(m for m in snapshot["messages"] if m["topic"] == target)
    assert command["raw_hex"] == "30"
    owner = ET.parse(P / "route-return.svg")
    for el in owner.getroot().findall(".//s:line", ns):
        if el.get("id") in ("tool-call", "publish", "actuator-command"):
            el.set("style", "stroke:#af7627;stroke-width:7;")
    heading = owner.getroot().findall("s:text", ns)[-1]
    heading.text = "Who commands the east lamps?"
    caption = ET.SubElement(
        owner.getroot(),
        "{" + ns["s"] + "}text",
        {"x": "76", "y": "195", "style": "font-family:Hack,monospace;font-size:33px;"},
    )
    caption.text = f"{target}    {command['payload']}%"
    f = P / "route-owner.svg"
    owner.write(f, encoding="utf-8")
    sp.run(
        ["inkscape", str(f), "--export-filename=" + str(P / "route-owner.png")],
        check=True,
        capture_output=True,
    )
    motions["route-owner"] = motions["route-return"][:3]
    return motions


def make():
    P.mkdir(exist_ok=True, parents=True)
    records = {
        k: json.loads((E / (k + ".json")).read_text())
        for k in ["dark", "sunset", "afternoon", "winter", "why", "republish", "wet30", "wet25"]
    }

    def vals(key):
        return {p["topic"]: p["payload"] for p in records[key]["messages"]}

    for k in ["dark", "sunset", "afternoon", "winter"]:
        v = vals(k)
        if k in ["dark", "sunset"]:
            items = [
                ("East grow lights", v["greenhouse/light/east/set"], "%"),
                ("West grow lights", v["greenhouse/light/west/set"], "%"),
            ]
        elif k == "afternoon":
            items = [
                ("East shade", v["greenhouse/shade/east/set"], "%"),
                ("West shade", v["greenhouse/shade/west/set"], "%"),
            ]
        else:
            items = [
                ("Roof vent", v["greenhouse/vent/roof/set"], "%"),
                ("Infrared heater", v["greenhouse/heating/infrared/set"], "%"),
            ]
        plant(
            k + "-result",
            k + "-after",
            items,
            {
                "sunset": "Sunset",
                "dark": "Dark day",
                "afternoon": "Afternoon",
                "winter": "Freezing winter",
            }[k],
            "Recorded requests",
        )
    for key, k in [("meters", "dark-selected"), ("night-meters", "sunset-after")]:
        im = frame()
        insert(im, plot(k), (32, 76, 1214, 1010), crop=(25, 60, 855, 558))
        write(im, 1260, 192, "Light meters", 52, "h")
        insert(im, S / (k + "-inputs.jpg"), (1256, 310, 1860, 610), crop=(0, 300, 365, 442))
        if key == "night-meters":
            insert(im, S / (k + "-inputs.jpg"), (1256, 667, 1860, 808), crop=(0, 520, 365, 594))
        save(im, key)
    for k in ["dark-selected", "afternoon-before", "winter-before"]:
        im = frame()
        insert(im, S / (k + "-console.jpg"), (0, 0, 1920, 1080), crop=(20, 15, 1375, 878))
        save(im, k + "-view")
    im = frame("greenhouse/sensor/daylight")
    insert(im, S / "sunset-before-inputs.jpg", (55, 208, 875, 980), crop=(0, 300, 365, 593))
    card(im, (920, 260, 1840, 840))
    write(im, 974, 330, "External publisher", 52, "h")
    write(im, 975, 427, "MQTTCLI", 34, "m", minor)
    row(im, 976, 555, "Daylight payload", records["sunset"]["messages"][0]["payload"], "", 793)
    save(im, "sunset-client")
    m = architecture()
    im = frame("Inference providers")
    node(im, (80, 460, 547, 610), "Codex app-server", "agent harness")
    for y, name, detail in [
        (218, "OpenAI", "GPT-6.1 Terra · recorded"),
        (526, "Local endpoint", "compatible Qwen model"),
        (834, "Claude", "Anthropic Messages API"),
    ]:
        if y == 834:
            arrow(im, (547, 550), (784, 813))
            node(im, (790, 756, 1265, 884), "AISuite adapter", "Responses ↔ Messages")
            arrow(im, (1267, 818), (1390, 818))
        else:
            arrow(im, (547, 524), (1380, y))
        node(im, (1392, y - 80, 1840, y + 80), name, detail)
    save(im, "providers")
    agents = (RECORDING / "private/env/instructions/AGENTS.md").read_text()
    skill = (RECORDING / "private/env/instructions/SKILL.md").read_text()
    sourcepage(
        "agents",
        "AGENTS.md",
        [agents.split(". ")[0] + ".", agents.split(". ")[1] + ".", agents.split(". ")[2] + "."],
        "dark-selected",
    )
    sourcepage(
        "day-rule",
        "SKILL.md",
        [
            s + "."
            for s in [
                skill.split("At 100% cloud")[1].split(". ")[0].join(["At 100% cloud", ""]),
                "Never infer night from zero irradiance",
            ]
        ],
        "dark-after",
    )
    sourcepage(
        "night-rule",
        "SKILL.md",
        [skill.split("- At night")[1].split(". During")[0].join(["At night", ""]) + "."],
        "sunset-after",
    )
    sourcepage(
        "base",
        "base.md",
        [
            (RECORDING / "private/env/instructions/base.md").read_text().split(". ")[0] + ".",
            (RECORDING / "private/env/instructions/base.md").read_text().split(". ")[2] + ".",
        ],
        "dark-selected",
    )
    sourcepage(
        "pot",
        "SKILL.md",
        [
            skill.split("- Only a fresh soil")[1]
            .split(". An unchanged")[0]
            .join(["Only a fresh soil", ""])
            + ".",
            "Without a soil field, never issue a water command.",
        ],
        "sunset-after",
    )
    im = frame("first-turn.md")
    para(im, 80, 205, "Start with all eight sensor values unknown.", 1670, 54, "r")
    para(im, 80, 306, "Publish nothing now. Reply only Ready.", 1670, 48, "r")
    insert(im, S / "ready-desktop.jpg", (86, 460, 1834, 917), crop=(1405, 171, 2530, 371))
    save(im, "startup")
    profile = read_json(E / "verification.json")["profiles"]["env"]
    inputs = profile["commissions"]
    for key, title, topics in [
        ("inputs", "agent.json", [s["filter"] for s in inputs]),
        ("allow", "deployment.json", profile["destinations"]),
    ]:
        im = frame(title)
        write(
            im,
            86,
            188,
            "Observation filters" if key == "inputs" else "mqttmcp.mcp.allow-publish",
            34,
            "m",
            minor,
        )
        for i, v in enumerate(topics):
            write(im, 100, 293 + i * 73, v, 39, "m", ink if i in (0, 5, 6, 8) else minor)
        save(im, key)
    dev = profile["config"]["developer_instructions"].split("\n\n")[0]
    sourcepage("typed-rule", "developer.md", [dev], "sunset-after")
    im = frame("Before the first reading")
    insert(im, S / "startup-record.jpg", (70, 185, 1850, 1010), crop=(0, 0, 1400, 612))
    save(im, "ready-status")
    for key, top in [("why", 314), ("republish", 363)]:
        im = frame("CodexUI")
        insert(
            im, S / (key + "-reply-desktop.jpg"), (75, 200, 1845, 699), crop=(1409, top, 2530, 548)
        )
        insert(
            im,
            S / (key + "-reply-desktop.jpg"),
            (75, 737, 1845, 1020),
            crop=(1386, 1222, 2557, 1428),
        )
        save(im, key + "-detail")
    im = frame("Two fresh conversations")
    for i, (v, tag) in enumerate([("30%", "wet30"), ("25%", "wet25")]):
        x = 77 + 906 * i
        card(im, (x, 225, x + 858, 933))
        write(im, x + 48, 290, "Soil threshold", 35, "r", minor)
        write(im, x + 48, 354, v, 90, "h")
        write(im, x + 48, 552, "Private broker  ·  MQTTCLI", 34, "b")
        write(im, x + 48, 629, "GPT-6.1 Terra  ·  Low", 35, "r")
        write(im, x + 48, 746, "Opening reply", 29, "r", minor)
        write(im, x + 48, 805, "Ready.", 46, "b")
    save(im, "pair")
    im = frame("SKILL.md")
    insert(im, S / "diff-record.jpg", (72, 215, 1848, 926), crop=(0, 0, 1550, 447))
    save(im, "diff")
    im = frame("greenhouse/measurements")
    report = vals("wet30")["greenhouse/measurements"]
    for i, (k, v) in enumerate(report.items()):
        x = 83 + 902 * (i // 4)
        y = 250 + (i % 4) * 156
        row(im, x, y, k, v, "", 802)
    save(im, "same-report")
    im = frame("The test pot")
    insert(im, plot("sunset-after"), (38, 180, 1028, 962), crop=(282, 310, 655, 555))
    node(im, (1080, 252, 1825, 415), "Water request", "greenhouse/water/pot/set")
    node(im, (1080, 689, 1825, 852), "Delivered volume", "Requires an independent measurement")
    save(im, "flow")
    im = frame("Four recorded turns")
    write(im, 741, 238, "First command", 37, "b")
    write(im, 1322, 238, "Turn complete", 37, "b")
    for i, (k, v) in enumerate(json.loads((E / "verification.json").read_text())["timing"].items()):
        y = 365 + i * 133
        write(
            im,
            90,
            y,
            {
                "dark": "Dark day",
                "sunset": "Sunset",
                "afternoon": "Afternoon",
                "winter": "Freezing winter",
            }[k],
            42,
            "b",
        )
        for j, n in enumerate(v):
            write(im, 751 + 582 * j, y, f"{n:.1f} s", 46, "m")
    write(im, 89, 956, "Start: broker receives the observation", 31, "r", minor)
    save(im, "timing")
    (P / "motion.json").write_text(json.dumps(m))


def hero(source, title=0):
    im = frame()
    pic = Image.open(source).convert("RGB")
    pic = pic.crop((0, 160, 1385, 1240))
    x, y = 0, (1080 - pic.height) // 2
    im.paste(pic, (x, y))
    # Feather only the open glasshouse background into the adjacent title field.
    strip = im.crop((1296, 0, 1385, 1080))
    mask = Image.fromarray(np.tile(np.linspace(0, 255, 89, dtype="uint8"), (1080, 1)))
    strip.paste(Image.new("RGB", strip.size, bg), (0, 0), mask)
    im.paste(strip, (1296, 0))
    if title:
        layer = im.copy()
        write(layer, 1646, 542, "MQTTMCP", 76, "h", ink, "mm")
        im = Image.blend(im, layer, min(1, title))
    return im


def archive_plates():
    im = frame("Database insert time")
    insert(im, S / "archive-result.jpg", (45, 185, 1875, 990), crop=(0, 382, 1560, 840))
    save(im, "archive-rows")
    stored = (E / "scene-session.log").read_text().split("payload_text: ")[-1].split("\n")[0]
    excerpt = "Daylight determines night independently of measured sunlight. Requested both grow-light groups 0% at night."
    if excerpt not in stored:
        raise ValueError("Select the actual stored sunset sentence")
    im = frame("The sunset assessment")
    insert(im, S / "archive-assessment.jpg", (75, 185, 972, 935), crop=(0, 250, 1560, 1050))
    write(im, 1012, 263, "greenhouse/assessment", 37, "m", minor)
    para(im, 1012, 365, "“" + excerpt + "”", 810, 49, "r", ink, 1.42)
    save(im, "archive-sentence")


def sunset_layout(width, centre):
    im = frame()
    still = Image.open(S / "sunset-after-plot.jpg").convert("RGB")
    still = still.crop((38, 66, 802, 577))
    w, h = still.size
    still = still.resize((width, round(width * h / w)), Image.Resampling.LANCZOS)
    px = round(centre - width / 2)
    py = round((1080 - still.height) / 2)
    # Feather the clean rectangular crop uniformly on all four sides.
    y, x = np.mgrid[: still.height, : still.width]
    alpha = np.minimum.reduce(
        [
            np.clip(x / 22, 0, 1),
            np.clip((width - 1 - x) / 24, 0, 1),
            np.clip(y / 22, 0, 1),
            np.clip((still.height - 1 - y) / 24, 0, 1),
        ]
    )
    im.paste(still, (px, py), Image.fromarray((alpha * 255).astype("uint8")))
    return im


def one_more_client():
    svg = ET.parse(P / "route-return.svg")
    root = svg.getroot()
    ns = {"s": "http://www.w3.org/2000/svg"}
    root.findall("s:text", ns)[-1].text = "One more client"
    store = root.find(".//s:rect[@y='839']", ns)
    agent = root.find(".//s:g[@id='card-gateway']/s:rect", ns)
    for name, focus in [("store", store), ("agent", agent)]:
        focus.set("style", "stroke:#af7627;stroke-width:6;fill:#f4ead2")
        f = P / ("one-more-" + name + ".svg")
        svg.write(f, encoding="utf-8")
        sp.run(
            ["inkscape", str(f), "--export-filename=" + str(f.with_suffix(".png"))],
            check=True,
            capture_output=True,
        )
        del focus.attrib["style"]


def closing_plates():
    one_more_client()
    im = sunset_layout(1610, 960)
    save(im, "sunset-wide")
    im = sunset_layout(1360, 687)
    save(im, "sunset-memory")
    write(im, 1646, 542, "MQTTMCP", 76, "h", ink, "mm")
    save(im, "end-title")
    im = frame("The test pot")
    insert(im, plot("winter-after"), (83, 165, 1837, 1010), crop=(300, 336, 615, 558))
    save(im, "pot-close")
