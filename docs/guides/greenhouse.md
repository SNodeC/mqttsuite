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
| Site with agent, 1 and CodexUI | Private application directory, the launcher starts the broker on 18883 | The saved conversation ID matches and the gateway has an active subscription |
| Translator and site reader, 2 and 3 | Checkout, Integrator and CLI use 18883 | The translator covers `vendor/machine` and the reader has its grant |
| Remote office, 4–6 | Checkout, second broker on 18884 and Bridge between both ports | Both connections are live and 6 has its grant |
| Optional archive, 7 plus a SQL prompt | Checkout, Store uses 18883 and the database from its Quickstart | The writer connects and subscribes. Leave the SQL session open for the query |
| Simulated sensor, 8 | Checkout, CLI publishes to 18883 | All selected readers are ready |

**To observe the messages yourself**, run [MQTTBroker](../../mqttbroker/README.md#banner) in terminal 1. Leave it running while you open terminal 2.

```bash
mqttbroker --config-file mqttbroker/docs/examples/private.conf
```

**To include the agent**, start the [reference application](../../mqttmcp/examples/greenhouse/README.md) in terminal 1 with `./start.sh`. Its broker replaces the separate broker above. Wait for readiness and leave the console drafts unsent while you test the translator.

Compare the CodexUI thread ID with `provisioning/case/thread-id`. Check the combined input and eight individual subscriptions with `./check.sh`. The manufacturer’s sensor will supply a partial report through MQTTIntegrator.

## Translate the sensor at the site

In terminal 2 run [MQTTIntegrator](../../mqttintegrator/README.md#banner). Its [mapping](../../mqttintegrator/docs/examples/workshop.json) subscribes to `vendor/machine`. It turns `t` into `temperature` and `ld` into `load`, with separate fields for soil and sunlight. The mapped topic falls outside its own input filter.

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

Wait for the request for `vendor/machine` and `Return codes: 0x01` in terminal 2. This broker has accepted the filter at QoS 1. A request alone leaves the outcome open. Stop on `0x80` and check the filter and broker policy.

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
            --topic 'workshop/#'
```

## Connect the office

Start an independent broker in terminal 4. In a distributed installation the listener would live on another machine and require appropriate access controls. The lab uses a second loopback port to exercise the routing without exposing a network listener.

```bash
mqttbroker --config-file mqttbroker/docs/examples/central.conf
```

In terminal 5 start [MQTTBridge](../../mqttbridge/README.md#banner) with [two broker connections](../../mqttbridge/docs/examples/workshop.json). Wait for both sessions. The outbound filter covers measurements only. The return filter covers office reports. The prefixes keep both outputs outside their input filters.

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

If you want a record of the morning, open [Prepare the database](../../mqttstore/docs/quickstart.md#1-prepare-the-database) in the MQTTStore Quickstart. Complete chapter 1 including the [measurements table](../../mqttstore/docs/examples/measurements.sql) once and continue through the login check in chapter 2. Leave the database session open. The site broker is already running. Return here and start only the writer in terminal 7.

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

Wait for the connection, raw table and subscription. The [projection](../../mqttstore/docs/examples/workshop.json) selects the measurement. Other greenhouse topics enter the raw archive only.

## Publish once and follow the reading

In terminal 8 send the [manufacturer sample](../../mqttintegrator/docs/examples/machine.json).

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

Compare observations in order. The exact timing of the different subscribers is independent.

| Observer | Evidence |
| --- | --- |
| Site, terminal 3 | `workshop/measurements` with temperature 34.8 °C, load 82%, soil moisture 24%, east 820 and west 180 W/m² |
| Office, terminal 6 | The same payload under `relay/site/office/workshop/measurements` |
| Database, if selected | One raw measurement and one measurements row for a single delivery |
| Agent, if selected | An observation in the selected conversation and an explanation of the simulated targets |

```sql
SELECT * FROM mqttsuite_demo.measurements ORDER BY id DESC LIMIT 1;
SELECT topic, payload_text FROM mqttsuite_demo.mqtt_messages
ORDER BY id DESC LIMIT 6;
```

The greenhouse agent gets its role, publishing instructions, workspace description, decision procedure and first prompt from [five text files](../../mqttmcp/examples/greenhouse/README.md#provision-the-greenhouse-agent-with-text). The skill explains why 24% means a 50 mL request for one test pot. A later air temperature reading alone cannot authorize another dose.

With the agent enabled, compare each receipt against [the decision procedure](../../mqttmcp/examples/greenhouse/provisioning/SKILL.md). The translator supplies five of the eight fields. Expect assessment, water, ventilation, heating and three shade targets. With no daylight history the agent leaves lighting alone. A prior daylight and cloud reading can change that result.

## Follow the afternoon

![Six rounds from the warm morning to the cooler, drier air](../../mqttmcp/docs/figures/greenhouse-rounds.svg)

To try the rest of the day use **Presets** in the [console](http://127.0.0.1:18080/clients/greenhouse/index.html). Its combined reports bypass the translator and exercise all eight inputs. The chart above follows four of the eight outputs.

Choose **Pot rechecked** and publish all once. Follow [the moving shadow](../../mqttmcp/docs/quickstart.md#10-follow-the-moving-shadow), waiting for the assessment after each new observation. To compare darkness at noon and at night, keep both solar readings at zero and send just the daylight change.

For each reading compare the subscriber, the conversation and the output targets. An omitted target and an explicit zero mean different things.

In CodexUI claim control of the same conversation and ask why the humid morning still called for water. Request an explanation without tools. Observation input can remain active during interactive control. Pause the simulated publisher while reviewing the reply. Release control when finished.

## Diagnose and stop

- **No site reading.** Subscribe to `vendor/machine` with a separate MQTTCLI instance, check the exact field names and read the translator log.
- **No office reading.** Verify both broker sessions, the office port and the full output prefix. A disconnected destination can miss a reading.
- **Only the raw record appears.** Inspect the projection error, column types and required fields. Use the [archive recovery procedure](../../mqttstore/docs/operator-guide.md).
- **No assessment.** Confirm the agent build, thread binding, commission, observation policy and tool grants. Check the [operator guide](../../mqttmcp/docs/operator-guide.md) before considering another sample.

Stop sending. Wait for the last turn to finish. Stop the writer, office observer, bridge, office broker, site observer and translator with Ctrl+C. Stop the site broker last. Protect the private database and conversation files.
