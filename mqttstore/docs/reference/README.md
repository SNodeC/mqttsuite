<!-- snodec:begin page-header -->
<a id="banner"></a><a id="page-overview"></a>
<p><picture><source media="(max-width: 640px)" srcset="../../../docs/media/nav/banner-mqttstore-compact.svg"><img src="../../../docs/media/nav/banner-mqttstore.svg" alt="MQTTSuite — MQTTStore" width="100%"></picture></p>
<p><a href="../README.md#banner" title="Up to Guides"><picture><source media="(prefers-color-scheme: dark)" srcset="../../../docs/media/nav/up-guides-dark.svg"><img src="../../../docs/media/nav/up-guides-light.svg" alt="Up to Guides" title="Up to Guides" width="160" height="28"></picture></a><a href="https://github.com/VolkerChristian#banner" title="Volker Christian account"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../../docs/media/nav/account-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../../docs/media/nav/account-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../../docs/media/nav/account-dark.svg"><img align="right" src="../../../docs/media/nav/account-light.svg" alt="Volker Christian account" title="Volker Christian account"></picture></a><a href="https://github.com/SNodeC#banner" title="SNode.C organization"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../../docs/media/nav/organization-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../../docs/media/nav/organization-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../../docs/media/nav/organization-dark.svg"><img align="right" src="../../../docs/media/nav/organization-light.svg" alt="SNode.C organization" title="SNode.C organization"></picture></a><a href="../../../README.md#banner" title="MQTTSuite repository"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../../docs/media/nav/repository-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../../docs/media/nav/repository-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../../docs/media/nav/repository-dark.svg"><img align="right" src="../../../docs/media/nav/repository-light.svg" alt="MQTTSuite repository" title="MQTTSuite repository"></picture></a><br clear="all"></p>
<!-- snodec:end page-header -->

# MQTTStore reference

