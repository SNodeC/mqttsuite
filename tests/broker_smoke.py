"""Exercise the real broker over MQTT 3.1.1 without third-party clients."""
import contextlib
import http.client
import json
import os
from pathlib import Path
import re
import signal
import socket
import struct
import subprocess
import sys
import tempfile
import time


def text(value):
    encoded = value.encode()
    return struct.pack("!H", len(encoded)) + encoded


def send(connection, header, payload):
    remaining = len(payload)
    length = bytearray()
    while True:
        byte = remaining % 128
        remaining //= 128
        length.append(byte | (128 if remaining else 0))
        if not remaining:
            break
    connection.sendall(bytes([header]) + length + payload)


def exact(connection, count):
    result = b""
    while len(result) < count:
        block = connection.recv(count - len(result))
        if not block:
            raise AssertionError("broker closed the connection")
        result += block
    return result


def receive(connection):
    header = exact(connection, 1)[0]
    length = 0
    for shift in range(0, 28, 7):
        byte = exact(connection, 1)[0]
        length |= (byte & 127) << shift
        if not byte & 128:
            return header, exact(connection, length)
    raise AssertionError("invalid MQTT remaining length")


def connect(port, name, flags=0x02, fields=b"", present=False):
    connection = socket.create_connection(("127.0.0.1", port), timeout=2)
    try:
        send(connection, 0x10, text("MQTT") + bytes((4, flags, 0, 30)) + text(name) + fields)
        assert receive(connection) == (0x20, bytes([present, 0])), "unexpected CONNACK"
    except BaseException:
        connection.close()
        raise
    return connection


TOPIC = text("snodec/ci/smoke")


def subscribe(connection, retained=None):
    send(connection, 0x82, b"\x00\x01" + TOPIC + b"\x00")
    # A broker may deliver retained messages before SUBACK.
    replies = [receive(connection)]
    if retained is not None:
        replies.append(receive(connection))
        assert (0x31, TOPIC + retained) in replies, "retained publish was not delivered"
    assert (0x90, b"\x00\x01\x00") in replies, "SUBSCRIBE refused"


def isolated(directory):
    env = os.environ.copy()
    for key in ("HOME", "XDG_STATE_HOME", "XDG_CONFIG_HOME", "XDG_DATA_HOME", "XDG_RUNTIME_DIR", "TMPDIR"):
        env[key] = str(directory)

    return env


def websocket_env(directory, executable):
    env = isolated(directory)
    env["WEBSOCKET_SUBPROTOCOL_INSTALL_LIBDIR"] = str(Path(executable).parent / "websocket")
    if "MQTTSUITE_TEST_PRELOAD" in env:
        env["LD_PRELOAD"] = env["MQTTSUITE_TEST_PRELOAD"]

    return env


# Distinct loopback addresses identify the broker's two ephemeral listeners.
DASHBOARD = "127.0.0.2"


def listeners(process):
    descriptors = Path(f"/proc/{process.pid}/fd")
    if descriptors.exists():
        links = set()
        for descriptor in descriptors.iterdir():
            with contextlib.suppress(FileNotFoundError):
                links.add(os.readlink(descriptor))
        owned = set()
        for line in Path("/proc/net/tcp").read_text().splitlines()[1:]:
            row = line.split()
            if row[3] == "0A" and f"socket:[{row[9]}]" in links:
                host, port = row[1].split(":")
                owned.add((socket.inet_ntoa(struct.pack("=I", int(host, 16))), int(port, 16)))
    else:
        listing = subprocess.run(["lsof", "-nP", "-a", "-p", str(process.pid), "-iTCP", "-sTCP:LISTEN"],
                                 text=True, capture_output=True, timeout=3)
        owned = {(host, int(port)) for host, port in re.findall(r"(127[.]0[.]0[.]\d+):(\d+)", listing.stdout)}

    return owned


def listener_port(process, host="127.0.0.1"):
    deadline = time.monotonic() + 10
    ports = []
    while not ports:
        assert process.poll() is None and time.monotonic() < deadline, f"private listener unavailable on {host}"
        ports = [port for address, port in listeners(process) if address == host]
        if not ports:
            time.sleep(0.03)
    port, = ports

    return port


