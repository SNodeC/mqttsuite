#!/usr/bin/env bash
set -euo pipefail
source "$(dirname "$0")/../common/session.bash"

begin 'Resume the saved thread without a new turn and watch it.' 'Session client exited.'
use_thread

export PROVIDER_SOCKET THREAD_ID
run python3 - <<'PY'
import json, os
from websockets.sync.client import unix_connect
thread = os.environ["THREAD_ID"]
with unix_connect(os.environ["PROVIDER_SOCKET"], uri="ws://localhost/",
                  open_timeout=5, max_size=30000000) as provider:
    def request(number, method, **params):
        provider.send(json.dumps(dict(id=number, method=method, params=params)))
        reply = json.loads(provider.recv())
        while reply.get("id") != number:
            reply = json.loads(provider.recv())
        if "error" in reply:
            raise RuntimeError(reply["error"])
        return reply["result"]
    request(1, "initialize", capabilities={"experimentalApi": True},
            clientInfo=dict(name="mqttview", title="MQTT view", version="1.0"))
    provider.send(json.dumps({"method":"initialized"}))
    result = request(2, "thread/resume", threadId=thread, excludeTurns=True)
    if result["thread"]["id"] != thread:
        raise RuntimeError("Unexpected conversation")
    print("Resumed", thread, flush=True)
    for event in provider:
        if json.loads(event).get("method") == "turn/completed":
            print("Turn completed", flush=True)
PY
