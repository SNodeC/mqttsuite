# MQTTIntegrator — Operator’s Guide

*Deploy and recover a mapping*

[Guide collection](README.md) · [Install MQTTIntegrator](../README.md#installation) · [Examples](examples/) · [Next · System Guide](system-guide.md)

Copyright © 2026 Volker Christian · [me@vchrist.at](mailto:me@vchrist.at)

Mara wants to try a new destination for the roof readings. While she edits the rule, the display should still receive measurements at the old address. At what point will the next report change course?

You will make the change on a private copy, watch the draft and the active mapping separately, then follow a real test message to the new topic. Keep the original file so you can restore the exercise.

**Predict before you start.** How will you distinguish a rejected sample from a stalled rule?

## 1. Protect the administration port

Use five terminals at the top of the repository, MQTTBroker, MQTTIntegrator, MQTTCLI, jq and curl with `--json`. In terminal 1 start the [MQTTIntegrator Quickstart broker](quickstart.md#1-inspect-the-input) on the private test machine.

```bash
mqttbroker --config-file mqttbroker/docs/examples/private.conf
```

Keep this broker running. Stop any other translator from that exercise. In terminal 2, at the top of the repository, run the block below. It copies the mapping to `lab.json` in a new private directory and opens the editor on this computer at port 18085. Anyone who can reach the editor and knows the default credentials can change the running rules.

```bash
umask 077
mkdir -p ../mqtt-work
export TMPDIR=$(mktemp -d "$PWD/../mqtt-work/integrator.XXXXXXXX")
cp mqttintegrator/docs/examples/greenhouse.json "$TMPDIR/lab.json"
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

The extra logging shows the broker’s reply to each subscription request. Look in terminal 2 for `Return codes: 0x01` after the request for `vendor/roof`. The broker granted quality of service (QoS) 1. In MQTTCLI look for `r: 1`. A grant of 0 means delivery at QoS 0. Stop on `0x80` or `r: 128`, which mean refusal.

On the same computer, open `http://127.0.0.1:18085/ui/index.html` in a browser. Enter `admin` for both the built-in Basic username and password. On a large screen use the tree on the left. On a small screen choose **Topic tree** first. Expand `vendor` and select `roof`. Find **Mapped Topic** in the JSON rule. It should read `greenhouse/measurements`. If the tree stays empty, open `/config` on the same host and port. Check the mapping and the address. An absent `connection` uses the service defaults. If a subscription combines kinds, the editor shows one and preserves the others. It blocks documents it cannot represent safely.

For a browser-only test, follow [Change one output](../ui/README.md#change-one-output). In this guide we will keep the browser open for inspection and use curl to make the change. Leave **Upload to server** alone during this exercise. That button opens a review of the local changes. **Deploy reviewed changes** creates its own named draft. History and rollback are API operations.

## 2. Inspect without changing traffic

**Terminal 3.** Ask the service for the active configuration. Note the `ETag` in the response headers so you can recognise that version later. The second request copies it into a named draft called `trial`. Enter `admin` at each curl password prompt. Keep this terminal open for the rest of the exercise so that `url` stays defined.

```bash
url=http://127.0.0.1:18085
curl -i --user admin "$url/config"
curl --user admin --json '{"draft_id":"trial"}' "$url/drafts/create"
```

Find `draft_revision` in the creation response. A fresh draft starts at 1. If `trial` already exists, choose another name and use it in every request below. Someone else may be preparing a change in that draft.

Reserve one draft per change. Run `curl --user admin "$url/config/history"` now and keep the result. After deployment you can compare the two lists to find the recovery point for this change.

The patch follows the two topic levels down to one field. The shell expands the path inside the block ending in `PATCH` and curl reads the resulting JSON from standard input. Read that path alongside the copy of `greenhouse.json`. Use the revision you just received as `expected_draft_revision`. After the patch, ask the server to validate the whole draft.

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
            "value": "audit/roof"
        }
    ]
}
PATCH
```

Check that the reply identifies draft revision 2. In terminal 3 fetch and compare both documents. These files can carry credentials, so keep them in a private directory. The draft envelope has a `mapping` field containing the entire document. Extract it before comparing.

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

Expect one changed destination in the diff. The comparison returns 1 for a difference. A read error or any unexpected line is a reason to stop. Look for `valid: true`, `base_revision: 0` and `draft_revision: 2` in the validation reply. These numbers apply to a fresh exercise. Use the actual pair you have reviewed. In terminal 3 repeat `curl -i --user admin "$url/config"`. The active topic should still be `greenhouse/measurements` with the same ETag. If either changed, find out who else is editing. On your private copy, the first command below is the one that puts the draft into service. The other two show you the result and the available recovery points.

```bash
curl --user admin --json '{
    "draft_id": "trial",
    "expected_draft_revision": 2,
    "expected_revision": 0
}' "$url/drafts/deploy"
curl -i --user admin "$url/config"
curl --user admin "$url/config/history"
```

HTTP 428 means a required revision is missing. A 412 means the active version, the draft’s starting point or the draft itself changed. Retrieve the current versions and compare. For a stale base create a fresh draft from the new active rules, reapply only reviewed edits and repeat validation. Never change just the numbers to force acceptance.

| Observation | Decision |
| --- | --- |
| `persist-ack` and revision 1 | File replacement and activation succeeded. Compare `/config` with the selected file and test a cold restart. |
| `deploy-ack` | Rules are live in memory only. Check that you explicitly selected a mapping file before relying on restart. |
| `hot`, one instance, zero subscriptions added or removed | This edit changes only the destination. The input filter still selects `vendor/roof`. |
| `reconnect` or changed counts | Wait for each MQTT connection and subscription grant. The counts measure requests. They cannot confirm broker acceptance. |
| No reply, a failed write or a plugin error | Pause new inputs. Follow chapter 4 before retrying. |

**Terminal 4.** Subscribe to both the original and the new route in separate tests. Start with the new route.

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

**Terminal 5.** Wait for terminal 4’s grant and the translator’s grant on `vendor/roof`. Then send a new report.

```bash
reading=$(jq -c . mqttintegrator/docs/examples/roof.json)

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
            --topic vendor/roof \
            --message "$reading"
