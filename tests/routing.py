"""Private live routing tests. No installed broker, credentials or managed services."""
import argparse
import contextlib
import copy
import http.client
import json
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time
import unittest

from broker_smoke import broker, isolated, owns, receive, send, text
from web_ui_smoke import AUTH


ROOT = Path(__file__).resolve().parents[1]
CONFIG = "/api/bridge/config"


def api(port, path, body=None, status=200, method=None):
    operation = method or ("GET" if body is None else "POST")
    mime = "application/json-patch+json" if path == CONFIG else "application/json"
    headers = {"Content-Type": mime}
    if path != CONFIG:
        headers.update(AUTH)

    with contextlib.closing(http.client.HTTPConnection("127.0.0.1", port, timeout=4)) as connection:
        connection.request(operation, path, None if body is None else json.dumps(body), headers)
        with connection.getresponse() as result:
            assert result.status == status, (operation, path, result.status, status)
            document = json.load(result)

    return document


def free_port():
    with socket.socket() as reservation:
        reservation.bind(("127.0.0.1", 0))
        port = reservation.getsockname()[1]

    return port


@contextlib.contextmanager
def route(root, app, filename, mqtt=None, *, reject=False):
    port = free_port()
    executable = getattr(args, app)
    command = [executable, "--config-file", "", "--log-level", "5", app, "--html-dir", ROOT / f"mqtt{app}/html"]
    if app == "bridge":
        command += ["--definition", filename, "admin-tls", "--disabled=true", "admin-legacy"]
    else:
        if filename:
            command += ["--mqtt-mapping-file", filename]
        command += ["in-https", "--disabled=true", "in-http"]
    command += ["local", "--port", str(port), "socket", "--retry=false"]
    if mqtt:
        command += ["in-mqtt", "--disabled=false", "remote", "--host", "127.0.0.1", "--port", str(mqtt)]

    env = isolated(root)
    env["WEBSOCKET_SUBPROTOCOL_INSTALL_LIBDIR"] = str(executable.parent / "websocket")
    with tempfile.TemporaryFile() as logs:
        process = subprocess.Popen(command, cwd=root, env=env, stdout=logs, stderr=logs)
        try:
            if reject:
                assert process.wait(timeout=4) > 0, "bad input accepted or process crashed"
            else:
                deadline = time.monotonic() + 6
                while not owns(process, {port}):
                    assert process.poll() is None and time.monotonic() < deadline, "private administration failed to start"
                    time.sleep(0.03)
            yield port
            if not reject:
                assert process.poll() is None, "unexpected service exit"
        finally:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
                raise
            logs.seek(0)
            assert b"private-test-marker" not in logs.read(), "configuration value in diagnostic"


def subscribe(client, topic):
    send(client, 0x82, b"\x00\x01" + text(topic) + b"\x00")
    assert receive(client) == (0x90, b"\x00\x01\x00")


def publish(root, port, topic, payload):
    command = [args.cli, "--config-file", "", "in-mqtt", "--disabled=false", "remote",
               "--host", "127.0.0.1", "--port", str(port), "socket", "--retry=false", "--reconnect=false",
               "session", "--qos", "1", "pub", "--topic", topic, "--message", payload]
    subprocess.run(command, cwd=root, env=isolated(root), capture_output=True, timeout=5, check=True)


def marker(root, origin, destination, name, mapped, payload):
    # Connection setup can outlast the HTTP listener. Do not retry a successful delivery.
    deadline = time.monotonic() + 6
    timeout = destination.gettimeout()
    destination.settimeout(0.35)
    result = None
    try:
        while result is None and time.monotonic() < deadline:
            publish(root, origin, name, payload)
            with contextlib.suppress(TimeoutError):
                result = receive(destination)
    finally:
        destination.settimeout(timeout)

    assert result == (0x30, text(mapped) + payload.encode()), ("route", name, mapped, result)


def edit(port, mapping):
    created = api(port, "/drafts/create", {}, 201)
    draft = api(port, "/drafts/replace", {"draft_id": created["id"], "expected_draft_revision": created["draft_revision"],
                                         "mapping": mapping})
    checked = api(port, "/drafts/validate", {"draft_id": created["id"]})
    assert checked["valid"] and checked["draft_revision"] == draft["draft_revision"]

    return {"draft_id": created["id"], "expected_revision": created["base_revision"],
            "expected_draft_revision": checked["draft_revision"]}


