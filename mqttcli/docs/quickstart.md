# MQTTCLI — Quickstart

*Simulate a greenhouse sensor*

Copyright © 2026 Volker Christian · [me@vchrist.at](mailto:me@vchrist.at)

The air in Mara’s greenhouse is humid, yet the soil in her test pot is dry. Before asking an agent what to do, she wants to check what the sensor actually sent. Did the receiver get both readings in the same message? Did the value for the soil arrive as a number?

Use MQTTCLI twice. One copy listens like the display in Mara’s packing room. The other stands in for the sensor. You will change one reading and watch exactly what reaches the display. You need MQTTBroker, MQTTCLI, jq and the example files in this repository.

![A controlled exchange](figures/quickstart.svg)

## 1. Put the observer in place

Open three terminals in the top-level MQTTSuite folder, where you can see both `mqttbroker/` and `mqttcli/`. Use a private machine with port 18883 free and no equipment attached.

**Terminal 1.** Start the broker and leave it running. The [private configuration](../../mqttbroker/docs/examples/private.conf) accepts connections from this computer only.

```bash
mqttbroker --config-file mqttbroker/docs/examples/private.conf
```

**Terminal 2.** Start the display. The filter `greenhouse/#` asks for everything below `greenhouse/`. This lets you see the measurements now and, if you later add an agent, its assessment and requests on neighbouring topics.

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

Wait for the broker to acknowledge the subscription. The client asks for quality of service (QoS) 1. Look for `r: 1` or a lower grant of 0. The number 128 means the broker refused the request. If you see only a connection attempt, check the address and the broker log in terminal 1 before sending the measurement.

## 2. Send the morning report

In terminal 3 inspect the [five-field file](examples/morning.json). Use `jq -c` to put the reading on one line. The file stays easy to inspect. Quoting `"$reading"` passes the complete object to MQTTCLI as one argument.

```json
{
    "humidity": 82,
    "soil_moisture": 24,
    "solar_east": 820,
    "solar_west": 180,
    "temperature": 34.8
}
```

```bash
reading=$(jq -c . mqttcli/docs/examples/morning.json)
```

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
            --client-id greenhouse-sensor \
            --qos 1 \
        pub \
            --topic greenhouse/measurements \
            --message "$reading"
```

The publisher should finish after the acknowledgement. Terminal 2 should display the concrete topic followed by the JSON values. Any key order is acceptable. A displayed string containing escaped braces suggests the producer encoded the JSON twice.

## 3. Change one variable

Keep terminal 2 running. In terminal 3 update soil moisture while leaving the four other fields alone.

```bash
reading=$(jq -c '.soil_moisture = 38' mqttcli/docs/examples/morning.json)
```

In terminal 3 run the long `mqttcli` command from chapter 2 again. Skip the earlier assignment to `reading`, which would put the original value back. In terminal 2 compare the two reports. Soil moisture should have risen from 24 to 38 while humidity stayed at 82. MQTTCLI delivered those values. Deciding whether to request water is a separate job for the [greenhouse agent](../../mqttmcp/docs/quickstart.md).

What happens while the display is off? Stop terminal 2 with Ctrl+C. Send the reading from terminal 3 and then restart the subscriber. This publisher did not ask the broker to keep a copy, so the display should stay quiet. Wait for the subscription acknowledgement and send one more reading to see the connection working again. Stop terminal 2 and then terminal 1 with Ctrl+C.