[Room temperature exercise](temperature.md#banner) · [Projection schema](../../lib/projection-schema.json) · [Measurements table](../examples/measurements.sql) · [Workshop mapping](../examples/workshop.json)

## Connection hierarchy

Start at the repository root with `mqttstore --config-file "" --command-line=complete` on a private profile. Open `mqttstore --config-file "" in-mqtt db --help` for the installed database defaults. Keep diagnostic output private because reconstructed commands can include option values. Use the [Quickstart](../quickstart.md#start-the-archive) for a complete executable command.

Select the client transport first. Under it, `remote` addresses the MQTT peer, `session` supplies the MQTT identity and default quality of service, and `sub --topic` requests delivery. Quote filters containing `#`. For example, `'normalized/###1'` requests `normalized/#` at QoS 1. The suffix must be exactly `##0`, `##1` or `##2`. A malformed suffix or a locally rejected request produces `MQTTStore subscription failed` before disconnect. Check every filter in that request. A later `r: 128` means the broker refused a filter it received. Database options belong to the same instance’s `db` section.

The default `session --retain-session=false` starts a clean MQTT session. A clean client can omit its ID if the broker accepts one assigned at connection time. For a persistent session, set `--retain-session`, supply a stable, nonempty `--client-id` and use a private `--session-store` for that client. Keep the same identity, broker and file together. Retaining a broker session does not provide a database transaction or repair a missing row. Check the [restart marker](../user-guide.md#1-choose-the-subscription) separately.

| Section | Option | Default and effect |
| --- | --- | --- |
| `db` | `--host` | Empty by default. Choose `localhost` for a Unix socket or an explicit IP address for TCP. |
| `db` | `--port` | 3306, the TCP port. |
| `db` | `--socket` | Unix socket named `run/mysqld/mysqld.sock` relative to the filesystem root. Verify the actual instance instead of relying on this default. |
| `db` | `--flags` | 0. An unsigned 32-bit mask passed to MariaDB Connector/C. Keep it at zero unless you have tested the requested connector flags. |
| `db` | `--database` | Empty by default. Name an existing database. |
| `db` | `--username`, `--password` | No credentials supplied by default. Set a dedicated writer identity and keep its password in the private file. |
| `db storage` | `--raw-table` | `mqtt_messages`. Choose a safe unqualified table name. |
| `db storage` | `--auto-create-raw-table` | True. Submit `CREATE TABLE IF NOT EXISTS` when storage is constructed. Set false for a preprovisioned table. |
| `db storage` | `--projection-file` | Unset. Without a file only the raw insert is submitted. |

## Check the database endpoint

The native and WebSocket entry points pass host, port, socket and flags together to the MariaDB connector. On Linux with MariaDB Connector/C, `localhost` selected the local socket. With `127.0.0.1` and a TCP port, a second test server received the data even with the first server’s socket configured. Use an explicit route, compare the account and server ID with the provisioning record and check a new row there. Two servers on one host may report the same hostname.

**Local socket.** Use the [private configuration](../quickstart.md#2-connect-the-writer) from the MQTTSuite root. In Bash run the following and compare the reported socket with `readlink -e ../mqtt-work/mariadb.sock`.

```bash
identity='SELECT CURRENT_USER(), @@server_id, @@socket, @@port, @@datadir'
mariadb --no-defaults --protocol=SOCKET \
    --socket=../mqtt-work/mariadb.sock -u mqttstore_demo -p \
    mqttsuite_demo -e "$identity"
```

**Loopback TCP.** Use a disposable TCP server with a login permitted from `127.0.0.1` and a prepared `mqttsuite_demo` database. In a separate private configuration select `in-mqtt.db.host="127.0.0.1"` and set `in-mqtt.db.port` to the actual numeric port. Supply this account’s password there. Start with this independent check in Bash.

```bash
read -r -p 'Test TCP port: ' database_port
identity='SELECT CURRENT_USER(), @@server_id, @@socket, @@port, @@datadir'
mariadb --no-defaults --protocol=TCP --host=127.0.0.1 \
    --port="$database_port" -u mqttstore_demo -p \
    mqttsuite_demo -e "$identity"
```

The server can report a socket path even when you reached it over TCP. Compare the ID, data directory and port. Stop on any mismatch. With the verified settings use the [writer](../quickstart.md#start-the-archive) and [sample](../quickstart.md#3-read-the-evidence), replacing the configuration filename in the writer command. Check both tables through the chosen endpoint using a reporting login.

## Raw storage

| Column | Type | Meaning |
| ------ | ---- | ------- |
| `id` | `BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY` | Local row number. |
| `received_at` | `TIMESTAMP(6)` | Server time for the insertion. |
| `source_instance` | `VARCHAR(255) NULL` | Writer connection name. |
| `topic` | `TEXT` | MQTT UTF-8 topic, at most 65,535 bytes. |
| `qos` | `TINYINT UNSIGNED` | QoS of the received publication. |
| `retain_flag`, `dup_flag` | `BOOLEAN` | Flags as delivered by the broker. |
| `packet_identifier` | `INT UNSIGNED NULL` | MQTT packet ID for QoS 1 or 2. |
| `payload` | `LONGBLOB` | Original payload bytes on a successful insert. |
| `payload_text` | `LONGTEXT NULL` | Text copy for JSON and text. |
| `payload_json` | `JSON NULL` | Parsed and serialized value on successful JSON parsing. |
| `payload_format` | `ENUM('json', 'text', 'binary')` | Classification explained below. |

The automatically created table uses `utf8mb4` and indexes `received_at` and the first 255 characters of `topic`. Inspect existing columns and indexes before relying on these capacities. See [schema preparation](../operator-guide.md#8-change-a-schema).

A parseable JSON value, even a scalar, qualifies for a projection. Raw NUL bytes disqualify a payload as JSON. Unparsed bytes that fail UTF-8 validation or include a byte below 9 or between 14 and 31 inclusive are binary. Other unparsed payloads, including an empty one, are text. Text classification cannot establish that content is safe to display. Treat payloads as untrusted.

The raw insert carries binary SQL literals. Each encoded byte needs two hexadecimal digits. A JSON message can appear three times in a statement, as original bytes, as text and in serialized form. Allow for all three lengths, topic, metadata and SQL syntax when checking `SELECT @@max_allowed_packet, @@sql_mode`. Test the largest real message. MQTT packet size, available memory, connector limits and column constraints still apply. Silence from the writer never proves durability. Check `OCTET_LENGTH(payload)` and `HEX(payload)` for a known sample.

## Projection fields

Use an array or an object containing a `projections` array. Each entry requires a `topic` filter, a target `table` and a non-empty `columns` object. Choose a descriptive `name` for diagnostics. It is optional and defaults to an empty string. Table and column identifiers are 1 to 64 ASCII letters, digits or underscores. The raw table name follows the same rule. Schema validation cannot check the actual database grants or table types.

| Source | Interpretation |
| --- | --- |
| `"/value"` or `json_pointer` | Non-empty JSON Pointer into the message. |
| `topic_level` | Zero-based MQTT topic component. |
| `literal` | Fixed string. |
| `required` | Optional modifier, false by default. True supplies SQL NULL for a missing source. |

Subscription and projection filters have separate jobs. The broker decides what arrives. Each projection then tests its own filter against the received topic. A leading `#` or `+` does not match a topic beginning with `$`. For example, to copy JSON reports from `$SYS/broker` into columns, request `--topic '$SYS/#'` and give the projection the filter `$SYS/#`. Quote the shell argument to keep the dollar sign literal. If an installation relies on a general projection for these topics, add the explicit rule and verify the resulting rows on a test copy before switching. The raw archive still receives every delivered message for insertion.

Choose one source per column. A missing optional source omits the column, so the table default can apply. An explicit JSON null always becomes SQL NULL. If all columns are omitted, MQTTStore skips that insert. Numbers remain numeric, booleans become SQL truth values, strings become byte literals and compound values are serialized. Check actual conversion and constraints on the target server. A failed projection leaves the outcome of the raw write independent.
