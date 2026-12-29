<!-- snodec:begin page-header -->
<a id="banner"></a><a id="page-overview"></a>
<p><picture><source media="(max-width: 640px)" srcset="../media/nav/banner-guides-compact.svg"><img src="../media/nav/banner-guides.svg" alt="MQTTSuite — Guides" width="100%"></picture></p>
<p><a href="README.md#banner" title="Up to Guides"><picture><source media="(prefers-color-scheme: dark)" srcset="../media/nav/up-guides-dark.svg"><img src="../media/nav/up-guides-light.svg" alt="Up to Guides" title="Up to Guides" width="160" height="28"></picture></a><a href="https://github.com/VolkerChristian#banner" title="Volker Christian account"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../media/nav/account-icon-dark.svg"><source media="(max-width: 640px)" srcset="../media/nav/account-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../media/nav/account-dark.svg"><img align="right" src="../media/nav/account-light.svg" alt="Volker Christian account" title="Volker Christian account"></picture></a><a href="https://github.com/SNodeC#banner" title="SNode.C organization"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../media/nav/organization-icon-dark.svg"><source media="(max-width: 640px)" srcset="../media/nav/organization-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../media/nav/organization-dark.svg"><img align="right" src="../media/nav/organization-light.svg" alt="SNode.C organization" title="SNode.C organization"></picture></a><a href="../../README.md#banner" title="MQTTSuite repository"><picture><source media="(max-width: 640px) and (prefers-color-scheme: dark)" srcset="../media/nav/repository-icon-dark.svg"><source media="(max-width: 640px)" srcset="../media/nav/repository-icon-light.svg"><source media="(prefers-color-scheme: dark)" srcset="../media/nav/repository-dark.svg"><img align="right" src="../media/nav/repository-light.svg" alt="MQTTSuite repository" title="MQTTSuite repository"></picture></a><br clear="all"></p>
<!-- snodec:end page-header -->

# A day in Mara’s tomato greenhouse

Mara can see sunlight on one bed of tomatoes and shade on the other. From the packing room she wants to know which side of the roof needs shade, why one pot needs water and what the office can see. Follow a single morning report from the sensor to each of those places. You can try the journey with the broker and command-line tools first, then add a database or ask an agent to interpret the readings.

![Mara’s two beds, shade rollers, roof vent, soil probe and simulated dripper](../../mqttmcp/docs/figures/greenhouse-climate.svg)

