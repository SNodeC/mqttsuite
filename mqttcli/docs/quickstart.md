# MQTTCLI — Quickstart

*Simulate a greenhouse sensor*

[Guide collection](README.md) · [Install MQTTCLI](../README.md#installation) · [Examples](examples/) · [Next · User’s Guide](user-guide.md)

Copyright © 2026 Volker Christian · [me@vchrist.at](mailto:me@vchrist.at)

The air in Mara’s greenhouse is humid, yet the soil in her test pot is dry. Before asking an agent what to do, she wants to check what the sensor actually sent. Did the receiver get both readings in the same message? Did the value for the soil arrive as a number?

Use MQTTCLI twice. One copy listens like the display in Mara’s packing room. The other stands in for the sensor. You will change one reading and watch exactly what reaches the display. You need MQTTBroker, MQTTCLI, jq and the example files in this repository.

The broker and client come from the same suite. Use `command -v mqttbroker mqttcli jq` to check what each shell will run. For a package installation, open [MQTTSuite on GitHub](https://github.com/SNodeC/mqttsuite), select the tag or commit that matches the package source, then choose **Code → Download ZIP**. Extract the whole tree so relative links between books, examples and PDFs work offline. For a source build, use the checkout you built. In each terminal start in the directory containing `mqttbroker/` and `mqttcli/`.

**Predict before you start.** What do you expect the publisher to print if no subscriber is listening?

## 1. Put the observer in place

Install [both applications](../../docs/guides/packages.md) or [build them from source](../../docs/guides/build-from-source.md). Open three terminals in the top-level MQTTSuite folder on a private host with no equipment attached. Use `ss -ltn` to check that port 18883 is free. If occupied, choose a free port in a private copy of the broker profile and use that number in both clients.

**Terminal 1.** Start the broker and leave it running. The [private configuration](../../mqttbroker/docs/examples/private.conf) accepts connections from this computer only.

```bash
mqttbroker --config-file mqttbroker/docs/examples/private.conf
```

Look for `listener started` for `in-mqtt` in terminal 1. In terminal 2 confirm `127.0.0.1:18883` with `ss -ltn`. This is the broker’s local address. Clients use it as their remote address.

**Terminal 2.** Start the display. An instance selects a transport. Here `in-mqtt` uses IPv4. An empty `--config-file` keeps other settings out of this exercise. The `session` section sets delivery defaults. The `sub` action asks to hear matching topics. `greenhouse/#` includes the whole subtree, so the display can also see later assessments and requests.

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

In terminal 3 inspect the [five-field file](examples/morning.json). Temperature is in °C, both moisture readings are percentages, and east and west radiation are in W/m². Use `jq -c` to put the reading on one line. The file stays easy to inspect. Quoting `"$reading"` passes the complete object to MQTTCLI as one argument.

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
publish_reading() {
    mqttcli \
        --config-file "" \
        in-mqtt \
            --disabled=false \
            remote \
                --host 127.0.0.1 \
                --port 18883 \
            socket \
                --retry=false \
                --reconnect=false \
            session \
                --client-id greenhouse-sensor \
                --qos 1 \
            pub \
                --topic greenhouse/measurements \
                --message "$1"
}

publish_reading "$reading"
```

Look for `PUBACK received` in terminal 3. That acknowledgement covers the publisher’s exchange with the broker. Terminal 2 should display `greenhouse/measurements` and all five fields. Any key order is acceptable. If you see one outer string with escaped quotation marks around keys, the producer may have encoded the JSON twice. Compare the [two representations](system-guide.md#3-what-reaches-the-terminal).

## 3. Change one variable

Keep terminal 2 running. In terminal 3 update soil moisture while leaving the four other fields alone.

```bash
reading=$(jq -c '.soil_moisture = 38' <<< "$reading")
jq '.soil_moisture, .humidity' <<< "$reading"
publish_reading "$reading"
```

The two numbers in terminal 3 should be 38 and 82. The function from chapter 2 sends the edited object. In terminal 2 compare the two reports. Soil moisture should have risen from 24 to 38 while humidity stayed at 82. MQTTCLI delivered those values. Deciding whether to request water is a separate job for the [greenhouse agent](../../mqttmcp/docs/quickstart.md).

What happens while the display is off? Stop terminal 2 with Ctrl+C. Send the reading from terminal 3 and then restart the subscriber. This publisher did not ask the broker to keep a copy, so the display should stay quiet. Wait for the subscription acknowledgement and send one more reading to see the connection working again. Stop terminal 2 and then terminal 1 with Ctrl+C. To repeat the exercise, restart the broker and reader before loading the original file in terminal 3.

**Compare the two receipts.** These are selected fields from the reader, with times and log decoration omitted. If both rows say 24, check whether you reloaded the input file after editing.

| Receipt | Humidity | Soil moisture |
| --- | --- | --- |
| First | `"humidity": 82` | `"soil_moisture": 24` |
| Second | `"humidity": 82` | `"soil_moisture": 38` |
