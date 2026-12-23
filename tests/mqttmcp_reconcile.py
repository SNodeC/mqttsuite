"""Controlled MQTT acknowledgements and T8 local refusal at the SDK send boundary."""
from contextlib import contextmanager, ExitStack
import json
from pathlib import Path
import select
import signal
import socket
import subprocess
import sys
import tempfile
import unittest

from mqttmcp_agent import MODERN, application, options, receive, role, send, text, wait_until


class Reconcile(unittest.TestCase):
    def setUp(self):
        stack = ExitStack()
        self.addCleanup(stack.close)
        self.root = Path(stack.enter_context(tempfile.TemporaryDirectory()))
        self.store = self.root / "session.commissions"
        self.listener = stack.enter_context(socket.socket())
        self.listener.bind(("127.0.0.1", 0))
        self.listener.listen()
        self.listener.settimeout(6)
        self.stack = stack

    @contextmanager
    def refuse(self, method="Subscribe", sabotage=False):
        marker = self.root / "armed"
        marker.unlink(missing_ok=True)
        args = ["gdb", "-nx", "-batch", "-iex", "set auto-load off", "-iex", "set debuginfod enabled off",
                "-p", str(self.user.process.pid), "-ex", "set confirm off",
                "-ex", "tbreak iot::mqtt::client::Mqtt::send" + method, "-ex", "shell touch armed", "-ex", "continue"]
        if sabotage:
            args += ["-ex", "shell mkdir session.commissions.tmp"]
        args += ["-ex", "return (long long)5", "-ex", "print/x $rax", "-ex", "detach"]
        with subprocess.Popen(args, cwd=self.root, stdout=subprocess.PIPE, stderr=subprocess.STDOUT) as debugger:
            try:
                wait_until(lambda: marker.exists() or debugger.poll() is not None)
                assert debugger.poll() is None, debugger.stdout.read()
                yield
                output = debugger.communicate(timeout=6)[0]
                assert b"0x5\n" in output and b"hit Temporary breakpoint" in output, output
                assert not select.select([self.peer], [], [], 0.06)[0]
                assert self.user.tool("mqtt_status")["pending"] == 0
            finally:
                if debugger.poll() is None:
                    debugger.kill()
        if sabotage:
            (self.root / "session.commissions.tmp").rmdir()

    def start(self, configured=None, timeout=10000):
        args = options(self.root, wait=0, grants=["dynamic"], commissions=[] if configured is None else
                       [("dynamic", 7, "input", configured, "false", 8192, 8192)])
        args = args[:args.index("--subscribe")] + args[args.index("--allow-subscribe"):]
        args[:0] = ["--ack-timeout-ms", str(timeout)]
        args += ["session", "--retain-session", "--session-store", str(self.root / "session")]
        self.process = application(self.root, self.listener.getsockname()[1], "http", MODERN, args)
        self.user = self.stack.enter_context(self.process)
        self.agent = role(self.user)
        self.accept()

    def accept(self):
        self.peer = self.stack.enter_context(self.listener.accept()[0])
        self.peer.settimeout(4)
        assert receive(self.peer)[0] == 0x10

    def connack(self, present=False):
        send(self.peer, 0x20, bytes([int(present), 0]))
        wait_until(lambda: self.user.tool("mqtt_status")["connected"])

    def view(self, agent=True):
        return (self.agent if agent else self.user).tool("mqtt_subscriptions")["subscriptions"][0]

    def submit(self, agent=True, qos=2):
        args = {"filter": "dynamic"}
        if qos is not None:
            args["qos"] = qos
        client = self.agent if agent else self.user
        handle = client.submit("tools/call", {"name": "mqtt_unsubscribe" if qos is None else "mqtt_subscribe", "arguments": args})
        return lambda: client.read(handle)["result"]

    def ack(self, target=2, grant=2):
        header, packet = receive(self.peer)
        self.assertEqual((header, packet[2:]), (0xa2, text("dynamic")) if target is None else (0x82, text("dynamic") + bytes([target])))
        send(self.peer, 0xb0 if target is None else 0x90, packet[:2] + (b"" if target is None else bytes([grant])))

    def commit(self, agent=True, qos=2):
        read = self.submit(agent, qos)
        self.ack(qos, qos)
        assert read()["structuredContent"]["status"] == "acknowledged"

    def check_projection(self, reply, status, agent=True):
        state = reply["structuredContent"]
        self.assertEqual(state["status"], status)
        projected = {k: v for k, v in state.items() if k not in ("status", "packetId", "committed", "operationRevision")}
        self.assertEqual(dict(projected, filter="dynamic"), self.view(agent))
        self.assertFalse(state["desired"])
        self.assertEqual(state["state"], "inactive")
        self.assertEqual(state["effectiveQos"], 1)
        return state

    def test_shared_withdrawal(self):
        self.start()
        self.connack()
        self.commit(False, 1)
        self.assertEqual(self.submit(qos=1)()["structuredContent"]["status"], "acknowledged")
        with self.subTest("immediate"):
            self.check_projection(self.submit(qos=None)(), "acknowledged")
        with self.subTest("idempotent"):
            self.check_projection(self.submit(qos=None)(), "committed")
        self.submit(qos=1)()
        with self.subTest("ordinary"):
            self.check_projection(self.submit(False, None)(), "acknowledged", False)

    def test_withdrawal_projection(self):
        for path in ("acknowledged", "timeout_unknown", "refused", "disconnected_unknown"):
            with self.subTest(path=path), ExitStack() as stack:
                self.stack = stack
                self.start(timeout=500 if path == "timeout_unknown" else 10000)
                self.connack()
                self.commit(False, 1)
                self.commit()
                read = self.submit(qos=None)
                if path in ("acknowledged", "refused"):
                    self.ack(1, 0 if path == "acknowledged" else 128)
                else:
                    self.assertEqual(receive(self.peer)[1][2:], text("dynamic") + b"\x01")
                    if path == "disconnected_unknown":
                        self.peer.close()
                state = self.check_projection(read(), "committed" if path == "refused" else path)
                self.assertEqual((state["appliedQos"], state["grantedQos"]), (1, 0) if path == "acknowledged" else (2, 2))
                self.assertEqual(state["pending"], path == "timeout_unknown")
                self.assertEqual(state["reconciliationOutstanding"], path == "disconnected_unknown")
                if path == "disconnected_unknown":
                    self.assertEqual(self.view(False)["state"], "unavailable")

    def test_withdrawal(self):
        self.start()
        self.connack()
        self.commit()
        with self.refuse("Unsubscribe"):
            result = self.submit(qos=None)()
        retry = self.submit(qos=None)()
        print("withdrawal", result, retry, self.view(), flush=True)
        assert json.loads(self.store.read_text()) == [] and not self.view()["desired"]
        for answer in (result, retry):
            state = answer["structuredContent"]
            assert not state["desired"] and "owner" not in state
            assert state["committed"] and state["reconciliationOutstanding"] and not state["pending"]
            assert state["revision"] == self.view()["revision"]
        self.peer.close()
        self.accept()
        self.connack(True)
        self.ack(None)
        wait_until(lambda: self.view()["state"] == "inactive")

    def test_newer_demand(self):
        for agent in (True, False):
            with self.subTest(agent=agent), ExitStack() as stack:
                self.stack = stack
                self.start()
                self.connack()
                self.commit()
                with self.refuse("Unsubscribe"):
                    self.submit(qos=None)()
                result = self.submit(agent, 2)()
                assert result["structuredContent"]["grantedQos"] == 2, result
                self.peer.close()
                self.accept()
                self.connack(True)
                assert not select.select([self.peer], [], [], 0.2)[0] and self.view(agent)["desired"]
                self.commit(agent, None)

    def test_rollback(self):
        self.start()
        self.connack()
        for agent in (False, True):
            with self.refuse():
                result = self.submit(agent)()
                assert result["isError"] and not result["structuredContent"]["committed"]
            assert not self.view(agent)["desired"] and json.loads(self.store.read_text()) == []
            self.commit(agent)
            if agent:
                assert self.view()["source"] == 2
            else:
                with self.refuse("Unsubscribe"):
                    assert self.submit(False, None)()["isError"]
                assert self.view(False)["desired"] and self.view(False)["grantedQos"] == 2
                self.commit(False, None)

    def test_recovery(self):
        for restored in (False, True):
            with self.subTest(restored=restored), ExitStack() as stack:
                self.stack = stack
                if restored:
                    with ExitStack() as first:
                        self.stack = first
                        self.start()
                        self.connack()
                        self.commit()
                    self.stack = stack
                self.start(None if restored else 2)
                with self.refuse():
                    self.connack(restored)
                state = self.view()
                send(self.peer, 0x30, text("dynamic") + b"admitted")
                wait_until(lambda: self.user.tool("mqtt_status")["agent"]["offered"] == 1)
                assert state["desired"] and state["source"] == (1 if restored else 7)
                assert state["owner"] == ("agent" if restored else "configuration") and state["state"] == "unavailable"
                assert bool(json.loads(self.store.read_bytes())) == restored
                if not restored:
                    assert self.submit(qos=None)()["isError"]
                self.peer.close()
                self.accept()
                self.connack(True)
                self.ack(2, 0)
                wait_until(lambda: self.view()["state"] == "active")
                self.peer.close()
                self.accept()
                self.connack(True)
                assert not select.select([self.peer], [], [], 0.2)[0]
                assert state["reconciliationOutstanding"] and not state["pending"]
                assert self.view()["appliedQos"] == 2 and self.view()["grantedQos"] == 0
                if restored:
                    with self.refuse("Unsubscribe"):
                        result = self.submit(qos=None)()
                    state = result["structuredContent"]
                    assert state["committed"] and state["reconciliationOutstanding"] and not state["pending"]
                    assert not self.view()["desired"] and json.loads(self.store.read_bytes()) == []

    def test_deferred(self):
        self.start()
        self.connack()
        first = self.submit(False, 1)
        wait_until(lambda: self.view(False)["state"] == "pending")
        assert self.submit()()["structuredContent"]["status"] == "submitted"
        packet = receive(self.peer)[1]
        with self.refuse():
            send(self.peer, 0x90, packet[:2] + b"\1")
            assert first()["structuredContent"]["grantedQos"] == 1
        view = self.view()
        assert view["owner"] == "agent" and view["state"] == "unavailable" and not view["pending"]
        assert json.loads(self.store.read_bytes())[0]["qos"] == 2
        self.peer.close()
        self.accept()
        self.connack(True)
        self.ack()
        wait_until(lambda: self.view()["state"] == "active")
        assert view["reconciliationOutstanding"] and view["appliedQos"] == 1 and view["effectiveQos"] == 2

    def test_sufficient(self):
        self.start()
        self.connack()
        self.commit(qos=0)
        read = self.submit(False, 2)
        self.ack(2, 128)
        error = read()
        assert error["isError"] and error["structuredContent"]["status"] == "rejected"
        assert error["structuredContent"]["appliedQos"] == error["structuredContent"]["grantedQos"] == 0
        view = self.view()
        assert view["state"] == "rejected" and view["desired"] and view["grantedQos"] == view["appliedQos"] == 0

    def test_insufficient(self):
        self.start()
        self.connack()
        self.commit(False, 0)
        read = self.submit()
        self.ack(2, 128)
        error = read()
        state = error["structuredContent"]
        assert error["isError"] and not state["committed"] and not state["desired"]
        assert state["operationRevision"] < state["revision"] and state["grantedQos"] == 0
        assert json.loads(self.store.read_text()) == [] and self.view(False)["desired"]
        self.peer.close()
        self.accept()
        self.connack(False)
        self.ack(0, 0)
        wait_until(lambda: self.view(False)["state"] == "active")

    def test_configured(self):
        self.start(0)
        self.connack()
        self.ack(0, 0)
        wait_until(lambda: self.view()["state"] == "active")
        self.commit(False, 1)
        with self.refuse():
            assert self.submit(False, None)()["isError"]
        assert self.view(False)["desired"] and self.view()["grantedQos"] == 1
        read = self.submit(False)
        self.ack(2, 128)
        assert read()["isError"]
        for view in (self.view(), self.view(False)):
            assert view["state"] == "rejected" and view["grantedQos"] == view["appliedQos"] == 1
        self.peer.close()
        self.accept()
        self.connack(True)
        self.ack()

    def test_retained_after_error(self):
        self.start()
        self.connack()
        with self.refuse(sabotage=True):
            result = self.submit()()
        assert "commission retained" in str(result) and self.view()["desired"] and json.loads(self.store.read_bytes())
        send(self.peer, 0x30, text("dynamic") + b"retained after rollback failure")
        wait_until(lambda: self.user.tool("mqtt_status")["agent"]["offered"] == 1)
        assert self.submit(qos=None)()["structuredContent"]["committed"]
        assert json.loads(self.store.read_bytes()) == [] and not self.view()["desired"]
        read = self.submit()
        packet = receive(self.peer)[1]
        temporary = self.root / "session.commissions.tmp"
        temporary.mkdir()
        send(self.peer, 0x90, packet[:2] + b"\x80")
        assert "commission retained" in str(read()) and self.view()["desired"] and json.loads(self.store.read_bytes())


if __name__ == "__main__":
    signal.pthread_sigmask(signal.SIG_UNBLOCK, {signal.SIGTERM})
    unittest.main(argv=[sys.argv[0], "-v", *sys.argv[3:]])