```

Terminal 4 should show `audit/roof`. Compare its five numbers with the original sensor report. Changing the destination should leave the values intact. After a deployment through the API, reload the browser before editing so that an old tab cannot undo your work.

For a cold restart, pause the publisher. Stop only MQTTIntegrator with Ctrl+C in terminal 2. Compare `jq -S . "$TMPDIR/lab.json"` with `GET /config` captured in terminal 3. Check the revision and the full document. In terminal 2 repeat **only** the `mqttintegrator` command from chapter 1 using the same `TMPDIR`. Repeating the copy step would overwrite the test. Wait for the input grant. In terminal 5 change one reading and repeat the publication. Confirm the new value appears on `audit/roof`.

## 4. Recover a known state

Compare the two history lists in terminal 3. On this private installation, one deployment adds one entry for the configuration it replaced. Copy the new entry’s `snapshot_id` into the command below in place of `SELECTED_ID`. The date can read `Unknown` and the comment can be empty. If several entries appeared, establish which change each belongs to before restoring anything.

```bash
curl --user admin --json '{
    "expected_revision": 1,
    "snapshot_id": "SELECTED_ID"
}' \
    "$url/config/rollback"
```

Read `/config` again and look for `greenhouse/measurements`. In terminal 4 stop the audit reader and run the chapter 3 reader with `greenhouse/#` in place of `audit/#`. Send a new roof report from terminal 5. Seeing it arrive in terminal 4 tells you both the route and the translator are working again.

Look for a new revision, 2 in this exercise. Check `persist-ack` and repeat the same cold restart and publication with the original destination. A manual browser edit can reverse one known field. Restoring a snapshot replaces all rules together.

A failed plugin load or failed file replacement leaves the active mapper and draft in place. Keep diagnostics private. Inspect `/config`, the selected file, `/config/history` and `/drafts/get` before deciding whether a response was lost after a successful change. Check the actual broker subscriptions too. Correct an unavailable trusted library or the service account’s write access, review the saved draft and validate again. If recovery instead requires the initial file, stop the service and run `cp "$TMPDIR/backup.json" "$TMPDIR/lab.json"` in terminal 2. Restart from that file and prove the route with a fresh sample.

Give each service a private `TMPDIR`. Keep a separate backup of the active mapping because a temporary directory can disappear at restart. If a save fails, compare `/config` with the file before stopping anything. Restore a verified copy under the service account and repeat the MQTT check after restart.

Monitor broker connection state, publication count and mapping errors together. An increasing input rate with no corresponding output may reflect a changed vendor field, a deliberately suppressed value or a delay. A rising output rate without new input suggests a feedback path.

## 5. Change subscriptions safely

For a fixed installation run the foreground command under one supervisor with a dedicated account, a private work directory and a separate temporary directory per service. Allow only administrators to edit the mapping. The two HTTP listeners default to loopback. Keep unused ones disabled and put any shared editor behind authenticated, encrypted access. Restrict the libraries the account can load.

A clean session starts with the current filters. A resumed session can include subscriptions that were present when the client disconnected. The translator requests its current filters again. Inspect the broker’s list and remove obsolete entries there. Account for queued messages before retiring an entire session. After changing `vendor/roof` to `vendor/new`, send one marked sample to each name. Expect only the new one at the destination.

An in-place edit can leave a rendered message waiting for its delay to expire. Pause inputs and allow the longest configured delay to pass if a final old-topic message would be unsafe. Destroying a client during reconnect can discard pending work. Before an upgrade back up the active document and session file after a clean stop, test the target binary and trusted libraries privately and repeat the cold-start checks. Restore the matching binaries and files together if the test fails.

Stop the reader in terminal 4, the translator in terminal 2 and the broker in terminal 1 after the exercise. Protect or remove the private review files when they are no longer needed.
