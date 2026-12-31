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

MQTTStore subscribes to messages on an MQTT broker and records them in MariaDB. You can retrieve the original bytes and use SQL to analyse individual values from JSON messages.

## Motivation

A current reading cannot tell you how long a machine ran hot before a change of mode. An archive lets you compare the temperature history with the requests sent to the machine. To establish when it actually changed mode you also need a report from the machine.

## Practical example

In the [Quickstart](docs/quickstart.md) you send [one workshop report](../mqttcli/docs/examples/reading.json). A **projection** maps fields to database columns. Follow `temperature` from [workshop.json](docs/examples/workshop.json) into [the measurements table](docs/examples/measurements.sql). A separate command such as `start` has no temperature. It belongs only in the raw archive.

## Architecture

![How storage works](docs/figures/system-guide.svg)

Each MQTT instance pairs its subscription with a database connection. For each delivery it submits a raw insert, then separate inserts for matching JSON projections.

## Communication possibilities

MQTT streams and WebSocket support IPv4, IPv6 and Unix sockets, with optional TLS. Choose a local MariaDB socket or a private database host independently.

## Capabilities and limitations

MQTTStore can create the raw table. The administrator manages the schema, grants and typed tables. Column constraints can reject small messages. Repeated copies of bytes in one statement can exceed server packet limits. Check [archive limits](docs/reference/README.md#raw-storage). No transaction spans MQTT and MariaDB, so allow for duplicates and gaps.

## Installation

Install `mqttsuite-store`, `mqttsuite-broker` and `mqttsuite-cli` or build from source. Use Linux, Bash, GNU coreutils, Python 3, `jq` and MariaDB server and client tools. For packaged binaries extract the [examples](docs/examples/) from [MQTTSuite](https://github.com/SNodeC/mqttsuite) at the matching revision via **Code → Download ZIP**. Start each shell in the directory containing `mqttstore/`. The [Quickstart](docs/quickstart.md) explains each check.

## Quickstart

Use a disposable test instance. Stop on any error or identity mismatch. In a dedicated Bash terminal, either enter the independently verified absolute socket and substitute your administrator for `test_admin` here, or skip to private setup.

```bash
read -r -p 'Test server socket: ' database_socket
[[ $database_socket == /* && -S $database_socket ]] &&
    MYSQL_HISTFILE='' mariadb --no-defaults --protocol=SOCKET \
        --socket="$database_socket" -u test_admin -p
```

If you reached the SQL prompt, skip to the identity query below. Otherwise use the next three blocks to start a private server. Initialise it once as an ordinary user in a short directory. Record its path privately.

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

Keep this shell open. Start the socket-only server and wait up to 20 seconds.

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

Verify its peer, directory, ID, port and mode before opening SQL. On failure leave files and server alone.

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

For either route run this identity query and check the account, ID, socket, data directory and strict mode (`STRICT_ALL_TABLES` or `STRICT_TRANS_TABLES`) against provisioning records.

```sql
SELECT CURRENT_USER(), @@server_id, @@socket, @@datadir, @@sql_mode;
```

Use a fresh schema and account. Replace the marker with a unique long random alphanumeric password.

```sql
CREATE DATABASE mqttsuite_demo
  CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

CREATE USER 'mqttstore_demo'@'localhost'
  IDENTIFIED BY 'REPLACE-WITH-A-UNIQUE-PASSWORD';

GRANT CREATE, INSERT ON mqttsuite_demo.*
  TO 'mqttstore_demo'@'localhost';
```

Load [the table definition](docs/examples/measurements.sql) once.

```sql
source mqttstore/docs/examples/measurements.sql
```

This executes the following SQL. Do not repeat it.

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

In another Bash terminal link the verified absolute socket. For existing files [check the existing setup](docs/user-guide.md#1-choose-the-subscription).

```bash
umask 077
mkdir -p ../mqtt-work
read -r -p 'Verified socket: ' database_socket
[[ $database_socket == /* && -S $database_socket ]] &&
    ln -sT -- "$database_socket" ../mqtt-work/mariadb.sock
```

Create `../mqtt-work/store.conf` privately with the same password. Verify mode 600 with `ls -l ../mqtt-work/store.conf`.

```ini
in-mqtt.db.host="localhost"
in-mqtt.db.socket="../mqtt-work/mariadb.sock"
in-mqtt.db.password="REPLACE-WITH-A-UNIQUE-PASSWORD"
```

Verify the writer login.

```bash
mariadb --no-defaults --protocol=SOCKET \
    --socket=../mqtt-work/mariadb.sock -u mqttstore_demo -p \
    mqttsuite_demo -e 'SELECT CURRENT_USER(), @@server_id; SHOW TABLES'
```

Expect `mqttstore_demo@localhost`, the same ID and `measurements`. In terminal 1 use free port 18883.

```bash
mqttbroker --config-file mqttbroker/docs/examples/private.conf
```

Confirm listener ownership. Start the writer in terminal 2.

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

Wait for `MariaDB: connected`, `ensured raw MQTT table` and the subscription grant `r: 1`. In terminal 3 publish once.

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

Compare the original and the five numbers at the SQL prompt.

```sql
SELECT topic, payload_format, payload_text
FROM mqttsuite_demo.mqtt_messages ORDER BY id DESC LIMIT 1;
SELECT temperature, `load`, coolant_level, spindle_power, pump_power
FROM mqttsuite_demo.measurements ORDER BY id DESC LIMIT 1;
```

Expect 34.8, 82, 24, 820 and 180. Publish again and count.

```sql
SELECT COUNT(*) FROM mqttsuite_demo.mqtt_messages;
SELECT COUNT(*) FROM mqttsuite_demo.measurements;
```

Both counts should reach two. Send an incomplete report in isolation.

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

Repeat both query blocks. Expect three raw rows, two typed rows and a `machine` insert error. Stop writer then broker with Ctrl+C. Query again before leaving SQL with `quit`. Only for your own private instance, verify again before shutdown.

```bash
check_fixture && "${admin[@]}" -e SHUTDOWN && wait "$server" &&
    printf 'Stopped %s\n' "$lab"
```

Require `Stopped` before retiring any files.

## Operating modes

Without `--projection-file` only raw storage runs. Include it for typed rows. For an existing managed raw table use `--auto-create-raw-table=false` under storage.

## Configuration

Under `in-mqtt`, `remote` selects the broker, `sub` the topics, `db` the connection and `db storage` the tables and projections. See [settings and columns](docs/reference/README.md#banner).

## Integration with other applications

Follow [a workshop report](../docs/guides/greenhouse.md#record-measurements-and-decisions) through MQTTIntegrator for consistent names. Subscribe to `workshop/#` to include decisions published by MQTTMCP. After MQTTBridge forwarding, include the destination prefix in both filters.

## Operation and maintenance

Check both tables for freshness, counts and errors. Back up schema, rows and rules together. Verify [restoration and a new write](docs/operator-guide.md#3-preserve-and-restore) independently.

## Security

Separate writer and reporting accounts. Restrict payloads, logs, configuration and backups. Keep passwords outside the checkout.

## Troubleshooting

For two empty tables, [listen with MQTTCLI](docs/user-guide.md#1-choose-the-subscription), check the subscription and repeat the [MariaDB login check](docs/quickstart.md#2-connect-the-writer). If only raw rows arrive, compare topic and fields with the plan. Look for the projection name and database error number as in the [incomplete sample](docs/quickstart.md#4-test-an-incomplete-sample).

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
