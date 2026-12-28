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

MQTTStore subscribes to MQTT publications and records them in MariaDB. Keep the payload bytes and MQTT delivery metadata together. Extract selected JSON values into ordinary relational tables for analysis.

## Motivation

The last value on a topic tells Mara how hot the greenhouse is now. To decide whether afternoon shade makes a difference she needs a time series and a record of what she requested.

## Practical example

The [climate projection](docs/examples/greenhouse.json) writes five sensor readings into a single row. A shade request on another topic remains available in the raw table. A request alone cannot establish that the shade moved.

## Architecture

![How storage works](docs/figures/system-guide.svg)

One MQTT instance combines an MQTT subscription with a database connection. For each publication the writer submits a raw insert and then evaluates matching projections for JSON. Each insert has its own outcome.

## Communication possibilities

Choose an MQTT stream or WebSocket over IPv4, IPv6 or Unix transport, with TLS where needed. Choose a local MariaDB socket or a reachable database host independently. Keep the database on a private network.

## Capabilities and limitations

The application can create the raw table. Your database administrator owns the schema, grants and typed tables. Plan for duplicate messages and missing rows across failures. There is no distributed transaction between the broker and MariaDB.

## Installation

Install `mqttsuite-store`, `mqttsuite-broker` and `mqttsuite-cli` or build the three programs from source. Supply a MariaDB server and client and `jq`. Run shell commands from the repository root.

## Quickstart

Use a disposable local MariaDB instance. In its administrator session choose a unique password in the following SQL, then run both blocks.

```sql
CREATE DATABASE mqttsuite_demo
  CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

CREATE USER 'mqttstore_demo'@'localhost'
  IDENTIFIED BY 'REPLACE-WITH-A-UNIQUE-PASSWORD';

GRANT CREATE, INSERT, SELECT, INDEX ON mqttsuite_demo.*
  TO 'mqttstore_demo'@'localhost';
```

```sql
CREATE TABLE mqttsuite_demo.climate (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,
  received_at TIMESTAMP(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
  temperature DOUBLE NOT NULL,
  humidity DOUBLE NOT NULL,
  soil_moisture DOUBLE NOT NULL,
  solar_east DOUBLE NOT NULL,
  solar_west DOUBLE NOT NULL
);
```

Create `$HOME/.config/mara/store.conf` outside the checkout. Use `umask 077`, create the parent with `mkdir -p "$HOME/.config/mara"` and edit a new file with the following content. Replace the socket with the server’s `socket` value and the password with the one you selected. Limit the file to mode 0600.

```ini
in-mqtt.db.socket="/run/mysqld/mysqld.sock"
in-mqtt.db.password="REPLACE-WITH-A-UNIQUE-PASSWORD"
```

Run the private broker in terminal 1.

```bash
mqttbroker --config-file mqttbroker/docs/examples/private.conf
```

Run the writer in terminal 2. Wait for the subscription acknowledgement and the log confirming the raw table.

```bash
mqttstore \
    --config-file "$HOME/.config/mara/store.conf" \
    in-mqtt \
        --disabled=false \
        remote \
            --host 127.0.0.1 \
            --port 18883 \
        session \
            --client-id climate-archive \
            --qos 1 \
        sub \
            --topic 'greenhouse/#' \
        db \
            --username mqttstore_demo \
            --database mqttsuite_demo \
            storage \
                --projection-file mqttstore/docs/examples/greenhouse.json
```

Send one reading in terminal 3.

```bash
reading=$(jq -c . mqttcli/docs/examples/morning.json)

mqttcli \
    --config-file /dev/null \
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
            --topic greenhouse/measurements \
            --message "$reading"
```

In the database session compare the latest sample with the raw message.

```sql
SELECT topic, payload_format, payload_text
FROM mqttsuite_demo.mqtt_messages ORDER BY id DESC LIMIT 1;
SELECT temperature, humidity, soil_moisture, solar_east, solar_west
FROM mqttsuite_demo.climate ORDER BY id DESC LIMIT 1;
```

Look for `34.8`, `82`, `24`, `820` and `180`. The original JSON remains in `mqtt_messages`. Stop the writer and broker with Ctrl+C. The rows remain available for queries.

## Operating modes

Omit `--projection-file` for a raw archive. Include it for typed analysis alongside the archive. To use a managed raw table, supply `--auto-create-raw-table=false` in the storage section after preparing that table.

## Configuration

`in-mqtt` selects a client instance. `remote` points at the broker, `sub` selects publications and `db` names the database connection. Under `db storage` select tables and projections. See [settings and columns](docs/reference/README.md#banner).

## Integration with other applications

Subscribe downstream of MQTTIntegrator to obtain stable names across device models. Capture MQTTMCP decisions on `greenhouse/#`. For central archiving via MQTTBridge change both the subscription and the projection filter to include the destination prefix.

## Operation and maintenance

Monitor row counts, freshness and failed inserts independently. Back up the schema, rows and projection definitions together. Test recovery on an isolated database before relying on those copies.

## Security

Separate the archive writer and reporting accounts. Limit access to raw payloads and store passwords outside the checkout. Protect service logs, configuration and backups.

## Troubleshooting

If both tables are empty, check the broker with MQTTCLI and the MariaDB login with the client. If only typed rows are absent, compare the topic and payload with the mapping. Check the log for the projection name and SQL error.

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
