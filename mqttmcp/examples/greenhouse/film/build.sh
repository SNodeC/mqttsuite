#!/usr/bin/env bash
# Assemble the greenhouse film from external production inputs.
set -euo pipefail

if [[ $# -gt 1 || ${1:-} == --help ]]; then
    echo "Usage: FILM_INPUTS=/path/to/film-inputs $0 [PRIVATE_RECORDING_DIRECTORY]"
    echo "Output: /tmp/greenhouse-film/MQTTMCP-Greenhouse.mp4"
    [[ ${1:-} == --help ]] && exit 0
    exit 2
fi
recipe=$(cd -- "$(dirname -- "$0")" && pwd -P)
inputs=${FILM_INPUTS:-$(dirname -- "${1:-.}")/film-inputs}
if [[ ! -f $inputs/speech.json ]]; then
    printf 'Film inputs are missing at %s. Set FILM_INPUTS to the external production inputs directory.\n' "$inputs" >&2
    exit 1
fi
export FILM_INPUTS FILM_RECORDING FILM_BUILD=/tmp/greenhouse-film PYTHONDONTWRITEBYTECODE=1
FILM_INPUTS=$(realpath -e -- "$inputs")
FILM_RECORDING=$(realpath -e -- "${1:-$FILM_INPUTS}")
for source in "$FILM_INPUTS" "$FILM_RECORDING"; do
    if [[ -L $FILM_BUILD || $source == "$FILM_BUILD" || $source == "$FILM_BUILD"/* || $FILM_BUILD == "$source"/* ]]; then
        echo "The inputs and build directory must be separate." >&2
        exit 1
    fi
done
mkdir -p -- "$FILM_BUILD"
cd -- "$FILM_BUILD"
exec 9>.build.lock
flock 9
unset PYTHONOPTIMIZE
mkdir -p logs plates review voice
if [[ $FILM_RECORDING == "$FILM_INPUTS" ]]; then
    cp -- "$FILM_INPUTS"/plates/*.png "$FILM_INPUTS/plates/motion.json" plates/
    PYTHONPATH="$recipe" python3 -c 'from site_diagram import pump; pump()'
else
    (cd -- "$FILM_RECORDING" && sha256sum --quiet -c "$FILM_INPUTS/recording.sha256")
    python3 "$recipe/plates.py"
    ffmpeg -nostdin -v error -y -i "$FILM_RECORDING/media/takes/dark.mp4" -frames:v 1 -vf scale=1920:1080 plates/three-panes.png
    python3 "$recipe/provisioning_pages.py"
    python3 "$recipe/site_diagram.py"
fi
python3 "$recipe/edit.py"
ffprobe -v error -show_format -show_streams -of json candidate.mp4 >review/export.json
if [[ $FILM_RECORDING != "$FILM_INPUTS" ]]; then
    python3 "$recipe/qualify_edit.py"
fi
ffmpeg -nostdin -hide_banner -nostats -i candidate.mp4 -vn -af silencedetect=n=-45dB:d=3 -f null - 2>review/silence.log
if [[ -n ${FILM_ASR_MODEL:-} ]]; then
    "${FILM_SPEECH_PYTHON:-python3}" "$recipe/listen.py"
    python3 "$recipe/voice_review.py"
fi
mv -fT -- candidate.mp4 MQTTMCP-Greenhouse.mp4
sha256sum MQTTMCP-Greenhouse.mp4 > film.sha256
printf 'Film built at %s/MQTTMCP-Greenhouse.mp4\n' "$FILM_BUILD"
