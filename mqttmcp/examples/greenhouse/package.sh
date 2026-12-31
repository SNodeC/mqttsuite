#!/usr/bin/env bash
# Package the runnable files only. A case, credentials and runtime data never travel.
set -euo pipefail
cd -- "$(dirname -- "$0")"

name=AI-Driven-MQTT-Greenhouse
tar --create --gzip --file "$name.tar.gz" --dereference --no-recursion \
    --mtime=@0 --owner=0 --group=0 --numeric-owner --mode='u+rwX,go-rwx' \
    --transform="s|^|$name/|" \
    start.sh setup.sh environment.bash dashboard.conf \
    01-mqttbroker.sh 02-mqttmcp.sh 03-codex-ui.sh check.sh \
    provisioning/{agent.json,deployment.json,mqttmcp.conf,base.md,developer.md,AGENTS.md,SKILL.md,first-turn.md} \
    static/{index.html,mqtt-dashboard.css,mqtt-dashboard.js} \
    static/greenhouse/{index.html,documentation.html,documentation.pdf} \
    -C "$PWD/../.." bootstrap/{bootstrap.sh,deployment.jq,deployment.schema.json} \
    bootstrap/scenarios/common/{session.bash,setup.bash,thread.py,resume.py} \
    -C "$PWD/../../.." LICENSE-MIT mqttbroker/ui/src/Attributions.md
printf 'Wrote %s/%s.tar.gz\n' "$PWD" "$name"
