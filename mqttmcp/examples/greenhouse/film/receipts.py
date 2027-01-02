"""Make editorial crops of verbatim MQTTCLI records from the named, closed turn."""

import json
import re
from datetime import datetime

from art import E, Image, P, card, dark, frame, save, write
from paths import REVIEW

light = "greenhouse/light/east/set"
water = "greenhouse/water/pot/set"
cases = {
    "dark": ("env", light),
    "sunset": ("env", light),
    "wet30": ("wet30", water),
    "wet25": ("wet25", water),
}


def read_case(key, topic=None):
    slot, default_topic = cases[key]
    topic = topic or default_topic
    turn = json.loads((E / (key + ".json")).read_text())
    start = json.loads((E / (key + "-start.json")).read_text())["utc"]
    stop = next(
        datetime.fromisoformat(x["time"]).timestamp()
        for x in turn["events"]
        if x["kind"] == "task_complete"
    )
    log = (E / (slot + "-subscriber.log")).read_text()
    blocks = re.findall(
        r"^(\d{4}-\S+)[^\n]* — PUBLISH received\n((?:│[^\n]*\n?)+)", log, re.MULTILINE
    )
    [(stamp, body)] = [
        (t, b)
        for t, b in blocks
        if start <= datetime.fromisoformat(t).timestamp() <= stop and f'Topic: "{topic}"' in b
    ]
    [wire] = [r for r in turn["messages"] if r["topic"] == topic]
    value = json.loads(body.strip().splitlines()[-1].removeprefix("│ "))
    assert (
        abs(
            datetime.fromisoformat(stamp).timestamp()
            - datetime.fromisoformat(wire["time"]).timestamp()
        )
        < 0.02
    )
    assert value.encode() == bytes.fromhex(wire["raw_hex"])
    packet = re.search(r"Packet ID: (0x[0-9a-f]+)", body).group(1)
    return {
        "topic": topic,
        "timestamp": stamp,
        "value": value,
        "packet": packet,
        "text": body,
        "log": slot + "-subscriber.log",
        "start": start,
        "end": stop,
    }


def paint(im, box, record):
    x, y, _X, _Y = box
    card(im, box, dark)
    lines = [record["timestamp"]] + record["text"].strip().splitlines()[1:]
    for n, line in enumerate(lines):
        write(im, x + 21, y + 19 + n * 38, line, 26, "m", "#eef4e9" if n else "#bed6ca")


def plates():
    data = {name: read_case(name) for name in cases}
    for name in ("dark", "sunset"):
        east = data[name]
        west = read_case(name, light.replace("east", "west"))
        assert west["value"] == east["value"]
        im = Image.open(P / (name + "-result.png")).convert("RGB")
        paint(im, (1117, 617, 1852, 977), east)
        save(im, name + "-receipt")
    im = frame("greenhouse/water/pot/set")
    for i, limit in enumerate(["30", "25"]):
        x = 68 + i * 929
        write(im, x, 218, "Below " + limit + "%", 52, "b")
        paint(im, (x, 349, x + 850, 707), data["wet" + limit])
    save(im, "water-receipts")
    for i, limit in enumerate(["30", "25"]):
        write(im, 100 + i * 929, 819, data["wet" + limit]["value"] + " mL", 88, "h")
    save(im, "water-values")
    (REVIEW / "receipt-sources.json").write_text(json.dumps(data, indent=2))


if __name__ == "__main__":
    plates()
