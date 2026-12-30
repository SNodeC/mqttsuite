"""Public MQTT, HTTP and bridge JSONL boundaries with an isolated broker."""
import json
import os
from pathlib import Path
import select
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import unittest

from broker_smoke import broker, exact, receive, send, text
from socket_directory import socket_directory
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


def options(root, stdio=False, **settings):
    config = root / "agent.json"
    credentials = []
    if not stdio:
        token = root / "agent-token"
        token.write_text("agent\n")
        credentials = ["--agent-token-file", str(token)]
    policy = dict(conversation="alpha", policy="turn", intervalMs=100, allowSubscribe=["in", "only", "+", "out", "dynamic"],
                  commissions=[dict(source=7, filter="in", name="greenhouse"), dict(source=8, filter="only", name="pump")])
    policy.update(settings)
    config.write_text(json.dumps(policy))
    return ["--agent-config", str(config), *credentials, "--allow-publish", "out",
            "--subscribe", "in", "--resource", "in", "--allow-subscribe", "dynamic", "--max-messages", "1",
            "agent-unix", "remote", "--sun-path", str(root / "bridge")]


def bridge(listener, shared=False):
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
    if shared:
        write(kind="bridge.controller", controllerConnectionId="operator", autonomousConnectionIds=[])
        assert json.loads(stream.readline()) == {"kind": "bridge.controller", "action": "claimAutonomous", "threadId": "alpha"}
        write(kind="bridge.controller", controllerConnectionId="operator", autonomousConnectionIds=["agent"])
    else:
        write(kind="bridge.controller", controllerConnectionId=None)
        assert json.loads(stream.readline()) == {"kind": "bridge.controller", "action": "claim"}
        write(kind="bridge.controller", controllerConnectionId="agent")
    write(kind="bridge.provider", state="ready", providerGeneration=1)
    idle = {"thread": {"id": "alpha", "status": {"type": "idle"}}}
    assert reply("thread/read", idle) == {"threadId": "alpha"}
    if not shared:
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


class Fixture(unittest.TestCase):
    def setUp(self):
        work = socket_directory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)


