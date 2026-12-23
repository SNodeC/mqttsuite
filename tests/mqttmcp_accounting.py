"""Reconstructed T12 campaign. Run with unused, mqttmcp executable, then optional seeds."""
import json
from pathlib import Path
import random
import select
import signal
import socket
import sys
import tempfile
import time
from collections import Counter
from contextlib import ExitStack

from mqttmcp_agent import MODERN, application, bridge, options, receive, role, send, text, wait_until


# Per-seed action totals preserved by the independent audit. Two additional
# publications per seed are delivered during withdrawal. Reconstruct the
# interleaving with a seeded shuffle around explicit settlement barriers.
ACTIONS = ("in", "only", "plain", "in/over", "dynamic", "oversize", "retained", "consume", "peek")
VOLUMES = {
    12000: (21, 14, 12, 13, 7, 38, 16, 34, 14),
    12001: (25, 14, 12, 12, 4, 35, 9, 30, 15),
    12002: (24, 10, 8, 14, 4, 33, 20, 31, 21),
    12010: (30, 10, 5, 11, 8, 37, 20, 43, 24),
    12011: (21, 13, 13, 10, 8, 36, 19, 40, 20),
    12012: (16, 11, 8, 14, 10, 32, 13, 38, 30),
    12020: (15, 14, 8, 10, 2, 40, 16, 28, 11),
    12021: (15, 11, 10, 10, 7, 42, 10, 29, 16),
    12022: (18, 16, 11, 3, 5, 36, 18, 36, 22),
    12030: (32, 10, 9, 8, 8, 36, 20, 42, 20),
    12031: (16, 8, 13, 10, 10, 33, 22, 33, 26),
    12032: (26, 6, 11, 4, 6, 37, 16, 28, 26),
    12040: (19, 12, 9, 10, 9, 49, 16, 44, 20),
    12041: (23, 11, 11, 11, 2, 32, 19, 30, 15),
    12042: (21, 10, 7, 10, 11, 25, 17, 32, 14),
    12050: (25, 10, 9, 7, 10, 22, 13, 24, 19),
    12051: (21, 4, 8, 9, 10, 39, 18, 22, 12),
    12052: (26, 12, 15, 5, 13, 36, 22, 38, 18),
}


