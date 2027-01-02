import argparse
from pathlib import Path

import soundfile as sf
import torch
from qwen_tts import Qwen3TTSModel
from qwen_tts.inference.qwen3_tts_model import VoiceClonePromptItem
from safetensors.torch import load_file

parser = argparse.ArgumentParser(
    description="Revoice selected passages with the film's saved narrator."
)
parser.add_argument("passages", nargs="+", help="Keys in production/speech.json")
parser.add_argument(
    "--model", type=Path, required=True, help="Local Qwen3-TTS Base snapshot directory"
)
parser.add_argument("--device", default="cpu")
args = parser.parse_args()
from paths import INPUTS, RECORDING, read_json, voice_path

vd = RECORDING / "Narrator"
lines = read_json(INPUTS / "speech.json")
unknown = set(args.passages) - lines.keys()
if unknown:
    parser.error("Unknown passages: " + ", ".join(sorted(unknown)))
modelpath = args.model.resolve(strict=True)
dev = args.device
torch.set_num_threads(5)
m = Qwen3TTSModel.from_pretrained(
    str(modelpath),
    device_map=dev,
    dtype=torch.float32 if dev == "cpu" else torch.bfloat16,
    attn_implementation="sdpa",
)
ref_text = (vd / "reference.txt").read_text().strip()
promptfile = vd / "narrator.safetensors"
tensors = load_file(str(promptfile))
prompt = [
    VoiceClonePromptItem(
        ref_code=tensors["ref_code"].to(dev),
        ref_spk_embedding=tensors["ref_spk_embedding"].to(dev),
        x_vector_only_mode=False,
        icl_mode=True,
        ref_text=ref_text,
    )
]
for key in dict.fromkeys(args.passages):
    words = lines[key]
    dest = voice_path(key, words)
    dest.parent.mkdir(parents=True, exist_ok=True)
    torch.manual_seed(28415)
    result, sr = m.generate_voice_clone(
        text=words,
        language="English",
        voice_clone_prompt=prompt,
        max_new_tokens=1150,
        temperature=0.72,
        top_p=0.90,
    )
    temp = dest.with_suffix(".part.wav")
    sf.write(temp, result[0], sr)
    temp.replace(dest)
    print(key, round(len(result[0]) / sr, 2), flush=True)
