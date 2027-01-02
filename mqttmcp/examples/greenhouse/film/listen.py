import json
import os
import subprocess as sp
from pathlib import Path

import numpy as np
import torch
from transformers import WhisperForConditionalGeneration, WhisperProcessor

from paths import BUILD, CANDIDATE, REVIEW, read_json

model = Path(os.environ["FILM_ASR_MODEL"]).resolve(strict=True)
device = "cuda:0" if torch.cuda.is_available() else "cpu"
torch.set_num_threads(4)
p = WhisperProcessor.from_pretrained(model, local_files_only=True)
m = WhisperForConditionalGeneration.from_pretrained(model, local_files_only=True).to(device)
timeline = read_json(BUILD / "speech-cues.json")
trans = {}
for c in timeline:
    key = c["voice"]
    cmd = [
        "ffmpeg",
        "-v",
        "error",
        "-ss",
        str(c["speech_at"]),
        "-t",
        str(c["speech_duration"] + 0.15),
        "-i",
        str(CANDIDATE),
        "-vn",
        "-ar",
        "16000",
        "-ac",
        "1",
        "-f",
        "f32le",
        "-",
    ]
    raw = np.frombuffer(sp.check_output(cmd), dtype="<f4")
    inputs = p(raw, sampling_rate=16000, return_tensors="pt").input_features.to(device)
    with torch.inference_mode():
        ids = m.generate(inputs, max_new_tokens=180)
    trans[key] = p.batch_decode(ids, skip_special_tokens=True)[0].strip()
    print(key, trans[key], flush=True)
(REVIEW / "encoded-speech-check.json").write_text(json.dumps(trans, indent=2))
