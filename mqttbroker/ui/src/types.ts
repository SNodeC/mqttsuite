export interface ClientNode {
  name: string;
  subscriptions: { topic: string; qos: number }[];
  connectedAt?: string;
  lastActivity?: string;
  protocol?: string;
  // New fields from enhanced client-connected SSE
  since?: string;
  duration?: string;
  connectionName?: string;
  localAddress?: string;
  remoteAddress?: string;
  cleanSession?: boolean;
  connectFlags?: number;
  username?: string;
  usernameFlag?: boolean;
  password?: string;
  passwordFlag?: boolean;
  keepAlive?: number;
  protocolLevel?: number;
  loopPrevention?: boolean;
  willMessage?: string;
  willMessageBinary?: boolean;
  willTopic?: string;
  willQoS?: number;
  willFlag?: boolean;
  willRetain?: boolean;
}

export interface Link {
  name: string;
  url: string;
}

export interface TopicNode {
  name: string;
  type: 'topic';
  children?: (TopicNode | ClientSubscription)[];
}

export interface ClientSubscription {
  name: string;
  type: 'client';
  qos: number;
}

export interface RetainedMessage {
  message: string;
  messageBinary?: boolean;
  size: number;
  qos: number;
  clientId?: string;
}

export interface RetainedNode extends Partial<RetainedMessage> {
  name: string;
  children?: RetainedNode[];
  updatedAt?: string;
}

// Activity Feed Events
export type ActivityEvent =
  | {
      id: string;
      timestamp: string;
      type: 'client-connected';
      clientId: string;
      protocol?: string;
      ipAddress?: string;
      localAddress?: string;
      remoteAddress?: string;
    }
  | {
      id: string;
      timestamp: string;
      type: 'client-disconnected';
      clientId: string;
    }
  | {
      id: string;
      timestamp: string;
      type: 'client-subscribed';
      clientId: string;
      topic: string;
      qos: number;
    }
  | {
      id: string;
      timestamp: string;
      type: 'client-unsubscribed';
      clientId: string;
      topic: string;
    }
  | {
      id: string;
      timestamp: string;
      type: 'retained-message-set';
      topic: string;
    } & RetainedMessage
  | {
      id: string;
      timestamp: string;
      type: 'retained-message-deleted';
      topic: string;
    }
  | {
      id: string;
      timestamp: string;
      type: 'log-message';
      message: string;
      level?: string;
    };

// Inspector Panel Content Types
export type InspectorContent =
  | { type: 'overview' }
  | { type: 'client'; clientId: string }
  | { type: 'topic'; topicPath: string }
  | { type: 'retained'; topicPath: string };

// Explorer Node Types (for the UnifiedExplorer component)
export interface ExplorerTopicNode {
  name: string;
  fullPath: string;
  children: ExplorerTopicNode[];
  subscribers: number;
  hasRetainedMessage: boolean;
}

export interface ExplorerClientNode {
  name: string;
  subscriptionCount: number;
  protocol?: string;
  isActive?: boolean;
  connectedAt?: string;
}

export interface ExplorerRetainedNode extends RetainedNode {
  fullPath: string;
  children: ExplorerRetainedNode[];
  hasMessage: boolean;
}
