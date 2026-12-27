#!/usr/bin/env bash
# Build the five guides in a new directory outside the checkout.
set -euo pipefail

docs=$(cd "$(dirname "$0")" && pwd -P)
output=$(realpath -m "${1:?Usage: build.sh NEW_OUTPUT_DIRECTORY}")
if [[ "$output/" == "$(realpath "$docs/../..")/"* ]]; then
    echo "Choose a directory outside the checkout." >&2
    exit 1
fi
mkdir "$output"
mkdir -p "$output/work/figures"
cd "$output/work"

export TMPDIR="$PWD" TZ=UTC LC_ALL=C.UTF-8 SOURCE_DATE_EPOCH=1798329600 FORCE_SOURCE_DATE=1
unset DISPLAY WAYLAND_DISPLAY
echo "Rendering figures"
for svg in "$docs"/figures/*.svg; do
    name=$(basename "$svg" .svg)
    inkscape "$svg" --export-type=pdf --export-filename="$PWD/figures/$name.pdf"
done

for name in quickstart user-guide operator-guide system-guide; do
    echo "Building $name"
    guide="$docs/$name.md"
    title=$(sed -n '1s/^# MQTTMCP — //p' "$guide")
    subject=$(sed -n '/^\*[^*]/ { s/^\*\(.*\)\*$/\1/p; q; }' "$guide")
    {
        printf '\\newcommand{\\GuideTitle}{%s}\n' "$title"
        printf '\\newcommand{\\GuideSubject}{%s}\n' "$subject"
        if [[ $name != quickstart ]]; then echo '\def\ChapterGuide{}'; fi
        if [[ $name == operator-guide || $name == system-guide ]]; then echo '\def\ContentsPage{}'; fi
        cat "$docs/src/header.tex"
    } > header.tex

    options=(--from=markdown --standalone --lua-filter="$docs/src/layout.lua" --syntax-highlighting=none)
    pandoc "$guide" "${options[@]}" --to=latex -H header.tex -o "$name.tex" \
        -V mainfont=Arimo -V 'monofont=Liberation Mono' -V monofontoptions=Scale=0.93 \
        -V papersize=a4 -V fontsize=11pt -V lang=en -V colorlinks=true -V urlcolor=blue -V linkcolor=teal \
        -V 'geometry=top=21mm,bottom=19mm,left=22mm,right=22mm,headheight=23pt,headsep=13pt,footskip=25pt'
    for pass in 1 2; do
        xelatex -no-shell-escape -interaction=nonstopmode -halt-on-error "$name.tex" > "$name-$pass.log" || {
            tail -30 "$name-$pass.log" >&2
            exit 1
        }
    done
    mv "$name.pdf" "$output/"

    pandoc "$guide" "${options[@]}" --to=html5 --embed-resources --resource-path="$docs" \
        --metadata "pagetitle=MQTTMCP — $title" --metadata lang=en --metadata 'author=Volker Christian' \
        --toc --toc-depth=3 --css "$docs/src/theme.css" -o "$output/$name.html"
done

echo "Building Bootstrap and checking its scripts"
TMPDIR="$output/bootstrap" python3 -B "$docs/bootstrap/src/atlas.py"
echo "Guides built in $output"
