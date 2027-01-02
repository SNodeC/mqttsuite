"""Read the actual encoded receipt pixels. The evidence is selected afresh for each turn."""

import json
import subprocess as sp

import cv2
import numpy as np

from art import Image, dark, write
from paths import BUILD, CANDIDATE, REVIEW
from receipts import light, read_case


def ocr(im, box, whitelist=None):
    x, y, X, Y = box
    a = cv2.cvtColor(im[y:Y, x:X], cv2.COLOR_BGR2GRAY)
    if np.median(a) < 128:
        a = 255 - a
    a = cv2.resize(a, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
    a = cv2.copyMakeBorder(a, 16, 16, 16, 16, cv2.BORDER_CONSTANT, value=255)
    options = ["-c", "tessedit_char_whitelist=" + whitelist] if whitelist else []
    return (
        sp.check_output(
            ["tesseract", "stdin", "stdout", "--psm", "7", *options],
            input=cv2.imencode(".png", a)[1].tobytes(),
            stderr=sp.DEVNULL,
        )
        .decode()
        .strip()
    )


def verify_record(im, x, y, record):
    # The readback compares four different lines from decoded pixels to the selected raw record.
    # Crop the payload token, excluding its two printed quotation marks and the record separator.
    def line(n, left, right):
        return (x + left, y + 15 + n * 38, x + right, y + 51 + n * 38)

    # Compare every original glyph (including the timestamp and complete topic) after
    # encoding. Per-line foreground overlap rejects even a single swapped payload.
    originals = [record["timestamp"]] + record["text"].strip().splitlines()[1:]
    scores = []
    for n, text in enumerate(originals):
        template = Image.new("RGB", (705, 36), dark)
        write(template, 0, 4, text, 26, "m", "#eef4e9" if n else "#bed6ca")
        expected = np.asarray(template.convert("L")) > 130
        actual = (
            cv2.cvtColor(
                im[y + 15 + n * 38 : y + 51 + n * 38, x + 21 : x + 726], cv2.COLOR_BGR2GRAY
            )
            > 130
        )
        score = np.count_nonzero(actual & expected) / np.count_nonzero(actual | expected)
        assert score > 0.945, (record["timestamp"], text, score)
        scores.append(round(score, 5))
    packet = ocr(im, line(5, 218, 360), "0123456789abcdefx")
    payload = ocr(im, line(7, 67, 67 + 16 * len(record["value"])), "0123456789")
    assert packet == record["packet"], (packet, record["packet"])
    assert payload == record["value"], (payload, record["value"])
    return {
        "timestamp": record["timestamp"],
        "topic": record["topic"],
        "packet": packet,
        "payload": payload,
        "minimum_glyph_overlap": min(scores),
    }


def compare(im, visual):
    if visual in ("dark-receipt", "sunset-receipt"):
        name = visual.split("-")[0]
        record = read_case(name)
        checked = [verify_record(im, 1117, 617, record)]
        for idx, side in enumerate(("east", "west")):
            record = read_case(name, light.replace("east", side))
            value = ocr(im, (1660, 291 + 115 * idx, 1836, 355 + 115 * idx), "0123456789%")
            assert value == record["value"] + "%", (value, record)
            checked.append({side: value})
    else:
        checked = []
        for i, k in enumerate(("wet30", "wet25")):
            record = read_case(k)
            checked.append(verify_record(im, 68 + i * 929, 349, record))
            if visual == "water-values":
                label = ocr(im, (80 + i * 929, 789, 510 + i * 929, 926), "0123456789mL")
                assert label.replace(" ", "") == record["value"] + "mL", (label, record)
                checked.append({"dose": label})
    return checked


def main():
    master = CANDIDATE
    cues = json.loads((BUILD / "cues.json").read_text())
    cap = cv2.VideoCapture(str(master))
    checks = {}
    for c in cues:
        key = c["visual"]
        if key in ("dark-receipt", "sunset-receipt", "water-receipts", "water-values"):
            cap.set(1, c["frame"] + c["frames"] // 2)
            ok, frame = cap.read()
            assert ok
            checks[key] = compare(frame, key)
            if key == "sunset-receipt":
                # Mutate only the displayed payload. A stale Afternoon value must fail independently
                # of the surrounding true time, packet and headline numbers.
                y = 617 + 19 + 7 * 38
                x = 1117 + 67
                damaged = frame.copy()
                damaged[y - 2 : y + 29, x : x + 36] = frame[y + 29, x]
                cv2.putText(
                    damaged, "70", (x, y + 20), cv2.FONT_HERSHEY_SIMPLEX, 0.82, (240, 246, 236), 2
                )
                try:
                    compare(damaged, key)
                except AssertionError:
                    checks["stale_payload_regression"] = "rejected"
                else:
                    raise ValueError("The incorrect sunset payload passed")
    cap.release()
    assert len(checks) == 5
    (REVIEW / "encoded-receipts.json").write_text(json.dumps(checks, indent=2))


if __name__ == "__main__":
    main()
