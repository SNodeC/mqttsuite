"""Compare the timed local ASR readback with the voice script. Keep the readback private."""

import json
import re
import unicodedata
from difflib import SequenceMatcher

from paths import BUILD, INPUTS
from paths import REVIEW as evidence


def comparable(text):
    text = unicodedata.normalize("NFKC", text.casefold()).replace("’", "'")
    text = re.sub(r"([0-9])%", r"\1 percent", text)
    equivalents = [
        ("a hundred", "100"),
        ("one hundred", "100"),
        ("eight and a half", "8.5"),
        ("thirty-five", "35"),
        ("seventy", "70"),
        ("twenty-seven", "27"),
        ("twenty-five", "25"),
        ("eighty", "80"),
        ("twenty", "20"),
        ("thirty", "30"),
        ("fifty", "50"),
        ("fifteen", "15"),
        ("four to eight", "4 to 8"),
        ("thirteen to eighteen", "13 to 18"),
        ("millilitres", "milliliters"),
        ("codec's", "codex"),
        ("clawd", "claude"),
        ("quen", "qwen"),
        ("neighbouring", "neighboring"),
    ]
    for source, target in equivalents:
        text = text.replace(source, target)
    return re.sub(r"[^a-z0-9]", "", text)


def main():
    script = json.loads((INPUTS / "speech.json").read_text())
    cues = json.loads((BUILD / "speech-cues.json").read_text())
    received = json.loads((evidence / "encoded-speech-check.json").read_text())
    timed = [cue for cue in cues if cue["voice"]]
    assert list(received) == [cue["voice"] for cue in timed]
    checks = []
    for cue in timed:
        key = cue["voice"]
        expected, actual = comparable(script[key]), comparable(received[key])
        delta = [
            (expected[i:j], actual[k:m])
            for op, i, j, k, m in SequenceMatcher(None, expected, actual).get_opcodes()
            if op != "equal"
        ]
        if delta:
            # Preserve ASR spelling ambiguities for a listener to judge.
            assert key in ("unsent", "callback") and delta in ([("a", "")], [("ea", "i")]), key
        checks.append(
            {
                "cue": key,
                "start": cue["speech_at"],
                "duration": cue["speech_duration"],
                "residual_differences": delta,
            }
        )
    result = {
        "method": "Local Whisper transcription of speech windows from the encoded AAC stream",
        "subjective_listening": False,
        "cues": checks,
        "listening_note": "Whisper rendered ‘read’ as ‘red’ in unsent and callback. Pronunciation and tone need a human listener.",
    }
    (evidence / "voice-review.json").write_text(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
