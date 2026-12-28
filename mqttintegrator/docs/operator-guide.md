# MQTTIntegrator — Operator’s Guide

*Deploy and recover a mapping*

Copyright © 2026 Volker Christian · [me@vchrist.at](mailto:me@vchrist.at)

Mara wants to try a new destination for the roof readings. While she edits the rule, the display should still receive measurements at the old address. At what point will the next report change course?

You will make the change on a private copy, watch the draft and the active mapping separately, then follow a real test message to the new topic. Keep the original file so you can restore the exercise.

![A controlled rule change](figures/operator-guide.svg)

## 1. Protect the administration port

In terminal 1 start [the Quickstart broker](quickstart.md#1-inspect-the-input). Stop any other translator from that exercise. In terminal 2, at the top of the repository, run the block below. It copies the mapping to `lab.json` in a new private directory and opens the editor on this computer at port 18085. Anyone who can reach the editor and knows the default credentials can change the running rules.

```bash
umask 077
mkdir -p ../mqtt-work
export TMPDIR=$(mktemp -d "$PWD/../mqtt-work/integrator.XXXXXXXX")
cp mqttintegrator/docs/examples/greenhouse.json "$TMPDIR/lab.json"
mqttintegrator \
    --config-file "" \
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

On the same computer, open `http://127.0.0.1:18085/ui/index.html` in a browser. Enter `admin` for both the built-in Basic username and password. Choose **Topic tree**, expand `vendor` and select `roof`. Find **Mapped Topic** in the JSON rule. It should read `greenhouse/measurements`. If the tree stays empty, open `/config` on the same host and port. Check that you copied the supplied file with its `connection` object.

For a browser-only test, follow [Change one output](../ui/README.md#change-one-output). In this guide we will keep the browser open for inspection and use curl to make the change. Leave **Upload to server** alone during this exercise. It deploys the editor’s own changes.

## 2. Inspect without changing traffic

**Terminal 3.** Ask the service for the active configuration. Note the `ETag` in the response headers so you can recognise that version later. The second request copies it into a named draft called `trial`. Enter `admin` at each curl password prompt. Keep this terminal open for the rest of the exercise so that `url` stays defined.

```bash
url=http://127.0.0.1:18085
curl -i --user admin "$url/config"
curl --user admin --json '{"draft_id":"trial"}' "$url/drafts/create"
```

Find `draft_revision` in the creation response. A fresh draft starts at 1. If `trial` already exists, choose another name and use it in every request below. Someone else may be preparing a change in that draft.

Run `curl --user admin "$url/config/history"` now and keep the result. After deployment you can compare the two lists to find the recovery point for this change.

The patch follows the two topic levels down to one field. Read that path alongside the copy of `greenhouse.json`. Use the revision you just received as `expected_draft_revision`. After the patch, ask the server to validate the whole draft.

```bash
curl --user admin -X PATCH "$url/drafts/patch" --json '{
    "draft_id": "trial",
    "expected_draft_revision": 1,
    "patch": [
        {
            "op": "replace",
            "path": "/mapping/topic_level/topic_level/subscription/json/mapped_topic",
            "value": "audit/roof"
        }
    ]
}'
curl --user admin --json '{"draft_id":"trial"}' "$url/drafts/validate"
```

## 3. Deploy and measure

Look for `valid: true`. In terminal 3 repeat `curl -i --user admin "$url/config"`. The active topic should still be `greenhouse/measurements` with the same ETag. If either changed, find out who else is editing. On your private copy, the first command below is the one that puts the draft into service. The other two show you the result and the available recovery points.

```bash
curl --user admin --json '{"draft_id":"trial"}' "$url/drafts/deploy"
curl -i --user admin "$url/config"
curl --user admin "$url/config/history"
```

Check the revision, reload mode, subscription counts and persistence acknowledgement. In a shared editor include the active revision as `expected_revision` or use the returned ETag as `If-Match`. On a conflict retrieve the latest versions and reconcile edits. Retrying an identical stale write cannot resolve it.

**Check the result on MQTT.** Open [Start the translator and observer](quickstart.md#2-start-the-translator-and-observer). In terminal 4 run only its MQTTCLI observer command, replacing `greenhouse/#` with `audit/#`. Leave the existing translator in terminal 2 running. In terminal 5 send the [manufacturer’s report](quickstart.md#3-exercise-both-sides) after the subscription succeeds.

Terminal 4 should show `audit/roof`. Compare its five numbers with the original sensor report. Changing the destination should leave the values intact. After a deployment through the API, reload the browser before editing so that an old tab cannot undo your work.

## 4. Recover a known state

Compare the two history lists in terminal 3. On this private installation, one deployment adds one entry for the configuration it replaced. Copy the new entry’s `snapshot_id` into the command below in place of `SELECTED_ID`. The date can read `Unknown` and the comment can be empty. If several entries appeared, establish which change each belongs to before restoring anything.

```bash
curl --user admin --json '{"snapshot_id":"SELECTED_ID"}' \
    "$url/config/rollback"
```

Read `/config` again and look for `greenhouse/measurements`. In terminal 4 stop the audit reader and repeat the Quickstart subscription with its original `greenhouse/#` filter. Send a new roof report from terminal 5. Seeing it arrive in terminal 4 tells you both the route and the translator are working again.

Give each service a private `TMPDIR`. Keep a separate backup of the active mapping because a temporary directory can disappear at restart. If a save fails, compare `/config` with the file before stopping anything. Restore a verified copy under the service account and repeat the MQTT check after restart.

Monitor broker connection state, publication count and mapping errors together. An increasing input rate with no corresponding output may reflect a changed vendor field, a deliberately suppressed value or a delay. A rising output rate without new input suggests a feedback path.
