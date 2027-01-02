"""Shared locations for the offline edit. All generated files use one build tree."""

import hashlib
import json
import os
from pathlib import Path

RECIPE = Path(__file__).resolve().parent
INPUTS = Path(os.environ["FILM_INPUTS"]).resolve(strict=True)
RECORDING = Path(os.environ["FILM_RECORDING"]).resolve(strict=True)
BUILD = Path(os.environ["FILM_BUILD"])
REVIEW = BUILD / "review"
CANDIDATE = BUILD / "candidate.mp4"


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def voice_path(key, text):
    # Approved recordings remain read-only. A revised line has its own cached take.
    digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
    return BUILD / "voice" / key / (digest + ".wav")