class Distribution(Fixture):
    def test_stdio_agent(self):
        for revision in (LEGACY, MODERN):
            with self.subTest(revision=revision), tempfile.TemporaryDirectory(dir=self.root) as work:
                root = Path(work)
                with socket.socket(socket.AF_UNIX) as listener, broker(root) as (publisher, port, _):
                    listener.bind(str(root / "bridge"))
                    listener.listen()
                    listener.settimeout(4)
                    args = options(root, stdio=True, startupMs=-1)
                    with application(root, port, "stdio", revision, args) as agent:
                        stream, turn = bridge(listener)
                        with stream:
                            def ready():
                                return any(s["filter"] == "in" and s["state"] == "active" and s["source"] == 7
                                           for s in agent.tool("mqtt_subscriptions")["subscriptions"])

                            wait_until(ready)
                            status = agent.tool("mqtt_status")
                            assert status["agent"]["bindingReady"] and "buffered" not in status
                            assert not agent.call("resources/list")["resources"]
                            assert not agent.call("resources/templates/list")["resourceTemplates"]
                            uri = {"uri": "mqtt://latest/topic-in"}
                            assert "error" in agent.read(agent.submit("resources/read", uri))
                            for name in ("mqtt_wait", "mqtt_peek"):
                                assert agent.call("tools/call", {"name": name, "arguments": {}})["isError"]
                            assert agent.tool("mqtt_subscribe", filter="dynamic")["status"] == "acknowledged"
                            assert agent.tool("mqtt_unsubscribe", filter="dynamic")["status"] == "acknowledged"
                            send(publisher, 0x30, text("in") + b"stdio")
                            assert turn("greenhouse")["payload"] == "stdio"
                            wait_until(lambda: agent.tool("mqtt_status")["agent"]["started"] == 1)

    def test_shared_conversation(self):
        with socket.socket(socket.AF_UNIX) as listener, broker(self.root) as (publisher, port, _):
            listener.bind(str(self.root / "bridge"))
            listener.listen()
            listener.settimeout(4)
            args = options(self.root, stdio=True, startupMs=-1)
            with application(self.root, port, "stdio", MODERN, args) as agent:
                stream, turn = bridge(listener, shared=True)
                with stream:
                    def status():
                        return agent.tool("mqtt_status")["agent"]

                    wait_until(lambda: any(s["filter"] == "in" and s["state"] == "active"
                                           for s in agent.tool("mqtt_subscriptions")["subscriptions"]))
                    before = status()
                    self.assertTrue(before["controller"] and before["bindingReady"])
                    send(publisher, 0x30, text("in") + b"shared")
                    self.assertEqual(turn("greenhouse")["payload"], "shared")
                    for owner in (None, "next"):
                        event = dict(kind="bridge.controller", controllerConnectionId=owner, autonomousConnectionIds=["agent"])
                        stream.write(json.dumps(event).encode() + b"\n")
                    completed = {"method": "turn/completed",
                                 "params": {"threadId": "alpha", "turn": {"id": "t", "status": "completed"}}}
                    stream.write(json.dumps(dict(kind="appserver", payload=completed)).encode() + b"\n")
                    wait_until(lambda: status()["completed"] == 1)
                    after = status()
                    self.assertTrue(after["controller"] and after["bindingReady"])
                    self.assertEqual(after["generation"], before["generation"])
                    self.assertEqual((after["started"], after["discarded"], after["unresolved"]), (1, 0, 0))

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
        args = ["--maximum-output-bytes", "16384", *options(self.root, startupMs=0)]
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
            args = options(self.root, commissions=[], allowSubscribe=["dynamic"])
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

        invalid(["--agent-token-file", str(token)], b"Agent requires HTTP(S)")
        invalid(["--agent-config", str(token)], b"--agent-token-file")
        invalid(["--agent-config", str(token), "--agent-token-file", str(token)], b"credentials must differ")
        invalid(options(self.root, allowSubscribe=["in/#"]), b"No exact agent grant for in")
        invalid(options(self.root, commissions=[dict(source=3, name="fan", filter="out")]), b"intersects publication grant")
        invalid(options(self.root, capacity=1025), b"Invalid agent setting capacity")
        command = [sys.argv[2], "--config-file", "/dev/null", "mcp", "--transport", "stdio"]
        invalid(options(self.root), b"stdio with --agent-config only")

    def test_retained_resubscribe(self):
        with broker(self.root) as (publisher, port, _):
            send(publisher, 0x31, text("in") + b"snapshot")
            send(publisher, 0xc0, b"")
            assert receive(publisher) == (0xd0, b"")
            for retained in (False, True):
                args = options(self.root, startupMs=0,
                               commissions=[dict(source=1, name="meter", filter="in", retained=retained)])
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
        args = options(self.root, startupMs=0) + ["session", "--retain-session", "--session-store", str(self.root / "state")]
        with broker(self.root) as (publisher, port, _):
            for run in range(3):
                with application(self.root, port, "http", MODERN, args) as ordinary:
                    agent = role(ordinary)

                    def subscriptions():
                        return {s["filter"]: s for s in agent.tool("mqtt_subscriptions")["subscriptions"]}

                    wait_until(lambda: ordinary.tool("mqtt_status")["connected"] and subscriptions()["in"]["state"] == "active")
                    if run == 0:
                        agent.tool("mqtt_subscribe", filter="dynamic", qos=2)
                        identity = subscriptions()["dynamic"]["source"]
                    elif run == 1:
                        wait_until(lambda: subscriptions()["dynamic"]["state"] == "active")
                        assert subscriptions()["dynamic"]["source"] == identity and subscriptions()["dynamic"]["grantedQos"] == 2
                        send(publisher, 0x30, text("dynamic") + b"restored")
                        wait_until(lambda: ordinary.tool("mqtt_status")["agent"]["rejected"] == 1)
                        assert ordinary.tool("mqtt_status")["eligible"] == 0
                        agent.tool("mqtt_unsubscribe", filter="dynamic")
                    else:
                        assert not subscriptions()["dynamic"]["desired"]

    def test_local_refusal(self):
        # A resumed session waiting for every possible PUBCOMP has no free
        # packet identifier. The sender must fail before emitting a packet.
        releases = range(1, 65536)
        stored = json.dumps({"pubrel_map": [{"packet_identifier": i, "sequence": i} for i in releases]})
        expected = b"".join(b"\x62\x02" + i.to_bytes(2, "big") for i in releases)
        for transport in ("stdio", "http"):
            with self.subTest(transport=transport), tempfile.TemporaryDirectory(dir=self.root) as work:
                root = Path(work)
                session = root / "state"
                session.write_text(stored)
                saved = root / "state.commissions"
                args = options(root, stdio=transport == "stdio", startupMs=-1, commissions=[], allowSubscribe=["dynamic", "in"])
                args[args.index("--subscribe")] = "--allow-subscribe"
                args[0:0] = ["--ack-timeout-ms", "1500"]
                args += ["session", "--retain-session", "--session-store", str(session)]
                with socket.socket() as listener, socket.socket(socket.AF_UNIX) as control:
                    listener.bind(("127.0.0.1", 0))
                    control.bind(str(root / "bridge"))
                    for server in (listener, control):
                        server.listen()
                        server.settimeout(8)

                    for restart in (False, True):
                        with application(root, listener.getsockname()[1], transport, MODERN, args) as client:
                            agent = client if transport == "stdio" else role(client)
                            stream, _ = bridge(control)
                            peer, _ = listener.accept()
                            with peer, stream:
                                peer.settimeout(8)
                                assert receive(peer)[0] == 0x10
                                send(peer, 0x20, b"\0\0" if restart else b"\1\0")

                                def state():
                                    return agent.tool("mqtt_subscriptions")["subscriptions"][0]

                                def counters():
                                    return agent.tool("mqtt_status")["agent"]

                                def refused(method):
                                    result = agent.call("tools/call", {"name": method, "arguments": {"filter": "dynamic"}})
                                    assert result["isError"] and result["content"][0]["text"] == "Exhausted", result
                                    assert not state()["desired"] and "source" not in state()
                                    assert all(c["filter"] != "dynamic" for c in json.loads(saved.read_text()))

                                def ignored():
                                    send(peer, 0x32, text("dynamic") + b"\0\1ignored")
                                    assert receive(peer) == (0x40, b"\0\1")
                                    assert counters()["matched"] == counters()["offered"] == 0

                                if restart:
                                    # Drain the resumed MQTT stream before requesting status, as on first connection.
                                    assert exact(peer, len(expected) - 4) == expected[4:]
                                    wait_until(lambda: agent.tool("mqtt_status")["connected"])
                                    assert not state()["desired"] and "source" not in state()
                                    assert all(c["filter"] != "dynamic" for c in json.loads(saved.read_text()))
                                    ignored()
                                else:
                                    assert exact(peer, len(expected)) == expected
                                    refused("mqtt_subscribe")
                                    assert counters()["rejectedCommissions"] == 1

                                    # Release one slot and commission a real SDK source.
                                    send(peer, 0x70, b"\0\1")
                                    ignored()
                                    call = agent.submit("tools/call", {"name": "mqtt_subscribe", "arguments": {"filter": "dynamic"}})
                                    header, packet = receive(peer)
                                    assert header == 0x82 and packet[2:-1] == text("dynamic")
                                    send(peer, 0x90, packet[:2] + b"\0")
                                    assert agent.read(call)["result"]["structuredContent"]["status"] == "acknowledged"
                                    assert json.loads(saved.read_text())[0]["source"] == state()["source"]
                                    send(peer, 0x30, text("dynamic") + b"waiting")
                                    request = json.loads(stream.readline())["payload"]
                                    assert request["method"] == "thread/read"

                                    # Withhold SUBACK so withdrawal runs out of IDs too.
                                    result = agent.tool("mqtt_subscribe", filter="in")
                                    header, pending = receive(peer)
                                    assert result["status"] == "timeout_unknown" and header == 0x82
                                    refused("mqtt_unsubscribe")
                                    assert state()["state"] == "unavailable"
                                    idle = {"thread": {"id": "alpha", "status": {"type": "idle"}}}
                                    stream.write(json.dumps({"kind": "appserver", "payload": {"id": request["id"], "result": idle}}).encode() + b"\n")
                                    send(peer, 0x30, text("dynamic") + b"withdrawn")
                                    wait_until(lambda: counters()["ineligible"] == 1 and counters()["discarded"] == 1)
                                    assert counters()["started"] == 0
                                    send(peer, 0x90, pending[:2] + b"\x80")
                                    wait_until(lambda: counters()["rejectedCommissions"] == 2)
                                    assert json.loads(saved.read_text()) == []

    def test_operations(self):
        args = options(self.root, startupMs=0, allowSubscribe=["in", "dynamic"],
                       commissions=[dict(source=1, name="source", filter="in", qos=2)])
        args[0:0] = ["--ack-timeout-ms", "1500"]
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
        args = options(self.root, startupMs=0, commissions=[dict(filter="in", name="first", source=1,
                       retained=True, rawBytes=300, documentBytes=256)])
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
        args = options(self.root, startupMs=0, policy="display", allowSubscribe=["in/#"],
                       commissions=[dict(filter="in/#", name="first", source=1, documentBytes=8192)])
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

    def test_indefinite_startup(self):
        token = self.root / "token"
        token.write_text("ordinary")
        ready = b'{"kind":"bridge.provider","state":"ready","providerGeneration":1}\n'
        lost = b'{"kind":"bridge.provider","state":"disconnected","providerGeneration":1}\n'
        with socket.socket(socket.AF_UNIX) as frontend, socket.socket() as mqtt:
            frontend.bind(str(self.root / "bridge"))
            mqtt.bind(("127.0.0.1", 0))
            for listener in (frontend, mqtt):
                listener.listen()
                listener.settimeout(4)
            for case in ("loss", "refused", "creation"):
                with self.subTest(case=case):
                    creating = case == "creation"
                    args = options(self.root, startupMs=-1, conversation="new" if creating else "alpha", workspace=str(self.root))
                    command = [sys.argv[2], "--config-file", "/dev/null", "in-mqtt", "remote", "--port", str(mqtt.getsockname()[1]),
                               "mcp", "--transport", "http", "--token-file", str(token), *args, "mcp-http", "local", "--port", "0"]
                    with subprocess.Popen(command, cwd=self.root, stdout=subprocess.PIPE, stderr=subprocess.STDOUT) as proc:
                        try:
                            with frontend.accept()[0] as peer, peer.makefile("rb") as stream:
                                peer.settimeout(4)
                                peer.sendall(b'{"kind":"bridge.connection","event":"opened","connectionId":"a","role":"controller"}\n' + ready)
                                request = json.loads(stream.readline())["payload"]
                                assert request["method"] == ("thread/start" if creating else "thread/read")
                                error = dict(code=-123 if case == "refused" else -32002, message="unavailable")
                                response = json.dumps(dict(kind="appserver", payload=dict(id=request["id"], error=error))).encode() + b"\n"
                                if case == "loss":
                                    # Let the observation callback run while the old provider still appears ready.
                                    peer.sendall(response)
                                    assert not select.select([peer, mqtt], [], [], 0.2)[0]
                                    peer.sendall(lost + b'{"kind":"bridge.provider","state":"ready","providerGeneration":2}\n')
                                    check = json.loads(stream.readline())["payload"]
                                    assert check["method"] == "thread/read" and check["params"] == {"threadId": "alpha"}
                                    idle = dict(thread=dict(id="alpha", status=dict(type="idle")))
                                    peer.sendall(json.dumps(dict(kind="appserver", payload=dict(id=check["id"], result=idle))).encode() + b"\n")
                                    with mqtt.accept()[0] as broker_peer:
                                        broker_peer.settimeout(4)
                                        assert receive(broker_peer)[0] == 0x10
                                else:
                                    peer.sendall(lost if creating else response + lost)
                                    output, _ = proc.communicate(timeout=4)
                                    reason = b"creation unresolved" if creating else b"thread/read refused"
                                    assert proc.returncode == 1 and b"Agent startup failed: " + reason in output, output
                                    assert not select.select([mqtt], [], [], 0)[0]
                        finally:
                            proc.terminate()

    def test_intersection(self):
        for first, second, overlap in (("a/#", "a", True), ("a/+", "a/", True), ("a/+", "a", False),
                                      ("#", "$SYS/#", False), ("+/x", "a/+", True), ("a/#", "b/#", False),
                                      ("+", "/#", False), ("/#", "+/#", True)):
            with self.subTest(first=first, second=second):
                args = options(self.root, allowSubscribe=[first, second], commissions=[
                    dict(filter=first, name="one", source=1), dict(filter=second, name="two", source=2)])
                del args[4:6]
                if overlap:
                    token = self.root / "token"
                    token.write_text("fixture")
                    proc = subprocess.run([sys.argv[2], "--config-file", "/dev/null", "mcp", "--transport", "http",
                                           "--token-file", str(token), *args], cwd=self.root, timeout=4, capture_output=True)
                    assert proc.returncode == 1 and f"Overlapping commissions {second} and {first}".encode() in proc.stderr + proc.stdout
                else:
                    with socket.socket() as offline:
                        offline.bind(("127.0.0.1", 0))
                        with application(self.root, offline.getsockname()[1], "http", MODERN, args) as client:
                            assert not client.tool("mqtt_status")["connected"]


