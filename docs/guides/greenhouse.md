<!-- snodec:begin page-header -->
<a id="banner"></a><a id="page-overview"></a>
<p><picture><source media="(max-width: 640px)" srcset="../media/nav/banner-guides-compact.svg"><img src="../media/nav/banner-guides.svg" alt="MQTTSuite — Guides" width="100%"></picture></p>
<p><a href="README.md#banner" title="Up to Guides"><picture><source media="(prefers-color-scheme: dark)" srcset="../media/nav/up-guides-dark.svg"><img src="../media/nav/up-guides-light.svg" alt="Up to Guides" title="Up to Guides" width="160" height="28"></picture></a><a href="https://github.com/VolkerChristian#banner" title="Volker Christian account"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../media/nav/account-icon-dark.svg"><source media="(max-width: 640px)" srcset="../media/nav/account-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../media/nav/account-dark.svg"><img align="right" src="../media/nav/account-light.svg" alt="Volker Christian account" title="Volker Christian account"></picture></a><a href="https://github.com/SNodeC#banner" title="SNode.C organization"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../media/nav/organization-icon-dark.svg"><source media="(max-width: 640px)" srcset="../media/nav/organization-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../media/nav/organization-dark.svg"><img align="right" src="../media/nav/organization-light.svg" alt="SNode.C organization" title="SNode.C organization"></picture></a><a href="../../README.md#banner" title="MQTTSuite repository"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../media/nav/repository-icon-dark.svg"><source media="(max-width: 640px)" srcset="../media/nav/repository-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../media/nav/repository-dark.svg"><img align="right" src="../media/nav/repository-light.svg" alt="MQTTSuite repository" title="MQTTSuite repository"></picture></a><br clear="all"></p>
<!-- snodec:end page-header -->

# A day in Mara’s tomato greenhouse

Mara wants to see whether the west bed needs shade and whether the test pot needs water. The roof sensor speaks a manufacturer-specific format. The office needs measurements, the database needs numbers, and Mara wants to discuss requests before trusting them. Each application has a separate job.

![Mara’s two beds, shade rollers, roof vent, soil probe and simulated dripper](../../mqttmcp/docs/figures/greenhouse-climate.svg)

