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

MQTTStore records MQTT messages in MariaDB. You can look up the original message exactly as it arrived or select values from a JSON report and store them in columns that you can query with SQL.

## Motivation

The thermometer in Mara’s greenhouse reads 21 °C now. How hot was it just before the west shade came down? How long did the air stay warm afterwards? The latest reading cannot answer those questions. Mara needs a sequence of measurements and a record of what the agent requested.

## Practical example

In the [Quickstart](docs/quickstart.md) you will send [one morning report](../mqttcli/docs/examples/reading.json) and look for it in two tables. The archive keeps the original message. A **projection** tells MQTTStore which fields to copy into separate columns. Open [workshop.json](docs/examples/workshop.json) and follow `temperature` to its column in [the measurements table](docs/examples/measurements.sql).

Now consider the number `80` sent to a shade controller. It belongs in the archive alongside the time of the request. It has no temperature or soil reading, so the measurements table should stay unchanged. Mara would need a separate measurement to tell when the shade actually moved.

## Architecture

![How storage works](docs/figures/system-guide.svg)

One MQTT instance combines an MQTT subscription with a database connection. For each publication the writer submits a raw insert and then evaluates matching projections for JSON. Each insert has its own outcome.

## Communication possibilities

Choose an MQTT stream or WebSocket over IPv4, IPv6 or Unix transport, with TLS where needed. Choose a local MariaDB socket or a reachable database host independently. Keep the database on a private network.

## Capabilities and limitations

