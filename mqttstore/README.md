<!-- snodec:begin page-header -->
<a id="banner"></a><a id="page-overview"></a>
<p><picture><source media="(max-width: 640px)" srcset="../docs/media/nav/banner-mqttstore-compact.svg"><img src="../docs/media/nav/banner-mqttstore.svg" alt="MQTTSuite — MQTTStore" width="100%"></picture></p>
<p><a href="../README.md#banner" title="Up to MQTTSuite"><picture><source media="(prefers-color-scheme: dark)" srcset="../docs/media/nav/up-mqttsuite-dark.svg"><img src="../docs/media/nav/up-mqttsuite-light.svg" alt="Up to MQTTSuite" title="Up to MQTTSuite" width="160" height="28"></picture></a><a href="https://github.com/VolkerChristian#banner" title="Volker Christian account"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../docs/media/nav/account-icon-dark.svg"><source media="(max-width: 640px)" srcset="../docs/media/nav/account-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../docs/media/nav/account-dark.svg"><img align="right" src="../docs/media/nav/account-light.svg" alt="Volker Christian account" title="Volker Christian account"></picture></a><a href="https://github.com/SNodeC#banner" title="SNode.C organization"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../docs/media/nav/organization-icon-dark.svg"><source media="(max-width: 640px)" srcset="../docs/media/nav/organization-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../docs/media/nav/organization-dark.svg"><img align="right" src="../docs/media/nav/organization-light.svg" alt="SNode.C organization" title="SNode.C organization"></picture></a><a href="../README.md#banner" title="MQTTSuite repository"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../docs/media/nav/repository-icon-dark.svg"><source media="(max-width: 640px)" srcset="../docs/media/nav/repository-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../docs/media/nav/repository-dark.svg"><img align="right" src="../docs/media/nav/repository-light.svg" alt="MQTTSuite repository" title="MQTTSuite repository"></picture></a><br clear="all"></p>
<!-- snodec:end page-header -->

# MQTTStore

<!-- snodec:begin menu -->
<p>
  <a href="#quickstart" title="Start"><img src="../docs/media/menu/start.svg" alt="Start" width="160" height="28"></a>
  <a href="#installation" title="Install"><img src="../docs/media/menu/install.svg" alt="Install" width="160" height="28"></a>
  <a href="../docs/guides/build-from-source.md#banner" title="Build"><img src="../docs/media/menu/build.svg" alt="Build" width="160" height="28"></a>
  <a href="docs/user-guide.md" title="Use"><img src="../docs/media/menu/use.svg" alt="Use" width="160" height="28"></a>
  <a href="#configuration" title="Configure"><img src="../docs/media/menu/configure.svg" alt="Configure" width="160" height="28"></a>
  <a href="#architecture" title="Architecture"><img src="../docs/media/menu/architecture.svg" alt="Architecture" width="160" height="28"></a>
</p>

<!-- snodec:end menu -->

