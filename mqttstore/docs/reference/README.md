<!-- snodec:begin page-header -->
<a id="banner"></a><a id="page-overview"></a>
<p><picture><source media="(max-width: 640px)" srcset="../../../docs/media/nav/banner-mqttstore-compact.svg"><img src="../../../docs/media/nav/banner-mqttstore.svg" alt="MQTTSuite — MQTTStore" width="100%"></picture></p>
<p><a href="../README.md#banner" title="Up to Guides"><picture><source media="(prefers-color-scheme: dark)" srcset="../../../docs/media/nav/up-guides-dark.svg"><img src="../../../docs/media/nav/up-guides-light.svg" alt="Up to Guides" title="Up to Guides" width="160" height="28"></picture></a><a href="https://github.com/VolkerChristian#banner" title="Volker Christian account"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../../docs/media/nav/account-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../../docs/media/nav/account-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../../docs/media/nav/account-dark.svg"><img align="right" src="../../../docs/media/nav/account-light.svg" alt="Volker Christian account" title="Volker Christian account"></picture></a><a href="https://github.com/SNodeC#banner" title="SNode.C organization"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../../docs/media/nav/organization-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../../docs/media/nav/organization-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../../docs/media/nav/organization-dark.svg"><img align="right" src="../../../docs/media/nav/organization-light.svg" alt="SNode.C organization" title="SNode.C organization"></picture></a><a href="../../../README.md#banner" title="MQTTSuite repository"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../../docs/media/nav/repository-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../../docs/media/nav/repository-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../../docs/media/nav/repository-dark.svg"><img align="right" src="../../../docs/media/nav/repository-light.svg" alt="MQTTSuite repository" title="MQTTSuite repository"></picture></a><br clear="all"></p>
<!-- snodec:end page-header -->

# MQTTStore reference

[Room temperature exercise](temperature.md#banner) · [Projection schema](../../lib/projection-schema.json) · [Climate table](../examples/climate.sql) · [Greenhouse mapping](../examples/greenhouse.json)

## Connection hierarchy

Use `mqttstore --command-line=complete` on a clean private profile for the available transport instances and defaults. Set `remote` for the MQTT peer, `session` for client identity and QoS, `sub --topic` for delivery and `db` for the MariaDB connection. Use a separate database identity. A literal `#` in a file needs quoting.

| Section | Option | Effect |
| --- | --- | --- |
| `db` | `--socket` | Unix socket path takes precedence over TCP |
| `db` | `--host`, `--port` | Database server for TCP |
| `db` | `--database` | Existing database |
| `db` | `--username`, `--password` | Database credentials |
| `db storage` | `--raw-table` | Archive table, default `mqtt_messages` |
| `db storage` | `--auto-create-raw-table` | Issue CREATE TABLE IF NOT EXISTS when enabled |
| `db storage` | `--projection-file` | JSON definitions for additional inserts |

## Raw storage

| Column | Type | Meaning |
| ------ | ---- | ------- |
| `id` | `BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY` | Stable row id. |
| `received_at` | `TIMESTAMP(6)` | Database receive timestamp. |
| `source_instance` | `VARCHAR(255)` | MQTTSuite connection instance such as `in-mqtt`. |
| `topic` | `VARCHAR(1024)` | MQTT topic. |
| `qos` | `TINYINT UNSIGNED` | MQTT QoS of the received publish. |
| `retain_flag` | `BOOLEAN` | MQTT retain flag. |
| `dup_flag` | `BOOLEAN` | MQTT duplicate flag. |
| `packet_identifier` | `INT UNSIGNED NULL` | MQTT packet id when present. |
| `payload` | `LONGBLOB` | Original payload bytes. |
| `payload_text` | `LONGTEXT NULL` | Text copy when the payload is safe to expose as text. |
| `payload_json` | `JSON NULL` | Parsed JSON copy when parsing succeeds. |
| `payload_format` | `ENUM('json', 'text', 'binary')` | Payload classification. |

The table also has indexes on `received_at` and the first 255 characters of `topic`.

## Projection fields

Use an array or an object with a `projections` array. Give each entry a diagnostic `name`, MQTT filter `topic`, SQL `table` and non-empty `columns` object. Choose safe identifiers containing letters, digits and underscores. Use one source per column.

| Source | Interpretation |
| --- | --- |
| `"/value"` or `json_pointer` | JSON Pointer into the message |
| `topic_level` | Zero-based topic component |
| `literal` | Fixed string |
| `required` | Modifier that inserts NULL for a missing source instead of omitting the column |

Numbers remain numeric, booleans become SQL truth values, null becomes SQL NULL, strings are quoted and compound values are serialised. Validate data types and missing fields against actual table constraints. An invalid projection or failed SQL operation has an independent outcome from raw storage.