Use a private Linux host with free loopback ports 18883 and 18884. Keep this exercise disconnected from all equipment. Start from the repository root in each terminal. Follow the [package](packages.md#banner) or [source](build-from-source.md#banner) instructions for the applications you select. Install `jq` for the publisher. Use one site broker throughout.

## Decide who starts the site

For a transport and storage exercise, start [MQTTBroker](../../mqttbroker/README.md#banner) in terminal 1. This is the site broker.

```bash
mqttbroker --config-file mqttbroker/docs/examples/private.conf
```

For an **agent exercise**, use the [MQTTMCP greenhouse Quickstart](../../mqttmcp/docs/quickstart.md) through chapter 8 instead of running the command above. Complete its profile setup, use its broker as terminal 1 and keep the agent and CodexUI terminals open separately. Use the dedicated test conversation. Wait for live coverage of `greenhouse/measurements` before sending anything. Keep the two exercises separate. Two processes cannot own the same listening address.

## Translate the sensor at the site

In terminal 2 run [MQTTIntegrator](../../mqttintegrator/README.md#banner). Its [mapping](../../mqttintegrator/docs/examples/greenhouse.json) subscribes to `vendor/roof`. It turns `t` into `temperature` and `rh` into `humidity`, with separate fields for soil and sunlight. The mapped topic falls outside its own input filter.

```bash
mqttintegrator \
    --config-file /dev/null \
    integrator \
        --mqtt-mapping-file mqttintegrator/docs/examples/greenhouse.json \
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

In terminal 3 use [MQTTCLI](../../mqttcli/README.md#banner) to monitor site measurements and decisions. Wait for the grant. For agent mode this monitor can take the place of the Quickstart monitor.

```bash
mqttcli \
    --config-file /dev/null \
    in-mqtt \
        --disabled=false \
        remote \
            --host 127.0.0.1 \
            --port 18883 \
        session \
            --qos 1 \
        sub \
            --topic 'greenhouse/#'
```

## Connect the office

Start an independent broker in terminal 4. In a distributed installation the listener would live on another machine and require appropriate access controls. The lab uses a second loopback port to exercise the routing without exposing a network listener.

```bash
mqttbroker --config-file mqttbroker/docs/examples/central.conf
```

In terminal 5 start [MQTTBridge](../../mqttbridge/README.md#banner) with [two broker connections](../../mqttbridge/docs/examples/greenhouse.json). Wait for both sessions. The outbound filter covers measurements only. The return filter covers office reports. The prefixes keep both outputs outside their input filters.

```bash
mqttbridge \
    --config-file /dev/null \
    bridge \
        --definition mqttbridge/docs/examples/greenhouse.json \
    admin-legacy \
        --disabled=true \
    admin-tls \
        --disabled=true
```

In terminal 6 subscribe at the office.

```bash
mqttcli \
    --config-file /dev/null \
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

## Record measurements and decisions

To include the archive, prepare the MariaDB account, private configuration file and [climate table](../../mqttstore/docs/examples/climate.sql) in the [MQTTStore Quickstart](../../mqttstore/docs/quickstart.md). Use the running site broker. In terminal 7 run only the writer.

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

Wait for the connection, raw table and subscription. The [projection](../../mqttstore/docs/examples/greenhouse.json) selects the measurement. Other greenhouse topics enter the raw archive only.

## Publish once and follow the reading

In terminal 8 send the [manufacturer sample](../../mqttintegrator/docs/examples/roof.json).

```bash
reading=$(jq -c . mqttintegrator/docs/examples/roof.json)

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
            --topic vendor/roof \
            --message "$reading"
```

Compare observations in order. The exact timing of the different subscribers is independent.

| Observer | Evidence |
| --- | --- |
| Site, terminal 3 | `greenhouse/measurements` with temperature 34.8 °C, humidity 82%, soil moisture 24%, east 820 and west 180 W/m² |
| Office, terminal 6 | The same payload under `relay/site/office/greenhouse/measurements` |
| Database, if selected | One raw measurement and one climate row for a single delivery |
| Agent, if selected | An observation in the selected conversation and an explanation of the simulated targets |

```sql
SELECT * FROM mqttsuite_demo.climate ORDER BY id DESC LIMIT 1;
SELECT topic, payload_text FROM mqttsuite_demo.mqtt_messages
ORDER BY id DESC LIMIT 6;
```

With the agent enabled, compare all five publications against [Mara’s procedure](../../mqttmcp/bootstrap/greenhouse/SKILL.md). Look for an assessment, more closure on the east than the west shade, 80 percent vent opening and 50 mL for the test pot. The simulation treats soil moisture and air humidity separately. The office should receive none of those requests. A broker receipt proves publication, never physical movement.

## Follow the afternoon

![Six rounds from the warm morning to the cooler, drier air](../../mqttmcp/docs/figures/greenhouse-rounds.svg)

The manufacturer sample supplies the morning reading. To continue without issuing it twice, define only the `publish_roof` function from [chapter 9](../../mqttmcp/docs/quickstart.md#9-send-a-sunny-morning) in terminal 8. Send the remaining five samples there and in chapter 10 one at a time. These samples go directly to the normalised topic. Wait for each result before continuing. A busy agent can combine or expire pending work.

Check that the soil reading rises, sunlight moves west and cloud cover clears both shade targets. Cooling while humidity stays high leaves ventilation at 40 percent. Once humidity falls too, expect four explicit zero requests. Silence has a different meaning. Never replay a dose merely because an answer is uncertain.

In CodexUI claim control of the same conversation and ask why the humid morning still called for water. Request an explanation without tools. Observation input can remain active during interactive control. Pause the simulated publisher while reviewing the reply. Release control when finished.

## Diagnose and stop

- **No site reading.** Subscribe to `vendor/roof` with a separate MQTTCLI instance, check the exact field names and read the translator log.
- **No office reading.** Verify both broker sessions, the office port and the full output prefix. A disconnected destination can miss a reading.
- **Only the raw record appears.** Inspect the projection error, column types and required fields. Use the [archive recovery procedure](../../mqttstore/docs/operator-guide.md).
- **No assessment.** Confirm the agent build, thread binding, commission, observation policy and tool grants. Check the [operator guide](../../mqttmcp/docs/operator-guide.md) before considering another sample.

Stop sending. Close the UI and agent as described in the Quickstart. Stop the writer, office observer, bridge, office broker, site observer and translator with Ctrl+C. Stop the site broker last. Protect the private database and conversation files.
