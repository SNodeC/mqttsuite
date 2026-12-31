# MQTTCLI — Quickstart

*Simulate a machine reporting five measurements*

Copyright © 2026 Volker Christian · [me@vchrist.at](mailto:me@vchrist.at)

MQTTCLI sends and receives MQTT messages from a terminal. A broker connects the two sides. A sender publishes data on a named topic. A reader subscribes with a filter that specifies which topics it wants.

Run MQTTCLI twice to check that a workshop display receives a complete machine report. You will change one number, send the report again and check the change at the display. A final test shows how to reject a file containing two reports before either reaches the broker.

Install [both applications](../../docs/guides/packages.md) or [build them from source](../../docs/guides/build-from-source.md). Use Bash with jq for JSON processing and GNU timeout for the checked script. Verify the paths with `command -v mqttbroker mqttcli jq`.

For a package installation, select the matching source tag or commit on [MQTTSuite on GitHub](https://github.com/SNodeC/mqttsuite) and choose **Code → Download ZIP**. Extract the entire archive to keep the offline links between guides, examples and PDFs intact. If you compiled the programs, use that checkout. Start each terminal in the directory containing `mqttbroker/` and `mqttcli/`.

![A controlled exchange](figures/quickstart.svg)

## 1. Put the observer in place

Open three terminals on a private Linux host without equipment attached. Use `ss -ltn` to check that port 18883 is free. If occupied, choose a free port in a private copy of the broker profile and in both clients.

In terminal 1 use the [private configuration](../../mqttbroker/docs/examples/private.conf) to accept connections only from this computer.

```bash
mqttbroker --config-file mqttbroker/docs/examples/private.conf
```

After `listener started` for `in-mqtt` leave the broker running. In terminal 2 verify `127.0.0.1:18883` with `ss -ltn`. This local address becomes the client’s remote destination.

Start the display in terminal 2. The empty configuration filename excludes personal settings. The instance `in-mqtt` selects IPv4 and `session` sets delivery defaults. The `sub` filter `workshop/#` covers the whole branch, including any later assessments and requests.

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

Wait for the subscription grant. The reader requests quality of service (QoS) 1. Expect `r: 1` for acknowledged delivery or a lower grant of 0. A reply of 128 means refusal. If you see only a connection attempt, check the address and terminal 1 before publishing.

<a id="2-send-the-morning-report"></a>

## 2. Send the machine report

In terminal 3 inspect the [five-field file](examples/reading.json). The temperature is in °C, load and coolant level are percentages and both power readings are in watts.

```json
{
    "coolant_level": 24,
    "load": 82,
    "pump_power": 180,
    "spindle_power": 820,
    "temperature": 34.8
}
```

Use `jq -c` to put the object on one line without modifying the readable file.

```bash
reading=$(jq -c . mqttcli/docs/examples/reading.json)
```

Quoting `"$reading"` keeps the entire object together as one argument to the publication action.

```bash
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
            --client-id workshop-sensor \
            --qos 1 \
        pub \
            --topic workshop/measurements \
            --message "$reading"
```

`PUBACK received` in terminal 3 confirms the broker accepted the message. Verify delivery separately. Terminal 2 should show `workshop/measurements` and all five numbers in any key order. Escaped quotes inside one outer string can indicate double encoding. Compare the [two representations](system-guide.md#3-what-reaches-the-terminal).

## 3. Change one variable

Keep the display running. In terminal 3 change the coolant level in memory.

```bash
reading=$(jq -c '.coolant_level = 38' mqttcli/docs/examples/reading.json)
```

Repeat only the long `mqttcli` command from chapter 2. Repeating the original assignment would undo the change. Compare both reports in terminal 2. Coolant rose from 24 to 38, load stayed at 82 and temperature and both powers are unchanged. Deciding what to do with a report belongs to a consumer such as an [MQTTMCP agent](../../mqttmcp/docs/quickstart.md).

Stop terminal 2 with Ctrl+C, send again and restart the reader. It misses the report because the publisher requested no saved copy. Wait for the grant and repeat the publication to verify the connection.

The checked publisher accepts one complete report per file. With the broker and reader still running, give it two together. Use Bash, jq and GNU timeout and run these lines in an interactive shell.

```bash
umask 077
mkdir -p ../mqtt-work
sample_dir=$(mktemp -d "$PWD/../mqtt-work/sample.XXXXXXXX")
cat mqttcli/docs/examples/reading.json mqttcli/docs/examples/reading.json > "$sample_dir/two.json"
bash mqttcli/docs/examples/publish-reading.sh "$sample_dir/two.json"
echo "$?"
```

Expect `Invalid workshop measurement` and status 65. The script stops before opening a connection, so the reader receives neither report.

Stop terminal 2 and then terminal 1 with Ctrl+C. To repeat, restart the broker and reader before loading the original file.
