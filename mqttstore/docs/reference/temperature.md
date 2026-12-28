<!-- snodec:begin page-header -->
<a id="banner"></a><a id="page-overview"></a>
<p><picture><source media="(max-width: 640px)" srcset="../../../docs/media/nav/banner-mqttstore-compact.svg"><img src="../../../docs/media/nav/banner-mqttstore.svg" alt="MQTTSuite — MQTTStore" width="100%"></picture></p>
<p><a href="../README.md#banner" title="Up to MQTTStore docs"><picture><source media="(prefers-color-scheme: dark)" srcset="../../../docs/media/nav/up-mqttstore-docs-dark.svg"><img src="../../../docs/media/nav/up-mqttstore-docs-light.svg" alt="Up to MQTTStore docs" title="Up to MQTTStore docs" width="160" height="28"></picture></a><a href="https://github.com/VolkerChristian#banner" title="Volker Christian account"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../../docs/media/nav/account-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../../docs/media/nav/account-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../../docs/media/nav/account-dark.svg"><img align="right" src="../../../docs/media/nav/account-light.svg" alt="Volker Christian account" title="Volker Christian account"></picture></a><a href="https://github.com/SNodeC#banner" title="SNode.C organization"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../../docs/media/nav/organization-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../../docs/media/nav/organization-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../../docs/media/nav/organization-dark.svg"><img align="right" src="../../../docs/media/nav/organization-light.svg" alt="SNode.C organization" title="SNode.C organization"></picture></a><a href="../../../README.md#banner" title="MQTTSuite repository"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../../../docs/media/nav/repository-icon-dark.svg"><source media="(max-width: 640px)" srcset="../../../docs/media/nav/repository-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../../../docs/media/nav/repository-dark.svg"><img align="right" src="../../../docs/media/nav/repository-light.svg" alt="MQTTSuite repository" title="MQTTSuite repository"></picture></a><br clear="all"></p>
<!-- snodec:end page-header -->

# Record room temperatures

Use the [Quickstart](../quickstart.md) database, account and private file. Stop the greenhouse writer. Start the loopback broker from the repository root in terminal 1 if it is offline.

```bash
mqttbroker --config-file mqttbroker/docs/examples/private.conf
```

## Create the typed table

In the database administrator session run the following SQL.

```sql
CREATE TABLE mqttsuite_demo.sensor_measurements (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,
  device_id VARCHAR(255) NOT NULL,
  value DOUBLE NOT NULL,
  unit VARCHAR(32) NULL,
  received_at TIMESTAMP(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6)
);
```

Use the supplied [projection file](../examples/projections.json).

The projection matches `normalized/+/temperature`, extracts the device from topic level 1, and reads `/value` and `/unit` from JSON. Topic levels are zero-based. `required: true` writes SQL NULL when the source is missing; without it, the column is omitted. It does not validate and reject the message before insertion. Here a missing `value` violates `NOT NULL`, causing the typed insert to fail; raw storage is independent. Choose nullability, defaults and validation to fit the data you accept.

## Start MQTTStore

Start the writer in terminal 2 and wait for the raw table confirmation and subscription.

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
            --topic 'normalized/#' \
        db \
            --username mqttstore_demo \
            --database mqttsuite_demo \
            storage \
                --projection-file mqttstore/docs/examples/projections.json
```

## Send a measurement

In terminal 3 publish a sample.

```bash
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
            --topic normalized/room1/temperature \
            --message '{"unit":"C","value":21.5}'
```

## Verify the raw message and projection

**Run — database client, with appropriate read access:**

```sql
SELECT topic, payload_text, payload_format
FROM mqttsuite_demo.mqtt_messages
ORDER BY id DESC LIMIT 1;

SELECT device_id, value, unit
FROM mqttsuite_demo.sensor_measurements
ORDER BY id DESC LIMIT 1;
```

**Expected result:** the raw row contains topic `normalized/room1/temperature` and the original JSON payload. The typed row contains device `room1`, value `21.5` and unit `C`. Stop MQTTStore and your demo broker with Ctrl+C when finished; the database remains until you deliberately remove it.

## Raw-only storage

Omit `--projection-file` when you only want raw persistence. The raw table records receive time, source instance, topic, QoS, retain/duplicate flags, packet identifier where present, original payload bytes and available text/JSON representations.

## Storage behavior

Raw-message and typed-projection inserts are separate operations. A failed projection does not undo a stored raw message. MQTT QoS does not guarantee exactly-once database insertion; account for duplicates in applications that require deduplication.

See [deployment](../../../docs/guides/deployment.md#banner), the [User’s Guide](../user-guide.md) and the [schema](../../lib/projection-schema.json).