[Signed packages](../docs/guides/packages.md#banner) · [Build from source](../docs/guides/build-from-source.md#banner) · [All MQTTStore guides](docs/README.md#banner)

## Introduction

MQTTStore records messages from an MQTT broker in MariaDB. You choose which messages it subscribes to and which values from JSON messages you want to analyse with SQL. You can still retrieve the original bytes for each delivery.

## Motivation

The latest temperature alone cannot tell you how long a machine ran hot before it changed mode. With an archive you can compare the readings with the requests sent to the machine. To tell when it actually changed mode, look for a report from the machine itself.

## Practical example

In the [Quickstart](docs/quickstart.md) you publish [one workshop report](../mqttcli/docs/examples/reading.json). To see how a number reaches a database column, follow `temperature` from [workshop.json](docs/examples/workshop.json) into [the measurements table](docs/examples/measurements.sql). The rule that makes this connection is called a **projection**. A command such as `start` carries no temperature, so it belongs only in the raw archive.

## Architecture

![How storage works](docs/figures/system-guide.svg)

Each MQTT instance uses a database connection for the messages it subscribes to. For each delivery it first submits the original message for insertion, then submits a separate insert for every matching JSON projection.

## Communication possibilities

You can connect to the broker over IPv4, IPv6 or Unix sockets using MQTT streams or WebSocket, with optional TLS. Independently, choose a local socket or private host for MariaDB.

## Capabilities and limitations

MQTTStore can create the raw table. The administrator manages the schema, grants and tables with typed columns. Even a small message can violate a column constraint, while repeating the same bytes in one statement can exceed the server’s packet limit. Check the [archive limits](docs/reference/README.md#raw-storage) and allow for duplicates and gaps because no transaction spans MQTT and MariaDB.

## Installation

Install `mqttsuite-store`, `mqttsuite-broker` and `mqttsuite-cli` or build them from source. You need Linux, Bash, GNU coreutils, Python 3, `jq` and the MariaDB server and client tools. For packaged binaries, extract the [examples](docs/examples/) from the matching revision of [MQTTSuite](https://github.com/SNodeC/mqttsuite) via **Code → Download ZIP**. Open each shell in the directory containing `mqttstore/`. The [Quickstart](docs/quickstart.md) explains the checks below.

## Quickstart

Use only a disposable database and stop on any error or identity mismatch. If you have a test server, open a dedicated Bash terminal and enter its independently verified absolute socket path. Substitute your administrator for `test_admin`. Otherwise skip this login and start a private server below.

```bash
read -r -p 'Test server socket: ' database_socket
[[ $database_socket == /* && -S $database_socket ]] &&
    MYSQL_HISTFILE=/dev/null mariadb --no-defaults --protocol=SOCKET \
        --socket="$database_socket" -u test_admin -p
```

If you have an SQL prompt, go straight to the identity query below. To start your own server, use the next three blocks. Initialise it once as an ordinary user in a short directory and save the printed path privately.

```bash
umask 077
export PATH="$PATH:/usr/sbin" MYSQL_HISTFILE=/dev/null
test "$(id -u)" -ne 0 &&
    mkdir -p ../mqtt-work &&
    lab=$(mktemp -d "$(realpath ../mqtt-work)/store.XXXXXXXX") &&
    mariadb-install-db --no-defaults --datadir="$lab/data" \
        --skip-test-db --auth-root-authentication-method=socket \
        --auth-root-socket-user="$(id -un)" &&
    printf 'Private directory %s\n' "$lab"
```

Keep this shell open so you can check the server process later. Start MariaDB with only the local socket enabled and allow up to 20 seconds for startup.

```bash
database_socket="$lab/db.sock"
admin=(mariadb --no-defaults --protocol=SOCKET
       --socket="$database_socket" --user="$(id -un)")
mariadbd --no-defaults --skip-networking --server-id=58317 \
    --socket="$database_socket" --datadir="$lab/data" \
    --pid-file="$lab/server.pid" --tmpdir="$lab" \
    --sql-mode=STRICT_ALL_TABLES >"$lab/server.log" 2>&1 &
server=$!
deadline=$((SECONDS + 20))
while (( SECONDS < deadline )) && kill -0 "$server" &&
    ! grep -q 'ready for connections' "$lab/server.log"; do
    sleep 0.2
done
```

Before opening SQL, check which process owns the socket and verify the data directory, ID, port and mode. Leave the server and files alone if verification fails.

```bash
check_fixture() {
    local actual
    python3 - "$database_socket" "$server" <<'PY' &&
import os, socket, struct, sys
with socket.socket(socket.AF_UNIX) as peer:
    peer.connect(sys.argv[1])
    raw = peer.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12)
    pid, uid, _ = struct.unpack("3i", raw)
    if (pid, uid) != (int(sys.argv[2]), os.getuid()):
        sys.exit("Unexpected MariaDB process")
PY
    actual=$("${admin[@]}" -NBr -e 'SELECT @@server_id,
        @@socket, @@datadir, @@port, @@sql_mode') &&
    test "$actual" = "$(printf '58317\t%s\t%s/data/\t0\tSTRICT_ALL_TABLES' \
        "$database_socket" "$lab")"
}
check_fixture && "${admin[@]}"
```

Whichever route you used, compare the account, ID, socket and data directory with your setup records. Check that the mode includes `STRICT_ALL_TABLES` or `STRICT_TRANS_TABLES`.

```sql
SELECT CURRENT_USER(), @@server_id, @@socket, @@datadir, @@sql_mode;
```

Once the identity matches, create a fresh schema and writer account. Replace the marker with a unique long random alphanumeric password.

```sql
CREATE DATABASE mqttsuite_demo
  CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

CREATE USER 'mqttstore_demo'@'localhost'
  IDENTIFIED BY 'REPLACE-WITH-A-UNIQUE-PASSWORD';

GRANT CREATE, INSERT ON mqttsuite_demo.*
  TO 'mqttstore_demo'@'localhost';
```

At the same prompt load [the table definition](docs/examples/measurements.sql) once.

```sql
source mqttstore/docs/examples/measurements.sql
```

The file runs the statement below, so do not enter it again.

```sql
CREATE TABLE mqttsuite_demo.measurements (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,
  received_at TIMESTAMP(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
  temperature DOUBLE NOT NULL,
  `load` DOUBLE NOT NULL,
  coolant_level DOUBLE NOT NULL,
  spindle_power DOUBLE NOT NULL,
  pump_power DOUBLE NOT NULL
) ENGINE=InnoDB;
```

In another Bash terminal link the verified absolute socket path so the writer can find it. If files already exist, [check the existing setup](docs/user-guide.md#1-choose-the-subscription) first.

```bash
umask 077
mkdir -p ../mqtt-work
read -r -p 'Verified socket: ' database_socket
[[ $database_socket == /* && -S $database_socket ]] &&
    ln -sT -- "$database_socket" ../mqtt-work/mariadb.sock
```

Create `../mqtt-work/store.conf` privately with the writer password. Use `ls -l ../mqtt-work/store.conf` to check for mode 600.

```ini
in-mqtt.db.host="localhost"
in-mqtt.db.socket="../mqtt-work/mariadb.sock"
in-mqtt.db.password="REPLACE-WITH-A-UNIQUE-PASSWORD"
```

Try the writer login through the link before starting MQTTStore.

```bash
mariadb --no-defaults --protocol=SOCKET \
    --socket=../mqtt-work/mariadb.sock -u mqttstore_demo -p \
    mqttsuite_demo -e 'SELECT CURRENT_USER(), @@server_id; SHOW TABLES'
```

You should see `mqttstore_demo@localhost`, the same server ID and `measurements`. Once you have checked that port 18883 is free, start the broker in terminal 1.

```bash
mqttbroker --config-file mqttbroker/docs/examples/private.conf
```

Check that your broker owns the listener, then start the writer in terminal 2.

```bash
mqttstore \
    --config-file "../mqtt-work/store.conf" \
    in-mqtt \
        --disabled=false \
        remote \
            --host 127.0.0.1 \
            --port 18883 \
        session \
            --client-id measurements-archive \
            --qos 1 \
        sub \
            --topic 'workshop/#' \
        db \
            --username mqttstore_demo \
            --database mqttsuite_demo \
            storage \
                --projection-file mqttstore/docs/examples/workshop.json
```

Wait for `MariaDB: connected` and `ensured raw MQTT table`. Once the broker also grants the subscription with `r: 1`, publish a report from terminal 3.

```bash
reading=$(jq -c . mqttcli/docs/examples/reading.json)

mqttcli \
    --config-file "" \
    in-mqtt \
        --disabled=false \
        remote \
            --host 127.0.0.1 \
            --port 18883 \
        socket \
            --reconnect=false \
        session \
            --qos 1 \
        pub \
            --topic workshop/measurements \
            --message "$reading"
```

At the SQL prompt compare the original message with the five numbers the writer extracted.

```sql
SELECT topic, payload_format, payload_text
FROM mqttsuite_demo.mqtt_messages ORDER BY id DESC LIMIT 1;
SELECT temperature, `load`, coolant_level, spindle_power, pump_power
FROM mqttsuite_demo.measurements ORDER BY id DESC LIMIT 1;
```

You should see 34.8, 82, 24, 820 and 180. Publish the same report again and count the rows.

```sql
SELECT COUNT(*) FROM mqttsuite_demo.mqtt_messages;
SELECT COUNT(*) FROM mqttsuite_demo.measurements;
```

Both counts should reach two. With equipment still disconnected, send just the temperature to see which table accepts an incomplete report.

```bash
mqttcli \
    --config-file "" \
    in-mqtt \
        --disabled=false \
        remote \
            --host 127.0.0.1 \
            --port 18883 \
        socket \
            --reconnect=false \
        session \
            --qos 1 \
        pub \
            --topic workshop/measurements \
            --message '{"temperature":26}'
```

Repeat both pairs of queries. Expect three raw rows, two typed rows and a `machine` insert error. Stop the writer and then the broker with Ctrl+C. Query again before leaving SQL with `quit`. Use the following identity check and shutdown command only for the private instance you started yourself.

```bash
check_fixture && "${admin[@]}" -e SHUTDOWN && wait "$server" &&
    printf 'Stopped %s\n' "$lab"
```

Wait for `Stopped` before retiring any files.

## Operating modes

Omit `--projection-file` to keep just the raw archive or supply it to populate typed columns too. If you manage the raw table yourself, set `--auto-create-raw-table=false` under storage.

## Configuration

Under `in-mqtt`, choose the broker in `remote` and the topics in `sub`. Set the database connection in `db` and the tables and projections in `db storage` as described in [settings and columns](docs/reference/README.md#banner).

## Integration with other applications

Follow [a workshop report](../docs/guides/greenhouse.md#record-measurements-and-decisions) through MQTTIntegrator to give the fields consistent names. Subscribe to `workshop/#` if you also want MQTTMCP decisions. If MQTTBridge forwards the messages, include the destination prefix in both the subscription and the projection filter.

## Operation and maintenance

Check when each table last received a row, compare counts and look for errors. Back up the schema, rows and rules together so you can verify [restoration and a new write](docs/operator-guide.md#3-preserve-and-restore) separately.

## Security

Give the writer and reporting tools separate accounts. Restrict access to payloads, logs, configuration and backups, and keep passwords outside the checkout.

## Troubleshooting

If both tables stay empty, [listen with MQTTCLI](docs/user-guide.md#1-choose-the-subscription), check the subscription and repeat the [MariaDB login check](docs/quickstart.md#2-connect-the-writer). If only the archive grows, compare the topic and fields with the projection plan. Look for the projection name and database error number as in the [incomplete sample](docs/quickstart.md#4-test-an-incomplete-sample).

## Detailed documentation and downloads

[Documentation index](docs/README.md#banner) · [Shared deployment and security](../docs/guides/deployment.md#banner)

| Guide | Download |
| --- | --- |
| [Quickstart](docs/quickstart.md) | [PDF](docs/quickstart.pdf) |
| [User’s Guide](docs/user-guide.md) | [PDF](docs/user-guide.pdf) |
| [Operator’s Guide](docs/operator-guide.md) | [PDF](docs/operator-guide.pdf) |
| [System Guide](docs/system-guide.md) | [PDF](docs/system-guide.pdf) |

<!-- snodec:begin footer -->
Copyright © Volker Christian and contributors. MQTTSuite is dual-licensed under **[MIT](../LICENSE-MIT) OR [GPL-3.0-or-later](../LICENSE-GPL-3.0-or-later)**. SNode.C and bundled dependencies retain their own licensing terms.

Maintainer: [Volker Christian](https://github.com/VolkerChristian#banner). [Organization](https://github.com/SNodeC#banner) · [Contributing](../README.md#contributing) · [Security](https://github.com/SNodeC/.github/blob/main/SECURITY.md)
<!-- snodec:end footer -->
