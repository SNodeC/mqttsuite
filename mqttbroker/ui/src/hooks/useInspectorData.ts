import { useMemo } from 'react';
import { TopicNode, ClientNode, RetainedNode, ActivityEvent } from '../types';

/**
 * Hook to get topic subscribers from tree
 */
export function useTopicSubscribers(topicPath: string, tree: TopicNode[]) {
  return useMemo(() => {
    const parts = topicPath.split('/');
    let current = tree;

    for (const part of parts) {
      const node = current.find(n => n.name === part && n.type === 'topic');
      if (!node) return [];
      current = node.children || [];
    }

    return current
      .filter(n => n.type === 'client')
      .map(n => ({ clientName: n.name, qos: n.qos }));
  }, [topicPath, tree]);
}

/**
 * Hook to get retained message from tree
 */
export function useRetainedMessage(topicPath: string, tree: RetainedNode[]) {
  return useMemo(() => {
    const parts = topicPath.split('/');
    let current: RetainedNode[] = tree;

    for (let i = 0; i < parts.length; i++) {
      const node = current.find(n => n.name === parts[i]);
      if (!node) return null;
      if (i === parts.length - 1) return node;
      current = node.children || [];
    }
    return null;
  }, [topicPath, tree]);
}

/**
 * Hook to calculate topic tree statistics
 */
export function useTopicStats(topicPath: string, tree: TopicNode[], retainedTree: RetainedNode[]) {
  return useMemo(() => {
    const parts = topicPath.split('/');
    let current = tree;

    // Navigate to the target node
    for (const part of parts) {
      const node = current.find(n => n.name === part && n.type === 'topic');
      if (!node) return { directSubtopics: 0, totalSubtopics: 0, subscribers: 0, retainedMessages: 0 };
      current = node.children || [];
    }

    // Count direct subtopics
    const directSubtopics = current.filter(n => n.type === 'topic').length;

    // Count total subtopics recursively
    const countSubtopics = (nodes: any[]): number => {
      return nodes.reduce((sum, n) => {
        if (n.type !== 'topic') return sum;
        return sum + 1 + countSubtopics(n.children || []);
      }, 0);
    };
    const totalSubtopics = countSubtopics(current);

    // Count subscribers
    const subscribers = current.filter(n => n.type === 'client').length;

    // Count retained messages in subtree
    const countRetained = (path: string): number => {
      const rParts = path.split('/');
      let rCurrent = retainedTree;

      for (const p of rParts) {
        const node = rCurrent.find(n => n.name === p);
        if (!node) return 0;
        rCurrent = node.children || [];
      }

      const countRetainedRecursive = (nodes: RetainedNode[]): number => {
        return nodes.reduce((sum, n) => {
          const hasMsg = n.message !== undefined ? 1 : 0;
          return sum + hasMsg + countRetainedRecursive(n.children || []);
        }, 0);
      };

      return countRetainedRecursive(rCurrent);
    };

    const retainedMessages = countRetained(topicPath);

    return { directSubtopics, totalSubtopics, subscribers, retainedMessages };
  }, [topicPath, tree, retainedTree]);
}

/**
 * Hook to get client activity events
 */
export function useClientActivity(clientId: string, events: ActivityEvent[]) {
  return useMemo(() => {
    return events.filter(e =>
      (e.type === 'client-connected' ||
       e.type === 'client-disconnected' ||
       e.type === 'client-subscribed' ||
       e.type === 'client-unsubscribed') &&
      e.clientId === clientId
    ).slice(-10);
  }, [clientId, events]);
}

/**
 * Hook to get recent clients sorted by connection time
 */
export function useRecentClients(clients: ClientNode[], limit = 5) {
  return useMemo(() => {
    return [...clients]
      .sort((a, b) => {
        const timeA = a.connectedAt ? new Date(a.connectedAt).getTime() : 0;
        const timeB = b.connectedAt ? new Date(b.connectedAt).getTime() : 0;
        return timeB - timeA;
      })
      .slice(0, limit);
  }, [clients, limit]);
}
