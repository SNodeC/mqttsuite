"""Opt-in Linux integration test. Start only disposable, process-owned MariaDB servers."""
from contextlib import contextmanager
import json
import os
from pathlib import Path
import pwd
import secrets
import select
import shlex
import signal
import socket
import struct
import subprocess
import sys
import time

from broker_smoke import listeners, receive, send, text
from socket_directory import socket_directory


REPO = Path(__file__).resolve().parents[1]
EXAMPLES = REPO / "mqttstore/docs/examples"
MEASUREMENT = "workshop/measurements"
SAMPLE = json.loads((REPO / "mqttcli/docs/examples/reading.json").read_text())
ADMIN = pwd.getpwuid(os.getuid()).pw_name


def wait_for(predicate, description):
    deadline = time.monotonic() + 10
    while not predicate():
        if time.monotonic() >= deadline:
            raise AssertionError("Timed out waiting for " + description)
        time.sleep(0.03)


@contextmanager
def process(args, root, **kwargs):
    with subprocess.Popen(args, cwd=root, **kwargs) as child:
        try:
            yield child
        finally:
            if child.poll() is None:
                child.terminate()
                try:
                    child.wait(timeout=8)
                except subprocess.TimeoutExpired:
                    child.kill()
                    child.wait()


class Database:
    def __init__(self, root, server_id, tcp):
        self.socket = root / "db.sock"
        self.data = root / "data"
        self.server_id = server_id
        self.port = 0
        self.root = root
        self.root.mkdir()
        if tcp:
            with socket.socket() as reservation:
                reservation.bind(("127.0.0.1", 0))
                self.port = reservation.getsockname()[1]

    def verify_owner(self):
        if self.child.poll() is not None:
            raise AssertionError("Test server exited")
        with socket.socket(socket.AF_UNIX) as peer:
            peer.connect(str(self.socket))
            pid, uid, _ = struct.unpack("3i", peer.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12))
            if (pid, uid) != (self.child.pid, os.getuid()):
                raise AssertionError("Foreign database socket")
        if self.port and ("127.0.0.1", self.port) not in listeners(self.child):
            raise AssertionError("Foreign TCP listener")

    def options(self, user=ADMIN):
        self.verify_owner()
        return ["--no-defaults", "--protocol=SOCKET", "--socket=" + str(self.socket), "--user=" + user]

    def sql(self, query, user=ADMIN):
        cmd = ["mariadb", *self.options(user), "--batch", "--skip-column-names", "--raw"]
        result = subprocess.run(cmd, input=query, text=True, capture_output=True, timeout=10)
        if result.returncode:
            raise AssertionError(f"MariaDB rejected {query.split()[0]} (status {result.returncode})")

        return result.stdout.rstrip("\n")

    @contextmanager
    def run(self):
        initialize = ["mariadb-install-db", "--no-defaults", f"--datadir={self.data}", "--skip-test-db",
                      "--auth-root-authentication-method=socket", f"--auth-root-socket-user={ADMIN}"]
        subprocess.run(initialize, cwd=self.root, timeout=40, capture_output=True, check=True)
        args = ["mariadbd", "--no-defaults", f"--datadir={self.data}", f"--socket={self.socket}",
                f"--server-id={self.server_id}", "--pid-file=server.pid", f"--tmpdir={self.root}", "--skip-name-resolve",
                "--innodb-buffer-pool-size=32M", "--character-set-server=latin1", "--collation-server=latin1_swedish_ci"]
        if self.port:
            args += ["--bind-address=127.0.0.1", f"--port={self.port}", "--sql-mode=STRICT_ALL_TABLES,NO_BACKSLASH_ESCAPES"]
        else:
            args.append("--skip-networking")
        with (self.root / "server.log").open("w") as log, process(args, self.root, stderr=log, stdout=log) as self.child:
            wait_for(lambda: self.child.poll() is not None or "ready for connections" in (self.root / "server.log").read_text(),
                     "isolated MariaDB startup")
            identity = self.sql("SELECT @@server_id, @@socket, @@datadir, @@port")
            assert identity == f"{self.server_id}\t{self.socket}\t{self.data}/\t{self.port}", identity
            print(f"Server {self.server_id} ownership, data directory and endpoint verified", self.sql("SELECT VERSION(), @@sql_mode"))
            yield self


