# MQTTCLI — Quickstart

*Simulate a greenhouse sensor*

Copyright © 2026 Volker Christian · [me@vchrist.at](mailto:me@vchrist.at)

One report tells Mara that the air is humid and the test pot is dry. Preserve that apparent contradiction as one JSON value. Use three shells, MQTTBroker, MQTTCLI, jq and the example files in the repository.

![A controlled exchange](figures/quickstart.svg)

## 1. Put the observer in place

Start every terminal in the repository root. Terminal 1 owns the isolated broker. Make sure nothing else owns the port. Leave the program in the foreground.

```bash
mqttbroker --config-file mqttbroker/docs/examples/private.conf
```

In terminal 2 enable just one client connection. Use a wildcard so the same observer can later see the assessment and actuator requests. There is no equipment on this broker.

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

The session asks for QoS 1. Wait for the returned code. A value of 0, 1 or 2 is a grant. A refusal is 128. If there is no connection, check the broker log and the selected address. A connecting socket alone cannot receive a sample.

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
    --config-file /dev/null \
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

Repeat just the publish command on the preceding page. Compare the two received documents. The client publishes the new value as supplied. It has no greenhouse logic. A separate agent, if deliberately connected to this simulation, decides whether the pot needs water.

Stop the subscriber, publish again, then reconnect. This example uses a clean observer and non-retained input. Expect no catch-up delivery. Publish a fresh sample after the grant as a positive control. Finish with Ctrl+C in terminals 2 and 1.
