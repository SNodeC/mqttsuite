import { TopicNode, RetainedNode } from '../types';

// Deep clone helper
export function deepClone<T>(obj: T): T {
  return JSON.parse(JSON.stringify(obj));
}

// Check if a topic node has any clients recursively
export function hasClients(node: TopicNode): boolean {
  if (!node.children?.length) return false;
  return node.children.some(c => c.type === 'client' || (c.type === 'topic' && hasClients(c)));
}

// Generic node finder for arrays
function findNode<T extends { name: string }>(nodes: T[], name: string): T | undefined {
  return nodes.find(n => n.name === name);
}

// Generic sorted insert
function sortedInsert<T extends { name: string }>(array: T[], item: T): T[] {
  const idx = array.findIndex(n => n.name > item.name);
  return idx === -1 ? [...array, item] : [...array.slice(0, idx), item, ...array.slice(idx)];
}

// Find or create a topic path in the tree
export function ensureTopicPath(tree: TopicNode[], topicPath: string): TopicNode {
  const parts = topicPath.split('/');
  let currentLevel = tree;
  let currentNode: TopicNode | null = null;

  for (const part of parts) {
    currentNode = findNode(currentLevel.filter(n => n.type === 'topic'), part) as TopicNode || null;

    if (!currentNode) {
      currentNode = { name: part, type: 'topic', children: [] };
      const insertIndex = currentLevel.findIndex(n => n.name > part);
      if (insertIndex === -1) {
        currentLevel.push(currentNode);
      } else {
        currentLevel.splice(insertIndex, 0, currentNode);
      }
    }

    currentNode.children = currentNode.children || [];
    currentLevel = currentNode.children;
  }

  return currentNode!;
}

// Remove empty topics from tree recursively
export function cleanEmptyTopics(tree: TopicNode[]): TopicNode[] {
  return tree.filter(node => {
    if (node.type === 'client') return true;
    if (node.type === 'topic') {
      if (node.children) node.children = cleanEmptyTopics(node.children);
      return hasClients(node);
    }
    return true;
  });
}

// Helper to update node immutably
function updateNode<T>(nodes: T[], index: number, updater: (node: T) => T): T[] {
  return [...nodes.slice(0, index), updater(nodes[index]), ...nodes.slice(index + 1)];
}

// Update retained messages tree recursively
export function updateRetainedNode(
  nodes: RetainedNode[],
  topicParts: string[],
  partIndex: number,
  message: string,
  qos: number
): RetainedNode[] {
  if (partIndex >= topicParts.length) return nodes;

  const part = topicParts[partIndex];
  const nodeIndex = nodes.findIndex(n => n.name === part);
  const isLeaf = partIndex === topicParts.length - 1;

  if (nodeIndex === -1) {
    const newNode: RetainedNode = { name: part };
    if (isLeaf) {
      newNode.message = message;
      newNode.qos = qos;
    } else {
      newNode.children = updateRetainedNode([], topicParts, partIndex + 1, message, qos);
    }
    return sortedInsert(nodes, newNode);
  }

  const existingNode = nodes[nodeIndex];
  if (isLeaf) {
    return updateNode(nodes, nodeIndex, () => ({ ...existingNode, message, qos }));
  }

  const updatedChildren = updateRetainedNode(existingNode.children || [], topicParts, partIndex + 1, message, qos);
  return updateNode(nodes, nodeIndex, () => ({ ...existingNode, children: updatedChildren }));
}

// Remove retained message from tree recursively
export function removeRetainedNode(
  nodes: RetainedNode[],
  topicParts: string[],
  partIndex: number
): RetainedNode[] | null {
  if (partIndex >= topicParts.length) return nodes;

  const part = topicParts[partIndex];
  const nodeIndex = nodes.findIndex(n => n.name === part);
  if (nodeIndex === -1) return null;

  const targetNode = nodes[nodeIndex];
  const isLeaf = partIndex === topicParts.length - 1;

  if (isLeaf) {
    if (targetNode.message === undefined) return null;

    // Keep node if it has children, otherwise remove it
    if (targetNode.children?.length) {
      const { message, qos, size, updatedAt, ...rest } = targetNode;
      return updateNode(nodes, nodeIndex, () => rest);
    }
    return [...nodes.slice(0, nodeIndex), ...nodes.slice(nodeIndex + 1)];
  }

  if (!targetNode.children) return null;

  const updatedChildren = removeRetainedNode(targetNode.children, topicParts, partIndex + 1);
  if (updatedChildren === null) return null;

  if (updatedChildren.length === 0) {
    // Remove node if it has no message and no children
    if (targetNode.message === undefined) {
      return [...nodes.slice(0, nodeIndex), ...nodes.slice(nodeIndex + 1)];
    }
    const { children, ...rest } = targetNode;
    return updateNode(nodes, nodeIndex, () => rest);
  }

  return updateNode(nodes, nodeIndex, () => ({ ...targetNode, children: updatedChildren }));
}