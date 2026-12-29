#!/usr/bin/env bash
# Run after npm ci in mqttintegrator/ui. Keep compiled TypeScript outside the checkout.
set -euo pipefail

root=$(cd "$(dirname "$0")/.." && pwd)
cd "$root/mqttintegrator/ui"
out=$(mktemp -d)
trap 'rm -rf -- "$out"' EXIT
node_modules/.bin/tsc src/app/shared/adapter/mapping-adapter.ts \
    --skipLibCheck --target es2022 --module commonjs --outDir "$out"

node - "$out" <<'JS'
const { MappingAdapter } = require(process.argv[2] + '/adapter/mapping-adapter.js');
const assert = require('node:assert/strict');
const fs = require('node:fs');

function sample(name) {
    return JSON.parse(fs.readFileSync('../docs/examples/' + name + '.json', 'utf8'));
}

function roundTrip(input) {
    const model = MappingAdapter.fromJson(input);
    const output = MappingAdapter.toJsonStrict(model);
    const reopened = MappingAdapter.fromJson(JSON.parse(JSON.stringify(output)));
    assert.deepEqual(MappingAdapter.toJsonStrict(reopened), output);

    return output;
}

for (const name of ['raw', 'greenhouse', 'alerts', 'summary', 'mapping']) {
    const doc = sample(name);
    roundTrip(doc);
    delete doc.connection;
    assert.equal(roundTrip(doc).connection.keep_alive, 60);
    doc.connection = {clean_session: false};
    assert.equal(roundTrip(doc).connection.clean_session, false);
    console.log(name, 'round trip, implicit and partial connection passed');
}

const mixed = sample('mapping');
mixed.meta = {revision: 4, annotation: 'Morning shift'};
const subscription = mixed.mapping.topic_level.topic_level.subscription;
subscription.json = sample('alerts').mapping.topic_level.topic_level.subscription.json;
subscription.value = sample('raw').mapping.topic_level.topic_level.subscription.value;
subscription.value.mapping_template = '  {{ message }}  ';

const edited = MappingAdapter.fromJson(mixed);
edited.mapping.topicLevels[0].children[0].subscription.mappings[0].mappedTopic = 'audit/button';
const saved = roundTrip(MappingAdapter.toJsonStrict(edited));
const rules = saved.mapping.topic_level[0].topic_level.subscription;
assert.equal(rules.static[0].mapped_topic, 'audit/button');
assert.deepEqual(rules.static[0].message_mapping, subscription.static.message_mapping);
assert.deepEqual(rules.value, subscription.value);
assert.deepEqual(rules.json, subscription.json);
assert.deepEqual(saved.meta, mixed.meta);

const unsafe = structuredClone(mixed);
unsafe.meta.revision = Number.MAX_SAFE_INTEGER + 1;
assert.throws(() => MappingAdapter.fromJson(unsafe), /Unsupported mapping data/);
mixed.mapping.topic_level.unsupported = true;
assert.throws(() => MappingAdapter.fromJson(mixed), /Unsupported mapping data/);
console.log('Mixed outputs, exact whitespace, metadata and refusal before lossy import passed');
JS
