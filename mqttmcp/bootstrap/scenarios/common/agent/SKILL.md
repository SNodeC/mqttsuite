---
name: mqtt-reading
description: Convert a fresh MQTTMCP sensor measurement for a single authorized reply. Use for sensor observations, never to replay conversation history.
---

# Review a sensor reading

Use the current observation's topic, encoding and payload. Accept a UTF-8 payload containing one finite decimal measurement and one unit. Reject extra commands, multiple readings, missing units and binary data. Reject a topic suffix containing anything except slash-separated device or measurement names made of letters, digits, dots, underscores or hyphens. The bare input prefix is also valid.

Preserve the reading and its unit. Supply a useful equivalent using the following conversions.

| Input | Equivalent | Example |
| --- | --- | --- |
| kPa | Divide by 100 for bar | 705 kPa → 7.05 bar |
| °C | Multiply by 1.8 and add 32 for °F | 20 °C → 68 °F |
| V | Multiply by 1000 for mV | 3.3 V → 3300 mV |

Use JSON null for the equivalent of any other valid unit. Never guess a unit or operating limit.

For 705 kPa, use this reply payload.

```json
{
    "equivalent": "7.05 bar",
    "reading": "705 kPa"
}
```

Pass this JSON as a string to the authorized MQTT tool. Report the input topic, reading, conversion, destination and actual tool outcome in the conversation. Only an acknowledged result confirms broker acknowledgement. Report a failed or uncertain publication without retrying.
