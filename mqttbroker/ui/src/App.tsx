import React, { useState, useEffect, useRef } from 'react';
import { CommandBar } from './components/CommandBar';
import { UnifiedExplorer } from './components/UnifiedExplorer';
import { ActivityFeed } from './components/ActivityFeedEnhanced';
import { InspectorPanel } from './components/InspectorPanel';
import { ResizablePanel } from './components/ResizablePanel';
import { Footer } from './components/Footer';
import { Menu, Activity, BarChart3 } from 'lucide-react';
import {
  TopicNode,
  ClientNode,
  RetainedNode,
  ActivityEvent,
  InspectorContent,
  ExplorerTopicNode,
  ExplorerClientNode,
  ExplorerRetainedNode,
  Link
} from './types';
import { deepClone, hasClients, ensureTopicPath, cleanEmptyTopics, updateRetainedNode, removeRetainedNode } from './utils/treeUtils';
import { toast, Toaster } from 'sonner@2.0.3';

const VERSION = 'v439';
const FADE_DURATION = 300;
const MAX_ACTIVITY_EVENTS = 500;

export default function App() {
  const [topicTree, setTopicTree] = useState<TopicNode[]>([]);
  const [clientList, setClientList] = useState<ClientNode[]>([]);
  const [retainedMessages, setRetainedMessages] = useState<RetainedNode[]>([]);
  const [activityEvents, setActivityEvents] = useState<ActivityEvent[]>([]);
  const [connectionStatus, setConnectionStatus] = useState<'connecting' | 'connected' | 'disconnected'>('connecting');
  const [connectionUptime, setConnectionUptime] = useState(0);
  const [inspectorContent, setInspectorContent] = useState<InspectorContent>({ type: 'overview' });
  const [isActionLoading, setIsActionLoading] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');
  const [activityFilter, setActivityFilter] = useState('all');
  const [expandTopicPath, setExpandTopicPath] = useState<string | null>(null);
  const [expandRetainedPath, setExpandRetainedPath] = useState<string | null>(null);
  const [expandClientId, setExpandClientId] = useState<string | null>(null);
  const [mobileView, setMobileView] = useState<'explorer' | 'activity'>('explorer');
  const [inspectorOpen, setInspectorOpen] = useState(false);
  const [uiConfig, setUiConfig] = useState<{
    title: string;
    creator?: Link;
    broker?: Link;
    suite?: Link;
    snodec?: Link;
    since?: string;
    duration?: string;
  }>({ title: 'MQTT' });
  const [metricsHistory, setMetricsHistory] = useState<Array<{
    timestamp: number;
    clients: number;
    topics: number;
    subscriptions: number;
    retained: number;
    eventCount: number;
  }>>([]);
  const searchInputRef = useRef<HTMLInputElement>(null);

  // Custom inspector content setter that handles topic expansion
  const handleInspectorContentChange = (content: InspectorContent) => {
    setInspectorContent(content);

    if (content.type === 'topic') {
      setExpandTopicPath(content.topicPath);
      setTimeout(() => setExpandTopicPath(null), 100);
    }

    if (content.type === 'retained') {
      setExpandRetainedPath(content.topicPath);
      setTimeout(() => setExpandRetainedPath(null), 100);
    }

    if (content.type === 'client') {
      setExpandClientId(content.clientId);
      setTimeout(() => setExpandClientId(null), 100);
    }
  };

  // NEW: Inspector handler WITHOUT expansion (for Eye icon clicks)
  // This SELECTS the item (deselecting all others) and opens the Inspector
  const handleInspectorOpen = (content: InspectorContent) => {
    setInspectorContent(content); // Selects the item (becomes selectedContent in UnifiedExplorer)
    setInspectorOpen(true); // Opens the Inspector panel
    // NO expansion triggered!
  };

  // NEW: Handler for Activity Feed "View Topic/Client" clicks
  // This selects, expands parent path (for visibility), and opens inspector
  const handleActivityFeedNavigate = (content: InspectorContent) => {
    setInspectorContent(content); // Select the item
    setInspectorOpen(true); // Open the Inspector panel

    // Expand parent path to make the item visible (but NOT the item itself)
    if (content.type === 'topic') {
      setExpandTopicPath(content.topicPath);
    } else if (content.type === 'retained') {
      setExpandRetainedPath(content.topicPath);
    }
    // For clients, no path expansion needed - they're at top level
  };

  // Helper to compare if two InspectorContent objects are the same
  const isSameContent = (a: InspectorContent, b: InspectorContent): boolean => {
    if (a.type !== b.type) return false;

    switch (a.type) {
      case 'client':
        return b.type === 'client' && a.clientId === b.clientId;
      case 'topic':
        return b.type === 'topic' && a.topicPath === b.topicPath;
      case 'retained':
        return b.type === 'retained' && a.topicPath === b.topicPath;
      case 'overview':
        return b.type === 'overview';
      default:
        return false;
    }
  };

  // Handle selection WITHOUT expansion (just selects the item)
  const handleSelect = (content: InspectorContent) => {
    setInspectorContent(content); // Just select, NO expansion
  };

  // Helper to get parent path (excludes the item itself)
  const getParentPath = (path: string): string | null => {
    const parts = path.split('/');
    if (parts.length <= 1) return null;
    return parts.slice(0, -1).join('/');
  };

  // Handle selection WITH expansion (selects and expands parent tree to reveal item)
  const handleSelectAndExpand = (content: InspectorContent) => {
    setInspectorContent(content); // Select the item

    // Trigger expansion of PARENT path only (not the item itself)
    if (content.type === 'topic') {
      const parentPath = getParentPath(content.topicPath);
      if (parentPath) {
        setExpandTopicPath(parentPath);
        setTimeout(() => setExpandTopicPath(null), 100);
      }
    }

    if (content.type === 'retained') {
      const parentPath = getParentPath(content.topicPath);
      if (parentPath) {
        setExpandRetainedPath(parentPath);
        setTimeout(() => setExpandRetainedPath(null), 100);
      }
    }

    if (content.type === 'client') {
      setExpandClientId(content.clientId);
      setTimeout(() => setExpandClientId(null), 100);
    }
  };

  // Keyboard shortcuts
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      const modifier = (navigator.platform.toUpperCase().indexOf('MAC') >= 0) ? e.metaKey : e.ctrlKey;

      if (modifier && e.key === 'k') {
        e.preventDefault();
        searchInputRef.current?.focus();
      }

      if (e.key === 'Escape') {
        e.preventDefault();
        setInspectorContent({ type: 'overview' });
      }

      if (modifier && e.shiftKey && e.key === 'C') {
        e.preventDefault();
        setActivityEvents([]);
        toast.success('Activity feed cleared');
      }
    };

    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, []);

  // Update window title with client count
  useEffect(() => {
    const count = clientList.length;
    const dashboardTitle = `${uiConfig.title} Dashboard`;
    document.title = count > 0 ? `(${count}) ${dashboardTitle}` : dashboardTitle;
  }, [clientList.length, uiConfig.title]);

  // Set favicon
  useEffect(() => {
    const link = document.querySelector("link[rel*='icon']") as HTMLLinkElement || document.createElement('link');
    link.type = 'image/svg+xml';
    link.rel = 'icon';

    // Change favicon color based on connection status
    const color = connectionStatus === 'connected' ? '#10B981' :
                  connectionStatus === 'connecting' ? '#F59E0B' : '#EF4444';

    link.href = 'data:image/svg+xml,' + encodeURIComponent(`
      <svg width="32" height="32" viewBox="0 0 32 32" fill="none" xmlns="http://www.w3.org/2000/svg">
        <circle cx="16" cy="16" r="15" fill="${color}"/>
        <circle cx="16" cy="16" r="2.5" fill="white"/>
        <path d="M 11 16 Q 11 11 16 11 Q 21 11 21 16 Q 21 21 16 21 Q 11 21 11 16" 
              stroke="white" stroke-width="1.5" fill="none" stroke-linecap="round"/>
        <path d="M 7 16 Q 7 7 16 7 Q 25 7 25 16 Q 25 25 16 25 Q 7 25 7 16" 
              stroke="white" stroke-width="1.5" fill="none" stroke-linecap="round" opacity="0.7"/>
        <circle cx="8" cy="16" r="1.5" fill="#FFA500"/>
        <circle cx="24" cy="16" r="1.5" fill="#FFA500"/>
        <circle cx="16" cy="8" r="1.5" fill="#10B981"/>
        <circle cx="16" cy="24" r="1.5" fill="#10B981"/>
      </svg>
    `);
    document.head.appendChild(link);
  }, [connectionStatus]);

  // Track connection uptime
  useEffect(() => {
    if (connectionStatus !== 'connected') {
      setConnectionUptime(0);
      return;
    }

    const startTime = Date.now();
    const interval = setInterval(() => {
      setConnectionUptime(Date.now() - startTime);
    }, 1000);

    return () => clearInterval(interval);
  }, [connectionStatus]);

  // Helper to add activity event
  const addActivityEvent = (type: ActivityEvent['type'], data: any) => {
    const event: ActivityEvent = {
      id: `${Date.now()}-${Math.random()}`,
      timestamp: new Date().toISOString(),
      type,
      ...data
    } as ActivityEvent;

    setActivityEvents(prev => {
      const updated = [...prev, event];
      // Keep only last MAX_ACTIVITY_EVENTS
      if (updated.length > MAX_ACTIVITY_EVENTS) {
        return updated.slice(updated.length - MAX_ACTIVITY_EVENTS);
      }
      return updated;
    });
  };

  // Server-Sent Events connection
  useEffect(() => {
    let eventSource: EventSource | null = null;
    let reconnectTimer: NodeJS.Timeout | null = null;
    let reconnectAttempts = 0;
    const maxReconnectDelay = 30000;

    const connect = () => {
      console.log('[SSE] Connecting to /api/mqtt/events...');
      setConnectionStatus('connecting');

      eventSource = new EventSource('/api/mqtt/events');
      let hasConnected = false;

      const eventHandlers = {
        'ui-initialize': (data: any) => {
          setUiConfig({
            title: data.title || 'MQTT',
            creator: data.creator,
            broker: data.broker,
            suite: data.suite,
            snodec: data.snodec,
            since: data.since,
            duration: data.duration
          });
        },
        'client-connected': (data: any) => {
          handleClientConnected(data);
          addActivityEvent('client-connected', data);
        },
        'client-disconnected': (data: any) => {
          handleClientDisconnected(data.clientId);
          addActivityEvent('client-disconnected', data);
        },
        'client-subscribed': (data: any) => {
          handleClientSubscribed(data.clientId, data.topic, data.qos);
          addActivityEvent('client-subscribed', data);
        },
        'client-unsubscribed': (data: any) => {
          handleClientUnsubscribed(data.clientId, data.topic);
          addActivityEvent('client-unsubscribed', data);
        },
        'client-activity': (data: any) => {
          handleClientActivity(data.clientId, data.timestamp);
          // Don't add to activity feed - just updates status
        },
        'retained-message-set': (data: any) => {
          handleRetainedMessageSet(data.topic, data.message, data.qos, data.size, data.clientId);
          addActivityEvent('retained-message-set', data);
        },
        'retained-message-deleted': (data: any) => {
          handleRetainedMessageDeleted(data.topic, data.clientId);
          addActivityEvent('retained-message-deleted', data);
        },
        'log-message': (data: any) => {
          handleLogMessage(data.message, data.level);
          addActivityEvent('log-message', data);
        },
      };

      Object.entries(eventHandlers).forEach(([event, handler]) => {
        eventSource!.addEventListener(event, (e) => {
          const data = JSON.parse((e as MessageEvent).data);
          console.log(`[SSE EVENT] ${event}:`, data);
          handler(data);
        });
      });

      eventSource.onopen = () => {
        hasConnected = true;
        reconnectAttempts = 0;
        setConnectionStatus('connected');
        console.log('[SSE] ✅ Connection opened successfully');
      };

      eventSource.onerror = (error) => {
        if (hasConnected) {
          console.error('[SSE] ❌ Connection lost - will attempt to reconnect');
          // Clear all data when connection is lost
          setTopicTree([]);
          setClientList([]);
          setRetainedMessages([]);
          setActivityEvents([]);
          setInspectorContent({ type: 'overview' });
          setMetricsHistory([]);
        } else if (reconnectAttempts === 0) {
          console.log('[SSE] ℹ️ Server not available yet, will keep trying...');
        }

        if (eventSource?.readyState === EventSource.CLOSED || eventSource?.readyState === EventSource.CONNECTING) {
          setConnectionStatus('disconnected');
          if (eventSource) eventSource.close();

          const delay = Math.min(1000 * Math.pow(2, reconnectAttempts), maxReconnectDelay);
          reconnectAttempts++;

          if (reconnectAttempts <= 3) {
            console.log(`[SSE] Reconnecting in ${delay / 1000}s...`);
          } else {
            console.log(`[SSE] Reconnecting in ${delay / 1000}s... (attempt ${reconnectAttempts})`);
          }
          reconnectTimer = setTimeout(connect, delay);
        }
      };
    };

    connect();

    return () => {
      console.log('[SSE] Cleaning up connection');
      if (reconnectTimer) clearTimeout(reconnectTimer);
      if (eventSource) {
        eventSource.close();
        eventSource = null;
      }
    };
  }, []);

  // Event Handlers
  const handleClientConnected = (data: any) => {
    const { clientId } = data;

    setClientList(prev => {
      const existingIndex = prev.findIndex(c => c.name === clientId);

      const clientData: ClientNode = {
        name: clientId,
        subscriptions: existingIndex >= 0 ? prev[existingIndex].subscriptions : [],
        // All fields from enhanced SSE
        protocol: data.protocol,
        since: data.since,
        duration: data.duration,
        connectionName: data.connectionName,
        localAddress: data.localAddress,
        remoteAddress: data.remoteAddress,
        protocolLevel: data.protocolLevel,
        keepAlive: data.keepAlive,
        cleanSession: data.cleanSession,
        username: data.username,
        usernameFlag: data.usernameFlag,
        password: data.password,
        passwordFlag: data.passwordFlag,
        willFlag: data.willFlag,
        willTopic: data.willTopic,
        willMessage: data.willMessage,
        willQoS: data.willQoS,
        willRetain: data.willRetain,
        connectFlags: data.connectFlags,
        loopPrevention: data.loopPrevention,
        connectedAt: new Date().toISOString(),
        lastActivity: new Date().toISOString() // Update lastActivity on connect
      };

      // If client exists, UPDATE it (preserving subscriptions and connectedAt)
      if (existingIndex >= 0) {
        const newList = [...prev];
        newList[existingIndex] = clientData;
        return newList;
      }

      // Otherwise, INSERT new client in sorted position
      const insertIndex = prev.findIndex(c => c.name > clientId);
      if (insertIndex === -1) {
        return [...prev, clientData];
      } else {
        return [...prev.slice(0, insertIndex), clientData, ...prev.slice(insertIndex)];
      }
    });
  };

  const handleClientDisconnected = (clientId: string) => {
    // Close inspector if showing this client - switch to overview but keep panel open on mobile
    setInspectorContent(prev => {
      if (prev?.type === 'client' && prev.clientId === clientId) {
        return { type: 'overview' };
      }
      return prev;
    });

    setTimeout(() => {
      setClientList(prev => prev.filter(c => c.name !== clientId));
      setTopicTree(prev => {
        const newTree = deepClone(prev);

        const removeClient = (node: TopicNode) => {
          if (node.children) {
            node.children = node.children.filter(c => !(c.name === clientId && c.type === 'client'));
            node.children.forEach(child => {
              if (child.type === 'topic') removeClient(child);
            });
          }
        };

        newTree.forEach(removeClient);
        return cleanEmptyTopics(newTree);
      });
    }, FADE_DURATION);
  };

  const handleClientSubscribed = (clientId: string, topic: string, qos: number) => {
    // Update client list
    setClientList(prev => {
      const newList = deepClone(prev).filter(c => c && c.name);
      let client = newList.find(c => c.name === clientId);

      if (!client) {
        client = {
          name: clientId,
          subscriptions: [],
          connectedAt: new Date().toISOString(),
          lastActivity: new Date().toISOString()
        };
        newList.push(client);
        // Safe sort with null checks
        newList.sort((a, b) => {
          if (!a || !a.name) return 1;
          if (!b || !b.name) return -1;
          return a.name.localeCompare(b.name);
        });
      } else {
        // Update lastActivity for existing client
        client.lastActivity = new Date().toISOString();
      }

      if (!client.subscriptions.some(s => s && s.topic === topic)) {
        client.subscriptions.push({ topic, qos });
        // Safe sort with null checks
        client.subscriptions.sort((a, b) => {
          if (!a || !a.topic) return 1;
          if (!b || !b.topic) return -1;
          return a.topic.localeCompare(b.topic);
        });
      }

      return newList.filter(c => c && c.name); // Final safety filter
    });

    // Update topic tree
    setTopicTree(prev => {
      const newTree = deepClone(prev);
      const topicNode = ensureTopicPath(newTree, topic);

      const clientExists = topicNode.children?.some(c => c.name === clientId && c.type === 'client');
      if (!clientExists) {
        const newClient = { name: clientId, type: 'client' as const, qos };
        const topicChildren = topicNode.children!.filter(c => c.type === 'topic');
        const clientChildren = topicNode.children!.filter(c => c.type === 'client');

        const insertIndex = clientChildren.findIndex(c => c.name > clientId);
        if (insertIndex === -1) {
          clientChildren.push(newClient);
        } else {
          clientChildren.splice(insertIndex, 0, newClient);
        }

        topicNode.children = [...topicChildren, ...clientChildren];
      }

      return newTree;
    });
  };

  const handleClientUnsubscribed = (clientId: string, topic: string) => {
    // Update lastActivity immediately
    setClientList(prev => {
      const newList = [...prev];
      const client = newList.find(c => c.name === clientId);
      if (client) {
        client.lastActivity = new Date().toISOString();
      }
      return newList;
    });

    setTimeout(() => {
      setClientList(prev => {
        const newList = deepClone(prev);
        const client = newList.find(c => c.name === clientId);
        if (client) {
          client.subscriptions = client.subscriptions.filter(s => s.topic !== topic);
        }
        return newList;
      });

      setTopicTree(prev => {
        const newTree = deepClone(prev);
        const parts = topic.split('/');

        const removeFromTopic = (nodes: TopicNode[], index: number): boolean => {
          if (index >= parts.length) return false;

          const node = nodes.find(n => n.name === parts[index] && n.type === 'topic');
          if (!node) return false;

          if (index === parts.length - 1) {
            node.children = node.children?.filter(c => !(c.name === clientId && c.type === 'client'));
            return !hasClients(node);
          }

          if (node.children && removeFromTopic(node.children, index + 1)) {
            node.children = node.children.filter(c => c.type === 'client' || hasClients(c));
          }

          return !hasClients(node);
        };

        removeFromTopic(newTree, 0);
        return cleanEmptyTopics(newTree);
      });
    }, FADE_DURATION);
  };

  const handleClientActivity = (clientId: string, timestamp: string) => {
    setClientList(prev => {
      const newList = [...prev];
      const client = newList.find(c => c.name === clientId);
      if (client) {
        client.lastActivity = timestamp;
      }
      return newList;
    });
  };

  const handleRetainedMessageSet = (topic: string, message: string, qos: number, size?: number, clientId?: string) => {
    // Update lastActivity if clientId is provided
    if (clientId) {
      setClientList(prev => {
        const newList = [...prev];
        const client = newList.find(c => c.name === clientId);
        if (client) {
          client.lastActivity = new Date().toISOString();
        }
        return newList;
      });
    }

    setRetainedMessages(prev => {
      const parts = topic.split('/');
      const newTree = updateRetainedNode(prev, parts, 0, message, qos);

      const addMetadata = (nodes: RetainedNode[], pathParts: string[], index: number): RetainedNode[] => {
        return nodes.map(node => {
          if (index < pathParts.length && node.name === pathParts[index]) {
            if (index === pathParts.length - 1 && node.message !== undefined) {
              return {
                ...node,
                size: size || new Blob([message]).size,
                updatedAt: new Date().toISOString(),
                clientId: clientId || node.clientId
              };
            } else if (node.children) {
              return {
                ...node,
                children: addMetadata(node.children, pathParts, index + 1)
              };
            }
          }
          return node;
        });
      };

      return addMetadata(newTree, parts, 0);
    });
  };

  const handleRetainedMessageDeleted = (topic: string, clientId?: string) => {
    // Update lastActivity if clientId is provided
    if (clientId) {
      setClientList(prev => {
        const newList = [...prev];
        const client = newList.find(c => c.name === clientId);
        if (client) {
          client.lastActivity = new Date().toISOString();
        }
        return newList;
      });
    }

    // Close inspector if showing this message
    setInspectorContent(prev => {
      if (prev?.type === 'retained' && prev.topicPath === topic) {
        return { type: 'overview' };
      }
      return prev;
    });

    setTimeout(() => {
      setRetainedMessages(prev => {
        const result = removeRetainedNode(prev, topic.split('/'), 0);
        return result === null ? prev : result;
      });
    }, FADE_DURATION);
  };

  const handleLogMessage = (message: string, level?: string) => {
    console.log(`[LOG MESSAGE] ${level || 'info'}: ${message}`);
  };

  // User Actions
  const handleUnsubscribe = async (clientId: string, topic: string) => {
    setIsActionLoading(true);

    try {
      const response = await fetch('/api/mqtt/unsubscribe', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ clientId, topic })
      });

      if (!response.ok) {
        const errorText = await response.text();
        console.error(`[UNSUBSCRIBE] HTTP ${response.status}:`, errorText);
        throw new Error(`Unsubscribe failed (${response.status}): ${errorText}`);
      }

      const result = await response.json().catch(() => ({}));
      console.log(`[UNSUBSCRIBE] Success: ${clientId} from \"${topic}\"`, result);
      toast.success(`Unsubscribed ${clientId} from ${topic}`);
    } catch (err) {
      console.error('[UNSUBSCRIBE] Error:', err);
      toast.error(`Failed to unsubscribe: ${err instanceof Error ? err.message : 'Unknown error'}`);
    } finally {
      setIsActionLoading(false);
    }
  };

  const handleDisconnect = async (clientId: string) => {
    setIsActionLoading(true);

    try {
      const response = await fetch('/api/mqtt/disconnect', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ clientId })
      });

      if (!response.ok) {
        const errorText = await response.text();
        console.error(`[DISCONNECT] HTTP ${response.status}:`, errorText);
        throw new Error(`Disconnect failed (${response.status}): ${errorText}`);
      }

      const result = await response.json().catch(() => ({}));
      console.log(`[DISCONNECT] Success: ${clientId}`, result);
      toast.success(`Disconnected client ${clientId}`);
    } catch (err) {
      console.error('[DISCONNECT] Error:', err);
      toast.error(`Failed to disconnect: ${err instanceof Error ? err.message : 'Unknown error'}`);
    } finally {
      setIsActionLoading(false);
    }
  };

  const handleSubscribe = async (clientId: string, topic: string, qos: number) => {
    setIsActionLoading(true);

    try {
      const response = await fetch('/api/mqtt/subscribe', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ clientId, topic, qos })
      });

      if (!response.ok) throw new Error('Subscribe failed');
      console.log(`[SUBSCRIBE] Success: ${clientId} to \"${topic}\" (QoS ${qos})`);
      toast.success(`Subscribed ${clientId} to ${topic} (QoS ${qos})`);
    } catch (err) {
      console.error('[SUBSCRIBE] Error:', err);
      toast.error(`Failed to subscribe: ${err instanceof Error ? err.message : 'Unknown error'}`);
    } finally {
      setIsActionLoading(false);
    }
  };

  const handleRelease = async (topic: string) => {
    setIsActionLoading(true);

    try {
      const response = await fetch('/api/mqtt/release', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ topic })
      });

      if (!response.ok) throw new Error('Release failed');
      console.log(`[RELEASE] Success: \"${topic}\"`);
      toast.success(`Released retained message on ${topic}`);
    } catch (err) {
      console.error('[RELEASE] Error:', err);
      toast.error(`Failed to release: ${err instanceof Error ? err.message : 'Unknown error'}`);
    } finally {
      setIsActionLoading(false);
    }
  };

  // Calculate stats
  const countTopics = (nodes: TopicNode[]): number => {
    let count = 0;
    const traverse = (node: TopicNode) => {
      if (node.type === 'topic') {
        count++;
        node.children?.forEach(traverse);
      }
    };
    nodes.forEach(traverse);
    return count;
  };

  const countSubscriptions = () => {
    return clientList.reduce((sum, client) => sum + client.subscriptions.length, 0);
  };

  const countRetained = (nodes: RetainedNode[]): number => {
    let count = 0;
    const traverse = (node: RetainedNode) => {
      if (node.message !== undefined) count++;
      node.children?.forEach(traverse);
    };
    nodes.forEach(traverse);
    return count;
  };

  // Build explorer data structures
  const buildExplorerTopics = (): ExplorerTopicNode[] => {
    const convert = (node: TopicNode, parentPath: string = ''): ExplorerTopicNode => {
      const path = parentPath ? `${parentPath}/${node.name}` : node.name;
      const subscriberCount = node.children?.filter(c => c.type === 'client').length || 0;
      const topicChildren = node.children?.filter(c => c.type === 'topic') || [];

      return {
        path,
        name: node.name,
        subscriberCount,
        children: topicChildren.map(c => convert(c, path)),
        hasRetainedMessage: false
      };
    };

    return topicTree.map(n => convert(n));
  };

  const buildExplorerClients = (): ExplorerClientNode[] => {
    return clientList.map(client => ({
      name: client.name,
      subscriptionCount: client.subscriptions.length,
      isActive: client.lastActivity ? (Date.now() - new Date(client.lastActivity).getTime() < 10000) : false,
      lastActivityTime: client.lastActivity
    }));
  };

  const buildExplorerRetained = (): ExplorerRetainedNode[] => {
    const convert = (node: RetainedNode, parentPath: string = ''): ExplorerRetainedNode => {
      const fullPath = parentPath ? `${parentPath}/${node.name}` : node.name;

      return {
        fullPath,
        name: node.name,
        size: node.size,
        hasMessage: node.message !== undefined,
        message: node.message,
        children: node.children?.map(c => convert(c, fullPath)) || []
      };
    };

    return retainedMessages.map(n => convert(n));
  };

  return (
    <div className="h-screen w-screen bg-gray-100 flex flex-col overflow-hidden">
      {/* Command Bar */}
      <CommandBar
        connectionStatus={connectionStatus}
        clientCount={clientList.length}
        topicCount={countTopics(topicTree)}
        subscriptionCount={countSubscriptions()}
        retainedCount={countRetained(retainedMessages)}
        uptime={connectionUptime}
        onSearchChange={setSearchQuery}
        searchInputRef={searchInputRef}
        title={`${uiConfig.title} Dashboard`}
        version={VERSION}
      />

      {/* Mobile Tab Navigation - Just below CommandBar */}
      <div className="lg:hidden bg-white border-b border-gray-200 flex items-center flex-shrink-0">
        <button
          onClick={() => setMobileView('explorer')}
          className={`flex-1 flex items-center justify-center gap-2 h-12 transition-colors border-b-2 ${
            mobileView === 'explorer'
              ? 'text-blue-600 border-blue-600 bg-blue-50'
              : 'text-gray-600 border-transparent hover:bg-gray-50'
          }`}
        >
          <Menu className="w-4 h-4" />
          <span className="text-sm font-medium">Explorer</span>
        </button>
        <button
          onClick={() => setMobileView('activity')}
          className={`flex-1 flex items-center justify-center gap-2 h-12 transition-colors border-b-2 ${
            mobileView === 'activity'
              ? 'text-blue-600 border-blue-600 bg-blue-50'
              : 'text-gray-600 border-transparent hover:bg-gray-50'
          }`}
        >
          <Activity className="w-4 h-4" />
          <span className="text-sm font-medium">Activity</span>
        </button>
      </div>

      {/* Main content area - Two-column layout with sliding Inspector */}
      <div className="flex-1 flex min-h-0 relative">
        {/* Mobile: Tabbed interface for Explorer/Activity */}
        {/* Desktop: Two-column layout (Explorer | Activity) */}

        {/* Left: Unified Explorer */}
        <div className={`${mobileView === 'explorer' ? 'flex' : 'hidden'} lg:flex w-full lg:w-auto min-w-0`}>
          {/* Desktop: Resizable panel */}
          <ResizablePanel minWidth={380} maxWidth={800} defaultWidth={480} className="lg:block hidden">
            <UnifiedExplorer
              topics={buildExplorerTopics()}
              clients={buildExplorerClients()}
              retained={buildExplorerRetained()}
              selectedContent={inspectorContent}
              onSelect={handleSelect}
              onSelectAndExpand={handleSelectAndExpand}
              onInspectorOpen={handleInspectorOpen}
              searchQuery={searchQuery}
              allClients={clientList}
              topicTree={topicTree}
              onUnsubscribe={handleUnsubscribe}
              onDisconnect={handleDisconnect}
              onRelease={handleRelease}
              expandTopicPath={expandTopicPath}
              expandRetainedPath={expandRetainedPath}
              expandClientId={expandClientId}
            />
          </ResizablePanel>

          {/* Mobile: Full width Explorer */}
          <div className="flex-1 lg:hidden">
            <UnifiedExplorer
              topics={buildExplorerTopics()}
              clients={buildExplorerClients()}
              retained={buildExplorerRetained()}
              selectedContent={inspectorContent}
              onSelect={handleSelect}
              onSelectAndExpand={handleSelectAndExpand}
              onInspectorOpen={handleInspectorOpen}
              searchQuery={searchQuery}
              allClients={clientList}
              topicTree={topicTree}
              onUnsubscribe={handleUnsubscribe}
              onDisconnect={handleDisconnect}
              onRelease={handleRelease}
              expandTopicPath={expandTopicPath}
              expandRetainedPath={expandRetainedPath}
              expandClientId={expandClientId}
            />
          </div>
        </div>

        {/* Right: Activity Feed - Takes remaining space */}
        <div className={`${mobileView === 'activity' ? 'flex' : 'hidden'} lg:flex flex-1 min-w-0`}>
          <ActivityFeed
            events={activityEvents}
            onClearEvents={() => setActivityEvents([])}
            onSelectFromEvent={handleSelect}
            onOpenInspectorFromEvent={handleActivityFeedNavigate}
            filterType={activityFilter}
          />
        </div>

        {/* Backdrop for Inspector - shows when Inspector is open */}
        <div
          className={`absolute inset-0 bg-black transition-opacity duration-300 z-40 ${
            inspectorOpen ? 'opacity-50 pointer-events-auto' : 'opacity-0 pointer-events-none'
          }`}
          onClick={() => setInspectorOpen(false)}
        />

        {/* Inspector Panel - Slides in from right on ALL devices */}
        <div className={`
          absolute inset-y-0 right-0 w-full max-w-md z-50
          transform transition-transform duration-300 ease-in-out
          ${inspectorOpen ? 'translate-x-0' : 'translate-x-full'}
        `}>
          <div className="w-full h-full bg-white shadow-2xl overflow-hidden">
            <InspectorPanel
              content={inspectorContent}
              clients={clientList}
              topicTree={topicTree}
              retainedMessages={retainedMessages}
              onDisconnect={handleDisconnect}
              onUnsubscribe={handleUnsubscribe}
              onSubscribe={handleSubscribe}
              onRelease={handleRelease}
              isLoading={isActionLoading}
              onClose={() => {
                // Just reset to overview - DON'T close the Inspector
                setInspectorContent({ type: 'overview' });
              }}
              onClosePanel={() => setInspectorOpen(false)}
              onSelect={handleSelect}
              onSelectAndExpand={handleSelectAndExpand}
              activityEvents={activityEvents}
              metricsHistory={metricsHistory}
            />
          </div>
        </div>
      </div>

      {/* Footer - Hidden on mobile */}
      <div className="hidden lg:block">
        <Footer
          broker={uiConfig.broker}
          suite={uiConfig.suite}
          snodec={uiConfig.snodec}
          creator={uiConfig.creator}
          since={uiConfig.since}
          initialDuration={uiConfig.duration}
        />
      </div>

      {/* Toaster */}
      <Toaster />
    </div>
  );
}