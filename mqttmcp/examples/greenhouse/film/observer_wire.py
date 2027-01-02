"""Read the TCP bytes delivered to the production-owned MQTTCLI child."""

import re
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path


def mqtt_packets(data, timestamp):
    events = []
    offset = 0
    while offset + 2 <= len(data):
        cursor = offset + 1
        length = 0
        complete = False
        for position, octet in enumerate(data[cursor : cursor + 4]):
            cursor += 1
            length += (octet & 127) << (position * 7)
            if octet < 128:
                complete = True
                break
        if not complete and cursor - offset == 5:
            raise ValueError("Malformed MQTT remaining length")
        end = cursor + length
        if not complete or end > len(data):
            break

        header = data[offset]
        body = data[cursor:end]
        if header == 0x90:
            if len(body) != 3:
                raise ValueError("Expected one grant for the single subscription")
            events.append(
                {
                    "kind": "suback",
                    "packet_id": int.from_bytes(body[:2], "big"),
                    "qos": body[2],
                    "time": timestamp,
                }
            )
        elif header >> 4 == 3:
            topic_size = int.from_bytes(body[:2], "big")
            qos = (header >> 1) & 3
            payload_start = 2 + topic_size + (2 if qos else 0)
            if len(body) < payload_start or not topic_size or qos == 3:
                raise ValueError("Malformed MQTT publication")
            topic = body[2 : 2 + topic_size]
            payload = body[payload_start:]
            events.append(
                {
                    "kind": "publish",
                    "topic": topic.decode("utf8"),
                    "raw_hex": payload.hex().upper(),
                    "qos": qos,
                    "retain": header & 1,
                    "dup": (header >> 3) & 1,
                    "time": timestamp,
                }
            )
        offset = end

    return events, data[offset:]


def trace_events(path, port, strict=True):
    # The trace covers a single-threaded MQTTCLI. Reject unsupported socket reads.
    marker = re.compile(r"<TCP:\[127\.0\.0\.1:\d+->127\.0\.0\.1:" + str(port) + r"\]>")
    pattern = re.compile(
        r"^(?:\d+\s+)?(?P<time>\d+\.\d+)\s+(?:read|recvfrom)\("
        r'\d+<TCP:[^>]*->[^>]+>,\s*"(?P<data>(?:\\x[0-9a-f]{2})*)"'
        r",.*=\s*(?P<count>\d+)\s+<(?P<duration>[\d.]+)>$"
    )
    pending = b""
    events = []
    lines = Path(path).read_bytes().splitlines(keepends=True)
    for line in lines:
        if not line.endswith(b"\n"):
            if strict:
                raise ValueError("Partial trace line at cutoff")
        else:
            text = line.decode("ascii", errors="backslashreplace").strip()
            if marker.search(text) and not re.search(
                r"=\s*-1 (?:EAGAIN|EINTR|EWOULDBLOCK)\b", text
            ):
                match = pattern.fullmatch(text)
                if match is None:
                    raise ValueError("Unsupported MQTTCLI socket read in private trace")
                packet = bytes.fromhex(match["data"].replace("\\x", ""))
                if len(packet) != int(match["count"]):
                    raise ValueError("Truncated MQTTCLI socket read")
                stamp = Decimal(match["time"]) + Decimal(match["duration"])
                end_time = datetime.fromtimestamp(float(stamp), UTC).isoformat(
                    timespec="microseconds"
                )
                received, pending = mqtt_packets(pending + packet, end_time)
                events.extend(received)

    if strict and pending:
        raise ValueError("Incomplete MQTT frame at cutoff")
    return events


def match_rows(stored, delivered):
    if len(stored) != len(delivered):
        raise ValueError(f"Archive contains {len(stored)} rows, MQTTCLI received {len(delivered)}")
    for index, (row, receipt) in enumerate(zip(stored, delivered), start=1):
        for key in ("topic", "raw_hex", "qos", "retain", "dup"):
            if row[key] != receipt[key]:
                raise ValueError(f"Archive and MQTTCLI differ at row {index}, field {key}")
