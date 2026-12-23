"""Public MQTT, HTTP and bridge JSONL boundaries with an isolated broker."""
import contextlib
import json
import os
import resource
from pathlib import Path
import select
import signal
import shutil
import socket
import subprocess
import sys
import tempfile
import unittest

from broker_smoke import broker, receive, send, text
from mqttmcp_test import Client, LEGACY, MODERN, application, event, wait_until


class Agent(Client):
    def http(self, message, token="agent"):
        return super().http(message, token)


def role(client):
    agent = Agent(client.process, client.port, client.tls, client.revision)
    if client.revision == LEGACY:
        agent.call("initialize", {"protocolVersion": LEGACY, "capabilities": {}, "clientInfo": {"name": "agent", "version": "1"}})
        agent.submit("notifications/initialized", notify=True)
    return agent


def options(root, *, wait=30000, policy="turn", capacity=1, grants=("in", "only", "+", "out", "dynamic"),
            commissions=(("in", 7, "greenhouse"), ("only", 8, "pump")), publish=True):
    token = root / "agent-token"
    token.write_text("agent\n")
    args = ["--agent-token-file", str(token), "--agent-conversation", "alpha", "--agent-policy", policy,
            "--agent-interval-ms", "100", "--agent-capacity", str(capacity), "--mqtt-wait-for-inference-ms", str(wait)]
    for grant in grants:
        args.extend(["--agent-allow-subscribe", grant])
    for topic, source, name, *limits in commissions:
        args.extend(["--agent-commission", topic, str(source), "mqttmcp", name,
                     *map(str, limits or (0, "false", 8192, 8192))])
    if publish:
        args.extend(["--allow-publish", "out"])
    return [*args, "--subscribe", "in", "--resource", "in", "--allow-subscribe", "dynamic", "--max-messages", "1",
            "agent-unix", "--disabled=false", "remote", "--sun-path", str(root / "bridge")]


@contextlib.contextmanager
def inject_store_errors(client, *faults):
    # Attach only for the change under test, after the initial store has been committed.
    pid = client.process.pid
    args = ["strace", "-qq", "-e", "trace=fsync,unlink,write,rename", "-p", str(pid)]
    for fault in faults:
        args.extend(["-e", "inject=" + fault])
    with subprocess.Popen(args, stderr=subprocess.PIPE, text=True) as tracer:
        try:
            status = Path(f"/proc/{pid}/status")
            wait_until(lambda: tracer.poll() is not None or f"TracerPid:\t{tracer.pid}\n" in status.read_text())
            assert tracer.poll() is None, tracer.stderr.read()
            yield
        finally:
            tracer.send_signal(signal.SIGINT)
            trace = tracer.communicate(timeout=5)[1]
        assert trace.count("(INJECTED)") == len(faults), trace


def bridge(listener, workspace=None):
    peer, _ = listener.accept()
    peer.settimeout(4)
    stream = peer.makefile("rwb", buffering=0)

    def write(**frame):
        stream.write(json.dumps(frame).encode() + b"\n")

    def reply(method, result):
        request = json.loads(stream.readline())["payload"]
        assert request["method"] == method, request
        write(kind="appserver", payload={"id": request["id"], "result": result})
        return request["params"]

    write(kind="bridge.connection", event="opened", connectionId="agent", role="observer")
    write(kind="bridge.controller", controllerConnectionId=None)
    assert json.loads(stream.readline()) == {"kind": "bridge.controller", "action": "claim"}
    write(kind="bridge.controller", controllerConnectionId="agent")
    write(kind="bridge.provider", state="ready", providerGeneration=1)
    idle = {"thread": {"id": "alpha", "status": {"type": "idle"}}}
    if workspace:
        params = reply("thread/start", idle)
        assert params["cwd"] == str(workspace) and params["developerInstructions"] == "Keep events separate."
    else:
        assert reply("thread/read", idle) == {"threadId": "alpha"}
    for method in ("item/commandExecution/requestApproval", "unknown/request"):
        write(kind="appserver", payload={"id": 71, "method": method, "params": {}})
        assert json.loads(stream.readline())["payload"]["error"]["code"] == -32601
    peer.close()

    def turn(name):
        assert reply("thread/read", idle) == {"threadId": "alpha"}
        params = reply("turn/start", {"turn": {"id": "t"}})
        assert params["input"] == [] and params["threadId"] == "alpha"
        output = params["toolOutput"]
        assert output["namespace"] == "mqttmcp" and output["name"] == name and "call_id" not in output
        return json.loads(output["output"])
    return stream, turn