def campaign(seed):
    rng = random.Random(seed)
    group, index = divmod(seed - 12000, 10)
    policy = ("turn", "context", "display", "turn", "turn", "context")[group]
    capacity = (0, 1, 4)[index]
    counts = Counter()
    volumes = dict(zip(ACTIONS, VOLUMES[seed]))
    volumes["in"] -= 6
    volumes["only"] -= 2
    volumes["dynamic"] -= int(group >= 4)
    assert min(volumes.values()) >= 0
    actions = [action for action, volume in volumes.items() for _ in range(volume)]
    rng.shuffle(actions)
    seen = set()
    idle = {"thread": {"id": "alpha", "status": {"type": "idle"}}}
    with ExitStack() as stack:
        root = Path(stack.enter_context(tempfile.TemporaryDirectory()))
        listener = stack.enter_context(socket.socket(socket.AF_UNIX))
        listener.bind(str(root / "bridge"))
        listener.listen()
        listener.settimeout(4)
        mqtt = stack.enter_context(socket.socket())
        mqtt.bind(("127.0.0.1", 0))
        mqtt.listen()
        mqtt.settimeout(4)
        args = options(root, wait=-1, capacity=capacity, policy=policy)
        args[:0] = ["--subscribe", "in/#", "--subscribe", "plain", "--agent-max-age-ms", "1000"]
        user = stack.enter_context(application(root, mqtt.getsockname()[1], "http", MODERN, args))
        agent = role(user)

        def attach():
            stream, _ = bridge(listener)
            stack.callback(stream.close)
            return stream

        stream = attach()
        peer = stack.enter_context(mqtt.accept()[0])
        peer.settimeout(4)
        assert receive(peer)[0] == 0x10
        send(peer, 0x20, b"\0\0")
        matched = eligible = 0

        def check(action):
            counts[action] += 1
            status = user.tool("mqtt_status")
            s = status["agent"]
            assert matched == s["matched"] == sum(s[k] for k in ("ineligible", "retainedSkipped", "tooLarge", "encodingFailed", "offered")), s
            assert s["offered"] == sum(s[k] for k in ("rejected", "displaced", "expired", "discarded", "displayed",
                                                      "inserted", "started", "refused", "uncertain", "queued", "inFlight")), s
            assert s["started"] == sum(s[k] for k in ("completed", "failed", "interrupted", "unresolved", "running")), s
            assert eligible == status["eligible"] == status["consumed"] + status["dropped"] + status["buffered"], status
            assert s["queued"] <= capacity and s["inFlight"] <= 1 and s["running"] <= 1
            return s

        for _ in range(4):
            header, packet = receive(peer)
            assert header == 0x82
            send(peer, 0x90, packet[:2] + b"\0")
            check("suback")
        wait_until(lambda: user.tool("mqtt_status")["pending"] == 0)

        def publish(topic, data=b"x", retained=False):
            nonlocal eligible, matched
            send(peer, 0x32 + int(retained), text(topic) + b"\0\x01" + data)
            assert receive(peer) == (0x40, b"\0\x01")
            matched += topic in ("in", "only", "dynamic")
            eligible += topic in ("in", "in/over", "plain")
            return check("publication")

        def frame(**data):
            stream.write(json.dumps(data).encode() + b"\n")

        def request(method):
            payload = json.loads(stream.readline())["payload"]
            assert payload["method"] == method, payload
            return payload["id"]

        def reply(identifier, result):
            frame(kind="appserver", payload=dict(id=identifier, result=result))

        def read():
            reply(request("thread/read"), idle)

        def operation():
            read()
            payload = json.loads(stream.readline())["payload"]
            params = payload["params"]
            assert payload["method"] == ("thread/inject_items" if policy == "context" else "turn/start")
            assert check("preflight")["inFlight"] == 1
            output = params["items"][0] if policy == "context" else params["toolOutput"]
            sequence = json.loads(output["output"])["id"]
            assert sequence not in seen, "replayed publication"
            seen.add(sequence)
            return payload["id"]

        def change(add):
            call = agent.submit("tools/call", {"name": "mqtt_subscribe" if add else "mqtt_unsubscribe", "arguments": {"filter": "dynamic"}})
            header, packet = receive(peer)
            assert header == (0x82 if add else 0xa2)
            if not add:
                publish("dynamic")
            send(peer, 0x90 if add else 0xb0, packet[:2] + (b"\0" if add else b""))
            assert agent.read(call)["result"]["structuredContent"]["status"] == "acknowledged"
            check("add" if add else "remove")

        def ready():
            wait_until(lambda: user.tool("mqtt_status")["agent"]["bindingReady"])
            assert check("ready")["controller"]

        def settle(outcome, early):
            time.sleep(0.11)
            before = publish("in")
            if policy == "display":
                wait_until(lambda: user.tool("mqtt_status")["agent"]["displayed"] > 0)
                check("display")
            else:
                identifier = operation()
                if policy == "turn":
                    terminal = dict(method="turn/completed", params=dict(threadId="alpha", turn=dict(id=identifier, status=outcome)))
                    if early:
                        frame(kind="appserver", payload=terminal)
                    reply(identifier, {"turn": {"id": identifier}})
                    wait_until(lambda: user.tool("mqtt_status")["agent"]["started"] == before["started"] + 1)
                    assert check("start")["running"] == int(not early)
                    frame(kind="appserver", payload=terminal)
                    frame(kind="appserver", payload=terminal)
                else:
                    outcome = "inserted"
                    reply(identifier, {})
                wait_until(lambda: user.tool("mqtt_status")["agent"][outcome] == before[outcome] + 1)
                assert check(outcome)["unresolved"] == 0

        ready()
        for phase in range(2):
            for outcome in ("completed", "failed", "interrupted"):
                settle(outcome, rng.choice([False, True]))
            change(True)
            time.sleep(0.11)
            publish("only")
            if policy != "display":
                lost_id = operation()
            loss = rng.randint(8, 24)
            batch = actions[phase::2]
            aging = len(batch) + 3
            for step in range(len(batch) + 5):
                if step == loss:
                    stream.close()
                    wait_until(lambda: not user.tool("mqtt_status")["agent"]["providerReady"])
                    lost = check("loss")
                    assert lost["uncertain"] == (0 if policy == "display" else phase + 1)
                elif step == loss + 8:
                    stream = attach()
                    ready()
                    if policy != "display":
                        reply(lost_id, {"turn": {"id": "stale"}})
                        assert check("late")["uncertain"] == phase + 1
                elif step == 45:
                    frame(kind="bridge.controller", controllerConnectionId="other")
                    wait_until(lambda: not user.tool("mqtt_status")["agent"]["controller"])
                    assert not check("handover")["bindingReady"]
                    if select.select([stream], [], [], 0.05)[0]:
                        read()
                elif step == 57:
                    frame(kind="bridge.controller", controllerConnectionId="agent")
                    read()
                    ready()
                elif step == aging:
                    time.sleep(1.05)
                    check("aging")
                else:
                    action = batch.pop()
                    if action == "consume":
                        user.tool("mqtt_wait", timeoutMs=0)
                        check(action)
                    elif action == "peek":
                        user.tool("mqtt_peek")
                        check(action)
                    elif action in ("oversize", "retained"):
                        publish(rng.choice(ACTIONS[:5]), b"o" * 8300 if action == "oversize" else b"body", action == "retained")
                    else:
                        publish(action, rng.choice([b"body", b"\xff"]))
            assert not batch
            change(False)
            frame(kind="bridge.controller", controllerConnectionId="other")
            wait_until(lambda: not user.tool("mqtt_status")["agent"]["controller"])
            if select.select([stream], [], [], 0.05)[0]:
                read()
            frame(kind="bridge.controller", controllerConnectionId="agent")
            read()
            ready()
        change(True)
        if group >= 4:
            time.sleep(0.11)
            publish("dynamic")
            frame(kind="appserver", payload=dict(id=operation(), error=dict(code=-123, message="denied")))
            wait_until(lambda: user.tool("mqtt_status")["agent"]["refused"] == 1)
            frame(kind="bridge.provider", state="ready", providerGeneration=2)
            wait_until(lambda: user.tool("mqtt_status")["agent"]["providerGeneration"] == 2)
            assert not check("refused")["bindingReady"] and not select.select([stream], [], [], 0.1)[0]
        final = check("end")
        assert counts["publication"] == sum(VOLUMES[seed][:7]) + 2
        assert (counts["consume"], counts["peek"]) == VOLUMES[seed][-2:]
        print(json.dumps(dict(seed=seed, capacity=capacity, policy=policy, steps=sum(counts.values()),
                              counts=counts, final=final, ordinary=user.tool("mqtt_status")["eligible"])), flush=True)


if __name__ == "__main__":
    signal.pthread_sigmask(signal.SIG_UNBLOCK, {signal.SIGTERM})
    seeds = list(map(int, sys.argv[3:])) or [12000 + i * 10 + j for i in range(6) for j in range(3)]
    for number in seeds:
        campaign(number)