Open the MQTTSuite folder that contains `mqttbroker/`, `mqttcli/` and `mqttintegrator/`. Start each numbered terminal in that folder on a private Linux host. Keep this exercise disconnected from all equipment. Check that ports 18883 and 18884 are free. Use the [package](packages.md#banner) or [source](build-from-source.md#banner) instructions for the programs you need and install `jq` for the publisher.

**Where to watch.** Terminals 1 and 2 run the site broker and the translator. Terminal 3 is Mara’s view of the greenhouse. Terminals 4 to 6 add the office. Terminal 7 records measurements if you choose to use MQTTStore. Keep terminal 8 for sending the sensor report. Wait until your readers are listening before you send it.

## Decide who starts the site

Decide whether you want the agent to respond today. Both routes use the same local port, so choose one before you start.

Keep terminal numbers in this chapter when another book uses the same numbers. Start each numbered shell in the MQTTSuite checkout unless the table says otherwise. Use a private test host with free ports and no connected equipment.

| Job and terminal | Directory and owner | Ready to continue when |
| --- | --- | --- |
| Site without agent, 1 | Checkout, you start the broker | The loopback listener on 18883 accepts the subscription in 3 |
| Site with agent, 1 plus the Quickstart shells | Private `mqtt-work`, the launcher starts the broker on 18883 | The saved conversation ID matches and the gateway has an active subscription |
| Translator and site reader, 2 and 3 | Checkout, Integrator and CLI use 18883 | The translator covers `vendor/roof` and the reader has its grant |
| Remote office, 4–6 | Checkout, second broker on 18884 and Bridge between both ports | Both connections are live and 6 has its grant |
| Optional archive, 7 plus a SQL prompt | Checkout, Store uses 18883 and the database from its Quickstart | The writer connects and subscribes. Leave the SQL session open for the query |
| Simulated sensor, 8 | Checkout, CLI publishes to 18883 | All selected readers are ready |

**To observe the messages yourself**, run [MQTTBroker](../../mqttbroker/README.md#banner) in terminal 1. Leave it running while you open terminal 2.

```bash
mqttbroker --config-file mqttbroker/docs/examples/private.conf
```

**To include the agent**, open [A day in the tomato greenhouse](../../mqttmcp/docs/quickstart.md#3-prepare-the-desktop). In the checkout open `mqttmcp/bootstrap/greenhouse/deployment.json`. Follow chapters 3 to 8, including setup and the broker launch. Its broker terminal is terminal 1 here. Skip the broker command above.

In CodexUI open **MQTT Greenhouse**. Compare its thread ID with the result from the setup terminal and check that `greenhouse/measurements` is active. Leave the setup, gateway and CodexUI terminals open. Return here before sending the first reading. This time the manufacturer’s sensor will supply it through MQTTIntegrator.

## Translate the sensor at the site

In terminal 2 run [MQTTIntegrator](../../mqttintegrator/README.md#banner). Its [mapping](../../mqttintegrator/docs/examples/greenhouse.json) subscribes to `vendor/roof`. It turns `t` into `temperature` and `rh` into `humidity`, with separate fields for soil and sunlight. The mapped topic falls outside its own input filter.

```bash
mqttintegrator \
    --config-file "" \
    --log-component-level=iot.mqtt.client=5 \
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

Wait for the request for `vendor/roof` and `Return codes: 0x01` in terminal 2. This broker has accepted the filter at QoS 1. A request alone leaves the outcome open. Stop on `0x80` and check the filter and broker policy.

**Terminal 3.** Start [MQTTCLI](../../mqttcli/README.md#banner) as Mara’s independent observer. When the broker accepts the subscription you will be able to see both the measurement and any replies. If you followed the agent route, use this window in place of the subscriber terminal in chapter 9 of the Quickstart.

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
            --topic 'greenhouse/#'
```

## Connect the office

Start an independent broker in terminal 4. In a distributed installation the listener would live on another machine and require appropriate access controls. The lab uses a second loopback port to exercise the routing without exposing a network listener.

```bash
mqttbroker --config-file mqttbroker/docs/examples/central.conf
```

In terminal 5 start [MQTTBridge](../../mqttbridge/README.md#banner) with [two broker connections](../../mqttbridge/docs/examples/greenhouse.json). Wait for both sessions. The outbound filter covers measurements only. The return filter covers office reports. The prefixes keep both outputs outside their input filters.

```bash
umask 077
mkdir -p ../mqtt-work
lab=$(mktemp -d ../mqtt-work/bridge.XXXXXXXX)
cp mqttbridge/docs/examples/greenhouse.json "$lab/lab.json"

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

The definition is a private copy. Before continuing, look for `Return codes: 0x01` for **both** `garden+site` and `garden+office`. If only one succeeds, check the other port and filter in `"$lab/lab.json"`. Stop Bridge before correcting the copy and repeat the `mqttbridge` command in that terminal.

In terminal 6 subscribe at the office. Wait for `r: 1` here and in terminal 3. A refusal (`r: 128`) or a lower grant (`r: 0`) means the experiment will not have the requested delivery guarantee.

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

## Record measurements and decisions

If you want a record of the morning, open [Prepare the database](../../mqttstore/docs/quickstart.md#1-prepare-the-database) in the MQTTStore Quickstart. Complete chapter 1 including the [climate table](../../mqttstore/docs/examples/climate.sql) once and continue through the login check in chapter 2. Leave the database session open. The site broker is already running. Return here and start only the writer in terminal 7.

```bash
mqttstore \
    --config-file "../mqtt-work/store.conf" \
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

From here the test starts **after translation**. Terminal 8 will publish directly to `greenhouse/measurements`, so a response no longer tests the vendor mapping. If you included the agent, keep the same conversation open. You have already sent the morning measurement through the translator. To avoid a second watering request, open [Send a sunny morning](../../mqttmcp/docs/quickstart.md#9-send-a-sunny-morning) and copy only the function from `publish_roof() {` through its closing brace into terminal 8. Skip the morning assignment and call.

Continue at [Did the water reach the pot?](../../mqttmcp/docs/quickstart.md#did-the-water-reach-the-pot). Send the `recheck` reading from terminal 8, then try the four readings in [Follow the moving shadow](../../mqttmcp/docs/quickstart.md#10-follow-the-moving-shadow). Wait for each turn and all five replies before sending another reading.

Check that the soil reading rises, sunlight moves west and cloud cover clears both shade targets. Cooling while humidity stays high leaves ventilation at 40 percent. Once humidity falls too, expect four explicit zero requests. Silence has a different meaning. Never replay a dose merely because an answer is uncertain.

In CodexUI claim control of the same conversation and ask why the humid morning still called for water. Request an explanation without tools. Observation input can remain active during interactive control. Pause the simulated publisher while reviewing the reply. Release control when finished.

## Diagnose and stop

- **No site reading.** Subscribe to `vendor/roof` with a separate MQTTCLI instance, check the exact field names and read the translator log.
- **No office reading.** Verify both broker sessions, the office port and the full output prefix. A disconnected destination can miss a reading.
- **Only the raw record appears.** Inspect the projection error, column types and required fields. Use the [archive recovery procedure](../../mqttstore/docs/operator-guide.md).
- **No assessment.** Confirm the agent build, thread binding, commission, observation policy and tool grants. Check the [operator guide](../../mqttmcp/docs/operator-guide.md) before considering another sample.

Stop sending. Close the UI and agent as described in the Quickstart. Stop the writer, office observer, bridge, office broker, site observer and translator with Ctrl+C. Stop the site broker last. Protect the private database and conversation files.
