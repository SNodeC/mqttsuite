<!-- snodec:begin page-header -->
<a id="banner"></a><a id="page-overview"></a>
<p><picture><source media="(max-width: 640px)" srcset="../media/nav/banner-guides-compact.svg"><img src="../media/nav/banner-guides.svg" alt="MQTTSuite — Guides" width="100%"></picture></p>
<p><a href="README.md#banner" title="Up to Guides"><picture><source media="(prefers-color-scheme: dark)" srcset="../media/nav/up-guides-dark.svg"><img src="../media/nav/up-guides-light.svg" alt="Up to Guides" title="Up to Guides" width="160" height="28"></picture></a><a href="https://github.com/VolkerChristian#banner" title="Volker Christian account"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../media/nav/account-icon-dark.svg"><source media="(max-width: 640px)" srcset="../media/nav/account-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../media/nav/account-dark.svg"><img align="right" src="../media/nav/account-light.svg" alt="Volker Christian account" title="Volker Christian account"></picture></a><a href="https://github.com/SNodeC#banner" title="SNode.C organization"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../media/nav/organization-icon-dark.svg"><source media="(max-width: 640px)" srcset="../media/nav/organization-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../media/nav/organization-dark.svg"><img align="right" src="../media/nav/organization-light.svg" alt="SNode.C organization" title="SNode.C organization"></picture></a><a href="../../README.md#banner" title="MQTTSuite repository"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../media/nav/repository-icon-dark.svg"><source media="(max-width: 640px)" srcset="../media/nav/repository-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../media/nav/repository-dark.svg"><img align="right" src="../media/nav/repository-light.svg" alt="MQTTSuite repository" title="MQTTSuite repository"></picture></a><br clear="all"></p>
<!-- snodec:end page-header -->

# Follow a workshop report through MQTTSuite

An MQTT publisher sends a message under a name called a topic. A broker delivers it to clients that have subscribed to a matching name. MQTTSuite lets you translate messages, move them between brokers, keep a database archive and give applications access through the Model Context Protocol (MCP). Each function can run independently.

Here one machine sends five numbers. You will follow the same temperature from the vendor’s `t` field to a display at the office, a row in MariaDB and a tool result in an MCP client. The client calls MQTTMCP directly. No model or provider account is needed.

<a id="decide-who-starts-the-site"></a>

## Prepare the two brokers