class Qualification(Fixture):
    def test_two_listeners_start_once(self):
        # Resolve one HTTP host to two loopback addresses only in this process.
        hosts = self.root / "hosts"
        hosts.write_text("127.0.0.1 listeners.test\n127.0.0.2 listeners.test\n")
        prefix = ["bwrap", "--die-with-parent", "--ro-bind", "/", "/", "--dev", "/dev", "--ro-bind", str(hosts), "/etc/hosts",
                  "--bind", str(self.root), str(self.root), "--"]
        if not shutil.which("bwrap") or subprocess.run([*prefix, "true"], capture_output=True, timeout=4).returncode:
            self.skipTest("two loopback addresses require a private hosts file")

        token = self.root / "token"
        token.write_text("ordinary")
        with socket.socket() as frontend, socket.socket() as mqtt, socket.socket() as reservation:
            for listener in (frontend, mqtt):
                listener.bind(("127.0.0.1", 0))
                listener.listen()
                listener.settimeout(4)
            reservation.bind(("127.0.0.1", 0))
            port = reservation.getsockname()[1]
            reservation.close()
            command = [*prefix, sys.argv[2], "--config-file", "/dev/null", "in-mqtt", "remote", "--port", str(mqtt.getsockname()[1]),
                       "mcp", "--transport", "http", "--token-file", str(token), *options(self.root, startupMs=0, transport="tcp4"),
                       "agent-tcp4", "remote", "--port", str(frontend.getsockname()[1]),
                       "mcp-http", "socket", "--listen-all", "local", "--host", "listeners.test", "--port", str(port)]
            env = dict(os.environ, HOME=str(self.root), XDG_CONFIG_HOME=str(self.root), XDG_STATE_HOME=str(self.root))
            with subprocess.Popen(command, cwd=self.root, env=env, start_new_session=True) as proc:
                try:
                    with frontend.accept()[0], mqtt.accept()[0] as peer:
                        peer.settimeout(4)
                        assert receive(peer)[0] == 0x10
                        for address in ("127.0.0.1", "127.0.0.2"):
                            with socket.create_connection((address, port), timeout=2):
                                pass
                        extra = select.select([frontend, mqtt], [], [], 0.3)[0]
                        assert not extra, ("duplicate bridge", frontend in extra, "duplicate MQTT", mqtt in extra)
                finally:
                    if proc.poll() is None:
                        os.killpg(proc.pid, signal.SIGTERM)

    def test_startup_deadline(self):
        with broker(self.root) as (publisher, port, _):
            args = options(self.root, startupMs=250)
            with application(self.root, port, "http", MODERN, args) as client:
                status = client.tool("mqtt_status")
                assert status["mcpReady"] and not status["connected"]
                wait_until(lambda: client.tool("mqtt_status")["connected"] and client.tool("mqtt_status")["pending"] == 0)
                send(publisher, 0x30, text("in") + b"waiting")
                assert client.tool("mqtt_wait")["message"]["payload"] == "waiting"
                assert client.tool("mqtt_status")["agent"]["rejected"] == 1


if __name__ == "__main__":
    signal.pthread_sigmask(signal.SIG_UNBLOCK, {signal.SIGTERM})
    unittest.main(argv=[sys.argv[0], *sys.argv[3:]])
