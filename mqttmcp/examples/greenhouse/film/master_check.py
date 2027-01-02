import json
import subprocess as sp

from paths import BUILD, CANDIDATE, RECORDING, REVIEW

takes = RECORDING / "media/takes"
import hashlib
import itertools
import re
import wave

import cv2
import numpy as np
from PIL import Image, ImageDraw

master = CANDIDATE
audit = REVIEW


def main():
    c = json.loads((BUILD / "cues.json").read_text())
    meta = json.loads((REVIEW / "export.json").read_text())
    v, a = meta["streams"]
    assert (v["codec_name"], v["width"], v["height"], v["avg_frame_rate"], v["pix_fmt"]) == (
        "h264",
        1920,
        1080,
        "24/1",
        "yuv420p",
    )
    assert a["codec_name"] == "aac" and a["sample_rate"] == "48000"
    assert not list(BUILD.glob("*.srt")) and not list(BUILD.glob("*.vtt"))
    times = sp.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-select_streams",
            "v",
            "-show_packets",
            "-show_entries",
            "packet=pts",
            "-of",
            "csv=p=0",
            str(master),
        ],
        text=True,
    )
    pts = sorted(int(l.strip().split(",")[0]) for l in times.splitlines() if l.strip())
    assert len(pts) == sum(x["frames"] for x in c) <= 1200 * 24 and all(
        t == i * 1000 for i, t in enumerate(pts)
    )
    audio = np.frombuffer(
        sp.check_output(
            [
                "ffmpeg",
                "-v",
                "error",
                "-i",
                str(master),
                "-map",
                "0:a",
                "-ac",
                "1",
                "-ar",
                "48000",
                "-f",
                "f32le",
                "-",
            ]
        ),
        dtype="<f4",
    )
    with wave.open(str(BUILD / "master-audio.wav"), "rb") as wav:
        reference = (
            np.frombuffer(wav.readframes(wav.getnframes()), dtype="<i2").astype("float32") / 32768
        )
    assert len(audio) >= len(reference)
    for cue in json.loads((BUILD / "speech-cues.json").read_text()):
        if cue["voice"]:
            start = round(cue["speech_at"] * 48000)
            end = start + round(cue["speech_duration"] * 48000)
            score = float(np.corrcoef(reference[start:end:3], audio[start:end:3])[0, 1])
            assert score > 0.985, (cue["voice"], score)
    last = float(np.flatnonzero(abs(audio) > 0.0032)[-1] / 48000)
    end = len(pts) / 24
    assert end - last > 6 and end - last < 6.7 and max(abs(audio[-47999:])) < 0.0005
    reader = cv2.VideoCapture(str(master))
    still = []
    for page in range((len(c) + 13) // 14):
        ls = c[page * 14 : page * 14 + 14]
        sheet = Image.new("RGB", (1080, ((len(ls) + 2) // 3) * 228), "white")
        draw = ImageDraw.Draw(sheet)
        for i, rec in enumerate(ls):
            t = rec["frame"] + rec["frames"] // 2
            reader.set(cv2.CAP_PROP_POS_FRAMES, t)
            ok, im = reader.read()
            assert ok
            im = Image.fromarray(cv2.cvtColor(im, cv2.COLOR_BGR2RGB))
            x = i % 3 * 360
            y = i // 3 * 228
            sheet.paste(im.resize((360, 202), Image.Resampling.LANCZOS), (x, y))
            draw.text((x + 4, y + 205), f"{t / 24:.1f}  {rec['visual']}", fill="black")
            if rec["voice"] in ["water", "dashboard", "lastquestion", "bye"]:
                im.resize((1200, 675), Image.Resampling.LANCZOS).save(
                    audit / (rec["voice"] + ".jpg")
                )
        sheet.save(audit / (str(page) + ".jpg"), quality=92)
    for sec in [
        last + 0.15,
        last + 2.9,
        end - 2.7,
        end - 2.2,
        end - 1.6,
        end - 1.1,
        end - 0.96,
        end - 0.1,
    ]:
        reader.set(cv2.CAP_PROP_POS_FRAMES, min(len(pts) - 1, round(sec * 24)))
        ok, im = reader.read()
        assert ok
        still.append(round(float(im.mean()), 3))
    assert (
        abs(still[0] - still[1]) < 0.6
        and all(a >= b - 0.1 for a, b in itertools.pairwise(still))
        and max(still[-2:]) < 1.0
    ), still
    dark = next(i for i in c if i["visual"] == "live-dark")
    f = dark["frame"]
    n = dark["frames"]
    cmd = [
        "ffmpeg",
        "-hide_banner",
        "-nostats",
        "-i",
        str(master),
        "-i",
        str(takes / "dark.mp4"),
        "-filter_complex",
        f"[0:v]trim=start_frame={f}:end_frame={f + n},setpts=PTS-STARTPTS,crop=1920:970:0:0[program];[1:v]scale=1920:1080:flags=lanczos,crop=1920:970:0:0[raw];[program][raw]ssim=shortest=1",
        "-an",
        "-frames:v",
        str(n),
        "-f",
        "null",
        "-",
    ]
    res = sp.run(cmd, stdout=sp.DEVNULL, stderr=sp.PIPE, text=True, check=True)
    (REVIEW / "dark-picture-comparison.log").write_text(res.stderr)
    score = float(re.findall(r"All:([\d.]+)", res.stderr)[-1])
    assert score > 0.98, score
    result = {
        "duration": end,
        "frames": len(pts),
        "continuous_dark_frames": n,
        "dark_ssim": score,
        "last_voiced_second": last,
        "silent_tail": end - last,
        "closing_frame_means": still,
        "sha256": hashlib.sha256(master.read_bytes()).hexdigest(),
    }
    (REVIEW / "master-check.json").write_text(json.dumps(result, indent=2))
    print(result)


if __name__ == "__main__":
    main()