class Routing(unittest.TestCase):
    def setUp(self):
        stack = contextlib.ExitStack()
        self.addCleanup(stack.close)
        self.root = Path(stack.enter_context(tempfile.TemporaryDirectory()))
        self.file = self.root / "private.json"
        self.definition = json.loads((ROOT / "mqttbridge/docs/examples/greenhouse.json").read_text())
        self.mapping = {"connection": {"client_id": "translator", "clean_session": False},
                        "mapping": {"topic_level": {"name": "vendor", "subscription": {
                            "value": {"mapped_topic": "mapped/text", "mapping_template": "{{ message }}"}}}}}

    def test_bad_files(self):
        for app in ("bridge", "integrator"):
            for content in (None, "{", '{"mapping":42,"private-test-marker":1}'):
                with self.subTest(app=app, content=bool(content)):
                    self.file.unlink(missing_ok=True)
                    if content:
                        self.file.write_text(content)
                    with route(self.root, app, self.file, reject=True):
                        pass

    def test_bridge_validation(self):
        self.definition["bridges"][0]["disabled"] = True
        group = self.definition["bridges"][0]
        member = group["brokers"][0]
        for change in (
                {"op": "add", "path": "/bridges/-", "value": group},
                {"op": "add", "path": "/bridges/0/brokers/-", "value": member},
                {"op": "replace", "path": "/bridges/0/name", "value": "a+b"},
                {"op": "replace", "path": "/bridges/0/brokers/0/topics/0/topic", "value": "#/invalid"},
                {"op": "replace", "path": "/bridges/0/brokers/0/network/protocol", "value": "rc"}):
            with self.subTest(path=change["path"]):
                bad = copy.deepcopy(self.definition)
                if change["op"] == "add":
                    target = bad["bridges"] if change["path"] == "/bridges/-" else bad["bridges"][0]["brokers"]
                    target.append(change["value"])
                elif change["path"].endswith("name"):
                    bad["bridges"][0]["name"] = change["value"]
                elif change["path"].endswith("topic"):
                    bad["bridges"][0]["brokers"][0]["topics"][0]["topic"] = change["value"]
                else:
                    bad["bridges"][0]["brokers"][0]["network"]["protocol"] = change["value"]

                self.file.write_text(json.dumps(bad))
                with route(self.root, "bridge", self.file, reject=True):
                    pass

                original = json.dumps(self.definition) + "\n"
                self.file.write_text(original)
                with route(self.root, "bridge", self.file) as port:
                    failure = api(port, CONFIG, [change], 422, "PATCH")
                    if change["op"] == "add":
                        assert "Conflicting names" in failure["message"]
                    assert api(port, CONFIG) == self.definition
                    assert self.file.read_text() == original

    def test_bridge_bidirectional(self):
        office = self.root / "office"
        office.mkdir()
        with broker(self.root) as (site, site_port, _), broker(office) as (desk, desk_port, _):
            subscribe(site, "+/office/#")
            subscribe(desk, "+/site/#")
            group = self.definition["bridges"][0]
            for member, origin in zip(group["brokers"], (site_port, desk_port)):
                member["network"]["in"]["port"] = origin
                member["mqtt"]["clean_session"] = False
            self.file.write_text(json.dumps(self.definition))
            self.file.chmod(0o400)

            with route(self.root, "bridge", self.file) as port:
                measurement = "greenhouse/measurements"
                marker(self.root, site_port, desk, measurement, "relay/site/office/" + measurement, "before")
                publish(self.root, site_port, "reports/shift", "forbidden")
                marker(self.root, site_port, desk, measurement, "relay/site/office/" + measurement, "after")
                marker(self.root, desk_port, site, "reports/shift", "relay/office/site/reports/shift", "return")
                api(port, CONFIG, [{"op": "add", "path": "/bridges/-", "value": group}], 422, "PATCH")
                assert self.file.read_text() == json.dumps(self.definition)
                self.file.chmod(0o600)
                backup = self.root / "backup"
                self.file.rename(backup)
                self.file.symlink_to(backup)
                patch = [{"op": "replace", "path": "/bridges/0/prefix", "value": "audit/"},
                         {"op": "replace", "path": "/bridges/0/brokers/0/topics/0/topic", "value": "revised"}]
                assert not api(port, CONFIG, patch, 500, "PATCH")["success"]
                assert api(port, CONFIG) == self.definition and backup.read_text() == json.dumps(self.definition)
                marker(self.root, site_port, desk, measurement, "relay/site/office/" + measurement, "survived")

                self.file.unlink()
                backup.rename(self.file)
                response = api(port, CONFIG, patch, 200, "PATCH")
                assert response["persisted"] and response["activation"] == "pending"
                deadline = time.monotonic() + 5
                while api(port, CONFIG)["bridges"][0]["prefix"] != "audit/":
                    assert time.monotonic() < deadline, "bridge activation timed out"
                    time.sleep(0.05)
                assert json.loads(self.file.read_text()) == api(port, CONFIG)
                publish(self.root, site_port, measurement, "retired")
                marker(self.root, site_port, desk, "revised", "audit/site/office/revised", "new")
                marker(self.root, desk_port, site, "reports/shift", "audit/office/site/reports/shift", "day")

            with route(self.root, "bridge", self.file):
                marker(self.root, site_port, desk, "revised", "audit/site/office/revised", "cold")
                marker(self.root, desk_port, site, "reports/shift", "audit/office/site/reports/shift", "night")

    def test_integrator_revisions(self):
        (self.root / "mapping.json").write_text("{")
        self.file.write_text(json.dumps(self.mapping))
        with broker(self.root) as (reader, mqtt, _):
            subscribe(reader, "mapped/#")
            with route(self.root, "integrator", self.file, mqtt) as port:
                marker(self.root, mqtt, reader, "vendor", "mapped/text", "before")
                candidate = copy.deepcopy(self.mapping)
                candidate["mapping"]["topic_level"]["subscription"]["value"]["mapped_topic"] = "mapped/new"
                reviewed = edit(port, candidate)
                api(port, "/drafts/deploy", {}, 428)
                api(port, "/drafts/deploy", {"expected_revision": 0}, 428)
                api(port, "/drafts/replace", {**reviewed, "mapping": self.mapping})
                api(port, "/drafts/deploy", reviewed, 412)
                assert api(port, "/config") == self.mapping

                invalid = copy.deepcopy(candidate)
                invalid["mapping"]["plugins"] = [str(self.root / "missing.so")]
                unavailable = edit(port, invalid)
                api(port, "/drafts/deploy", unavailable, 500)
                assert api(port, "/drafts/get", unavailable)["mapping"] == invalid
                assert api(port, "/config/history") == []
                assert api(port, "/config") == self.mapping

                approved = edit(port, candidate)
                backup = self.root / "backup"
                self.file.rename(backup)
                self.file.symlink_to(backup)
                api(port, "/drafts/deploy", approved, 500)
                assert api(port, "/drafts/get", approved)["mapping"] == candidate
                assert api(port, "/config/history") == []
                assert api(port, "/config") == self.mapping and self.file.read_text() == json.dumps(self.mapping)
                marker(self.root, mqtt, reader, "vendor", "mapped/text", "survived")

                self.file.unlink()
                backup.rename(self.file)
                deployed = api(port, "/drafts/deploy", approved)
                assert deployed["status"] == "persist-ack" and deployed["reload_mode"] == "hot"
                assert deployed["subscribed"] == deployed["unsubscribed"] == 0
                assert deployed["revision"] == 1
                api(port, "/drafts/deploy", unavailable, 412)
                marker(self.root, mqtt, reader, "vendor", "mapped/new", "changed")

            with route(self.root, "integrator", self.file, mqtt) as port:
                marker(self.root, mqtt, reader, "vendor", "mapped/new", "cold")
                snapshot = api(port, "/config/history")[0]["snapshot_id"]
                rollback = api(port, "/config/rollback", {"snapshot_id": snapshot, "expected_revision": 1})
                assert rollback["revision"] == 2 and rollback["status"] == "persist-ack"
                marker(self.root, mqtt, reader, "vendor", "mapped/text", "restored")

            with route(self.root, "integrator", self.file, mqtt) as port:
                assert api(port, "/config") == json.loads(self.file.read_text())
                marker(self.root, mqtt, reader, "vendor", "mapped/text", "restored-cold")

            with route(self.root, "integrator", None) as port:
                assert api(port, "/drafts/deploy", edit(port, candidate))["status"] == "deploy-ack"
                assert (self.root / "mapping.json").read_text() == "{"

    def test_mixed_rules(self):
        subscription = self.mapping["mapping"]["topic_level"]["subscription"]
        subscription["json"] = {"mapped_topic": "mapped/json", "mapping_template": "{{ message.t }}"}
        subscription["static"] = {"mapped_topic": "mapped/static",
                                  "message_mapping": {"message": '{"t":7}', "mapped_message": "seven"}}
        self.file.write_text(json.dumps(self.mapping))
        with broker(self.root) as (reader, mqtt, _):
            subscribe(reader, "mapped/#")
            with route(self.root, "integrator", self.file, mqtt) as port:
                marker(self.root, mqtt, reader, "vendor", "mapped/text", "ready")
                publish(self.root, mqtt, "vendor", '{"t":7}')
                for suffix, payload in (("static", b"seven"), ("text", b'{"t":7}'), ("json", b"7")):
                    assert receive(reader) == (0x30, text("mapped/" + suffix) + payload)

                del subscription["json"], subscription["static"]
                subscription["value"]["delay"] = 1.0
                api(port, "/drafts/deploy", edit(port, self.mapping))
                publish(self.root, mqtt, "vendor", "pending")
                self.mapping["mapping"]["topic_level"]["name"] = "active"
                del subscription["value"]["delay"]
                subscription["value"]["mapped_topic"] = "mapped/new"
                response = api(port, "/drafts/deploy", edit(port, self.mapping))
                assert response["subscribed"] == response["unsubscribed"] == 1
                assert receive(reader) == (0x30, text("mapped/text") + b"pending")
                publish(self.root, mqtt, "vendor", "retired")
                marker(self.root, mqtt, reader, "active", "mapped/new", "current")

            self.mapping["mapping"]["topic_level"]["name"] = "offline"
            self.file.write_text(json.dumps(self.mapping))
            with route(self.root, "integrator", self.file, mqtt):
                publish(self.root, mqtt, "active", "stale")
                marker(self.root, mqtt, reader, "offline", "mapped/new", "resumed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for name in ("broker", "cli", "bridge", "integrator"):
        parser.add_argument("--" + name, required=True, type=lambda s: Path(s).resolve())
    args, selected = parser.parse_known_args()
    sys.argv[1:] = [str(args.broker)]  # broker_smoke's executable parameter
    unittest.main(argv=[sys.argv[0], *selected])
