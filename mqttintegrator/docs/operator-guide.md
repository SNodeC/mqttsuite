# MQTTIntegrator — Operator’s Guide

*Deploy and recover a mapping*

Copyright © 2026 Volker Christian · [me@vchrist.at](mailto:me@vchrist.at)

Make a change without guessing which file is active. The lab uses a private copy, a named draft and an independent MQTT observer. Keep the two revision numbers visible throughout the edit.

![A controlled rule change](figures/operator-guide.svg)

## 1. Protect the administration port

Use the private broker in terminal 1. In terminal 2 at the repository root, prepare a writable copy outside the checkout. The sample enables only the loopback HTTP editor on 18085. Use a private test machine. Anyone with access to the default credentials can modify behavior.

```bash
umask 077
export TMPDIR=$(mktemp -d)
cp mqttintegrator/docs/examples/greenhouse.json "$TMPDIR/lab.json"
mqttintegrator \
    --config-file /dev/null \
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

Open `http://127.0.0.1:18085/ui/index.html`. The built-in Basic username and password are both `admin`. Use a protected authenticated gateway with TLS for remote management. Never forward this listener directly to an untrusted network.

## 2. Inspect without changing traffic

In terminal 3 use curl with `--user admin` so it prompts for the password. Use a fresh draft ID. Inspect the active ETag and keep the returned draft revision.

```bash
url=http://127.0.0.1:18085
curl -i --user admin "$url/config"
curl --user admin --json '{"draft_id":"trial"}' "$url/drafts/create"
```

Creation returns 201. In the editor change the mapped topic to `audit/roof`. Save and validate the draft. Reload the active configuration separately. A draft can be valid while the active output remains unchanged.

For an API-only exercise send the following instead of editing in the browser. Use the actual `draft_revision` returned at creation.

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

Require `valid: true` in the validation result. Compare the active revision again. In the private single-editor exercise use the following requests.

```bash
curl --user admin --json '{"draft_id":"trial"}' "$url/drafts/deploy"
curl -i --user admin "$url/config"
curl --user admin "$url/config/history"
```

Check the revision, reload mode, subscription counts and persistence acknowledgement. In a shared editor include the active revision as `expected_revision` or use the returned ETag as `If-Match`. On a conflict retrieve the latest versions and reconcile edits. Retrying an identical stale write cannot resolve it.

Start a subscriber on `audit/#` before repeating the Quickstart’s vendor message. Verify the new destination and the saved file. A change to connection settings can reconnect clients. Wait for confirmed coverage before restarting senders.

## 4. Recover a known state

Choose a `snapshot_id` from history after checking what it represents. Substitute the selected value below. Read the resulting active configuration and compare a new publication with your saved expectation.

```bash
curl --user admin --json '{"snapshot_id":"SELECTED_ID"}' \
    "$url/config/rollback"
```

Use a distinct TMPDIR for each service. Back up the active JSON separately from the administration directory. A temporary directory can disappear at restart. If persistence fails, compare the effective mapping with the file before stopping anything. Restore a verified copy under the service account, restart with the intended path and retest.

Monitor broker connection state, publication count and mapping errors together. An increasing input rate with no corresponding output may reflect a changed vendor field, a deliberately suppressed value or a delay. A rising output rate without new input suggests a feedback path.
