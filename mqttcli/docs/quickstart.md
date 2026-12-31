# MQTTCLI — Quickstart

*Simulate a machine reporting five measurements*

Copyright © 2026 Volker Christian · [me@vchrist.at](mailto:me@vchrist.at)

MQTTCLI lets you send and receive MQTT messages from a terminal. A sender publishes data on a named topic. A reader subscribes to the topics it wants by giving a filter to the broker, which delivers matching messages.

You will use one copy of MQTTCLI as a workshop machine and another as its display. Once the display shows a complete report, you will change one number and send it again to see what changed at the other end. Finally you will give the publisher a file with two reports and check that it rejects both before it connects.

Install [MQTTBroker and MQTTCLI](../../docs/guides/packages.md) or [build them from source](../../docs/guides/build-from-source.md). The commands use Bash and jq to prepare JSON, and the checked script uses GNU timeout to limit how long it waits. Verify the program paths with `command -v mqttbroker mqttcli jq`.

For a package installation open [MQTTSuite on GitHub](https://github.com/SNodeC/mqttsuite) at the matching source tag or commit and choose **Code → Download ZIP**. Extract the complete archive to keep the offline links among guides, examples and PDFs. If you compiled the programs, use your checkout. Start each terminal in the directory containing `mqttbroker/` and `mqttcli/`.

![A controlled exchange](figures/quickstart.svg)

## 1. Put the observer in place

On a private Linux host with equipment disconnected, open three terminals. Check with `ss -ltn` that port 18883 is free. If another program uses it, choose a free port in a private copy of the broker profile and use the same port for both clients.

In terminal 1 start MQTTBroker with the [private configuration](../../mqttbroker/docs/examples/private.conf) so it accepts connections only from this computer.

```bash
mqttbroker --config-file mqttbroker/docs/examples/private.conf
```

Leave the broker running when `in-mqtt` reports `listener started`. In terminal 2 use `ss -ltn` to confirm that it is listening on `127.0.0.1:18883`. The address you see here is the one you give the client under `remote`.

Start the display in terminal 2 with an empty configuration filename so personal settings cannot change the exercise. The `in-mqtt` instance uses IPv4 and `session` sets the delivery defaults. Under `sub` the filter `workshop/#` includes the whole branch, so the display can also receive later assessments and requests.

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

The display has asked for quality of service (QoS) 1. Wait for the broker’s reply before sending. A grant of `r: 1` allows acknowledged delivery, 0 limits delivery to level 0 and 128 means refusal. If you see only a connection attempt, check the address and the broker log in terminal 1.

<a id="2-send-the-morning-report"></a>

## 2. Send the machine report

In terminal 3 open the [machine report](examples/reading.json). Its five values give the temperature in °C, load and coolant level in percent and the power drawn by the spindle and pump in watts.

```json
{
    "coolant_level": 24,
    "load": 82,
    "pump_power": 180,
    "spindle_power": 820,
    "temperature": 34.8
}
```

You can leave the file in this readable form. Use `jq -c` to put a single-line copy in a shell variable.

```bash
reading=$(jq -c . mqttcli/docs/examples/reading.json)
```

Pass that copy to MQTTCLI with `"$reading"` in double quotes so the shell gives `pub` the entire object as one argument.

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

When terminal 3 reports `PUBACK received`, the broker has accepted the message. Look in terminal 2 to verify that the display received all five numbers on `workshop/measurements`. The keys can appear in any order. If you see escaped quotes inside one outer string, compare the [two representations](system-guide.md#3-what-reaches-the-terminal) to check for double encoding.

## 3. Change one variable

Leave the display running so you can compare successive reports. In terminal 3 change the coolant level in memory.

```bash
reading=$(jq -c '.coolant_level = 38' mqttcli/docs/examples/reading.json)
```

Repeat only the long `mqttcli` command from chapter 2. The original assignment would overwrite your change. In terminal 2 the coolant level should rise from 24 to 38 while load stays at 82 and temperature and both power readings stay the same. A consumer such as an [MQTTMCP agent](../../mqttmcp/docs/quickstart.md) can decide how to respond.

Now stop the display with Ctrl+C, send the report again and restart the reader. It misses this report because the publisher never asked the broker to save a copy. Wait for the new grant and publish again to verify the connection.

Before automating publication, try the supplied script with two reports in one file. It accepts just one complete report. Keep both broker and reader running and use an interactive Bash shell with jq and GNU timeout available.

```bash
umask 077
mkdir -p ../mqtt-work
sample_dir=$(mktemp -d "$PWD/../mqtt-work/sample.XXXXXXXX")
cat mqttcli/docs/examples/reading.json mqttcli/docs/examples/reading.json > "$sample_dir/two.json"
bash mqttcli/docs/examples/publish-reading.sh "$sample_dir/two.json"
echo "$?"
```

The script should print `Invalid workshop measurement` and return 65. The reader stays quiet because the script rejects the file before it opens a connection.

Stop the display in terminal 2 and then the broker in terminal 1 with Ctrl+C. To repeat the exercise, restart both before loading the original file.