@contextmanager
def writer(root, database, schema, source_socket, password, projection, extra=(), filters=("#",)):
    database.verify_owner()
    settings = root / "store.conf"
    settings.write_text(f'in-mqtt.db.socket="{source_socket}"\nin-mqtt.db.password="{password}"\n')
    assert settings.stat().st_mode & 0o777 == 0o600
    host = ["--host", "127.0.0.1", "--port", str(database.port)] if database.port else ["--host", "localhost"]
    with socket.socket() as broker:
        broker.bind(("127.0.0.1", 0))
        broker.listen()
        broker.settimeout(6)
        session = ["--retain-session=false"] if database.port else ["--client-id", "measurements-archive"]
        topics = [arg for topic in filters for arg in ("--topic", topic)]
        cmd = [sys.argv[1], "--config-file", str(settings), "in-mqtt", "--disabled=false", "remote",
               "--host", "127.0.0.1", "--port", str(broker.getsockname()[1]), "socket", "--reconnect=false",
               "session", *session, "--qos", "1", "sub", *topics, "db",
               *host, "--flags", "0", "--username", "mqttstore_demo", "--database", schema, "storage",
               "--projection-file", str(projection), *extra]
        path = root / "writer.log"
        with path.open("w") as log, process(cmd, root, stderr=log, stdout=log) as child:
            peer, _ = broker.accept()
            with peer:
                peer.settimeout(5)
                assert receive(peer)[0] == 0x10
                send(peer, 0x20, b"\0\0")
                header, packet = receive(peer)
                assert header == 0x82 and packet[2:] == b"".join(text(topic) + b"\1" for topic in filters)
                send(peer, 0x90, packet[:2] + b"\1" * len(filters))
                wait_for(lambda: "r: 1" in path.read_text(), "subscription grant")
                yield peer, path, child
                if child.poll() is None:
                    child.send_signal(signal.SIGINT)
                    assert receive(peer) == (0xe0, b"")
                    peer.close()
                    child.wait(timeout=8)
                assert password not in path.read_text()


def publish(peer, topic, payload):
    send(peer, 0x32, text(topic) + b"\0\1" + payload)
    assert receive(peer) == (0x40, b"\0\1")


def counts(db, schema, user=ADMIN):
    values = []
    for table in ("mqtt_messages", "measurements"):
        query = f"SELECT COUNT(*), MAX(id), MAX(UNIX_TIMESTAMP(received_at)) FROM {schema}.{table}"
        values.append(db.sql(query, user))

    return values


def archive(db, schema, peer):
    samples = [(MEASUREMENT, json.dumps(SAMPLE).encode(), "json"),
               (MEASUREMENT, b'{"temperature":26}', "json"),
               ("workshop/plain", "motor 'left'\\right ⚙️🔧".encode(), "text"),
               ("workshop/bytes", bytes(range(256)), "binary"),
               ("workshop/invalid", b"\xc3\x28", "binary"),
               ("workshop/null", b"{}\0trailing", "binary"),
               ("workshop/overflow", b"1e1000", "text"),
               ("workshop/empty", b"", "text"),
               ("workshop/x/" + "a" * 65524, b"long", "text")]
    table = f"{schema}.mqtt_messages"
    cutoff = db.sql(f"SELECT COALESCE(MAX(id), 0) FROM {table}")
    for topic, payload, _ in samples:
        publish(peer, topic, payload)
    wait_for(lambda: db.sql(f"SELECT COUNT(*) FROM {table} WHERE id > {cutoff}") == str(len(samples)), "raw samples")
    query = (f"SELECT HEX(topic),OCTET_LENGTH(payload),HEX(payload),payload_format,HEX(payload_text),"
             f"payload_json IS NULL FROM {table} WHERE id > {cutoff} ORDER BY id")
    for row, (topic, payload, kind) in zip(db.sql(query).splitlines(), samples, strict=True):
        name, size, data, category, decoded, absent = row.split("\t")
        assert bytes.fromhex(name) == topic.encode()
        assert int(size) == len(payload) and bytes.fromhex(data) == payload
        assert category == kind and int(absent) == (kind != "json")
        assert decoded == ("NULL" if kind == "binary" else data)
    assert db.sql(f"SELECT temperature,`load`,coolant_level,spindle_power,pump_power FROM {schema}.measurements ORDER BY id DESC LIMIT 1") == "34.8\t82\t24\t820\t180"
    print(f"{schema} byte lengths and equality, 65,535-byte topic, UTF-8, binary, malformed data, JSON and projection verified")



