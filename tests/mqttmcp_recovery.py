"""Loss and late settlement through the installed bridge and an isolated provider."""
import json
import os
from pathlib import Path
import signal
import socket
import subprocess
import sys
import tempfile
import threading
import unittest

from websockets.exceptions import ConnectionClosed
from websockets.sync.server import serve

from mqttmcp_agent import MODERN, application, options, receive, send, text, wait_until


@unittest.skipIf(os.getenv("MQTTMCP_TEST_WS") == "0", "no provider WebSocket")
class Recovery(unittest.TestCase):
    def exercise(self, loss="", order="", close="closed", wait=0):
        calls = []
        listening = threading.Event()
        idle = {"thread": {"id": "alpha", "status": {"type": "idle"}}}

        def provider(ws):
            try:
                for frame in ws:
                    message = json.loads(frame)
                    method = message["method"]
                    calls.append(method)
                    if method == loss and calls.count(loss) == 1:
                        assert listening.wait(4)
                        ws.close()
                    elif "id" in message:
                        result = {"initialize": {"userAgent": "fixture"}, "thread/read": idle,
                                  "turn/start": {"turn": {"id": "t"}}}.get(method, {})
                        response = {"id": message["id"], "result": result}
                        if order and method == "turn/start":
                            terminal = {"method": "turn/completed", "params": {"threadId": "alpha",
                                        "turn": {"id": "t", "status": "failed"}}}
                            retirement = {"method": "thread/" + close, "params": {"threadId": "alpha"}}
                            for event in order + "T":
                                ws.send(json.dumps(dict(A=response, T=terminal, C=retirement)[event]))
                        else:
                            ws.send(json.dumps(response))
            except ConnectionClosed:
                pass

        with tempfile.TemporaryDirectory() as work, socket.socket() as mqtt, serve(provider, "127.0.0.1", 0) as server:
            root = Path(work) / "private"
            root.mkdir()
            thread = threading.Thread(target=server.serve_forever)
            thread.start()
            self.addCleanup(thread.join, 3)
            mqtt.bind(("127.0.0.1", 0))
            mqtt.listen()
            mqtt.settimeout(4)
            args = options(root, wait=wait, policy="context" if loss == "thread/inject_items" else "turn",
                           grants=["in"], commissions=[("in", 1, "lamp")])
            if loss == "thread/start":
                args[args.index("alpha")] = "new"
                (Path(work) / "workspace").mkdir()
                args[:0] = ["--agent-workspace", str(Path(work) / "workspace")]
            command = [sys.argv[3], "--config-file", "/dev/null", "codex", "--app-server-transport", "websocket-ipv4",
                       "codex-bridge-app-server-websocket-ipv4", "remote", "--port", str(server.socket.getsockname()[1]),
                       "codex-bridge", "local", "--sun-path", str(root / "bridge")]
            log = root / "log"
            with log.open("w") as out, subprocess.Popen(command, cwd=root, env=dict(os.environ, HOME=work,
                    XDG_RUNTIME_DIR=work, XDG_CONFIG_HOME=work, XDG_STATE_HOME=work), stdout=out, stderr=out) as bridge:
                try:
                    wait_until(lambda: (root / "bridge").is_socket() or bridge.poll() is not None)
                    assert bridge.poll() is None, log.read_text()
                    fatal = loss == "thread/start"
                    with application(root, mqtt.getsockname()[1], "http", MODERN, args, failure=fatal, log_path=root / "mqtt") as client:
                        listening.set()

                        def status():
                            return client.tool("mqtt_status")["agent"]

                        if fatal:
                            assert client.process.wait(4) == 1 and calls.count(loss) == 1
                            assert "creation unresolved" in (root / "mqtt").read_text()
                        else:
                            with mqtt.accept()[0] as peer:
                                peer.settimeout(4)
                                assert receive(peer)[0] == 0x10
                                send(peer, 0x20, b"\0\0")
                                header, packet = receive(peer)
                                assert header == 0x82
                                send(peer, 0x90, packet[:2] + b"\0")
                                wait_until(lambda: status()["bindingReady"])
                                if loss != "thread/read":
                                    send(peer, 0x30, text("in") + b"first")
                                if order:
                                    wait_until(lambda: status()["started"] == 1 and not status()["running"])
                                    state = status()
                                    self.assertEqual((state["failed"], state["unresolved"]), (1, 0), state)
                                else:
                                    wait_until(lambda: status()["providerGeneration"] == 2 and status()["bindingReady"])
                                    assert status()["uncertainOperations"] == 1
                                    if loss != "thread/read":
                                        assert status()["uncertain"] == 1 and calls.count(loss) == 1
                                    send(peer, 0x30, text("in") + b"next")
                                    wait_until(lambda: status()["inserted" if loss == "thread/inject_items" else "started"] == 1)
                                    self.assertEqual(calls.count(loss), 3 if loss == "thread/read" else 2)
                finally:
                    print(loss or order, close, wait, calls, flush=True)
                    if bridge.poll() is None:
                        bridge.terminate()
                        bridge.wait(5)

    def test_loss(self):
        for method in ("thread/read", "turn/start", "thread/inject_items"):
            with self.subTest(method=method):
                self.exercise(method)

    def test_wait(self):
        for method in ("thread/read", "thread/start"):
            with self.subTest(method=method):
                self.exercise(method, wait=-1)

    def test_retirement(self):
        for close in ("closed", "archived"):
            for order in ("ACT", "CAT", "CTA", "ATC", "TAC", "TCA"):
                with self.subTest(close=close, order=order):
                    self.exercise(order=order, close=close)


if __name__ == "__main__":
    signal.pthread_sigmask(signal.SIG_UNBLOCK, {signal.SIGTERM})
    unittest.main(argv=[sys.argv[0], *sys.argv[5:]])
