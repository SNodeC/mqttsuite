"""Qualify the edit against source clocks, recorded screen frames and subscriber events."""

import json
import re
import subprocess as sp
from datetime import datetime

import cv2
import numpy as np
from PIL import Image, ImageDraw

from paths import BUILD, INPUTS
from paths import CANDIDATE as master
from paths import RECORDING as root
from paths import REVIEW as audit

evidence = root / "evidence"


def load(path):
    return json.loads(path.read_text())


def data(key):
    return load(evidence / (key + ".json"))


def render_frame(cap, n):
    cap.set(cv2.CAP_PROP_POS_FRAMES, n)
    ok, im = cap.read()
    assert ok, n
    return im


def main():
    pictures = load(BUILD / "cues.json")
    speech = {c["voice"]: c for c in load(BUILD / "speech-cues.json")}

    def picture(key):
        return next(v for v in pictures if v["visual"] == key)

    # Frames selected by inspecting the original at 24 fps. Each is a positive witness;
    # neither publisher time nor the first call to the tool proves the screen has changed.
    anchors = [
        ("darkReport", "dark", 41, "measurements", "Whole sensor report in MQTTCLI"),
        (
            "darkLamps",
            "dark",
            229,
            "light/west/set",
            "Both published requests and running conversation",
        ),
        (
            "darkExplanation",
            "dark",
            360,
            "assessment",
            "Published explanation appears in console and subscriber",
        ),
        (
            "nightIndicator",
            "sunset",
            35,
            "sensor/daylight",
            "Night with two unchanged zero readings",
        ),
        (
            "nightLamps",
            "sunset",
            164,
            "light/west/set",
            "Both lamp levels at zero and both beds dark",
        ),
        ("tempHumid", "afternoon", 37, "measurements", "New report, 34.8 degrees and 82% humidity"),
        ("shadesLive", "afternoon", 191, "vent/roof/set", "West 80%, east 20%, open roof vent"),
        ("winterWatch", "winter", 37, "measurements", "Winter report visible before the question"),
        (
            "winterLive",
            "winter",
            171,
            "heating/infrared/set",
            "Shades retract, roof closes and heater reads 70%",
        ),
    ]
    report = {}
    film = cv2.VideoCapture(str(master))
    pcm = np.frombuffer(
        sp.check_output(
            [
                "ffmpeg",
                "-v",
                "error",
                "-i",
                str(master),
                "-map",
                "0:a",
                "-ar",
                "48000",
                "-f",
                "f32le",
                "-",
            ]
        ),
        "<f4",
    )
    sheet = Image.new("RGB", (1260, 3 * 254), "white")
    draw = ImageDraw.Draw(sheet)
    for index, (voice, key, visible, topic, description) in enumerate(anchors):
        pic = picture("live-" + key)
        cue = speech[voice]
        inp = next(x for x in data(key)["messages"] if x["topic"] == "greenhouse/" + topic)
        stamp = datetime.fromisoformat(inp["time"]).timestamp() - data(key + "-camera")["start"]
        assert visible / 24 >= stamp, (voice, visible / 24, stamp)
        scheduled = round(cue["speech_at"] * 48000)
        first = np.flatnonzero(
            abs(pcm[scheduled : scheduled + int(cue["speech_duration"] * 48000)]) > 0.006
        )[0]
        audible = (scheduled + int(first)) / 48000
        assert cue["speech_at"] > (pic["frame"] + visible) / 24
        cap = cv2.VideoCapture(str(root / "media/takes" / (key + ".mp4")))
        raw = render_frame(cap, visible)
        cap.release()
        actual = render_frame(film, pic["frame"] + visible)
        expected = cv2.resize(raw, (1920, 1080), interpolation=cv2.INTER_LANCZOS4)
        delta = float(cv2.absdiff(expected[:970], actual[:970]).mean())
        assert delta < 4, (voice, delta)
        report[voice] = {
            "recorded_topic": inp["topic"],
            "subscriber_utc": inp["time"],
            "source_witness_frame": visible,
            "picture_at": (pic["frame"] + visible) / 24,
            "narration_at": cue["speech_at"],
            "audible_at": audible,
            "description": description,
            "mean_pixel_delta": round(delta, 3),
        }
        im = Image.fromarray(cv2.cvtColor(actual, cv2.COLOR_BGR2RGB))
        im.thumbnail((420, 236))
        x = index % 3 * 420
        y = index // 3 * 254
        sheet.paste(im, (x, y))
        draw.text((x + 4, y + 236), voice + "  " + str(visible), fill="black")
    sheet.save(audit / "result-witnesses.jpg", quality=94)
    dark = picture("live-dark")
    origin = data("dark-camera")["start"]
    done = next(
        datetime.fromisoformat(x["time"]).timestamp() - origin
        for x in data("dark")["events"]
        if x["kind"] == "task_complete"
    )
    assert done < dark["frames"] / 24 < done + 0.10
    assert (
        speech["darkLamps"]["speech_at"] + speech["darkLamps"]["speech_duration"]
        < dark["frame"] / 24 + done
    )
    report["dark-end"] = {"completed_in_source": done, "cut": dark["frames"] / 24}
    for key, typed, first_text, submitted, final_text in [
        ("why", "whyTyped", 55, 108, 175),
        ("republish", "republishTyped", 31, 80, 117),
    ]:
        pic = picture("live-" + key)
        track = speech[typed]
        start = round((track["speech_at"] - pic["frame"] / 24) * 24)
        assert first_text <= start < submitted
        check = data(key + "-tool-check")
        end = (
            datetime.fromisoformat(check["completed"][0]["time"]).timestamp()
            - data(key + "-camera")["start"]
        )
        assert pic["frames"] / 24 > end and pic["frames"] - final_text < 2 * 24
        assert not check["calls"] and not check["publications"] and not data(key)["messages"]
        # Compare *every frame* of the independent client through completion, before the answer card.
        n = pic["frames"]
        f = pic["frame"]
        filters = (
            f"[0:v]trim=start_frame={f}:end_frame={f + n},setpts=PTS-STARTPTS,crop=700:366:1200:375[a];"
            "[1:v]crop=1174:614:1386:826,scale=700:366[b];[a][b]ssim=shortest=1"
        )
        run = sp.run(
            [
                "ffmpeg",
                "-hide_banner",
                "-nostats",
                "-i",
                str(master),
                "-i",
                str(root / "media/takes" / (key + ".mp4")),
                "-filter_complex",
                filters,
                "-frames:v",
                str(n),
                "-an",
                "-f",
                "null",
                "-",
            ],
            capture_output=True,
            check=True,
        )
        ssim = float(re.findall(rb"All:([\d.]+)", run.stderr)[-1])
        assert ssim > 0.97, ssim
        report[key] = {
            "typing_frame": start,
            "completion": end,
            "observer_through": n / 24,
            "observer_ssim": ssim,
            "calls": check["calls"],
            "publications": check["publications"],
        }
    # The table enlargement bridges two pieces of the same SQL take. Every source frame survives up to the detail.
    first, second = picture("db-query"), picture("db-detail")
    assert first["source_frame"] == 0 and first["frames"] == second["source_frame"]
    assert (
        first["frames"] > 177 and speech["archiveRows"]["speech_at"] > (first["frame"] + 177) / 24
    )
    typed_at = (second["frame"] + 319 - second["source_frame"]) / 24
    assert (
        speech["dbExpand"]["speech_at"]
        < typed_at
        < speech["dbExpand"]["speech_at"] + speech["dbExpand"]["speech_duration"]
    )
    assert second["source_frame"] + second["frames"] > 338
    report["database"] = {
        "first_table_frame": 177,
        "second_query_typing_frame": 319,
        "full_detail_visible_frame": 338,
        "archived_assessment": data("archive-query-execution")["assessment_row"],
    }
    baseline = load(root / "edit/cues.json")
    keep = ["hello", "product", "virtual", "callback", "invite", "yours", "lastquestion", "bye"]
    words = load(INPUTS / "speech.json")
    recorded_words = load(root / "production/speech.json")
    keep = [key for key in keep if key in words and words[key] == recorded_words.get(key)]
    for key in keep:
        old = next(c for c in baseline if c["voice"] == key)
        new = next(c for c in pictures if c["voice"] == key)
        assert new["frames"] == old["frames"]
        assert (
            abs((old["speech_at"] - old["frame"] / 24) - (new["speech_at"] - new["frame"] / 24))
            < 0.000011
        )
    report["original_greeting_closing"] = keep
    film.release()
    (audit / "visible-events.json").write_text(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