@contextlib.contextmanager
def broker(directory, *, mapping=None, log_options=("--log-level", "0"), output=None):
    executable = str(Path(sys.argv[1]).resolve())
    with tempfile.TemporaryFile() as log:
        # Isolate configuration, session persistence and all other listeners.
        configuration = Path(directory) / "broker.conf"
        configuration.write_text("")
        env = websocket_env(directory, executable)
        command = [executable, "--config-file", str(configuration), *log_options]
        help_output = subprocess.run([executable, "--help"], env=env, capture_output=True, text=True, timeout=5)
        assert help_output.returncode == 2, "broker help contract changed"
        instances = re.findall(r"^  ([a-z0-9-]+)\n       Configuration for server instance",
                               help_output.stdout, flags=re.M)
        assert "in-mqtt" in instances, "IPv4 broker listener unavailable"
        assert "in-http" in instances, "IPv4 dashboard listener unavailable"
        command += ["broker", "--mqtt-session-store", "session.json",
                    "--html-root", str(Path(__file__).resolve().parents[1] / "mqttbroker/html")]
        if mapping is not None:
            command += ["--mqtt-mapping-file", str(mapping)]
        for instance in instances:
            if instance not in ("in-mqtt", "in-http"):
                command += [instance, "--disabled=true"]
        command += ["in-mqtt", "local", "--host", "127.0.0.1", "--port", "0", "socket", "--retry=false"]
        command += ["in-http", "local", "--host", DASHBOARD, "--port", "0", "socket", "--retry=false"]
        process = subprocess.Popen(command, cwd=directory, env=env, stdout=log, stderr=log)
        try:
            port = listener_port(process)
            http_port = listener_port(process, DASHBOARD)
            with connect(port, "snodec-ci-publisher") as client:
                yield client, port, http_port
            assert process.poll() is None, "broker died during publish/subscribe"
        finally:
            process.terminate()
            try:
                status = process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
                raise
            if output is not None:
                log.seek(0)
                output.extend(log.read())
            assert status >= 0, f"broker terminated by signal {-status}"


@contextlib.contextmanager
def dashboard(port, path="/api/mqtt/events"):
    with contextlib.closing(http.client.HTTPConnection(DASHBOARD, port, timeout=4)) as http_client:
        http_client.request("GET", "/clients/index.html")
        page = http_client.getresponse()
        assert page.status == 200 and b"mqtt-dashboard.js" in page.read()
        http_client.request("GET", path, headers={"Accept": "text/event-stream"})
        with http_client.getresponse() as stream:
            assert stream.status == 200 and stream.headers.get_content_type() == "text/event-stream"
            assert event(stream, "ui-initialize")["title"] == "MQTTBroker"
            assert event(stream, "client-connected")["clientId"] == "snodec-ci-publisher"
            yield stream


def event(stream, expected):
    fields = {}
    line = stream.readline()
    while line.strip():
        key, value = line.decode().rstrip().split(":", 1)
        fields[key] = value.strip()
        line = stream.readline()
    assert line and fields.get("event") == expected, (expected, fields.get("event"))
    return json.loads(fields["data"])


def retained(stream, payload, qos=0):
    if payload:
        data = event(stream, "retained-message-set")
        assert data["topic"] == "snodec/ci/smoke" and data["qos"] == qos
        assert data["size"] == len(payload)
        try:
            value = payload.decode()
        except UnicodeDecodeError:
            assert data["messageBinary"] is True and data["message"] == "[binary payload]"
        else:
            assert data["message"] == value and "messageBinary" not in data
    else:
        assert event(stream, "retained-message-deleted") == {"topic": "snodec/ci/smoke"}


