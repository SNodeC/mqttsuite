import assert from 'node:assert/strict';
import { after, test } from 'node:test';
import { createElement } from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import { createServer } from 'vite';

const vite = await createServer({
  server: { middlewareMode: true, hmr: false, watch: null },
  optimizeDeps: { noDiscovery: true }
});
after(() => vite.close());
const { InspectorPanel } = await vite.ssrLoadModule('/src/components/InspectorPanel.tsx');
const { updateRetainedNode, removeRetainedNode } = await vite.ssrLoadModule('/src/utils/treeUtils.ts');
const label = '[binary payload]';
const text = { message: label, size: 16, qos: 1 };
const binary = { ...text, messageBinary: true };

function inspect(content, retainedMessages, clients = []) {
  const panel = createElement(InspectorPanel, { content, retainedMessages, clients, topicTree: [] });
  return renderToStaticMarkup(panel).replace(/<[^>]+>/g, ' ').replace(/\s+/g, ' ');
}

test('retained binary data is identified without offering the placeholder as content', () => {
  const retained = [{ name: 'sample', ...binary, size: 65537 }];
  for (const type of ['topic', 'retained']) {
    const view = inspect({ type, topicPath: 'sample' }, retained);
    assert.match(view, /BINARY/);
    assert.match(view, /65537/);
    assert.doesNotMatch(view, /\[binary payload\]|Message Content|Lines/);
  }
});

test('same topic, label and byte count can change type in either direction', () => {
  let tree = [];
  for (const value of [text, binary, text]) {
    tree = updateRetainedNode(tree, ['parent', 'child'], 0, value);
    const view = inspect({ type: 'retained', topicPath: 'parent/child' }, tree);
    assert.match(view, value.messageBinary ? /Format BINARY/ : /Format TEXT/);
    assert.equal(view.includes(label), !value.messageBinary);
    assert.equal(view.includes('Copy'), !value.messageBinary);
  }
  tree = updateRetainedNode(tree, ['parent'], 0, binary);
  tree = removeRetainedNode(tree, ['parent'], 0);
  assert.doesNotMatch(inspect({ type: 'retained', topicPath: 'parent' }, tree), /BINARY/);
  assert.match(inspect({ type: 'retained', topicPath: 'parent/child' }, tree), /Format TEXT/);
});

test('Will display follows the binary field even when the label matches literal text', () => {
  for (const willMessageBinary of [true, false]) {
    const client = { name: 'sensor', subscriptions: [], willFlag: true, willMessage: label, willMessageBinary };
    const view = inspect({ type: 'client', clientId: client.name }, [], [client]);
    assert.equal(view.includes('BINARY'), willMessageBinary);
    assert.equal(view.includes(label), !willMessageBinary);
  }
});