def stopped_writer(db, root, password):
    table = "mqttsuite_demo.mqtt_messages"
    with writer(root, db, "mqttsuite_demo", db.socket, password, EXAMPLES / "workshop.json") as (peer, log, child):
        wait_for(lambda: "ensured raw MQTT table" in log.read_text(), "raw DDL")
        archive(db, "mqttsuite_demo", peer)
        assert "projection 'machine' insert failed" in log.read_text()
        assert db.sql("SELECT COUNT(*) FROM mqttsuite_demo.measurements") == "1"
        db.sql(f"RENAME TABLE {table} TO mqttsuite_demo.saved")
        publish(peer, MEASUREMENT, json.dumps(SAMPLE).encode())
        wait_for(lambda: db.sql("SELECT COUNT(*) FROM mqttsuite_demo.measurements") == "2", "independent measurements insert")
        assert "raw MQTT message insert failed" in log.read_text()
        db.sql(f"RENAME TABLE mqttsuite_demo.saved TO {table}")
        print("Rejected projection with intact raw data and rejected raw write with intact projection verified")

        publish(peer, "workshop/check", b"before")
        wait_for(lambda: db.sql(f"SELECT COUNT(*) FROM {table} WHERE payload='before'") == "1", "last marker")
        lock = ["mariadb", *db.options(), "--batch", "--skip-column-names", "--unbuffered"]
        with process(lock, root, stdin=subprocess.PIPE, stdout=subprocess.PIPE) as blocker:
            blocker.stdin.write(f"LOCK TABLES {table} WRITE; SELECT 1;\n".encode())
            blocker.stdin.flush()
            assert select.select([blocker.stdout], [], [], 5)[0] and blocker.stdout.readline() == b"1\n"
            publish(peer, "workshop/check", b"pending")
            pending = "SELECT COUNT(*) FROM information_schema.processlist WHERE user='mqttstore_demo' AND info LIKE 'INSERT INTO %'"
            wait_for(lambda: db.sql(pending) == "1", "a pending write despite MQTT PUBACK")
            child.send_signal(signal.SIGINT)
            assert receive(peer) == (0xe0, b"")
            peer.close()
            child.wait(timeout=8)
        wait_for(lambda: db.sql(pending) == "0", "database to settle")
        assert db.sql(f"SELECT COUNT(*) FROM {table} WHERE payload='before'") == "1"
        final = db.sql(f"SELECT COUNT(*) FROM {table} WHERE payload='pending'")
        assert final in {"0", "1"}
        print(f"Stopped with an insert pending, confirmed marker count 1, interrupted marker count {final}")

    with writer(root, db, "mqttsuite_demo", db.socket, password, EXAMPLES / "workshop.json") as (peer, _, _):
        publish(peer, "workshop/check", b"after")
        wait_for(lambda: db.sql(f"SELECT COUNT(*) FROM {table} WHERE payload='after'") == "1", "restart marker")
        assert db.sql(f"SELECT COUNT(*) FROM {table} WHERE payload='pending'") == final
        assert db.sql(f"SELECT COUNT(*) FROM {table} WHERE payload='before'") == "1"
        print("Restart with existing endpoint and fresh marker verified")


def projection(db, root, password):
    mapping = json.loads((EXAMPLES / "projections.json").read_text())
    rule = mapping["projections"][0]
    rule.pop("name")
    rule["columns"]["source"] = {"literal": "room's\\sensor"}
    path = root / "projection.json"
    path.write_text(json.dumps(mapping))
    db.sql("CREATE TABLE mqttsuite_demo.sensor_measurements (id INT AUTO_INCREMENT PRIMARY KEY, device_id TEXT, "
           "value DOUBLE NOT NULL, unit VARCHAR(32) DEFAULT 'default', source TEXT) CHARACTER SET utf8mb4")
    with writer(root, db, "mqttsuite_demo", db.socket, password, path) as (peer, log, _):
        for sample in (b'{"value":21.5,"unit":"C"}', b'{"value":22}', b'{"value":23,"unit":null}', b'{}'):
            publish(peer, "normalized/room1/temperature", sample)
        wait_for(lambda: "projection '' insert failed" in log.read_text(), "missing required value rejection")
        rows = db.sql("SELECT device_id,value,unit,HEX(source) FROM mqttsuite_demo.sensor_measurements ORDER BY id")
        literal = b"room's\\sensor".hex().upper()
        assert rows.splitlines() == [f"room1\t{value}\t{unit}\t{literal}" for value, unit in
                                    (("21.5", "C"), ("22", "default"), ("23", "NULL"))]
        print("Optional projection name, topic level, literal, missing field, explicit null and NOT NULL verified")


