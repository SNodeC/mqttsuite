# MQTTBridge — Quickstart

*Carry a report to the office and send a reply*

[Guide collection](README.md) · [Install MQTTBridge](../README.md#installation) · [Examples](examples/) · [Next · User’s Guide](user-guide.md)

Copyright © 2026 Volker Christian · [me@vchrist.at](mailto:me@vchrist.at)

The office needs Mara’s measurements, but a reader in the office should not have to connect to the greenhouse broker. Each site already has a broker of its own. You will connect the two, send one report to the office and return a note from the next shift.

With both sites on one computer, the clearest way to tell them apart is the port number. Write **site · 18883** and **office · 18884** beside your terminals. The port tells you which broker you are talking to. The topic tells you what you are sending or listening for.

**Predict before you start.** If the office receives a prefixed topic, can publishing that name send it back?

## 1. Start two brokers

If you installed binaries, open the [MQTTSuite repository](https://github.com/SNodeC/mqttsuite), select the tag or revision matching your installation and choose **Code → Download ZIP**. Extract it and open the folder containing both `mqttbroker` and `mqttbridge`. Run the commands from that folder.

Open five terminals in the top-level MQTTSuite folder. You need the full MQTTBroker build, MQTTBridge, MQTTCLI, jq and the supplied example files. Check that both ports are free and keep the exercise separate from equipment.

**Terminal 1.** Start the site broker using [private.conf](../../mqttbroker/docs/examples/private.conf). Leave it running.

```bash
mqttbroker --config-file mqttbroker/docs/examples/private.conf
```

**Terminal 2.** Start the office broker using [central.conf](../../mqttbroker/docs/examples/central.conf). It listens on 18884. Leave this terminal open too.

```bash
mqttbroker --config-file mqttbroker/docs/examples/central.conf
```

**Terminal 3.** Open [greenhouse.json](examples/greenhouse.json) from `mqttbridge/docs/examples/` in an editor. Find the two ports and compare the `topics` entries beside each connection. This file gives each client a fixed ID, so run just one copy of the bridge. The bridge reads this file without saving changes at startup. Work on a private copy so a later editor exercise cannot overwrite the example. Leave administration off here.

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

The extra logging shows the broker’s reply to each subscription request. Look in terminal 3 for `Return codes: 0x01` beside each of `garden+site` and `garden+office`. The broker granted quality of service (QoS) 1. In MQTTCLI look for `r: 1`. A grant of 0 means delivery at QoS 0. Stop on `0x80` or `r: 128`, which mean refusal.

Leave terminals 1–3 running. Use the same two Bash shells for the remaining roles. Stop the old reader with Ctrl+C before changing sides and wait for the new grant.

| Phase | Terminal 4 reads | Terminal 5 sends |
| --- | --- | --- |
| Export | Office 18884 | Site 18883, morning with humidity 82 |
| Return | Site 18883 | Office 18884, `checked` |
| Filter check | Office 18884 | Site 18883, morning then `site-only` then humidity 81 |

## 2. Export a measurement

**Terminal 4.** Listen at the office. The filter starts with `relay/site/office/` because the bridge adds the route to the front of the topic. That makes it possible to tell where a report came from.

```bash
office_reader() {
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
}

office_reader
```

**Terminal 5.** Once terminal 4 shows that the office broker accepted the subscription, publish the morning report to the site. Check the port in this command. You are sending to 18883 and listening on 18884.

```bash
reading=$(jq -c . mqttcli/docs/examples/morning.json)

send_site() {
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
                --topic greenhouse/measurements \
                --message "$1"
}

send_site "$reading"
```

Expect the topic `relay/site/office/greenhouse/measurements`. The payload still has five numbers. A subscriber to just `greenhouse/#` at the office misses this name. A subscriber on the site sees the original name.

## 3. Return a shift report

The office has received the measurements and wants to tell Mara that the shift has checked them. Reverse the roles of the two brokers. In terminal 4 stop the reader with Ctrl+C. Start the next reader on port 18883 so Mara can see what comes back to the site.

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

Wait for the new subscription in terminal 4. In terminal 5 send `checked` to the office broker on 18884. The bridge listens for `reports/#` there, so it should carry this note back to the site.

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

Look for `relay/office/site/reports/shift` with `checked`. No rule consumes this result again. Now check that the site cannot send reports the wrong way. Keep a reader at the receiving end throughout this test. Stop terminal 4’s site reader with Ctrl+C and run `office_reader` on 18884. Wait for its grant. In terminal 5 run `send_site "$reading"` on 18883 with the original humidity of 82. Confirm it arrives at the office.

In terminal 5 send this report to the **site**.

```bash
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
            --topic reports/shift \
            --message site-only
```

Watch terminal 4 for `relay/site/office/reports/shift`. It should stay absent because the site client selects only measurements. Repeat the morning measurement with a different value. In terminal 5 set `reading=$(jq -c '.humidity = 81' mqttcli/docs/examples/morning.json)`, then run `send_site "$reading"`. Expect the new measurement on 18884. Two successful measurements surrounding the missing report distinguish a selective route from a broken reader.

Stop the subscriber, bridge and both brokers. In terminal 3 record the location of `$lab/lab.json` if you plan to continue. Otherwise retire just this private lab copy after the bridge stops. Keep the original example unchanged. If you see repeated prefixes, disconnect the bridge first and check for broad filters before testing again.

**Office reader, last two measurements.** The timestamps and alignment vary. The two visible markers bracket the local-only publication.

```text
relay/site/office/greenhouse/measurements   "humidity": 82
relay/site/office/greenhouse/measurements   "humidity": 81
```

If both markers are missing, check for `garden+office` and `Return codes: 0x01` on the same connection. A grant from before a disconnect describes an older subscription.
