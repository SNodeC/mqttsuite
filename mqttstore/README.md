<!-- snodec:begin page-header -->
<a id="banner"></a><a id="page-overview"></a>
<p><picture><source media="(max-width: 640px)" srcset="../docs/media/nav/banner-mqttstore-compact.svg"><img src="../docs/media/nav/banner-mqttstore.svg" alt="MQTTSuite — MQTTStore" width="340"></picture></p>
<p><a href="../README.md#banner" title="Up to MQTTSuite"><picture><source media="(prefers-color-scheme: dark)" srcset="../docs/media/nav/up-mqttsuite-dark.svg"><img src="../docs/media/nav/up-mqttsuite-light.svg" alt="Up to MQTTSuite" title="Up to MQTTSuite" width="160" height="28"></picture></a><br clear="all"></p>
<!-- snodec:end page-header -->

# MQTTStore

<!-- snodec:begin menu -->

**[Quickstart](docs/quickstart.md)** · [Install](#installation) · [User’s Guide](docs/user-guide.md) · [Operate](docs/operator-guide.md) · [Architecture](#architecture)

<!-- snodec:end menu -->

[Signed packages](../docs/guides/packages.md#banner) · [Build from source](../docs/guides/build-from-source.md#banner) · [All MQTTStore guides](docs/README.md#banner)

## Introduction

MQTTStore records MQTT messages in MariaDB. You can look up the original message exactly as it arrived or select values from a JSON report and store them in columns that you can query with SQL.

## Motivation

The thermometer in Mara’s greenhouse reads 21 °C now. How hot was it just before the west shade came down? How long did the air stay warm afterwards? The latest reading cannot answer those questions. Mara needs a sequence of measurements and a record of what the agent requested.

## Practical example

In the [Quickstart](docs/quickstart.md) you will send [one morning report](../mqttcli/docs/examples/morning.json) and look for it in two tables. The archive keeps the original message. A **projection** tells MQTTStore which fields to copy into separate columns. Open [greenhouse.json](docs/examples/greenhouse.json) and follow `temperature` to its column in [the climate table](docs/examples/climate.sql).

Now consider the number `80` sent to a shade controller. It belongs in the archive alongside the time of the request. It has no temperature or soil reading, so the climate table should stay unchanged. Mara would need a separate measurement to tell when the shade actually moved.

## Architecture

One MQTT instance combines an MQTT subscription with a database connection. For each publication the writer submits a raw insert and then evaluates matching projections for JSON. Each insert has its own outcome.

## Communication possibilities

Choose an MQTT stream or WebSocket over IPv4, IPv6 or Unix transport, with TLS where needed. Choose a local MariaDB socket or a reachable database host independently. Keep the database on a private network.

## Capabilities and limitations

The application can create the raw table. Your database administrator owns the schema, grants and typed tables. Plan for duplicate messages and missing rows across failures. Even a small message can fail a column constraint. A large message may exceed the server packet limit because its bytes can occur several times in one statement. Check the [archive limits](docs/reference/README.md#raw-storage) before collecting live data. There is no distributed transaction between the broker and MariaDB.

## Installation

Install `mqttsuite-store`, `mqttsuite-broker` and `mqttsuite-cli` or build the three programs from source. You also need a disposable MariaDB instance, its command-line client, Bash, GNU coreutils and `jq`. To get the [examples](docs/examples/) for a packaged installation, open [MQTTSuite](https://github.com/SNodeC/mqttsuite) at the matching tag or commit, choose **Code → Download ZIP** and extract it. Start each shell in the directory containing `mqttstore/`. The [Quickstart](docs/quickstart.md) walks through the same exercise and adds a deliberately incomplete measurement.

## Quickstart

**What did the writer keep?** Start at the repository root. Use MQTTStore, MQTTBroker, MQTTCLI, jq and a disposable MariaDB instance. Inspect the rule with `jq .projections mqttstore/docs/examples/greenhouse.json`.

Choose a [managed or private database](docs/quickstart.md#1-prepare-the-database) and verify its identity before writing. Send two complete readings, then just a temperature. Expect three raw rows and two climate rows. Follow the [cleanup instructions](docs/quickstart.md#keep-or-retire) for your private instance. The [Quickstart PDF](docs/quickstart.pdf) contains the same steps for use beside the terminals.

## Operating modes

Omit `--projection-file` for a raw archive. Include it for typed analysis alongside the archive. To use a managed raw table, supply `--auto-create-raw-table=false` in the storage section after preparing that table.

## Configuration

`in-mqtt` selects a client instance. `remote` points at the broker, `sub` selects publications and `db` names the database connection. Under `db storage` select tables and projections. See [settings and columns](docs/reference/README.md#banner).

## Integration with other applications

Follow [the complete greenhouse](../docs/guides/greenhouse.md#record-measurements-and-decisions) to record a translated vendor measurement and compare it with a later assessment. Subscribe downstream of MQTTIntegrator to obtain stable names across device models. Capture MQTTMCP decisions on `greenhouse/#`. For central archiving via MQTTBridge change both the subscription and the projection filter to include the destination prefix.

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