def filter_roots(db, root, password):
    db.sql("CREATE TABLE mqttsuite_demo.coverage (rule TEXT, reading INT)")
    path = root / "filters.json"
    rules = [dict(topic=pattern, table="coverage", columns={"rule": {"literal": pattern}, "reading": "/value"})
             for pattern in ("#", "+/pressure", "$shop/#")]
    path.write_text(json.dumps(rules))
    with writer(root, db, "mqttsuite_demo", db.socket, password, path, filters=("#", "$shop/#")) as (peer, _, _):
        for number, topic in enumerate(("room/pressure", "$shop/pressure", "done"), 1):
            publish(peer, topic, json.dumps({"value": number}).encode())
        wait_for(lambda: db.sql("SELECT COUNT(*) FROM mqttsuite_demo.coverage WHERE reading=3") == "1", "final projection")
        rows = db.sql("SELECT rule, reading FROM mqttsuite_demo.coverage ORDER BY reading, rule")
        assert rows.splitlines() == ["#\t1", "+/pressure\t1", "$shop/#\t2", "#\t3"]
        assert db.sql("SELECT COUNT(*) FROM mqttsuite_demo.mqtt_messages WHERE topic='$shop/pressure'") == "1"
        print("Root wildcard projections skip dollar topics. Explicit projection and raw archive each stored the report")


def recover(root, source, target, password):
    db = "mqttsuite_demo"
    backup = "archive_backup"
    restore = "archive_restore"
    source.sql(f"CREATE USER '{backup}'@'localhost' IDENTIFIED VIA unix_socket AS '{ADMIN}';"
               f"GRANT SELECT ON {db}.* TO '{backup}'@'localhost'")
    target.sql(f"CREATE USER '{restore}'@'localhost' IDENTIFIED VIA unix_socket AS '{ADMIN}';"
               f"CREATE DATABASE recovered CHARACTER SET utf8mb4;"
               f"GRANT CREATE,INSERT,SELECT ON recovered.* TO '{restore}'@'localhost';"
               "CREATE TABLE recovered.occupied (id int)")
    before = counts(source, db, backup)
    dump = ["mariadb-dump", *source.options(backup), "--single-transaction", "--hex-blob", "--skip-triggers",
            "--skip-add-drop-table", "--skip-add-locks", "--skip-disable-keys", db, "mqtt_messages", "measurements"]
    snapshot = subprocess.run(dump, check=True, capture_output=True, timeout=12).stdout
    assert snapshot and before == counts(source, db, backup) and b"DROP TABLE" not in snapshot
    assert target.sql("SHOW TABLES FROM recovered", restore) == "occupied"
    target.sql("DROP TABLE recovered.occupied")
    if target.sql("SHOW TABLES FROM recovered", restore) != "":
        raise AssertionError("Restore requires an empty destination")
    subprocess.run(["mariadb", *target.options(restore), "recovered"], input=snapshot, check=True, timeout=12)
    assert before == counts(target, "recovered", restore)
    for table, columns in [("mqtt_messages", "HEX(topic), HEX(payload)"),
                           ("measurements", "temperature,`load`,coolant_level,spindle_power,pump_power")]:
        assert source.sql(f"SELECT {columns} FROM {db}.{table} ORDER BY id", backup) == target.sql(
            f"SELECT {columns} FROM recovered.{table} ORDER BY id", restore)
    print("Nonempty target detected. Empty target restored. Counts, cutoffs, topic and payload bytes and measurements match", before)

    target.sql("CREATE USER 'mqttstore_demo'@'127.0.0.1' IDENTIFIED BY '" + password + "';"
               "GRANT INSERT ON recovered.* TO 'mqttstore_demo'@'127.0.0.1'")
    with writer(root, target, "recovered", source.socket, password, EXAMPLES / "workshop.json",
                ["--auto-create-raw-table=false"]) as (peer, log, _):
        assert "MariaDB: connected" not in log.read_text()
        publish(peer, MEASUREMENT, json.dumps(dict(SAMPLE, temperature=19.25)).encode())
        wait_for(lambda: "MariaDB: connected" in log.read_text(), "first statement connection")
        for table, row in zip(("mqtt_messages", "measurements"), before, strict=True):
            count = int(row.split()[0]) + 1
            wait_for(lambda: target.sql(f"SELECT COUNT(*) FROM recovered.{table}") == str(count), "next " + table)
        assert target.sql("SELECT temperature FROM recovered.measurements ORDER BY id DESC LIMIT 1") == "19.25"
        assert before == counts(source, db, backup)
        print("TCP target with source socket configured, INSERT-only writer, next two writes and unchanged source verified")
        archive(target, "recovered", peer)