Use a private Linux host with all six [applications](../../README.md#install), `jq`, OpenSSL, Bash, `snodec-mcp-client` and the [matching checkout and MCP client build](../../mqttmcp/docs/reference/tools.md#build-from-the-matching-sources). Start each shell in the top-level directory. Reserve loopback ports 18883, 18884 and 3337. Keep equipment disconnected.

Keep the terminal numbers below when following instructions in another guide. Start just one broker per port. If you later try the agent application with its own broker, stop this exercise first.

| Terminal | Process | Check before publishing |
| --- | --- | --- |
| 1 and 2 | Workshop and office brokers | Each owns its loopback listener |
| 3 | Translator | The broker accepts `vendor/machine` |
| 4 and 5 | Bridge and office reader | Both bridge connections and the reader have grants |
| 6 plus SQL prompt | Archive writer | The database and subscription are ready |
| 7 and 8 | MQTTMCP and its client | The subscription is active |
| 9 and 10 | Machine and workshop display | The display has its grant before the machine sends |

First follow [the database setup](../../mqttstore/docs/quickstart.md#1-prepare-the-database) and [the writer login check](../../mqttstore/docs/quickstart.md#2-connect-the-writer). Stop before **Start the archive**. Keep the verified SQL session open.

In terminal 1 start the broker for the workshop. Leave it running.

```bash
mqttbroker --config-file mqttbroker/docs/examples/private.conf
```

In terminal 2 start a second broker for the office. Confirm that your processes own ports 18883 and 18884 respectively.

```bash
mqttbroker --config-file mqttbroker/docs/examples/central.conf
```

The second loopback listener lets you test both directions without exposing either port to the network. A separate office host would need its own access controls.

<a id="translate-the-sensor-at-the-site"></a>

## Translate the machine report

Examine [the vendor message](../../mqttintegrator/docs/examples/machine.json) beside [the mapping](../../mqttintegrator/docs/examples/workshop.json). MQTTIntegrator subscribes to `vendor/machine` at the workshop. Its rule publishes on `workshop/measurements` with longer field names and the original units. The output topic falls outside the input filter.

| Vendor | Workshop | Meaning | Sample |
| --- | --- | --- | ---: |
| `t` | `temperature` | Temperature in °C | 34.8 |
| `ld` | `load` | Load in percent | 82 |
| `cl` | `coolant_level` | Coolant level in percent | 24 |
| `sp` | `spindle_power` | Spindle power in W | 820 |
| `pp` | `pump_power` | Pump power in W | 180 |

Start the translator in terminal 3. The extra logging shows whether the broker granted the requested quality of service (QoS).

```bash
mqttintegrator \
    --config-file "" \
    --log-component-level=iot.mqtt.client=5 \
    integrator \
        --mqtt-mapping-file mqttintegrator/docs/examples/workshop.json \
    in-http \
        --disabled=true \
    in-https \
        --disabled=true \
    in-mqtt \
        --disabled=false \
        remote \
            --host 127.0.0.1 \
            --port 18883
```

Look for `Return codes: 0x01`. This means QoS 1. For each subscription requesting level 1 below, wait for that grant or its MQTTCLI equivalent `r: 1`. Stop on a lower grant, refusal (`0x80` or `r: 128`) or no reply.

## Connect the office

In terminal 4 start one bridge with a private copy of [its routes](../../mqttbridge/docs/examples/workshop.json). The bridge uses a different client identity on each broker.

```bash
umask 077
mkdir -p ../mqtt-work
lab=$(mktemp -d ../mqtt-work/bridge.XXXXXXXX)
cp mqttbridge/docs/examples/workshop.json "$lab/lab.json"

mqttbridge \
    --config-file "" \
    --log-component-level=iot.mqtt.client=5 \
    bridge \
        --definition "$lab/lab.json" \
    admin-legacy \
        --disabled=true \
    admin-tls \
        --disabled=true
```

Check the grants for both `workshop+site` and `workshop+office`. If one is missing, verify that port and filter in `"$lab/lab.json"`. Stop the bridge before correcting its copy and repeat the `mqttbridge` command in that terminal. Both routes add prefixes that keep forwarded traffic outside their input filters. The outbound name includes the bridge prefix `relay/`, the sending prefix `site/` and the destination prefix `office/`. In terminal 5 start an office display that accepts any topic below that prefix.

```bash
mqttcli \
    --config-file "" \
    in-mqtt \
        --disabled=false \
        remote \
            --host 127.0.0.1 \
            --port 18884 \
        session \
            --qos 1 \
        sub \
            --topic 'relay/site/office/#'
```

Wait for the grant. An office subscription to `workshop/#` would miss this message.

## Record measurements and decisions

In terminal 6 run MQTTStore against the workshop broker. Its subscription covers all topics under `workshop/`. The [projection](../../mqttstore/docs/examples/workshop.json) copies the five fields on the measurement topic into individual columns. A text decision elsewhere under `workshop/` would reach the raw archive alone.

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

Wait for `MariaDB: connected`, `ensured raw MQTT table` and `r: 1`. These establish the login, table setup and subscription. After publishing you will verify the inserts themselves.

## Read the topic without a model

In terminal 7 generate a temporary credential and start MQTTMCP. It offers an HTTP endpoint on loopback and subscribes to just the measurement topic.

```bash
umask 077
mkdir -p ../mqtt-work
lab=$(mktemp -d ../mqtt-work/reader.XXXXXXXX)
openssl rand -hex 32 > "$lab/token"
printf 'Reader directory %s\n' "$lab"
mqttmcp \
    --config-file "" \
    mcp \
        --transport http \
        --token-file "$lab/token" \
        --subscribe workshop/measurements \
    session \
        --client-id workshop-reader \
    in-mqtt \
        remote \
            --host 127.0.0.1 \
            --port 18883 \
    mcp-http \
        local \
            --host 127.0.0.1 \
            --port 3337
```

Wait for `MQTT session accepted`. Copy the printed directory name to terminal 8 when prompted. Keep the credential private. Define a client command in that shell so subsequent calls reach the same server.

```bash
read -r -p 'Reader directory: ' lab
export MCP_BEARER_TOKEN="$(cat "$lab/token")"
workshop_client() {
    snodec-mcp-client \
        --config-file "" \
        --log-console stderr \
        client \
            "$@" \
        mcp-client-http \
            remote \
                --host 127.0.0.1 \
                --port 3337
}
workshop_client --command call --name mqtt_subscriptions --arguments '{}'
```

Require `state` to be `active` for `workshop/measurements`. This subscription uses the default QoS 0. Keep terminal 8 open.

## Publish once and follow the reading

In terminal 10 start a second display on the workshop broker. It shows the local name without the bridge prefixes.

```bash
mqttcli \
    --config-file "" \
    in-mqtt \
        --disabled=false \
        remote \
            --host 127.0.0.1 \
            --port 18883 \
        session \
            --qos 1 \
        sub \
            --topic 'workshop/#'
```

Wait for `r: 1`. In terminal 9 use MQTTCLI to send the vendor file to the workshop broker.

```bash
reading=$(jq -c . mqttintegrator/docs/examples/machine.json)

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
            --topic vendor/machine \
            --message "$reading"
```

The publisher’s acknowledgement covers the first broker exchange. The subscribers can receive their copies in any order. Compare these results before sending anything else.

| Observer | Evidence |
| --- | --- |
| Workshop, terminal 10 | Five fields on `workshop/measurements` with `temperature` equal to 34.8 |
| Office, terminal 5 | The same payload on `relay/site/office/workshop/measurements` |
| Database | One raw message and one typed row for a single delivery |
| MCP client, terminal 8 | A message in the inbox under the local name |

At the SQL prompt compare the original translated JSON and the typed row.

```sql
SELECT * FROM mqttsuite_demo.measurements ORDER BY id DESC LIMIT 1;
SELECT topic, payload_text FROM mqttsuite_demo.mqtt_messages
ORDER BY id DESC LIMIT 6;
```

Both results should contain 34.8 °C, 82% load, 24% coolant and power values of 820 and 180 W. Now inspect the oldest message in the MQTTMCP inbox from terminal 8.

```bash
workshop_client --command call --name mqtt_peek --arguments '{}'
```

Look in `structuredContent` for `status` equal to `message`. The payload on `workshop/measurements` contains `temperature` with value 34.8. The call leaves that message available. To configure an agent to act on incoming messages, follow the [MQTTMCP Quickstart](../../mqttmcp/docs/quickstart.md) in a separate session.

<a id="follow-the-afternoon"></a>

## Return a report

Stop the office display with Ctrl+C. In terminal 5 listen on the workshop broker for messages coming back from the office.

```bash
mqttcli \
    --config-file "" \
    in-mqtt \
        --disabled=false \
        remote \
            --host 127.0.0.1 \
            --port 18883 \
        session \
            --qos 1 \
        sub \
            --topic 'relay/office/site/#'
```

Once the subscription is active use terminal 9 to publish on the office broker.

```bash
mqttcli \
    --config-file "" \
    in-mqtt \
        --disabled=false \
        remote \
            --host 127.0.0.1 \
            --port 18884 \
        socket \
            --reconnect=false \
        session \
            --qos 1 \
        pub \
            --topic reports/shift \
            --message checked
```

The workshop reader should see `checked` on `relay/office/site/reports/shift`. The bridge imports `reports/#` from the office. The machine’s original vendor report stays at the workshop.

## Diagnose and stop

If a result is missing, [trace the message](deployment.md#where-did-the-message-stop) before sending it again. For a missing local measurement subscribe separately to `vendor/machine` with MQTTCLI and compare field names with the translator log. At the office verify both sessions, the port and the full prefix. A disconnected destination can miss a reading. If only raw data arrives, check the projection error, required fields and column types before [archive recovery](../../mqttstore/docs/operator-guide.md).

In terminal 8 unset the credential with `unset MCP_BEARER_TOKEN`. Protect the private credential and database files. Stop both displays, MQTTMCP, MQTTStore, MQTTBridge and MQTTIntegrator with Ctrl+C, then the two brokers. Follow [the private shutdown checks](../../mqttstore/docs/quickstart.md#keep-or-retire) before retiring the database.
