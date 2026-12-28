import json
import os
import shlex
import subprocess
import sys
from pathlib import Path

case = Path(os.environ["CASE_DIR"])
name = "MQTT " + os.environ["SCENARIO"]
thread = os.environ["EXISTING_THREAD"]
if thread:
    import tomllib

    config = Path(os.environ["CODEX_HOME"]) / "config.toml"
    if "mqtt" in tomllib.loads(config.read_text()).get("mcp_servers", {}):
        raise RuntimeError("The selected profile already registers mqtt. Inspect that entry first.")
else:
    prompt = (case / "first-turn.md").read_text().strip()

command = [os.environ["CODEX_BIN"], "app-server"]
if os.environ.get("MQTTMCP_VERBOSE") == "true":
    print("+", shlex.join(command), file=sys.stderr, flush=True)
with subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True) as server:

    def send(message):
        print(json.dumps(message), file=server.stdin, flush=True)

    def receive(match):
        event = json.loads(server.stdout.readline())
        while not match(event):
            event = json.loads(server.stdout.readline())
        if "error" in event:
            raise RuntimeError(event["error"])
        return event

    def request(number, method, **params):
        send({"id": number, "method": method, "params": params})
        return receive(lambda event: event.get("id") == number)["result"]

    request(
        1,
        "initialize",
        capabilities={"experimentalApi": True},
        clientInfo={"name": "mqttsetup", "title": "MQTT setup", "version": "1.0"},
    )
    send({"method": "initialized"})
    if thread:
        saved = request(2, "thread/read", threadId=thread)["thread"]
        if saved["id"] != thread or Path(saved["cwd"]).resolve() != Path(os.environ["WORKSPACE"]).resolve():
            raise RuntimeError("Thread or workspace mismatch")
        print("Verified", thread, flush=True)
    else:
        result = request(
            2, "thread/start", cwd=os.environ["WORKSPACE"], approvalPolicy="never", sandbox="read-only"
        )
        thread = result["thread"]["id"]
        (case / "creation" / "id").write_text(thread + "\n")
        print("Created", thread, flush=True)
        turn = request(3, "turn/start", threadId=thread, input=[{"type": "text", "text": prompt}])["turn"]
        done = receive(lambda e: e.get("method") == "turn/completed" and e["params"]["turn"]["id"] == turn["id"])
        if done["params"]["turn"]["status"] != "completed":
            raise RuntimeError("Inspect the existing thread before continuing")
        request(4, "thread/name/set", threadId=thread, name=name)
    (case / "thread-id").write_text(thread + "\n")