def topic_suffixes(root):
    with socket.socket() as broker:
        broker.bind(("127.0.0.1", 0))
        broker.listen()
        broker.settimeout(4)
        endpoint = [sys.argv[1], "--config-file", "", "in-mqtt", "--disabled=false", "remote", "--host", "127.0.0.1",
                    "--port", str(broker.getsockname()[1]), "socket", "--reconnect=false", "session", "--client-id", "probe"]
        database = ["db", "--host", "localhost", "--socket", str(root / "unused.sock"), "storage", "--auto-create-raw-table=false"]
        for suffix, qos in [("###0", 0), ("###1", 1), ("###2", 2), ("###1x", None), ("###", None), ("###3", None), ("#/west", None)]:
            cmd = [*endpoint, "sub", "--topic", "machines/" + suffix, *database]
            with process(cmd, root, stderr=subprocess.DEVNULL, stdout=subprocess.DEVNULL):
                peer, _ = broker.accept()
                with peer:
                    peer.settimeout(4)
                    assert receive(peer)[0] == 0x10
                    send(peer, 0x20, b"\0\0")
                    header, packet = receive(peer)
                    if qos is None:
                        assert (header, packet) == (0xe0, b"")
                    else:
                        assert header == 0x82 and packet[2:] == text("machines/#") + bytes([qos])
                        send(peer, 0x90, packet[:2] + bytes([qos]))
    print("QoS suffixes 0, 1 and 2 verified on wire. Bad suffixes and invalid filters disconnected without SUBSCRIBE")


def sessions(root):
    inspection = [sys.argv[1], "--config-file", "", "--command-line=active"]
    endpoint = ["in-mqtt", "--disabled=false", "remote", "--host", "127.0.0.1", "--port", "18883", "session"]
    destination = ["sub", "--topic", "test/in", "db", "--database", "archive", "--username", "writer"]
    for args in (["--retain-session"], ["--retain-session=true", "--client-id", ""]):
        refused = subprocess.run([*inspection, *endpoint, *args, *destination], cwd=root, capture_output=True, timeout=5)
        assert b"--retain-session requires --client-id" in refused.stderr + refused.stdout

    for args in ([], ["--retain-session=true", "--client-id", "archive"]):
        first = subprocess.run([*inspection, *endpoint, *args, *destination], cwd=root, capture_output=True, text=True, timeout=5)
        assert first.returncode == 2 and not first.stderr
        command = shlex.split(first.stdout[first.stdout.index(sys.argv[1]):].replace("\\\n", " "))
        assert ("--retain-session=true" if args else "--retain-session=false") in command
        second = subprocess.run([*inspection, *command[1:]], cwd=root, capture_output=True, text=True, timeout=5)
        assert second.returncode == 2 and not second.stderr and second.stdout == first.stdout
    print("Clean and persistent session profiles replayed, persistent sessions rejected missing and empty client IDs")


def main():
    if len(sys.argv) != 2 or not Path(sys.argv[1]).is_absolute() or not __debug__ or os.getuid() == 0:
        raise SystemExit("Run as a regular user with assertions enabled and an absolute MQTTStore executable path")
    os.umask(0o077)
    with socket_directory() as work:
        root = Path(work)
        for key in ("HOME", "XDG_STATE_HOME", "XDG_CONFIG_HOME", "XDG_RUNTIME_DIR", "TMPDIR"):
            os.environ[key] = work
        sessions(root)
        topic_suffixes(root)
        with Database(root / "s", 731, False).run() as source, Database(root / "t", 732, True).run() as target:
            password = secrets.token_hex()
            source.sql("CREATE DATABASE mqttsuite_demo;"
                       "CREATE USER 'mqttstore_demo'@'localhost' IDENTIFIED BY '" + password + "';"
                       "GRANT CREATE,INSERT ON mqttsuite_demo.* TO 'mqttstore_demo'@'localhost'")
            source.sql((EXAMPLES / "measurements.sql").read_text())
            stopped_writer(source, root, password)
            projection(source, root, password)
            filter_roots(source, root, password)
            recover(root, source, target, secrets.token_hex())


if __name__ == "__main__":
    main()