def display(directory):
    binary = bytes(range(256)) * 256 + b"\xff"
    with broker(directory) as (publisher, port, http_port):
        # The first snapshot must include retained binary data published before the stream opened.
        send(publisher, 0x31, TOPIC + binary)
        send(publisher, 0xc0, b"")
        assert receive(publisher) == (0xd0, b"")
        with dashboard(http_port) as stream:
            retained(stream, binary)
            # Clean session with a binary Will, a username and a binary password.
            fields = text("snodec/ci/will") + b"\x00\x01\xff" + text("fixture") + b"\x00\x01\xfe"
            with connect(port, "observer", 0xc6, fields) as reader:
                client = event(stream, "client-connected")
                assert client["willMessage"] == "[binary payload]" and client["willMessageBinary"] is True
                assert client["passwordFlag"] and client["password"] == "********"
                subscribe(reader, binary)
                assert event(stream, "client-subscribed")["clientId"] == "observer"
                label = b"[binary payload]"
                for payload in (b"", b"ASCII", "Grüße".encode(), b"a\x00b",
                                # Same display string and byte count, different binary flags.
                                label, b"\x80" * len(label),
                                b"\xff", b"\xc3", b"\xed\xa0\x80", b"text again", b"x" * 65537,
                                # Validate UTF-8 across and beyond the 65,535-byte boundary.
                                b"x" * 65534 + "€".encode(), b"x" * 65536 + b"\xff", binary):
                    for header in (0x30, 0x31):
                        send(publisher, header, TOPIC + payload)
                        assert receive(reader) == (0x30, TOPIC + payload)
                    retained(stream, payload)
                send(reader, 0xe0, b"")
            assert event(stream, "client-disconnected")["willMessageBinary"] is True
            with connect(port, "text-will", 0x06, text("snodec/ci/will") + text("Grüße")) as sender:
                client = event(stream, "client-connected")
                assert client["willMessage"] == "Grüße" and "willMessageBinary" not in client
                send(sender, 0xe0, b"")
        send(publisher, 0xe0, b"")

    with broker(directory) as (client, port, http_port):
        with dashboard(http_port, "/sse") as stream:
            retained(stream, binary)
            subscribe(client, binary)
            assert event(stream, "client-subscribed")["clientId"] == "snodec-ci-publisher"
            send(client, 0x31, TOPIC + b"restored")
            assert receive(client) == (0x30, TOPIC + b"restored")
            retained(stream, b"restored")
            with contextlib.closing(http.client.HTTPConnection(DASHBOARD, http_port, timeout=4)) as admin:
                admin.request("POST", "/api/mqtt/release", json.dumps({"topic": "snodec/ci/smoke"}),
                              {"Content-Type": "application/json"})
                result = admin.getresponse()
                assert result.status == 200 and json.load(result)["success"]
            retained(stream, b"")
            send(client, 0xe0, b"")
    print("Binary MQTT delivery, display events, snapshot and restart passed")


def main():
    # Allow orderly shutdown and persistence even if the test runner blocked SIGTERM.
    if hasattr(signal, "pthread_sigmask"):
        signal.pthread_sigmask(signal.SIG_UNBLOCK, {signal.SIGTERM})
    with tempfile.TemporaryDirectory() as directory:
        with broker(directory) as (client, port, http_port):
            if sys.argv[2:] == ["OFF"]:
                for path in ("/", "/mqtt", "/ws"):
                    with contextlib.closing(http.client.HTTPConnection(DASHBOARD, http_port, timeout=3)) as connection:
                        headers = {"Connection": "Upgrade", "Upgrade": "websocket", "Sec-WebSocket-Protocol": "mqtt",
                                   "Sec-WebSocket-Version": "13", "Sec-WebSocket-Key": "dGhlIHNhbXBsZSBub25jZQ=="}
                        connection.request("GET", path, headers=headers)
                        with connection.getresponse() as result:
                            assert result.status == 404, (path, result.status)
                print("All three disabled upgrade routes rejected requests")

            subscribe(client)
            payload = TOPIC + b"first success"
            send(client, 0x31, payload)  # QoS 0, retained publish.
            assert receive(client) == (0x30, payload), "live publish was not delivered"
            send(client, 0xc0, b"")
            assert receive(client) == (0xd0, b""), "PINGRESP missing"
            with connect(port, "snodec-ci-retained") as reader:
                subscribe(reader, b"first success")
                send(reader, 0xe0, b"")
            send(client, 0xe0, b"")
        print("MQTT CONNECT, SUBSCRIBE, live/retained PUBLISH, PING and DISCONNECT passed")
    with tempfile.TemporaryDirectory() as directory:
        display(directory)


if __name__ == "__main__":
    main()
