#!/usr/bin/env bash
# Build one application’s editions in a fresh directory outside the checkout.
set -euo pipefail

shared=$(cd "$(dirname "$0")" && pwd -P)
case ${1:-} in
    mqttbroker|mqttcli|mqttintegrator|mqttbridge|mqttstore|mqttmcp) docs="$shared/../$1/docs" ;;
    *) echo "Usage: build.sh APPLICATION NEW_OUTPUT_DIRECTORY" >&2; exit 1 ;;
esac
output=$(realpath -m "${2:?Usage: build.sh APPLICATION NEW_OUTPUT_DIRECTORY}")
if [[ "$output/" == "$(realpath "$docs/../..")/"* ]]; then
    echo "Choose a directory outside the checkout." >&2
    exit 1
fi
if [[ $1 == mqttmcp ]]; then
    python3 -B "$docs/src/check_examples.py"
fi
MQTTSUITE_DOC_REF=$("$shared/src/publication-ref")
export MQTTSUITE_DOC_REF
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
find "$docs/figures" -maxdepth 1 -type f -name '*.png' -exec cp -t figures/ {} +

application=$(sed -n 's/^# \(MQTT[^ ]*\) — .*/\1/p' "$docs/quickstart.md")
series="MQTTSuite"
if [[ $1 == mqttmcp ]]; then
    series="Distributed AI Systems with MQTT and MCP"
fi
sed "s/@series@/$series/g" "$shared/src/theme.css" > theme.css

for name in quickstart user-guide operator-guide system-guide; do
    echo "Building $name"
    guide="$docs/$name.md"
    title=$(sed -n "s/^# $application — //p" "$guide")
    subject=$(sed -n '/^\*[^*]/ { s/^\*\(.*\)\*$/\1/p; q; }' "$guide")
    {
        printf '\\newcommand{\\GuideTitle}{%s}\n' "$title"
        printf '\\newcommand{\\GuideSubject}{%s}\n' "$subject"
        sed "s/@application@/$application/g; s/@series@/$series/g; s/@ref@/$MQTTSUITE_DOC_REF/g" "$shared/src/header.tex"
    } > header.tex

    options=(--from=markdown --standalone --lua-filter="$shared/src/layout.lua" --syntax-highlighting=none)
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
        --metadata "pagetitle=$application — $title" --metadata lang=en --metadata 'author=Volker Christian' \
        --toc --toc-depth=3 --css theme.css -o "$output/$name.html"
done

if [[ $1 == mqttmcp ]]; then
    echo "Building Bootstrap and checking its scripts"
    TMPDIR="$output/bootstrap" python3 -B "$docs/bootstrap/src/atlas.py"
fi
(
    cd "$output"
    printf 'Application %s\nBase revision ' "$1"
    git -C "$docs" rev-parse HEAD
    pandoc --version | sed -n 1p
    xelatex --version | sed -n 1p
    inkscape --version
    fc-match Arimo
    fc-match 'Liberation Mono'
    if [[ $1 == mqttmcp ]]; then
        node --version
        python3 -c 'import cairo, pypdf; print("Pycairo", cairo.version, "pypdf", pypdf.__version__)'
        sha256sum bootstrap/MQTTMCP-*
    fi
    sha256sum *.pdf *.html
    cd "$docs/../.."
    sha256sum "$1/docs/"{quickstart,user-guide,operator-guide,system-guide}.md
) > "$output/edition.txt"
echo "Guides built in $output"
