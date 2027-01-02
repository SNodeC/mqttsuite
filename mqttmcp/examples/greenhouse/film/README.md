# Build the MQTTMCP Greenhouse film

The renderer assembles the approved English film from an external production input directory. Obtain the matching `film-inputs/` directory from the recording owner and keep it outside the checkout. It contains the camera and terminal excerpts, approved voice takes, scene artwork, fonts and their licenses, narration, timing and source snapshots.

From the repository root, run

```bash
export FILM_INPUTS=/path/to/film-inputs
mqttmcp/examples/greenhouse/film/build.sh
```

Open `/tmp/greenhouse-film/MQTTMCP-Greenhouse.mp4`. Intermediates and reusable segments share that build directory. The approved edit builds offline with Bash, GNU coreutils, flock, Python 3.11 or later with NumPy, Pillow and SciPy, and FFmpeg with libx264, AAC, drawtext, xfade and ffprobe.

The reviewed cut has 23,291 frames at 24 fps and runs 16:10. Its 1920 × 1080 H.264/AAC master has SHA-256 `344aea3486964a7e4dff0d055c7d8c2b2afb35eccd26857f57788ee3242b660c`. Encoder and library versions can affect output bytes.

## Editing and verification

[edit.py](edit.py) orders the pictures and places the voice against the recorded events. In the input directory, `speech.json` holds the working script, `production/speech.json` identifies the approved takes in `media/voice/`, and `word-cues.json` times the picture changes within a passage. Keep these files together with `shots/`, `plates/`, `provisioning/` and `media/fonts/`. The SQL used on screen and the diagram source also belong to the production inputs.

The recording owner can rebuild from the original takes and repeat the checks against the subscriber and archive records. With the matching input directory and original `qualified/` directory side by side, run

```bash
mqttmcp/examples/greenhouse/film/build.sh /path/to/qualified
```

This mode also uses OpenCV, Inkscape, Tesseract with English data and the repository’s Git history. It reads the pump example and broker schema from published commit `50117eb`, where both match the sources used for the recording. It reads `recording.sha256` from the external inputs and verifies the original recording before rendering. Keep the environment referenced by the recording available for checks of the deployed instructions.

To voice a changed passage, use the original recording with its private `Narrator/` reference. Set `FILM_TTS_MODEL` to the local Qwen3-TTS Base snapshot and `FILM_SPEECH_PYTHON` to the Python interpreter with Qwen3-TTS and PyTorch. The build reuses approved takes and caches newly voiced passages in the build directory. For a local transcription check, set `FILM_ASR_MODEL` to the Whisper model directory.