The application can create the raw table. Your database administrator owns the schema, grants and typed tables. Plan for duplicate messages and missing rows across failures. Even a small message can fail a column constraint. A large message may exceed the server packet limit because its bytes can occur several times in one statement. Check the [archive limits](docs/reference/README.md#raw-storage) before collecting live data. There is no distributed transaction between the broker and MariaDB.

## Installation

Install `mqttsuite-store`, `mqttsuite-broker` and `mqttsuite-cli` or build the three programs from source. You also need a disposable MariaDB instance, its command-line client, Bash, GNU coreutils and `jq`. To get the [examples](docs/examples/) for a packaged installation, open [MQTTSuite](https://github.com/SNodeC/mqttsuite) at the matching tag or commit, choose **Code → Download ZIP** and extract it. Start each shell in the directory containing `mqttstore/`. The [Quickstart](docs/quickstart.md) walks through the same exercise and adds a deliberately incomplete measurement.

## Quickstart

In a dedicated Bash terminal at the MQTTSuite root, get the test socket’s absolute path, server ID and data directory from the person or process that provisioned your disposable instance. Use its administrator login in place of `test_admin`. Disable client history in this terminal before entering any private values.

```bash
read -r -p 'Test server socket: ' database_socket
[[ $database_socket == /* && -S $database_socket ]] &&
    MYSQL_HISTFILE='' mariadb --no-defaults --protocol=SOCKET \
        --socket="$database_socket" -u test_admin -p
```

At the MariaDB prompt identify the server and account. Stop if the results differ from the expected test instance. This exercise needs a strict SQL mode. Check for either `STRICT_TRANS_TABLES` or `STRICT_ALL_TABLES`. Keep this terminal open for the final queries.

```sql
SELECT CURRENT_USER(), @@server_id, @@socket, @@datadir, @@sql_mode;
```

Choose a unique, long random alphanumeric password and replace the marker. Start with a fresh schema and user. Run the following at the database prompt, stopping on any error.

```sql
CREATE DATABASE mqttsuite_demo
  CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

CREATE USER 'mqttstore_demo'@'localhost'
  IDENTIFIED BY 'REPLACE-WITH-A-UNIQUE-PASSWORD';

GRANT CREATE, INSERT ON mqttsuite_demo.*
  TO 'mqttstore_demo'@'localhost';
```

Now load [the table definition](docs/examples/measurements.sql) in the same client. Its five measurement columns each need a number.

```sql
source mqttstore/docs/examples/measurements.sql
```

From another Bash terminal at the MQTTSuite root, create a private working directory and give the verified socket a local name. Paste the absolute name from `@@socket`. Stop on any error. An existing link or private file means you should [check the existing setup](docs/user-guide.md#1-choose-the-subscription) before proceeding.

```bash
umask 077
mkdir -p ../mqtt-work
read -r -p 'Verified socket: ' database_socket
[[ $database_socket == /* && -S $database_socket ]] &&
    ln -sT -- "$database_socket" ../mqtt-work/mariadb.sock
```

In the same shell, open your editor to create `../mqtt-work/store.conf`. Replace the marker with your password. Keep the three lines separate. Check with `ls -l ../mqtt-work/store.conf` that only you can read and write it (`-rw-------`).

```ini
in-mqtt.db.host="localhost"
in-mqtt.db.socket="../mqtt-work/mariadb.sock"
in-mqtt.db.password="REPLACE-WITH-A-UNIQUE-PASSWORD"
```

Verify the writer’s login on that same socket. Enter its password at the prompt.

```bash
mariadb --no-defaults --protocol=SOCKET \
    --socket=../mqtt-work/mariadb.sock -u mqttstore_demo -p \
    mqttsuite_demo -e 'SELECT CURRENT_USER(), @@server_id; SHOW TABLES'
```

Expect `mqttstore_demo@localhost`, the same server ID and `measurements`. If any differs, check the socket destination and grants before starting a writer.

With port 18883 free, run the private broker in terminal 1. Confirm the listener is yours before connecting the writer.

```bash
mqttbroker --config-file mqttbroker/docs/examples/private.conf
```

Run the writer in terminal 2. Wait for `r: 1`, `MariaDB: connected` and `ensured raw MQTT table`. These establish the subscription grant, database connection and a successful table setup statement. Sending a sample checks whether the writer can actually insert a row.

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

Send one reading in terminal 3.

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

In the database session compare the latest sample with the raw message.

```sql
SELECT topic, payload_format, payload_text
FROM mqttsuite_demo.mqtt_messages ORDER BY id DESC LIMIT 1;
SELECT temperature, `load`, coolant_level, spindle_power, pump_power
FROM mqttsuite_demo.measurements ORDER BY id DESC LIMIT 1;
```

Look for `34.8`, `82`, `24`, `820` and `180`. The original JSON remains in `mqtt_messages`. Stop the writer and broker with Ctrl+C. The rows remain available for queries.

## Operating modes

Omit `--projection-file` for a raw archive. Include it for typed analysis alongside the archive. To use a managed raw table, supply `--auto-create-raw-table=false` in the storage section after preparing that table.

## Configuration

`in-mqtt` selects a client instance. `remote` points at the broker, `sub` selects publications and `db` names the database connection. Under `db storage` select tables and projections. See [settings and columns](docs/reference/README.md#banner).

## Integration with other applications

Follow [the complete greenhouse](../docs/guides/greenhouse.md#record-measurements-and-decisions) to record a translated vendor measurement and compare it with a later assessment. Subscribe downstream of MQTTIntegrator to obtain stable names across device models. Capture MQTTMCP decisions on `workshop/#`. For central archiving via MQTTBridge change both the subscription and the projection filter to include the destination prefix.

## Operation and maintenance

Monitor row counts, freshness and failed inserts independently. Back up the schema, rows and projection definitions together. Use the [restore exercise](docs/operator-guide.md#3-preserve-and-restore) to verify both tables on an independent test server. Check a fresh write there before relying on the backup.

## Security

Separate the archive writer and reporting accounts. Limit access to raw payloads and store passwords outside the checkout. Protect service logs, configuration and backups.

## Troubleshooting

If both tables stay empty, open a second terminal and [listen with MQTTCLI](docs/user-guide.md#1-choose-the-subscription). When the messages are visible there, check the writer’s subscription and repeat the [MariaDB login check](docs/quickstart.md#2-connect-the-writer).

If only the archive grows, open the last raw message beside the projection file. Does its topic match? Are all five numbers present? Look in the writer log for the projection name and MariaDB error number. The [incomplete sample](docs/quickstart.md#4-test-an-incomplete-sample) lets you reproduce this situation on the test database.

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
