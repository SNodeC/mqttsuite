# MQTTIntegrator — Operator’s Guide

*Deploy and recover a mapping*

Copyright © 2026 Volker Christian · [me@vchrist.at](mailto:me@vchrist.at)

MQTTIntegrator lets an administrator review a change before activating it. A draft can have a different destination while traffic still follows the active rules. Confirm deployment through a new message as well as the configuration response.

Use a private working copy for this exercise. Preserve the initial file for recovery and compare what is active, what is saved and what reaches an independent subscriber.

![A controlled rule change](figures/operator-guide.svg)

## 1. Protect the administration port

Use five terminals at the repository root with MQTTBroker, MQTTIntegrator, MQTTCLI, jq and curl supporting `--json`. Start the [MQTTIntegrator Quickstart broker](quickstart.md#1-inspect-the-input) in terminal 1 on an isolated host.

```bash
mqttbroker --config-file mqttbroker/docs/examples/private.conf
```

Keep the broker running and stop any other translator. Terminal 2 creates a private directory, makes a working file and backup and opens administration on loopback port 18085. Anyone with access and the default credentials can change live rules.

```bash
umask 077
mkdir -p ../mqtt-work
export TMPDIR=$(mktemp -d "$PWD/../mqtt-work/integrator.XXXXXXXX")
cp mqttintegrator/docs/examples/workshop.json "$TMPDIR/lab.json"
cp "$TMPDIR/lab.json" "$TMPDIR/backup.json"
printf 'Working directory %s\n' "$TMPDIR"
mqttintegrator \
    --config-file "" \
    --log-component-level=iot.mqtt.client=5 \
    integrator \
        --mqtt-mapping-file "$TMPDIR/lab.json" \
    in-http \
        local \
            --host 127.0.0.1 \
            --port 18085 \
    in-https \
        --disabled=true \
    in-mqtt \
        --disabled=false \
        remote \
            --host 127.0.0.1 \
            --port 18883
```

The extra logging shows the broker’s subscription reply. A grant of `Return codes: 0x01` for `vendor/machine` accepts quality of service (QoS) 1. MQTTCLI prints `r: 1`. A grant of 0 limits delivery to level 0. Stop on refusal (`0x80` or `r: 128`) or a missing grant.

On this computer open `http://127.0.0.1:18085/ui/index.html`. For HTTP Basic authentication enter `admin` for both username and password. Use the left tree or choose **Topic tree** on a small display. Expand `vendor` and select `machine`. Under the JSON rule verify **Mapped Topic** reads `workshop/measurements`. If the tree is empty, check the address and inspect `/config` on the same host and port.

An absent `connection` selects service defaults. The editor displays one kind on a mixed subscription, preserving the rest. It refuses documents it cannot represent safely.

Use [Change one output](../ui/README.md#change-one-output) for a separate browser exercise. Here leave the browser open for inspection and use curl for changes. Avoid **Upload to server**, which opens a comparison. **Deploy reviewed changes** would create another named draft. History and rollback are API operations.

## 2. Inspect without changing traffic

In terminal 3 retrieve the active configuration and note its version identifier, the HTTP `ETag`. Create a draft called `trial` from that version. Enter `admin` at curl’s password prompts. Keep this shell open to preserve `url`.

```bash
url=http://127.0.0.1:18085
curl -i --user admin "$url/config"
curl --user admin --json '{"draft_id":"trial"}' "$url/drafts/create"
```

Check `draft_revision`. A new draft starts at 1. Reserve one draft per change. If the name is taken, choose another throughout. Record `curl --user admin "$url/config/history"` now so you can identify the recovery point added at deployment.

Follow the path through both topic levels in `workshop.json`. Use the revision just returned as `expected_draft_revision`. The shell expands the path inside the block ending in `PATCH` and curl reads the resulting JSON from standard input.

```bash
output=/mapping/topic_level/topic_level/subscription/json/mapped_topic
curl --user admin -X PATCH "$url/drafts/patch" --json @- <<PATCH
{
    "draft_id": "trial",
    "expected_draft_revision": 1,
    "patch": [
        {
            "op": "replace",
            "path": "$output",
            "value": "audit/machine"
        }
    ]
}
PATCH
```

Check for draft revision 2. Compare the active document with the full draft inside its `mapping` field and validate the draft. These files can contain credentials. Keep them private.

```bash
umask 077
review=$(mktemp -d ../mqtt-work/review.XXXXXXXX)
curl -fsS --user admin "$url/config" | jq -S . > "$review/live"
curl -fsS --user admin --json '{"draft_id":"trial"}' \
    "$url/drafts/get" | jq -S '.mapping' > "$review/draft"
diff -u "$review/live" "$review/draft"
curl --user admin --json '{"draft_id":"trial"}' "$url/drafts/validate"
```

## 3. Deploy and measure

Require a single destination change. The diff exits 1 for a difference. Stop on a read error or unexpected line. For a fresh run require `valid: true`, `base_revision: 0` and `draft_revision: 2`. Repeat `curl -i --user admin "$url/config"`. Verify the same ETag and active `workshop/measurements`. Investigate concurrent edits if either changed.

In terminal 3 supply the reviewed revision pair. The first request activates the draft. The others retrieve the result and recovery points.

```bash
curl --user admin --json '{
    "draft_id": "trial",
    "expected_draft_revision": 2,
    "expected_revision": 0
}' "$url/drafts/deploy"
curl -i --user admin "$url/config"
curl --user admin "$url/config/history"
```

HTTP 428 indicates a missing revision. HTTP 412 indicates a stale active revision, base or draft. Retrieve and compare current versions. If the base changed, start a new draft from the current rules and reapply only reviewed edits. Validate again. Never force acceptance by changing just the numbers.

| Observation | Decision |
| --- | --- |
| `persist-ack` and revision 1 | File replacement and activation succeeded. Compare `/config` with the selected file and test a cold restart. |
| `deploy-ack` | Rules are live in memory only. Check that you explicitly selected a mapping file before relying on restart. |
| `hot`, one instance, zero subscriptions added or removed | This edit changes only the destination. The input filter still selects `vendor/machine`. |
| `reconnect` or changed counts | Wait for each MQTT connection and subscription grant. The counts measure requests. They cannot confirm broker acceptance. |
| No reply, a failed write or a plugin error | Pause new inputs. Follow chapter 4 before retrying. |

In terminal 4 test the new route first. Check the original separately after recovery.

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
            --topic 'audit/#'
```

Wait for this grant and the input grant on `vendor/machine`. In terminal 5 send a fresh report.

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

Expect the five original numbers on `audit/machine`. Reload the browser after API deployment before editing to avoid reverting the change from an old tab.

Pause publication for a cold restart. Stop only MQTTIntegrator with Ctrl+C. Compare `jq -S . "$TMPDIR/lab.json"` in terminal 2 with the captured `GET /config` in terminal 3. Check the whole document and revision. Repeat only the `mqttintegrator` command using the same `TMPDIR`. Repeating the copy would overwrite the test. Wait for the grant, change one number in terminal 5 and verify it on `audit/machine`.

## 4. Recover a known state

Compare the two history lists. On a private installation one deployment adds one snapshot of the replaced configuration. The date may be `Unknown` and the comment empty. If several appeared, establish their origins before proceeding. Substitute the new `snapshot_id` for `SELECTED_ID` in terminal 3.

```bash
curl --user admin --json '{
    "expected_revision": 1,
    "snapshot_id": "SELECTED_ID"
}' \
    "$url/config/rollback"
```

Retrieve `/config`. Verify `workshop/measurements`, a new revision (2 here) and `persist-ack`. Restart terminal 4’s reader with `workshop/#` in place of `audit/#`. Send a new machine report and verify receipt. Repeat the cold restart and publication at this destination. A snapshot restores all rules together. A browser edit can reverse one field.

A plugin load or file replacement failure preserves the active mapper and draft. Keep diagnostics private. If the outcome is uncertain, inspect `/config`, the selected file, `/config/history`, `/drafts/get` and actual broker subscriptions before retrying. Correct trusted library availability or service write access, review the draft and validate again.

Give each service a private `TMPDIR`. Keep a separate backup because temporary files may disappear on restart. If a save fails, compare active and disk state before stopping. For recovery from the initial copy, stop the service and run `cp "$TMPDIR/backup.json" "$TMPDIR/lab.json"` in terminal 2. Restore verified files under the service account and test a fresh message after restart.

Monitor connectivity, publication counts and mapping errors together. Missing output can indicate changed fields, suppression or delay. Rising output without new input suggests feedback.

## 5. Change subscriptions safely

Run the foreground command under one supervisor with a dedicated account, private working directory and separate temporary directory. Limit mapping edits to administrators and restrict loadable libraries. Both web listeners default to loopback. Disable unused listeners and require authenticated, encrypted access for shared editing.

A clean session starts with the current filters. A resumed session can retain previous subscriptions even though the translator requests the current set again. Inspect the broker list and remove obsolete entries there. Account for queued messages before retiring the session. After changing `vendor/machine` to `vendor/new`, send distinct markers to both names and verify that only the new one reaches the destination.

In-place edits can leave previously rendered output pending. If delivery on an old topic would be unsafe, pause inputs for the longest configured delay before activation. Destroying a client during reconnect can discard pending work. For upgrades back up the active document and session file after a clean stop. Test the target binary and trusted libraries privately and repeat cold-start checks. Restore matching binaries and files together on failure.

Stop the reader, translator and broker in terminals 4, 2 and 1. Protect or remove the private review files.