class Distribution(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)

    def test_modern(self):
        self.exercise(MODERN, "http")

    def test_legacy(self):
        self.exercise(LEGACY, "https")

    def exercise(self, revision, transport):
        with socket.socket(socket.AF_UNIX) as listener, broker(self.root) as (publisher, port, _):
            listener.bind(str(self.root / "bridge"))
            listener.listen()
            listener.settimeout(6)
            with application(self.root, port, transport, revision, options(self.root)) as ordinary:
                agent = role(ordinary)
                stream, turn = bridge(listener)
                self.addCleanup(stream.close)

                def status():
                    return ordinary.tool("mqtt_status")

                def ready():
                    return all(s["state"] == "active" for s in agent.tool("mqtt_subscriptions")["subscriptions"] if s["desired"])

                wait_until(lambda: status()["connected"] and ready())
                assert {s["filter"] for s in ordinary.tool("mqtt_subscriptions")["subscriptions"]} == {"in", "dynamic"}
                assert "buffered" not in agent.tool("mqtt_status")
                assert not agent.call("resources/list")["resources"]
                assert not agent.call("resources/templates/list")["resourceTemplates"]
                uri = {"uri": "mqtt://latest/topic-in"}
                if revision == MODERN:
                    _, channel = agent.submit("subscriptions/listen", {"notifications": {"resourceSubscriptions": [uri["uri"]]}})
                    self.addCleanup(channel.close)
                    events = channel.getresponse()
                    self.addCleanup(events.close)
                    ack = event(events)
                    assert ack["method"] == "notifications/subscriptions/acknowledged" and uri["uri"] not in str(ack)
                for method in ("resources/read", "resources/subscribe"):
                    assert "error" in agent.read(agent.submit(method, uri), 404 if revision == MODERN and method == "resources/subscribe" else 400)
                waiting = ordinary.submit("tools/call", {"name": "mqtt_wait"})
                wait_until(lambda: status()["waits"] == 1)
                for name, args in [("mqtt_wait", {}), ("mqtt_peek", {}), ("mqtt_unsubscribe", {"filter": "in"}),
                                   ("mqtt_subscribe", {"filter": "+"}), ("mqtt_subscribe", {"filter": "out"})]:
                    assert agent.call("tools/call", {"name": name, "arguments": args})["isError"]
                assert status()["waits"] == 1
                send(publisher, 0x30, text("in") + b"hihi")
                item = ordinary.read(waiting)["result"]["structuredContent"]["message"]
                assert item == turn("greenhouse") and item["payload"] == "hihi"
                if revision == MODERN:
                    assert not select.select([events], [], [], 0.1)[0], "agent must receive no resource updates"
                    events.close()
                    channel.close()
                assert status()["buffered"] == 0 and status()["consumed"] == 1
                send(publisher, 0x82, b"\0\1" + text("out") + b"\0")
                assert receive(publisher)[0] == 0x90
                agent.tool("mqtt_publish", topic="out", payload="action")
                assert receive(publisher) == (0x30, text("out") + b"action")
                for index in range(6):
                    send(publisher, 0x30, text("in") + bytes([index]))
                wait_until(lambda: status()["agent"]["offered"] == 7)
                assert status()["dropped"] == 5 and status()["agent"]["displaced"] == 5
                assert ordinary.tool("mqtt_wait", timeoutMs=0)["message"]["id"] == 7
                stream.close()
                wait_until(lambda: status()["agent"]["unresolved"] == 1)
                waiting = ordinary.submit("tools/call", {"name": "mqtt_wait"})
                send(publisher, 0x30, text("in") + b"offline")
                assert ordinary.read(waiting)["result"]["structuredContent"]["message"]["payload"] == "offline"
                assert json.loads(ordinary.call("resources/read", uri)["contents"][0]["text"])["message"]["payload"] == "offline"
                assert status()["agent"]["rejected"] == 1
                stream, turn = bridge(listener)
                self.addCleanup(stream.close)
                wait_until(lambda: status()["agent"]["bindingReady"])
                send(publisher, 0x30, text("only") + b"\x00\xff")
                assert turn("pump")["payload"] == "AP8="
                assert status()["eligible"] == 8 and status()["buffered"] == 0
                assert status()["agent"]["started"] == 2

                ordinary.tool("mqtt_subscribe", filter="dynamic", qos=0)
                assert agent.tool("mqtt_subscribe", filter="dynamic", qos=2)["grantedQos"] == 2
                assert agent.tool("mqtt_unsubscribe", filter="dynamic")["grantedQos"] == 0
                ordinary.tool("mqtt_unsubscribe", filter="dynamic")
                ordinary.tool("mqtt_unsubscribe", filter="in")
                send(publisher, 0x30, text("in") + b"commission only")
                wait_until(lambda: status()["agent"]["matched"] == 10)
                assert status()["eligible"] == 8 and status()["buffered"] == 0
                assert json.loads(ordinary.call("resources/read", uri)["contents"][0]["text"])["message"]["payload"] == "offline"
                # A replacement provider retires an already confirmed turn without replay.
                stream.write(b'{"kind":"bridge.provider","state":"ready","providerGeneration":2}\n')
                read = json.loads(stream.readline())["payload"]
                assert read["method"] == "thread/read"
                idle = {"thread": {"id": "alpha", "status": {"type": "idle"}}}
                stream.write(json.dumps({"kind": "appserver", "payload": {"id": read["id"], "result": idle}}).encode() + b"\n")
                wait_until(lambda: status()["agent"]["bindingReady"] and status()["agent"]["unresolved"] == 2)
                stream.write(b'{"kind":"bridge.controller","controllerConnectionId":"operator"}\n')
                wait_until(lambda: not status()["agent"]["bindingReady"])
                ordinary.tool("mqtt_subscribe", filter="in")
                send(publisher, 0x30, text("in") + b"operator")
                assert ordinary.tool("mqtt_wait")["message"]["payload"] == "operator"
                assert status()["agent"]["rejected"] == 2
                stream.write(b'{"kind":"bridge.controller","controllerConnectionId":"agent"}\n')
                read = json.loads(stream.readline())["payload"]
                assert read["method"] == "thread/read"
                stream.write(json.dumps({"kind": "appserver", "payload": {"id": read["id"], "result": idle}}).encode() + b"\n")
                wait_until(lambda: status()["agent"]["bindingReady"])
                send(publisher, 0x30, text("in") + b"back")
                assert turn("greenhouse")["payload"] == "back"
                stream.close()

    def test_refused_wait_and_cancellation(self):
        args = ["--maximum-output-bytes", "16384", *options(self.root, wait=0)]
        with broker(self.root) as (publisher, port, _), application(self.root, port, "http", MODERN, args) as client:
            agent = role(client)
            wait_until(lambda: client.tool("mqtt_status")["connected"] and client.tool("mqtt_status")["pending"] == 0)
            for number, cancel in enumerate((True, False), 1):
                handle = client.submit("tools/call", {"name": "mqtt_wait"}, identifier="z" * 10000)
                wait_until(lambda: client.tool("mqtt_status")["waits"] == 1)
                if cancel:
                    handle[1].close()
                    wait_until(lambda: client.tool("mqtt_status")["waits"] == 0)
                data = str(number).encode().ljust(4096, b"x")
                send(publisher, 0x30, text("in") + data)
                if not cancel:
                    assert client.read(handle)["error"]["code"] == -32603
                wait_until(lambda: client.tool("mqtt_status")["buffered"] == 1)
                assert client.tool("mqtt_status")["agent"]["offered"] == number
                assert client.tool("mqtt_wait", timeoutMs=0)["message"]["payload"] == data.decode()

            agent.tool("mqtt_subscribe", filter="dynamic", qos=0)
            assert client.tool("mqtt_subscribe", filter="dynamic", qos=2)["grantedQos"] == 2
            assert client.tool("mqtt_unsubscribe", filter="dynamic")["grantedQos"] == 0
            agent.tool("mqtt_unsubscribe", filter="dynamic")
            agent.tool("mqtt_subscribe", filter="dynamic")
            send(publisher, 0x30, text("dynamic") + b"same filter")
            wait_until(lambda: client.tool("mqtt_status")["agent"]["offered"] == 3)
            assert client.tool("mqtt_status")["eligible"] == 2

    def test_revoke_during_read(self):
        with socket.socket(socket.AF_UNIX) as listener, broker(self.root) as (publisher, port, _):
            listener.bind(str(self.root / "bridge"))
            listener.listen()
            listener.settimeout(6)
            args = options(self.root, commissions=[], grants=["dynamic"])
            with application(self.root, port, "http", MODERN, args) as client:
                agent = role(client)
                stream, _ = bridge(listener)
                self.addCleanup(stream.close)

                def status():
                    return client.tool("mqtt_status")

                wait_until(lambda: status()["connected"] and status()["agent"]["bindingReady"])
                client.tool("mqtt_subscribe", filter="dynamic")
                agent.tool("mqtt_subscribe", filter="dynamic")
                for count, cancel_first in enumerate((True, False), 1):
                    send(publisher, 0x30, text("dynamic") + b"before")
                    request = json.loads(stream.readline())["payload"]
                    assert request["method"] == "thread/read"
                    assert client.tool("mqtt_wait", timeoutMs=0)["message"]["payload"] == "before"
                    _, pending = client.submit("tools/call", {"name": "mqtt_wait"})
                    wait_until(lambda: status()["waits"] == 1)
                    if cancel_first:
                        pending.close()
                        wait_until(lambda: status()["waits"] == 0)
                    old = agent.tool("mqtt_subscriptions")["subscriptions"][0]["source"]
                    agent.tool("mqtt_unsubscribe", filter="dynamic")
                    agent.tool("mqtt_subscribe", filter="dynamic")
                    assert old != agent.tool("mqtt_subscriptions")["subscriptions"][0]["source"]
                    if not cancel_first:
                        pending.close()
                        wait_until(lambda: status()["waits"] == 0)
                    idle = {"thread": {"id": "alpha", "status": {"type": "idle"}}}
                    stream.write(json.dumps({"kind": "appserver", "payload": {"id": request["id"], "result": idle}}).encode() + b"\n")
                    wait_until(lambda: status()["agent"]["discarded"] == count)
                    assert status()["agent"]["started"] == 0 and status()["consumed"] == count
                send(publisher, 0x30, text("dynamic") + b"after")
                read = json.loads(stream.readline())["payload"]
                assert read["method"] == "thread/read"
                stream.write(json.dumps({"kind": "appserver", "payload": {"id": read["id"], "result": idle}}).encode() + b"\n")
                turn = json.loads(stream.readline())["payload"]
                assert turn["method"] == "turn/start" and json.loads(turn["params"]["toolOutput"]["output"])["payload"] == "after"
                stream.close()
                wait_until(lambda: status()["agent"]["uncertain"] == 1)
                assert client.tool("mqtt_wait", timeoutMs=0)["message"]["payload"] == "after"

    def test_inbox_control(self):
        with socket.socket(socket.AF_UNIX) as listener, broker(self.root) as (publisher, port, _):
            listener.bind(str(self.root / "bridge"))
            listener.listen()
            listener.settimeout(6)
            for capacity in (None, 0, 1, 4):
                args = ["--subscribe", "in"]
                if capacity is not None:
                    args = options(self.root, capacity=capacity)
                    args[args.index("--max-messages") + 1] = "24"
                with application(self.root, port, "http", MODERN, args) as client:
                    if capacity is not None:
                        stream, turn = bridge(listener)
                        self.addCleanup(stream.close)
                    wait_until(lambda: client.tool("mqtt_status")["connected"] and client.tool("mqtt_status")["pending"] == 0)
                    for index in range(20):
                        send(publisher, 0x30, text("in") + bytes([index, 0xff, 0]))
                    wait_until(lambda: client.tool("mqtt_status")["buffered"] == 20)
                    sequence = [client.tool("mqtt_wait", timeoutMs=0)["message"] for _ in range(20)]
                    for message in sequence:
                        del message["receivedMs"]
                    if capacity is None:
                        control = sequence
                    else:
                        assert sequence == control
                        assert turn("greenhouse")["id"] == 1
                        stats = client.tool("mqtt_status")["agent"]
                        assert stats["offered"] == 20 and stats["displaced"] == 19 - capacity
                        stream.close()

    def test_configuration(self):
        token = self.root / "token"
        token.write_text("fixture")
        command = [sys.argv[2], "--config-file", "/dev/null", "mcp", "--transport", "http", "--token-file", str(token)]
        def invalid(args, reason):
            proc = subprocess.run(command + args, cwd=self.root, timeout=4, capture_output=True)
            assert proc.returncode == 1 and reason in proc.stderr + proc.stdout, proc.stderr

        enabled = ["agent-unix", "--disabled=false"]
        invalid(["--agent-token-file", str(token)], b"require an enabled")
        invalid(["--agent-capacity", "1"], b"require an enabled")
        invalid(["--mqtt-wait-for-inference-ms", "30000"], b"require an enabled")
        invalid(enabled, b"Agent requires HTTP(S)")
        invalid(["--agent-token-file", str(token), *enabled], b"credentials must differ")
        invalid([*options(self.root), "agent-tcp4", "--disabled=false", "remote", "--port", "1"], b"only one agent")
        invalid(["--agent-token-file", str(self.root / "agent-token"), *enabled], b"requires --agent-conversation")
        invalid(options(self.root, grants=["in/#"]), b"No exact agent grant for in")
        invalid(options(self.root, commissions=[("out", 3, "fan")]), b"intersects publication grant")
        for entry, reason in [(("a/#/b", 9, "bad"), "Invalid filter"), (("in", 9, "bad"), "Duplicate filter"),
                              (("only", 7, "bad"), "Duplicate source ID"), (("only", 9, ""), "Empty source namespace or name"),
                              (("only", -1, "bad"), "Invalid source ID"), (("only", 9, "bad", 3, "true", 1, 1), "Invalid QoS"),
                              (("only", 9, "bad", 1, "no", 1, 1), "Expected true or false"),
                              (("only", 9, "bad", 0, "true", 65537, 1), "Invalid raw bytes"),
                              (("only", 9, "bad", 0, "true", 1, 8193), "Invalid document bytes")]:
            with self.subTest(entry=entry):
                invalid(options(self.root, commissions=[("in", 7, "greenhouse"), entry]),
                        ("--agent-commission #2 " + reason).encode())
        proc = subprocess.run(command + options(self.root, capacity=1025), cwd=self.root, timeout=4, capture_output=True)
        assert proc.returncode != 0 and b"--agent-capacity" in proc.stdout + proc.stderr, proc.stderr

    def test_disabled_bridge(self):
        saved = self.root / "mqttmcp.conf"
        with broker(self.root) as (publisher, port, _):
            for from_file in (True, False):
                saved.write_text("agent-unix.disabled=true\nagent-unix.socket.retry-limit=9\n" if from_file else "")
                args = ["--subscribe", "in"]
                if not from_file:
                    args.extend(["agent-unix", "--disabled=true", "socket", "--retry-limit", "9"])
                with application(self.root, port, "http", MODERN, args) as client:
                    wait_until(lambda: client.tool("mqtt_subscriptions")["subscriptions"][0]["state"] == "active")
                    assert "agent" not in client.tool("mqtt_status")
                    send(publisher, 0x30, text("in") + b"standalone")
                    assert client.tool("mqtt_wait")["message"]["payload"] == "standalone"

    def test_socket_retry_settings(self):
        instances = ["agent-" + suffix for suffix in ("unix", "tcp4", "tcp6", "tls4", "tls6", "ws4", "ws6", "wss4", "wss6")]
        if os.getenv("MQTTMCP_TEST_WS") == "0":
            instances = instances[:5]
        defaults = {"retry": True, "reconnect": True, "retry-tries": 0, "retry-base": 1.8, "retry-limit": 60,
                    "retry-timeout": 1, "retry-jitter": 0, "reconnect-time": 1}
        source = self.root / "settings.conf"
        saved = self.root / "effective.conf"

        def check(settings, from_file):
            args = []
            lines = []
            for instance, values in settings.items():
                args.extend([instance, "socket"])
                for key, value in values.items():
                    args.append(f"--{key}={json.dumps(value)}")
                    lines.append(f"{instance}.socket.{key}={json.dumps(value)}")
            source.write_text("\n".join(lines) if from_file else "")
            command = [sys.argv[2], "--config-file", str(source), "-w", str(saved)]
            result = subprocess.run(command if from_file else command + args, cwd=self.root, timeout=5, capture_output=True)
            assert result.returncode == 2, result

            # SNode.C emits commented defaults and separate assignments for operator overrides.
            entries = dict(line.split("=", 1) for line in saved.read_text().splitlines() if "=" in line)
            for instance in instances:
                for key, default in defaults.items():
                    name = f"{instance}.socket.{key}"
                    with self.subTest(instance=instance, key=key, from_file=from_file):
                        assert json.loads(entries["#" + name]) == default
                        if key in settings.get(instance, {}):
                            assert json.loads(entries[name]) == settings[instance][key]
                        else:
                            assert name not in entries

        check({}, False)
        for from_file in (False, True):
            check({instance: {"retry": False, "reconnect": False} for instance in instances}, from_file)
            check({instance: {"retry-tries": index, "retry-base": 2.5, "retry-limit": 10 + index,
                               "retry-timeout": 2, "retry-jitter": 5, "reconnect-time": 3}
                   for index, instance in enumerate(instances, 1)}, from_file)

    def test_native_config(self):
        saved = self.root / "mqttmcp.conf"
        project = tempfile.TemporaryDirectory()
        self.addCleanup(project.cleanup)
        instructions = self.root / "instructions file"
        instructions.write_text("Keep events separate.")
        read_fd, ready_fd = os.pipe()
        self.addCleanup(os.close, read_fd)
        self.addCleanup(os.close, ready_fd)
        topic = "sé/ ,:=|;//pump"
        args = options(self.root, wait=-1, capacity=4, grants=("in", topic),
                       commissions=[("in", 7, "greenhouse"), (topic, 8, "pump", 2, "true", 10, 1024)])
        args[args.index("alpha")] = "new"
        args[:0] = ["--agent-workspace", project.name, "--agent-instructions-file", str(instructions),
                    "--agent-max-age-ms", "12000", "--agent-max-bytes", "9000", "--agent-ready-fd", str(ready_fd),
                    "--agent-respawn-limit", "17"]
        args.extend(["socket", "--retry-limit", "9", "--retry-tries", "3", "--reconnect=false"])

        with socket.socket(socket.AF_UNIX) as listener, broker(self.root) as (publisher, port, _):
            listener.bind(str(self.root / "bridge"))
            listener.listen()
            listener.settimeout(6)
            for from_file in (False, True):
                if from_file:
                    result = subprocess.run([sys.argv[2], "--config-file", "/dev/null", "-w", str(saved), "mcp", *args],
                                            cwd=self.root, timeout=5, capture_output=True)
                    assert result.returncode == 2, result
                    for flag in args:
                        if flag.startswith("--"):
                            assert flag.split("=")[0][2:] in saved.read_text(), flag
                with application(self.root, port, "http", MODERN, [] if from_file else args, pass_fds=(ready_fd,)) as client:
                    assert not client.tool("mqtt_status")["connected"]
                    agent = role(client)
                    stream, turn = bridge(listener, project.name)
                    self.addCleanup(stream.close)
                    assert select.select([read_fd], [], [], 5)[0] and os.read(read_fd, 32) == b"ready\n"
                    wait_until(lambda: client.tool("mqtt_status")["connected"] and client.tool("mqtt_status")["pending"] == 0)
                    view = agent.tool("mqtt_subscriptions")["subscriptions"]
                    assert [(s["filter"], s["source"], s["grantedQos"]) for s in view] == [("in", 7, 0), (topic, 8, 2)]
                    send(publisher, 0x30, text(topic) + b"01234567890")
                    send(publisher, 0x30, text(topic) + b"sample")
                    document = turn("pump")
                    del document["receivedMs"]
                    assert document["topic"] == topic and document["payload"] == "sample"
                    assert client.tool("mqtt_status")["agent"]["tooLarge"] == 1
                    if from_file:
                        assert (view, document) == expected
                    else:
                        expected = (view, document)
                    stream.close()

    def test_retained_resubscribe(self):
        with broker(self.root) as (publisher, port, _):
            send(publisher, 0x31, text("in") + b"snapshot")
            send(publisher, 0xc0, b"")
            assert receive(publisher) == (0xd0, b"")
            for retained in (False, True):
                args = options(self.root, wait=0,
                               commissions=[("in", 1, "meter", 0, str(retained).lower(), 8192, 8192)])
                with application(self.root, port, "http", MODERN, args) as client:
                    for count in (1, 2):
                        if count == 2:
                            assert client.tool("mqtt_subscribe", filter="in", qos=2)["grantedQos"] == 2
                        item = client.tool("mqtt_wait")["message"]
                        assert item["retained"] and item["payload"] == "snapshot"
                        status = client.tool("mqtt_status")
                        assert status["consumed"] == count and status["agent"]["matched"] == count
                        assert status["agent"]["retainedSkipped"] == (0 if retained else count)
                        assert status["agent"]["offered"] == (count if retained else 0)

    def test_retained_restart(self):
        args = options(self.root, wait=0) + ["session", "--retain-session", "--session-store", str(self.root / "state")]
        with broker(self.root) as (publisher, port, _):
            store = self.root / "state.commissions"
            temporary = self.root / "state.commissions.tmp"
            for run in range(3):
                if run == 1:
                    committed = store.read_bytes()
                    temporary.write_bytes(b'[{"filter":"interrupted"')
                with application(self.root, port, "http", MODERN, args) as ordinary:
                    agent = role(ordinary)

                    def subscriptions():
                        return {s["filter"]: s for s in agent.tool("mqtt_subscriptions")["subscriptions"]}

                    wait_until(lambda: ordinary.tool("mqtt_status")["connected"] and subscriptions()["in"]["state"] == "active")
                    if run == 0:
                        agent.tool("mqtt_subscribe", filter="dynamic", qos=2)
                        identity = subscriptions()["dynamic"]["source"]
                    elif run == 1:
                        assert store.read_bytes() == committed and not temporary.exists()
                        assert store.stat().st_mode & 0o777 == 0o600
                        wait_until(lambda: subscriptions()["dynamic"]["state"] == "active")
                        assert subscriptions()["dynamic"]["source"] == identity and subscriptions()["dynamic"]["grantedQos"] == 2
                        send(publisher, 0x30, text("dynamic") + b"restored")
                        wait_until(lambda: ordinary.tool("mqtt_status")["agent"]["rejected"] == 1)
                        assert ordinary.tool("mqtt_status")["eligible"] == 0
                        agent.tool("mqtt_unsubscribe", filter="dynamic")
                    else:
                        assert not subscriptions()["dynamic"]["desired"]

    def test_atomic_write_failure(self):
        store = self.root / "state.commissions"
        args = options(self.root, wait=0) + ["session", "--retain-session", "--session-store", str(self.root / "state")]
        with broker(self.root) as (_, port, _):
            # Have the kernel allow one byte of the replacement, then fail write with EFBIG.
            mask = signal.pthread_sigmask(signal.SIG_BLOCK, {signal.SIGXFSZ})
            self.addCleanup(signal.pthread_sigmask, signal.SIG_SETMASK, mask)
            with application(self.root, port, "http", MODERN, args) as client:
                agent = role(client)
                wait_until(lambda: client.tool("mqtt_status")["connected"] and client.tool("mqtt_status")["pending"] == 0)
                for name in ("mqtt_subscribe", "mqtt_unsubscribe"):
                    before = agent.tool("mqtt_subscriptions")
                    committed = store.read_bytes()
                    pid = client.process.pid
                    original = resource.prlimit(pid, resource.RLIMIT_FSIZE)
                    resource.prlimit(pid, resource.RLIMIT_FSIZE, (1, original[1]))
                    try:
                        result = agent.call("tools/call", {"name": name, "arguments": {"filter": "dynamic"}})
                    finally:
                        resource.prlimit(pid, resource.RLIMIT_FSIZE, original)
                    assert result["isError"] and "write " + str(store) + ".tmp" in result["content"][0]["text"], result
                    assert agent.tool("mqtt_subscriptions") == before and store.read_bytes() == committed
                    assert not (self.root / "state.commissions.tmp").exists()
                    agent.tool(name, filter="dynamic")
                    if name == "mqtt_subscribe":
                        assert json.loads(store.read_bytes())[0]["source"] == 9
                    else:
                        assert json.loads(store.read_bytes()) == []

    def test_failed_commission_restart(self):
        store = self.root / "state.commissions"
        args = options(self.root, wait=0, grants=("dynamic",), commissions=())
        args += ["session", "--retain-session", "--session-store", str(self.root / "state")]
        with broker(self.root) as (publisher, port, _):
            for failure in ("label", "file sync", "rename"):
                with self.subTest(failure=failure):
                    with application(self.root, port, "http", MODERN, args) as client:
                        agent = role(client)
                        wait_until(lambda: client.tool("mqtt_status")["connected"])
                        client.tool("mqtt_subscribe", filter="dynamic")
                        before = agent.tool("mqtt_subscriptions")
                        committed = store.read_bytes()
                        assert json.loads(committed) == []
                        call = {"name": "mqtt_subscribe", "arguments": {"filter": "dynamic"}}
                        if failure == "label":
                            # Generated IDs are unique. Force one refusal at the installed SDK boundary.
                            cmd = ["gdb", "-nx", "-batch", "-iex", "set auto-load off", "-iex", "set debuginfod enabled off",
                                   "-p", str(client.process.pid), "-ex", "set confirm off",
                                   "-ex", "tbreak ai::openai::codex::frontend::Observations::addSource",
                                   "-ex", "shell touch armed", "-ex", "continue", "-ex", "return (int)0", "-ex", "detach"]
                            with subprocess.Popen(cmd, cwd=self.root, stdout=subprocess.PIPE, stderr=subprocess.STDOUT) as debugger:
                                try:
                                    wait_until(lambda: (self.root / "armed").exists() or debugger.poll() is not None)
                                    assert debugger.poll() is None, debugger.stdout.read()
                                    result = agent.call("tools/call", call)
                                    output = debugger.communicate(timeout=5)[0]
                                    assert debugger.returncode == 0, output
                                finally:
                                    if debugger.poll() is None:
                                        debugger.kill()
                            reason = "Duplicate source ID 1"
                        else:
                            reason = "fsync" if failure == "file sync" else "rename"
                            with inject_store_errors(client, reason + ":error=EIO:when=1"):
                                result = agent.call("tools/call", call)
                        assert result["isError"] and reason in result["content"][0]["text"], result
                        assert agent.tool("mqtt_subscriptions") == before and store.read_bytes() == committed
                        assert not (self.root / "state.commissions.tmp").exists()
                        send(publisher, 0x30, text("dynamic") + b"ordinary only")
                        assert client.tool("mqtt_wait", filter="dynamic")["message"]["payload"] == "ordinary only"
                        assert client.tool("mqtt_status")["agent"]["offered"] == 0
                    with application(self.root, port, "http", MODERN, args) as client:
                        wait_until(lambda: client.tool("mqtt_status")["connected"] and client.tool("mqtt_status")["pending"] == 0)
                        view = role(client).tool("mqtt_subscriptions")["subscriptions"]
                        assert len(view) == 1 and not view[0]["desired"] and "source" not in view[0]
                        assert store.read_bytes() == committed

    def test_uncertain_directory_sync(self):
        store = self.root / "state.commissions"
        log = self.root / "mqttmcp.log"
        args = options(self.root, wait=0, grants=("dynamic", "second"), commissions=())
        args += ["session", "--retain-session", "--session-store", str(self.root / "state")]
        with broker(self.root) as (publisher, port, _):
            with socket.socket(socket.AF_UNIX) as listener, contextlib.ExitStack() as stack:
                listener.bind(str(self.root / "bridge"))
                listener.listen()
                listener.settimeout(5)
                client = stack.enter_context(application(self.root, port, "http", MODERN, args, log_path=log))
                stream, turn = bridge(listener)
                stack.callback(stream.close)
                agent = role(client)
                wait_until(lambda: client.tool("mqtt_status")["connected"] and client.tool("mqtt_status")["agent"]["bindingReady"])
                with inject_store_errors(client, "fsync:error=EIO:when=2"):
                    assert agent.tool("mqtt_subscribe", filter="dynamic")["status"] == "acknowledged"
                assert "Uncertain durability after rename: fsync directory for " + str(store) in log.read_text()
                committed = json.loads(store.read_bytes())
                assert len(committed) == 1 and committed[0]["filter"] == "dynamic"
                entry = agent.tool("mqtt_subscriptions")["subscriptions"][0]
                assert entry["state"] == "active" and entry["source"] == committed[0]["source"]
                send(publisher, 0x30, text("dynamic") + b"active")
                assert turn("source_1dynamic")["payload"] == "active"

            with application(self.root, port, "http", MODERN, args) as client:
                agent = role(client)
                wait_until(lambda: agent.tool("mqtt_subscriptions")["subscriptions"][0]["state"] == "active")
                assert agent.tool("mqtt_subscriptions")["subscriptions"][0]["source"] == entry["source"]
                inode = store.stat().st_ino
                agent.tool("mqtt_subscribe", filter="second")
                updated = json.loads(store.read_bytes())
                assert store.stat().st_ino != inode and updated[0] == committed[0] and updated[1]["filter"] == "second"

    def test_failed_cleanup_recovery(self):
        store = self.root / "state.commissions"
        temporary = self.root / "state.commissions.tmp"
        log = self.root / "mqttmcp.log"
        args = options(self.root, wait=0) + ["session", "--retain-session", "--session-store", str(self.root / "state")]
        with broker(self.root) as (_, port, _), application(self.root, port, "http", MODERN, args, log_path=log) as client:
            agent = role(client)
            wait_until(lambda: client.tool("mqtt_status")["connected"])
            before = agent.tool("mqtt_subscriptions")
            # Leave the failed replacement in place by denying the cleanup unlink.
            with inject_store_errors(client, "write:error=EIO:when=1", "unlink:error=EACCES:when=2"):
                result = agent.call("tools/call", {"name": "mqtt_subscribe", "arguments": {"filter": "dynamic"}})
            assert result["isError"] and "write " + str(temporary) in result["content"][0]["text"], result
            assert temporary.exists() and "unlink " + str(temporary) in log.read_text()
            assert agent.tool("mqtt_subscriptions") == before and json.loads(store.read_bytes()) == []
            assert agent.tool("mqtt_subscribe", filter="dynamic")["status"] == "acknowledged"
            assert not temporary.exists() and "Removed stale commission store " + str(temporary) in log.read_text()
            assert json.loads(store.read_bytes())[0]["source"] == 9

    def test_store_revalidation(self):
        store = self.root / "state.commissions"
        args = options(self.root, wait=0, grants=["in", "only", "in/#", "out", "dynamic"])
        args.extend(["session", "--retain-session", "--session-store", str(self.root / "state")])
        entries = [{"filter": topic, "source": n, "namespace": "mqttmcp", "name": "room", "qos": 1}
                   for n, topic in enumerate(("removed", "in/#", "out", "dynamic"), 11)]
        store.write_text(json.dumps(entries))
        with broker(self.root) as (_, port, _), application(self.root, port, "http", MODERN, args) as client:
            agent = role(client)
            wait_until(lambda: client.tool("mqtt_status")["connected"] and client.tool("mqtt_status")["pending"] == 0)
            view = {s["filter"]: s for s in agent.tool("mqtt_subscriptions")["subscriptions"]}
            assert "removed" not in view and not view["in/#"]["desired"] and not view["out"]["desired"]
            assert view["dynamic"]["source"] == 14 and view["dynamic"]["state"] == "active"
            assert json.loads(store.read_bytes()) == entries[-1:]

    def test_malformed_store(self):
        store = self.root / "state.commissions"
        token = self.root / "token"
        token.write_text("ordinary")
        args = [sys.argv[2], "--config-file", "/dev/null", "mcp", "--transport", "http", "--token-file", str(token),
                *options(self.root), "session", "--client-id", "test", "--retain-session", "--session-store", str(self.root / "state")]
        for data in ("[", "{}", '[{"source":1}]', '[{"source":-1,"filter":"in","qos":0,"namespace":"n","name":"a"}]'):
            with self.subTest(data=data):
                store.write_text(data)
                result = subprocess.run(args, cwd=self.root, timeout=4, capture_output=True, text=True)
                assert result.returncode == 1 and str(store) in result.stderr + result.stdout, result
                assert store.read_text() == data

    def test_operations(self):
        args = options(self.root, wait=0, grants=["in", "dynamic"],
                       commissions=[("in", 1, "source", 2, "false", 8192, 8192)])
        args[0:0] = ["--ack-timeout-ms", "120"]
        args += ["session", "--retain-session", "--session-store", str(self.root / "session")]
        with socket.socket() as listener:
            listener.bind(("127.0.0.1", 0))
            listener.listen()
            listener.settimeout(4)
            with application(self.root, listener.getsockname()[1], "http", MODERN, args) as ordinary:
                agent = role(ordinary)

                def state(topic):
                    return next(s for s in agent.tool("mqtt_subscriptions")["subscriptions"] if s["filter"] == topic)

                peer, _ = listener.accept()
                with peer:
                    peer.settimeout(4)
                    assert receive(peer)[0] == 0x10
                    send(peer, 0x20, b"\0\0")
                    header, packet = receive(peer)
                    assert header == 0x82 and packet[2:] == text("in") + b"\2"
                    send(peer, 0x30, text("in") + b"early")
                    send(peer, 0x31, text("in") + b"snapshot")
                    wait_until(lambda: state("in")["state"] == "pending-timeout")
                    status = ordinary.tool("mqtt_status")
                    assert status["eligible"] == 2 and status["buffered"] == status["dropped"] == 1 and status["agent"]["rejected"] == status["agent"]["retainedSkipped"] == 1
                    send(peer, 0x90, packet[:2] + b"\1")
                    wait_until(lambda: state("in")["state"] == "active")
                    assert state("in")["effectiveQos"] == 2 and state("in")["grantedQos"] == 1
                    for reject in (False, True):
                        call = agent.submit("tools/call", {"name": "mqtt_subscribe", "arguments": {"filter": "dynamic", "qos": 2}})
                        header, packet = receive(peer)
                        assert header == 0x82 and packet[2:] == text("dynamic") + b"\2"
                        store = self.root / "session.commissions"
                        assert json.loads(store.read_bytes())[0]["filter"] == "dynamic"
                        if reject:
                            send(peer, 0x90, packet[:2] + b"\x80")
                            assert agent.read(call)["result"]["isError"]
                            assert not state("dynamic")["desired"]
                        else:
                            assert agent.tool("mqtt_unsubscribe", filter="dynamic")["status"] == "submitted"
                            send(peer, 0x90, packet[:2] + b"\2")
                            assert agent.read(call)["result"]["structuredContent"]["grantedQos"] == 2
                            header, withdrawal = receive(peer)
                            assert header == 0xa2 and withdrawal[2:] == text("dynamic")
                            assert json.loads(store.read_bytes()) == []
                            send(peer, 0x30, text("dynamic") + b"withdrawn")
                            wait_until(lambda: ordinary.tool("mqtt_status")["agent"]["ineligible"] == 1)
                            send(peer, 0xb0, withdrawal[:2])
                            wait_until(lambda: state("dynamic")["state"] == "inactive")

                    # A rejected upgrade must leave the ordinary grant intact.
                    call = ordinary.submit("tools/call", {"name": "mqtt_subscribe", "arguments": {"filter": "dynamic", "qos": 0}})
                    header, packet = receive(peer)
                    assert header == 0x82 and packet[2:] == text("dynamic") + b"\0"
                    send(peer, 0x90, packet[:2] + b"\0")
                    assert ordinary.read(call)["result"]["structuredContent"]["grantedQos"] == 0
                    call = agent.submit("tools/call", {"name": "mqtt_subscribe", "arguments": {"filter": "dynamic", "qos": 2}})
                    header, packet = receive(peer)
                    assert header == 0x82 and packet[2:] == text("dynamic") + b"\2"
                    send(peer, 0x90, packet[:2] + b"\x80")
                    assert agent.read(call)["result"]["isError"]
                    assert not state("dynamic")["desired"]
                    entry = next(s for s in ordinary.tool("mqtt_subscriptions")["subscriptions"] if s["filter"] == "dynamic")
                    assert entry["state"] == "active" and entry["grantedQos"] == 0
                    call = ordinary.submit("tools/call", {"name": "mqtt_unsubscribe", "arguments": {"filter": "dynamic"}})
                    header, packet = receive(peer)
                    assert header == 0xa2 and packet[2:] == text("dynamic")
                    # A lost UNSUBACK leaves a withdrawal to reconcile in the retained session.
                    assert ordinary.read(call)["result"]["structuredContent"]["status"] == "timeout_unknown"

                for step, resumed in enumerate((True, False, True)):
                    peer, _ = listener.accept()
                    with peer:
                        peer.settimeout(4)
                        assert receive(peer)[0] == 0x10
                        send(peer, 0x20, bytes([int(resumed), 0]))
                        header, packet = receive(peer)
                        if step == 0:
                            assert header == 0xa2 and packet[2:] == text("dynamic")
                            send(peer, 0xb0, packet[:2])
                            wait_until(lambda: state("dynamic")["state"] == "inactive")
                        else:
                            assert header == 0x82 and packet[2:] == text("in") + b"\2"
                            send(peer, 0x90, packet[:2] + (b"\x80" if step == 1 else b"\2"))
                        if step == 1:
                            wait_until(lambda: state("in")["state"] == "rejected")
                            assert state("in")["desired"] and "grantedQos" not in state("in")
                        else:
                            wait_until(lambda: state("in")["state"] == "active")
                            send(peer, 0x32, text("in") + b"\0\x09restored")
                            assert receive(peer) == (0x40, b"\0\x09")
                            assert ordinary.tool("mqtt_wait", timeoutMs=0)["message"]["payload"] == "restored"

    def test_independent_limits(self):
        args = options(self.root, wait=0, commissions=[("in", 1, "first", 0, "true", 300, 256)])
        args[0:0] = ["--max-incoming-payload-bytes", "100"]
        with socket.socket() as listener:
            listener.bind(("127.0.0.1", 0))
            listener.listen()
            listener.settimeout(5)
            with application(self.root, listener.getsockname()[1], "http", MODERN, args) as client:
                peer, _ = listener.accept()
                with peer:
                    peer.settimeout(4)
                    assert receive(peer)[0] == 0x10
                    send(peer, 0x20, b"\0\0")
                    _, packet = receive(peer)
                    send(peer, 0x90, packet[:2] + b"\0")
                    send(peer, 0x31, text("in") + b"x"*101)
                    send(peer, 0x30, text("in") + b"\xff"*100)
                    send(peer, 0x30, text("in") + b'"'*100)
                    wait_until(lambda: client.tool("mqtt_status")["eligible"] == 3)
                    status = client.tool("mqtt_status")
                    assert status["dropped"] == 2 and status["buffered"] == 1
                    assert status["agent"]["retainedSkipped"] == 0 and status["agent"]["rejected"] == 1 and status["agent"]["tooLarge"] == 2
                    assert client.tool("mqtt_wait", timeoutMs=0)["message"]["payload"] == '"'*100

    def test_long_topic_and_envelope(self):
        args = options(self.root, wait=0, policy="display", grants=["in/#"],
                       commissions=[("in/#", 1, "first")])
        args[args.index("--subscribe") + 1] = "in/#"
        args[0:0] = ["--maximum-output-bytes", "16384"]
        with broker(self.root) as (publisher, port, _), application(self.root, port, "http", MODERN, args) as client:
            wait_until(lambda: client.tool("mqtt_status")["connected"] and client.tool("mqtt_status")["pending"] == 0)
            send(publisher, 0x30, text("in") + b"initial")
            send(publisher, 0x30, text("in") + b"x" * 8000)
            send(publisher, 0x30, text("in/" + "x" * 7900) + b"next")
            wait_until(lambda: client.tool("mqtt_status")["eligible"] == 3)
            status = client.tool("mqtt_status")
            assert status["dropped"] == 2 and status["buffered"] == 1
            assert status["agent"]["offered"] == status["agent"]["rejected"] == 3
            latest = client.call("resources/read", {"uri": "mqtt://latest/topic-in"})
            assert json.loads(latest["contents"][0]["text"])["message"]["payload"] == "initial"

    def test_startup_deadline(self):
        with broker(self.root) as (publisher, port, _):
            args = options(self.root, wait=250)
            with application(self.root, port, "http", MODERN, args) as client:
                status = client.tool("mqtt_status")
                assert status["mcpReady"] and not status["connected"]
                wait_until(lambda: client.tool("mqtt_status")["connected"] and client.tool("mqtt_status")["pending"] == 0)
                send(publisher, 0x30, text("in") + b"waiting")
                assert client.tool("mqtt_wait")["message"]["payload"] == "waiting"
                assert client.tool("mqtt_status")["agent"]["rejected"] == 1

    def test_listen_all(self):
        # Give only this child a two-address name when a private mount namespace is available.
        hosts = self.root / "hosts"
        hosts.write_text("127.0.0.1 multi.test\n127.0.0.2 multi.test\n")
        prefix = ["bwrap", "--die-with-parent", "--ro-bind", "/", "/", "--dev", "/dev", "--bind", str(self.root), str(self.root),
                  "--ro-bind", str(hosts), "/etc/hosts", "--"]
        multiple = shutil.which("bwrap") and subprocess.run([*prefix, "true"], timeout=4, capture_output=True).returncode == 0
        host = "multi.test" if multiple else "localhost"
        token = self.root / "token"
        token.write_text("ordinary")
        with socket.socket() as reservation, socket.socket() as mqtt, socket.socket(socket.AF_UNIX) as frontend:
            reservation.bind(("127.0.0.1", 0))
            port = reservation.getsockname()[1]
            reservation.close()
            mqtt.bind(("127.0.0.1", 0))
            frontend.bind(str(self.root / "bridge"))
            for listener in (frontend, mqtt):
                listener.listen()
                listener.settimeout(5)
            cmd = [sys.argv[2], "--config-file", "/dev/null",
                   "in-mqtt", "remote", "--port", str(mqtt.getsockname()[1]),
                   "mcp", "--transport", "http", "--token-file", str(token), *options(self.root, wait=350),
                   "mcp-http", "socket", "--listen-all", "local", "--host", host, "--port", str(port)]
            log = self.root / "listen.log"
            info = self.root / "namespace.json"
            with log.open("w") as output, info.open("w") as metadata:
                if multiple:
                    cmd = [*prefix[:-1], "--info-fd", str(metadata.fileno()), "--", *cmd]
                proc = subprocess.Popen(cmd, cwd=self.root, stdout=output, stderr=output, pass_fds=(metadata.fileno(),),
                                        env=dict(os.environ, XDG_CONFIG_HOME=str(self.root), XDG_STATE_HOME=str(self.root)))
                try:
                    with frontend.accept()[0] as bridge_peer:
                        assert not select.select([mqtt], [], [], 0.05)[0]
                        for address in ("127.0.0.1", "127.0.0.2") if multiple else ("127.0.0.1",):
                            with socket.create_connection((address, port), timeout=2):
                                pass
                        with mqtt.accept()[0] as peer:
                            peer.settimeout(3)
                            assert receive(peer)[0] == 0x10
                            assert not select.select([frontend, mqtt], [], [], 0.2)[0]
                            assert proc.poll() is None
                            # After the first connection, native reconnect still works independently.
                            bridge_peer.close()
                            with frontend.accept()[0]:
                                assert not select.select([mqtt], [], [], 0.1)[0]
                except BaseException:
                    sys.stderr.write(log.read_text())
                    raise
                finally:
                    if proc.poll() is None:
                        if multiple and info.stat().st_size:
                            os.kill(json.loads(info.read_text())["child-pid"], signal.SIGTERM)
                        else:
                            proc.terminate()
                    proc.wait(timeout=5)
                assert proc.returncode == 256 - signal.SIGTERM, (proc.returncode, log.read_text())
            messages = log.read_text()
            assert messages.count("MCP ready on") == (2 if multiple else 1), messages
            assert messages.count("Starting agent with initial MQTT wait 350 ms") == 1, messages
            assert messages.count("Initial inference deadline expired") == 1, messages
            print("Successful --listen-all addresses", messages.count("MCP ready on"))

    def test_private_respawn(self):
        child = self.root / "child.py"
        child.write_text("with open('attempts', 'a') as log:\n    log.write('launch\\n')\n")
        attempts = self.root / "attempts"
        args = options(self.root, wait=0)
        args[args.index("agent-unix"):] = ["--agent-respawn-limit", "1", "agent-stdio", "--disabled=false",
                                          "remote", "--exec", f"{sys.executable} {child}"]
        with broker(self.root) as (_, port, _), application(self.root, port, "http", MODERN, args) as client:
            wait_until(lambda: attempts.exists() and len(attempts.read_text().splitlines()) >= 3)
            assert client.tool("mqtt_status")["connected"]

    def test_private_respawn_stability(self):
        child = self.root / "crash.py"
        child.write_text("""import os, signal, time
from pathlib import Path
attempts = Path("attempts")
with attempts.open("a") as log:
    print(time.monotonic(), file=log)
if len(attempts.read_text().splitlines()) == 4:
    time.sleep(2.2)
    Path("crash").write_text(str(time.monotonic()))
os.kill(os.getpid(), signal.SIGKILL)
""")
        attempts = self.root / "attempts"
        args = options(self.root, wait=0)
        args[args.index("agent-unix"):] = ["--agent-respawn-limit", "2", "agent-stdio", "--disabled=false",
                                          "remote", "--exec", f"{sys.executable} {child}"]
        with broker(self.root) as (_, port, _), application(self.root, port, "http", MODERN, args) as client:
            for count in range(1, 6):
                wait_until(lambda: attempts.exists() and attempts.read_text().count("\n") >= count)
            starts = list(map(float, attempts.read_text().splitlines()))
            crash = float((self.root / "crash").read_text())
            assert 0.9 <= starts[1] - starts[0] < 1.9, starts
            assert 1.9 <= starts[2] - starts[1] < 3 and 1.9 <= starts[3] - starts[2] < 3, starts
            assert crash - starts[3] >= 2 and 0.9 <= starts[4] - crash < 1.9, (starts, crash)
            assert client.tool("mqtt_status")["connected"]

    def test_permanent_initial_error(self):
        with socket.socket(socket.AF_UNIX) as listener, socket.socket() as mqtt:
            listener.bind(str(self.root / "bridge"))
            mqtt.bind(("127.0.0.1", 0))
            listener.listen()
            listener.settimeout(5)
            mqtt.listen()
            with application(self.root, mqtt.getsockname()[1], "http", MODERN, options(self.root, wait=-1), failure=True) as client:
                with listener.accept()[0] as peer, peer.makefile("rwb", buffering=0) as stream:
                    peer.settimeout(5)
                    for frame in (dict(kind="bridge.connection", event="opened", connectionId="agent", role="controller"),
                                  dict(kind="bridge.controller", controllerConnectionId="agent"),
                                  dict(kind="bridge.provider", state="ready", providerGeneration=1)):
                        stream.write(json.dumps(frame).encode() + b"\n")
                    request = json.loads(stream.readline())["payload"]
                    assert request["method"] == "thread/read"
                    reply = dict(kind="appserver", payload=dict(id=request["id"], error=dict(code=-32602, message="missing")))
                    stream.write(json.dumps(reply).encode() + b"\n")
                    assert client.process.wait(timeout=4) == 1
                    assert not select.select([mqtt], [], [], 0.1)[0]

    def test_intersection(self):
        for first, second, overlap in (("a/#", "a", True), ("a/+", "a/", True), ("a/+", "a", False),
                                      ("#", "$SYS/#", False), ("+/x", "a/+", True), ("a/#", "b/#", False),
                                      ("+", "/#", False), ("/#", "+/#", True)):
            with self.subTest(first=first, second=second):
                args = options(self.root, grants=[first, second], commissions=[
                    (first, 1, "one"), (second, 2, "two")], publish=False)
                if overlap:
                    token = self.root / "token"
                    token.write_text("fixture")
                    proc = subprocess.run([sys.argv[2], "--config-file", "/dev/null", "mcp", "--transport", "http",
                                           "--token-file", str(token), *args], cwd=self.root, timeout=4, capture_output=True)
                    assert proc.returncode == 1 and f"Overlapping commissions {second} and {first}".encode() in proc.stderr + proc.stdout
                else:
                    with application(self.root, 1, "http", MODERN, args) as client:
                        assert not client.tool("mqtt_status")["connected"]


if __name__ == "__main__":
    signal.pthread_sigmask(signal.SIG_UNBLOCK, {signal.SIGTERM})
    unittest.main(argv=[sys.argv[0], *sys.argv[3:]])
