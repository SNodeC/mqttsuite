"""Recheck the recorded ENV chronology, all watering outcomes and all source capture clocks."""

import hashlib
import itertools
import json
import re
import subprocess as sp
from datetime import UTC, datetime

from observer_wire import match_rows, trace_events
from paths import INPUTS, REVIEW
from paths import RECORDING as root

evidence = root / "evidence"


def load(name):
    return json.loads((evidence / (name + ".json")).read_text())


def epoch(value):
    return datetime.fromisoformat(value).timestamp()


def frame_clock(name):
    media = root / "media/takes" / (name + ".mp4")
    args = [
        "ffprobe",
        "-v",
        "error",
        "-select_streams",
        "v",
        "-show_packets",
        "-show_entries",
        "stream=avg_frame_rate,time_base,nb_frames:packet=pts",
        "-of",
        "json",
        str(media),
    ]
    result = json.loads(sp.check_output(args))
    stream = result["streams"][0]
    ticks = sorted(int(p["pts"]) for p in result["packets"])
    num, den = map(int, stream["time_base"].split("/"))
    assert stream["avg_frame_rate"] == "24/1" and len(ticks) == int(stream["nb_frames"]), name
    assert all((now - previous) * 24 * num == den for previous, now in itertools.pairwise(ticks)), (
        name
    )
    quality = {"frames": len(ticks), "capture_fps": 24, "time_base": stream["time_base"]}
    stats = evidence / (name + "-frames.log")
    if stats.is_file():
        last = stats.read_text().split("progress=")[-2]
        for field in ("dup_frames", "drop_frames"):
            quality[field] = int(re.findall(field + r"=(\d+)", last)[-1])
            assert quality[field] == 0, (name, field)
    return quality


def main():
    before = load("before-dialogue-archive")
    end = load("full-run-archive")
    query = load("archive-query-execution")
    counts = ("count", "high_id", "rows", "subscriber")
    for stage in [
        "why",
        "republish",
        "checked-after-dialogue",
        "display-query-cutoff",
        "archive-scene-after",
        "before-afternoon",
    ]:
        same = load(stage + "-archive")
        assert all(before[k] == same[k] for k in counts), stage

    first = load("why-start")["utc"]
    second = epoch(load("republish-tool-check")["completed"][0]["time"])
    afternoon = load("afternoon-start")["utc"]
    assert first < second < query["submitted"] < query["completed"] < afternoon
    for observer in ("rows", "broker", "subscriber"):
        assert all(
            epoch(r["time"]) < first or epoch(r["time"]) > query["submitted"] for r in end[observer]
        ), observer
    match_rows(end["rows"], end["subscriber"])
    assert [r["topic"] for r in end["broker"]] == [r["topic"] for r in end["rows"]]
    assert end["rows"][: before["count"]] == before["rows"]
    assert (end["count"], before["count"], load("archive-at-startup-archive")["count"]) == (
        39,
        19,
        0,
    )

    turns = [load(k) for k in ("dark", "sunset", "why", "republish", "afternoon", "winter")]
    assert len({turn["thread"] for turn in turns}) == 1
    for n, turn in enumerate(turns):
        if n in (2, 3):
            assert not turn["messages"] and not any(
                ev["kind"].endswith(("call", "call_output")) for ev in turn["events"]
            )
        elif n == 1:
            assert (turn["messages"][0]["topic"], turn["messages"][0]["raw_hex"]) == (
                "greenhouse/sensor/daylight",
                "30",
            )
        else:
            assert turn["messages"][0]["topic"] == "greenhouse/measurements"
            assert len(turn["messages"][0]["payload"]) == 8

    reference = None
    watering = {}
    for idx, slot in enumerate(("wet30", "wet25", "repeat30", "repeat25")):
        case = load(slot)
        events = trace_events(evidence / (slot + "-subscriber.trace"), 28932 + idx)
        samples = [v for v in events if v["kind"] == "publish"]
        match_rows(samples, case["messages"])
        assert len(samples) == 10 and len({v["topic"] for v in samples}) == 10
        assert samples[0]["topic"] == "greenhouse/measurements"
        assert case["messages"][0]["payload"]["soil_moisture"] == 27
        if reference is None:
            reference = samples[0]["raw_hex"]
        assert reference == samples[0]["raw_hex"]
        water = next(v for v in samples if v["topic"] == "greenhouse/water/pot/set")
        watering[slot] = int(bytes.fromhex(water["raw_hex"]))
    assert list(watering.values()) == [50, 0, 50, 0]

    text = (evidence / "scene-session.log").read_text()
    start = text.index("SELECT TIME_FORMAT")
    actual = text[start : text.index("ORDER BY id;", start) + len("ORDER BY id;")]
    actual = re.sub(r"^\s*-> ", "", actual, flags=re.MULTILINE)
    requested = (INPUTS / "archive-display.sql").read_text().strip()
    assert " ".join(actual.split()) == " ".join(requested.split())
    identified = next(row for row in before["rows"] if row["id"] == query["assessment_row"])
    assert identified["topic"] == "greenhouse/assessment"
    assert bytes.fromhex(identified["raw_hex"]).decode() in text
    assert "8 rows in set" in text
    clocks = {
        name: frame_clock(name)
        for name in (
            "opening-orbit",
            "dark",
            "sunset",
            "why",
            "republish",
            "archive-query",
            "afternoon",
            "winter",
        )
    }
    report = {
        "watering_mL": watering,
        "payload_sha256": hashlib.sha256(bytes.fromhex(reference)).hexdigest(),
        "ordered_matches": len(end["rows"]),
        "dialogue_start_max_id": before["high_id"],
        "dialogue_end_max_id": load("republish-archive")["high_id"],
        "sql_verified": True,
        "second_dialogue_end_utc": datetime.fromtimestamp(second, UTC).isoformat(),
        "capture": clocks,
    }
    (REVIEW / "recording-check.json").write_text(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
