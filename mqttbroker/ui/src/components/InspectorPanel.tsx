import React, { useState, useEffect } from 'react';
import { User, Radio, Database, Copy, Trash2, Plus, Loader2, Activity, TrendingUp, X, Plug, BarChart3, Clock } from 'lucide-react';
import { InspectorContent, ClientNode, TopicNode, RetainedNode, ActivityEvent } from '../types';
import { useTopicSubscribers, useRetainedMessage, useTopicStats, useRecentClients } from '../hooks/useInspectorData';
import { formatBytes, formatMessage, getMessageStats } from '../utils/formatters';
import { SectionHeader, InfoRow, StatGrid, EmptyState } from './shared/InspectorUI';
import { AreaChart, Area, BarChart, Bar, PieChart, Pie, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Cell, Legend } from 'recharts';

// Simple inline stat component
function StatItem({ label, value }: { label: string; value: number | string }) {
  return (
    <div className="bg-white rounded-lg p-3 border border-gray-200">
      <div className="text-xs text-gray-500">{label}</div>
      <div className="text-lg font-semibold text-gray-900">{value}</div>
    </div>
  );
}

// Simple chart placeholder components
function RecentActivityChart({ events }: { events: ActivityEvent[] }) {
  // Group events by 5-minute intervals over the last hour
  const now = Date.now();
  const oneHourAgo = now - 60 * 60 * 1000;

  // Create 12 buckets (5-minute intervals for 1 hour)
  const buckets = Array.from({ length: 12 }, (_, i) => {
    const bucketStart = oneHourAgo + (i * 5 * 60 * 1000);
    const bucketEnd = bucketStart + 5 * 60 * 1000;

    const eventsInBucket = events.filter(e => {
      const timestamp = new Date(e.timestamp).getTime();
      return timestamp >= bucketStart && timestamp < bucketEnd;
    });

    // Format time label
    const date = new Date(bucketStart);
    const minutes = date.getMinutes();
    const label = `${minutes}m`;

    return {
      time: label,
      events: eventsInBucket.length,
      timestamp: bucketStart
    };
  });

  const totalEvents = events.filter(e => new Date(e.timestamp).getTime() > oneHourAgo).length;

  return (
    <div className="h-48 bg-gray-50 rounded-lg p-4">
      <div className="h-full">
        <ResponsiveContainer width="100%" height="100%">
          <AreaChart data={buckets} margin={{ top: 5, right: 5, left: -20, bottom: 5 }}>
            <defs>
              <linearGradient id="colorEvents" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor="#3b82f6" stopOpacity={0.3}/>
                <stop offset="95%" stopColor="#3b82f6" stopOpacity={0}/>
              </linearGradient>
            </defs>
            <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
            <XAxis
              dataKey="time"
              tick={{ fontSize: 11, fill: '#6b7280' }}
              stroke="#9ca3af"
            />
            <YAxis
              tick={{ fontSize: 11, fill: '#6b7280' }}
              stroke="#9ca3af"
              allowDecimals={false}
            />
            <Tooltip
              contentStyle={{
                backgroundColor: 'white',
                border: '1px solid #e5e7eb',
                borderRadius: '0.5rem',
                fontSize: '12px'
              }}
              labelStyle={{ color: '#374151', fontWeight: 600 }}
            />
            <Area
              type="monotone"
              dataKey="events"
              stroke="#3b82f6"
              strokeWidth={2}
              fillOpacity={1}
              fill="url(#colorEvents)"
            />
          </AreaChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}

function TopTopicsChart({ clients, onSelect }: { clients: ClientNode[]; onSelect: (content: InspectorContent) => void }) {
  const topicCounts = clients.reduce((acc, client) => {
    client.subscriptions.forEach(sub => {
      acc[sub.topic] = (acc[sub.topic] || 0) + 1;
    });
    return acc;
  }, {} as Record<string, number>);

  const topTopics = Object.entries(topicCounts)
    .sort(([, a], [, b]) => b - a)
    .slice(0, 5)
    .map(([topic, count]) => ({
      topic: topic.length > 20 ? topic.substring(0, 20) + '...' : topic,
      fullTopic: topic,
      subscribers: count
    }));

  const COLORS = ['#3b82f6', '#60a5fa', '#93c5fd', '#bfdbfe', '#dbeafe'];

  if (topTopics.length === 0) {
    return (
      <div className="h-48 bg-gray-50 rounded-lg p-4 flex items-center justify-center">
        <p className="text-sm text-gray-500">No topics available</p>
      </div>
    );
  }

  return (
    <div className="h-48 bg-gray-50 rounded-lg p-4">
      <div className="h-full">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={topTopics} layout="vertical" margin={{ top: 5, right: 20, left: 5, bottom: 5 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
            <XAxis
              type="number"
              tick={{ fontSize: 11, fill: '#6b7280' }}
              stroke="#9ca3af"
              allowDecimals={false}
            />
            <YAxis
              type="category"
              dataKey="topic"
              tick={{ fontSize: 10, fill: '#6b7280' }}
              stroke="#9ca3af"
              width={100}
            />
            <Tooltip
              contentStyle={{
                backgroundColor: 'white',
                border: '1px solid #e5e7eb',
                borderRadius: '0.5rem',
                fontSize: '12px'
              }}
              labelStyle={{ color: '#374151', fontWeight: 600 }}
              formatter={(value: number, name: string, props: any) => [value, 'Subscribers']}
              labelFormatter={(label: string, payload: any) => {
                return payload[0]?.payload?.fullTopic || label;
              }}
            />
            <Bar
              dataKey="subscribers"
              radius={[0, 4, 4, 0]}
              cursor="pointer"
              onClick={(data: any) => {
                if (data && data.fullTopic) {
                  onSelect({ type: 'topic', topicPath: data.fullTopic });
                }
              }}
            >
              {topTopics.map((entry, index) => (
                <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}

function ClientQoSChart({ clients }: { clients: ClientNode[] }) {
  const qosCounts = { '0': 0, '1': 0, '2': 0 };
  clients.forEach(client => {
    client.subscriptions.forEach(sub => {
      const key = sub.qos.toString() as '0' | '1' | '2';
      qosCounts[key]++;
    });
  });

  const data = [
    { name: 'QoS 0', value: qosCounts['0'], color: '#3b82f6' },
    { name: 'QoS 1', value: qosCounts['1'], color: '#8b5cf6' },
    { name: 'QoS 2', value: qosCounts['2'], color: '#ec4899' }
  ].filter(item => item.value > 0);

  const total = Object.values(qosCounts).reduce((a, b) => a + b, 0);

  if (total === 0) {
    return (
      <div className="h-48 bg-gray-50 rounded-lg p-4 flex items-center justify-center">
        <p className="text-sm text-gray-500">No QoS data available</p>
      </div>
    );
  }

  return (
    <div className="h-48 bg-gray-50 rounded-lg p-4">
      <div className="h-full">
        <ResponsiveContainer width="100%" height="100%">
          <PieChart>
            <Pie
              data={data}
              cx="50%"
              cy="50%"
              labelLine={false}
              label={({ name, percent }) => `${name}: ${(percent * 100).toFixed(0)}%`}
              outerRadius={60}
              fill="#8884d8"
              dataKey="value"
            >
              {data.map((entry, index) => (
                <Cell key={`cell-${index}`} fill={entry.color} />
              ))}
            </Pie>
            <Tooltip
              contentStyle={{
                backgroundColor: 'white',
                border: '1px solid #e5e7eb',
                borderRadius: '0.5rem',
                fontSize: '12px'
              }}
              formatter={(value: number) => [value, 'Subscriptions']}
            />
          </PieChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}

export interface InspectorPanelProps {
  content: InspectorContent;
  clients: ClientNode[];
  topicTree: TopicNode[];
  retainedMessages: RetainedNode[];
  onDisconnect?: (clientId: string) => void;
  onUnsubscribe?: (clientId: string, topic: string) => void;
  onSubscribe?: (clientId: string, topic: string, qos: number) => void;
  onRelease?: (topic: string) => void;
  isLoading?: boolean;
  onClose?: () => void; // Back to Overview
  onClosePanel?: () => void; // Close the entire Inspector panel
  onSelect: (content: InspectorContent) => void;
  onSelectAndExpand?: (content: InspectorContent) => void; // For expanding parent tree when selecting from Inspector
  activityEvents: ActivityEvent[];
  metricsHistory: Array<{
    timestamp: number;
    clients: number;
    topics: number;
    subscriptions: number;
    retained: number;
    eventCount: number;
  }>;
}

export function InspectorPanel(props: InspectorPanelProps) {
  // Directly pass through props without wrapping
  return <InspectorPanelInner {...props} />;
}

function InspectorPanelInner({
  content,
  clients,
  topicTree,
  retainedMessages,
  onDisconnect,
  onUnsubscribe,
  onSubscribe,
  onRelease,
  isLoading = false,
  onClose,
  onClosePanel,
  onSelect,
  onSelectAndExpand,
  activityEvents,
  metricsHistory
}: InspectorPanelProps) {
  // CRITICAL: Call ALL hooks unconditionally at the top level (Rules of Hooks)
  // We pass empty string for topicPath if content doesn't have it - hooks will handle gracefully
  const topicPath = (content.type === 'topic' || content.type === 'retained') ? content.topicPath : '';
  const subscribers = useTopicSubscribers(topicPath, topicTree);
  const retainedMsg = useRetainedMessage(topicPath, retainedMessages);

  // Now we can safely use conditionals for rendering
  if (!content || content.type === 'overview') {
    return <OverviewPanel clients={clients} onSelect={onSelect} onSelectAndExpand={onSelectAndExpand} activityEvents={activityEvents} metricsHistory={metricsHistory} onClosePanel={onClosePanel} />;
  }

  if (content.type === 'client') {
    const client = clients.find(c => c.name === content.clientId);
    if (!client) return <NotFoundPanel type="Client" onClose={onClose} onClosePanel={onClosePanel} />;
    return (
      <ClientInspector
        client={client}
        onDisconnect={onDisconnect}
        onUnsubscribe={onUnsubscribe}
        onSubscribe={onSubscribe}
        isLoading={isLoading}
        onClose={onClose}
        onClosePanel={onClosePanel}
        onSelect={onSelect}
        onSelectAndExpand={onSelectAndExpand}
      />
    );
  }

  if (content.type === 'topic') {
    return (
      <TopicInspector
        topicPath={content.topicPath}
        subscribers={subscribers}
        retainedMessage={retainedMsg}
        onClose={onClose}
        onClosePanel={onClosePanel}
        onSelect={onSelect}
        onSelectAndExpand={onSelectAndExpand}
        onUnsubscribe={onUnsubscribe}
        isLoading={isLoading}
        topicTree={topicTree}
        retainedMessages={retainedMessages}
      />
    );
  }

  if (content.type === 'retained') {
    // Allow intermediate nodes without messages to show statistics
    return (
      <RetainedInspector
        topicPath={content.topicPath}
        message={retainedMsg?.message || null}
        qos={retainedMsg?.qos || 0}
        size={retainedMsg?.size}
        updatedAt={retainedMsg?.updatedAt}
        onRelease={onRelease}
        isLoading={isLoading}
        onClose={onClose}
        onClosePanel={onClosePanel}
        retainedMessages={retainedMessages}
        topicTree={topicTree}
        clients={clients}
        onSelect={onSelect}
        onSelectAndExpand={onSelectAndExpand}
      />
    );
  }

  return null;
}

function OverviewPanel({ clients, onSelect, onSelectAndExpand, activityEvents, metricsHistory, onClosePanel }: {
  clients: ClientNode[];
  onSelect: (content: InspectorContent) => void;
  onSelectAndExpand?: (content: InspectorContent) => void;
  activityEvents: ActivityEvent[];
  metricsHistory: Array<{
  timestamp: number;
  clients: number;
  topics: number;
  subscriptions: number;
  retained: number;
  eventCount: number;
}>; onClosePanel?: () => void }) {
  const recentClients = useRecentClients(clients, 5);
  const totalTopics = metricsHistory.length > 0 ? metricsHistory[metricsHistory.length - 1].topics : 0;
  const totalRetained = metricsHistory.length > 0 ? metricsHistory[metricsHistory.length - 1].retained : 0;

  return (
    <div className="flex flex-col h-full bg-white border-l border-gray-200 overflow-auto">
      <div className="p-6 space-y-6">
        <div className="flex items-center justify-between">
          <h2 className="text-xl font-semibold text-gray-900">Overview</h2>
          {onClosePanel && (
            <button
              onClick={onClosePanel}
              className="p-1.5 hover:bg-gray-100 rounded transition-colors"
              title="Close Inspector"
            >
              <X className="w-5 h-5 text-gray-500" />
            </button>
          )}
        </div>
        <div>
          <div className="flex items-center gap-3 mb-4">
            <div className="w-12 h-12 bg-gradient-to-br from-blue-500 to-purple-600 rounded-lg flex items-center justify-center">
              <Activity className="w-6 h-6 text-white" />
            </div>
            <div>
              <h3 className="text-lg font-bold text-gray-900">Dashboard Overview</h3>
              <p className="text-sm text-gray-500">System status at a glance</p>
            </div>
          </div>
        </div>

        <div className="space-y-4">
          <h4 className="text-sm font-semibold text-gray-700">System Metrics</h4>
          <div className="grid grid-cols-2 gap-3">
            <StatItem label="Active Clients" value={clients.length} />
            <StatItem label="Topics" value={totalTopics} />
            <StatItem label="Subscriptions" value={clients.reduce((acc, client) => acc + client.subscriptions.length, 0)} />
            <StatItem label="Retained" value={totalRetained} />
          </div>
        </div>

        <div className="space-y-4">
          <div>
            <h4 className="text-sm font-semibold text-gray-700 mb-3">Recent Clients</h4>
            {recentClients.length === 0 ? (
              <p className="text-sm text-gray-500 italic">No clients connected</p>
            ) : (
              <div className="space-y-2">
                {recentClients.map((client) => (
                  <div
                    key={client.name}
                    className="flex items-center gap-2 bg-gray-50 rounded-lg p-2 cursor-pointer hover:bg-gray-100 transition-colors"
                    onClick={() => onSelect({ type: 'client', clientId: client.name })}
                  >
                    <User className="w-4 h-4 text-purple-600" />
                    <span className="text-sm text-gray-900 flex-1 truncate">{client.name}</span>
                    <span className="text-xs text-gray-500">
                      {client.subscriptions.length} subs
                    </span>
                  </div>
                ))}
              </div>
            )}
          </div>

          <div className="pt-4 border-t border-gray-200">
            <p className="text-xs text-gray-500 italic">
              Select an item from the explorer or activity feed to inspect it
            </p>
          </div>
        </div>

        <div className="space-y-4">
          <h4 className="text-sm font-semibold text-gray-700">Recent Activity (Last Hour)</h4>
          {activityEvents.length > 0 ? (
            <RecentActivityChart events={activityEvents} />
          ) : (
            <div className="h-48 flex items-center justify-center text-sm text-gray-500">
              No activity data available
            </div>
          )}
        </div>

        <div className="space-y-4">
          <h4 className="text-sm font-semibold text-gray-700">Top Topics</h4>
          {clients.length > 0 && clients.some(c => c.subscriptions.length > 0) ? (
            <TopTopicsChart clients={clients} onSelect={onSelect} />
          ) : (
            <div className="h-48 flex items-center justify-center text-sm text-gray-500">
              No subscription data available
            </div>
          )}
        </div>

        <div className="space-y-4">
          <h4 className="text-sm font-semibold text-gray-700">QoS Distribution</h4>
          {clients.length > 0 && clients.some(c => c.subscriptions.length > 0) ? (
            <ClientQoSChart clients={clients} />
          ) : (
            <div className="h-48 flex items-center justify-center text-sm text-gray-500">
              No QoS data available
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

function ClientInspector({
  client,
  onDisconnect,
  onUnsubscribe,
  onSubscribe,
  isLoading,
  onClose,
  onClosePanel,
  onSelect,
  onSelectAndExpand
}: {
  client: ClientNode;
  onDisconnect?: (clientId: string) => void;
  onUnsubscribe?: (clientId: string, topic: string) => void;
  onSubscribe?: (clientId: string, topic: string, qos: number) => void;
  isLoading: boolean;
  onClose?: () => void;
  onClosePanel?: () => void;
  onSelect: (content: InspectorContent) => void;
  onSelectAndExpand?: (content: InspectorContent) => void;
}) {
  const [showSubscribeForm, setShowSubscribeForm] = useState(false);
  const [newTopic, setNewTopic] = useState('');
  const [newQos, setNewQos] = useState(0);
  const [currentTime, setCurrentTime] = useState(Date.now());

  // Update time every second to keep duration counting
  useEffect(() => {
    const interval = setInterval(() => {
      setCurrentTime(Date.now());
    }, 1000);
    return () => clearInterval(interval);
  }, []);

  const formatDuration = (timestamp?: string) => {
    if (!timestamp) return 'Unknown';
    const ms = currentTime - new Date(timestamp).getTime();
    const seconds = Math.floor(ms / 1000);

    // Never show negative times
    if (seconds < 0) return '0s';

    const minutes = Math.floor(seconds / 60);
    const hours = Math.floor(minutes / 60);
    const days = Math.floor(hours / 24);

    if (days > 0) return `${days}d ${hours % 24}h ${minutes % 60}m`;
    if (hours > 0) return `${hours}h ${minutes % 60}m`;
    if (minutes > 0) return `${minutes}m ${seconds % 60}s`;
    return `${seconds}s`;
  };

  const handleSubscribe = () => {
    if (onSubscribe && newTopic.trim()) {
      onSubscribe(client.name, newTopic.trim(), newQos);
      setNewTopic('');
      setNewQos(0);
      setShowSubscribeForm(false);
    }
  };

  const isActive = client.lastActivity &&
    (Date.now() - new Date(client.lastActivity).getTime()) < 10000;

  // Calculate duration from the "since" field (when client went online)
  const calculateDurationFromSince = (): string => {
    if (!client.since) return 'Unknown';

    try {
      // Parse the "since" string into a Date
      const sinceDate = new Date(client.since);
      const ms = currentTime - sinceDate.getTime();
      const seconds = Math.floor(ms / 1000);

      // Never show negative times
      if (seconds < 0) return '0s';

      const minutes = Math.floor(seconds / 60);
      const hours = Math.floor(minutes / 60);
      const days = Math.floor(hours / 24);

      if (days > 0) return `${days}d ${hours % 24}h ${minutes % 60}m`;
      if (hours > 0) return `${hours}h ${minutes % 60}m`;
      if (minutes > 0) return `${minutes}m ${seconds % 60}s`;
      return `${seconds}s`;
    } catch (error) {
      return 'Unknown';
    }
  };

  // Map protocol level to version string
  const getProtocolVersion = (): string | null => {
    if (client.protocolLevel === undefined) return null;
    switch (client.protocolLevel) {
      case 3: return '3.1';
      case 4: return '3.1.1';
      case 5: return '5.0';
      default: return client.protocolLevel.toString();
    }
  };

  return (
    <div className="flex flex-col h-full bg-white border-l border-gray-200">
      {/* Header */}
      <div className="bg-white border-b border-gray-200 px-4 py-3 h-14 flex items-center justify-between flex-shrink-0">
        <div className="flex items-center gap-3">
          <User className="w-5 h-5 text-gray-700" />
          <h2 className="font-semibold text-gray-900">Inspect Client</h2>
          {isActive && <span className="w-2 h-2 bg-green-500 rounded-full inline-block animate-pulse" />}
        </div>
        {onClosePanel && (
          <button
            onClick={onClosePanel}
            className="p-1.5 hover:bg-gray-100 rounded transition-colors"
            title="Close Inspector"
          >
            <X className="w-5 h-5 text-gray-500" />
          </button>
        )}
      </div>

      <div className="p-6 space-y-6 overflow-auto flex-1">
        {/* Client ID with colored icon */}
        <div>
          <div className="flex items-center gap-3">
            <User className="w-5 h-5 text-purple-600 flex-shrink-0" />
            <h3 className="text-sm font-semibold font-mono text-gray-900 break-all">{client.name}</h3>
          </div>
        </div>

        {/* Status */}
        <div className="bg-orange-50 rounded-lg p-4 space-y-3 border border-orange-200">
          <div className="flex items-center justify-between min-h-[24px]">
            <h4 className="text-xs font-bold text-orange-700 uppercase tracking-wide flex items-center gap-2">
              <Activity className="w-4 h-4" />
              Status
            </h4>
            <div className={`flex items-center gap-2 text-sm transition-opacity duration-300 ${isActive ? 'opacity-100' : 'opacity-0'}`}>
              <div className="w-2 h-2 bg-green-500 rounded-full animate-pulse" />
              <span className="text-green-700 font-medium">Active (last seen {formatDuration(client.lastActivity)})</span>
            </div>
          </div>
          {client.protocol && (
            <div className="text-sm flex items-center justify-between">
              <div>
                <span className="text-orange-600 font-medium">Protocol:</span>
                <span className="ml-2 text-gray-900">{client.protocol}</span>
              </div>
              {getProtocolVersion() && (
                <span className="text-xs font-mono text-blue-600 bg-blue-50 px-2 py-1 rounded">
                  v{getProtocolVersion()}
                </span>
              )}
            </div>
          )}
          {client.lastActivity && (
            <div className="text-sm">
              <span className="text-orange-600 font-medium">Last Activity:</span>
              <span className="ml-2 text-gray-900">{formatDuration(client.lastActivity)} ago</span>
            </div>
          )}
        </div>

        {/* Connection Details - NEW */}
        {(client.since || client.connectedAt || client.connectionName || client.localAddress || client.remoteAddress) && (
          <div className="bg-blue-50 rounded-lg p-4 space-y-3 border border-blue-200">
            <h4 className="text-xs font-bold text-blue-700 uppercase tracking-wide flex items-center gap-2">
              <Plug className="w-4 h-4" />
              Connection Details
            </h4>
            {(client.since || client.connectedAt) && (
              <div className="text-sm">
                <span className="text-blue-600 font-medium">Online Since:</span>
                <span className="ml-2 font-mono text-gray-900">
                  {client.since ? new Date(client.since).toLocaleString() : 'Unknown'}
                </span>
              </div>
            )}
            {client.connectedAt && (
              <div className="text-sm">
                <span className="text-blue-600 font-medium">Duration:</span>
                <span className="ml-2 font-mono text-gray-900">{calculateDurationFromSince()}</span>
              </div>
            )}
            {client.connectionName && (
              <div className="text-sm">
                <span className="text-blue-600 font-medium">Connection Name:</span>
                <span className="ml-2 font-mono text-gray-900">{client.connectionName}</span>
              </div>
            )}
            {client.localAddress && (
              <div className="text-sm">
                <span className="text-blue-600 font-medium">Local Address:</span>
                <span className="ml-2 font-mono text-gray-900">{client.localAddress}</span>
              </div>
            )}
            {client.remoteAddress && (
              <div className="text-sm">
                <span className="text-blue-600 font-medium">Remote Address:</span>
                <span className="ml-2 font-mono text-gray-900">{client.remoteAddress}</span>
              </div>
            )}
          </div>
        )}

        {/* MQTT Configuration - NEW */}
        {(client.protocolLevel !== undefined || client.keepAlive !== undefined || client.cleanSession !== undefined || client.connectFlags !== undefined || client.loopPrevention !== undefined) && (
          <div className="bg-purple-50 rounded-lg p-4 space-y-3 border border-purple-200">
            <h4 className="text-xs font-bold text-purple-700 uppercase tracking-wide flex items-center gap-2">
              <Radio className="w-4 h-4" />
              MQTT Configuration
            </h4>
            <div className="grid grid-cols-2 gap-3 text-sm">
              {client.protocolLevel !== undefined && (
                <div>
                  <span className="text-purple-600 font-medium">Protocol Level:</span>
                  <span className="ml-2 text-gray-900">{client.protocolLevel}</span>
                </div>
              )}
              {client.keepAlive !== undefined && (
                <div>
                  <span className="text-purple-600 font-medium">Keep Alive:</span>
                  <span className="ml-2 text-gray-900">{client.keepAlive}s</span>
                </div>
              )}
              {client.cleanSession !== undefined && (
                <div>
                  <span className="text-purple-600 font-medium">Clean Session:</span>
                  <span className={`ml-2 font-medium ${client.cleanSession ? 'text-green-600' : 'text-orange-600'}`}>
                    {client.cleanSession ? 'Yes' : 'No'}
                  </span>
                </div>
              )}
              {client.connectFlags !== undefined && (
                <div>
                  <span className="text-purple-600 font-medium">Flags:</span>
                  <span className="ml-2 font-mono text-gray-900">0x{client.connectFlags.toString(16).toUpperCase()}</span>
                </div>
              )}
              {client.loopPrevention !== undefined && (
                <div className="whitespace-nowrap">
                  <span className="text-purple-600 font-medium">Loop Prevention:</span>
                  <span className={`ml-2 font-medium ${client.loopPrevention ? 'text-green-600' : 'text-orange-600'}`}>
                    {client.loopPrevention ? 'Enabled' : 'Disabled'}
                  </span>
                </div>
              )}
            </div>
          </div>
        )}

        {/* Authentication - NEW */}
        {(client.username || client.usernameFlag !== undefined || client.passwordFlag !== undefined) && (
          <div className="bg-green-50 rounded-lg p-4 space-y-3 border border-green-200">
            <h4 className="text-xs font-bold text-green-700 uppercase tracking-wide flex items-center gap-2">
              <User className="w-4 h-4" />
              Authentication
            </h4>
            {client.username && (
              <div className="text-sm">
                <span className="text-green-600 font-medium">Username:</span>
                <span className="ml-2 font-mono text-gray-900">{client.username}</span>
              </div>
            )}
            {client.usernameFlag !== undefined && (
              <div className="text-sm">
                <span className="text-green-600 font-medium">Username Flag:</span>
                <span className={`ml-2 font-medium ${client.usernameFlag ? 'text-green-600' : 'text-gray-500'}`}>
                  {client.usernameFlag ? 'Set' : 'Not Set'}
                </span>
              </div>
            )}
            {client.password && (
              <div className="text-sm">
                <span className="text-green-600 font-medium">Password:</span>
                <span className="ml-2 font-mono text-gray-900">{'•'.repeat(Math.min(client.password.length, 12))}</span>
              </div>
            )}
            {client.passwordFlag !== undefined && (
              <div className="text-sm">
                <span className="text-green-600 font-medium">Password Flag:</span>
                <span className={`ml-2 font-medium ${client.passwordFlag ? 'text-green-600' : 'text-gray-500'}`}>
                  {client.passwordFlag ? 'Set' : 'Not Set'}
                </span>
              </div>
            )}
          </div>
        )}

        {/* Last Will & Testament - NEW */}
        {(client.willFlag || client.willTopic || client.willMessage) && (
          <div className="bg-orange-50 rounded-lg p-4 space-y-3 border border-orange-200">
            <h4 className="text-xs font-bold text-orange-700 uppercase tracking-wide flex items-center gap-2">
              <Database className="w-4 h-4" />
              Last Will & Testament
            </h4>
            {client.willFlag !== undefined && (
              <div className="text-sm">
                <span className="text-orange-600 font-medium">Will Flag:</span>
                <span className={`ml-2 font-medium ${client.willFlag ? 'text-green-600' : 'text-gray-500'}`}>
                  {client.willFlag ? 'Set' : 'Not Set'}
                </span>
              </div>
            )}
            {client.willTopic && (
              <div className="text-sm">
                <span className="text-orange-600 font-medium">Will Topic:</span>
                <span className="ml-2 font-mono text-gray-900 break-all">{client.willTopic}</span>
              </div>
            )}
            {client.willMessage && (
              <div className="text-sm">
                <span className="text-orange-600 font-medium">Will Message:</span>
                <div className="mt-1 p-2 bg-white rounded border border-orange-200 font-mono text-xs text-gray-900 break-all max-h-24 overflow-y-auto">
                  {client.willMessage}
                </div>
              </div>
            )}
            <div className="grid grid-cols-2 gap-3 text-sm">
              {client.willQoS !== undefined && (
                <div>
                  <span className="text-orange-600 font-medium">Will QoS:</span>
                  <span className="ml-2 text-gray-900">{client.willQoS}</span>
                </div>
              )}
              {client.willRetain !== undefined && (
                <div>
                  <span className="text-orange-600 font-medium">Will Retain:</span>
                  <span className={`ml-2 font-medium ${client.willRetain ? 'text-green-600' : 'text-gray-500'}`}>
                    {client.willRetain ? 'Yes' : 'No'}
                  </span>
                </div>
              )}
            </div>
          </div>
        )}

        {/* Client Analytics */}
        {client.subscriptions.length > 0 && (
          <div className="bg-gray-50 rounded-lg p-4 space-y-3">
            <h4 className="text-xs font-bold text-gray-700 uppercase tracking-wide">Analytics</h4>
            <div className="grid grid-cols-3 gap-3">
              <div className="bg-white rounded p-2">
                <div className="text-xs text-gray-500">QoS 0</div>
                <div className="text-lg font-bold text-blue-600">
                  {client.subscriptions.filter(s => s.qos === 0).length}
                </div>
              </div>
              <div className="bg-white rounded p-2">
                <div className="text-xs text-gray-500">QoS 1</div>
                <div className="text-lg font-bold text-purple-600">
                  {client.subscriptions.filter(s => s.qos === 1).length}
                </div>
              </div>
              <div className="bg-white rounded p-2">
                <div className="text-xs text-gray-500">QoS 2</div>
                <div className="text-lg font-bold text-orange-600">
                  {client.subscriptions.filter(s => s.qos === 2).length}
                </div>
              </div>
            </div>
          </div>
        )}

        {/* Subscriptions */}
        <div className="bg-blue-50 rounded-lg p-4 border border-blue-200">
          <div className="flex items-center justify-between mb-3">
            <h4 className="text-xs font-bold text-blue-700 uppercase tracking-wide flex items-center gap-2">
              <Radio className="w-4 h-4" />
              Subscriptions ({client.subscriptions.length})
            </h4>
            <button
              onClick={() => setShowSubscribeForm(!showSubscribeForm)}
              className="text-xs text-blue-600 hover:text-blue-700 font-medium flex items-center gap-1"
            >
              <Plus className="w-3 h-3" />
              Add
            </button>
          </div>

          {showSubscribeForm && (
            <div className="bg-white rounded-lg p-3 space-y-2 mb-3 border border-blue-300">
              <input
                type="text"
                value={newTopic}
                onChange={(e) => setNewTopic(e.target.value)}
                placeholder="Topic path..."
                className="w-full px-3 py-2 border border-gray-300 rounded text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
              <select
                value={newQos}
                onChange={(e) => setNewQos(Number(e.target.value))}
                className="w-full px-3 py-2 border border-gray-300 rounded text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
              >
                <option value={0}>QoS: 0 - At most once</option>
                <option value={1}>QoS: 1 - At least once</option>
                <option value={2}>QoS: 2 - Exactly once</option>
              </select>
              <div className="flex gap-2">
                <button
                  onClick={() => setShowSubscribeForm(false)}
                  className="flex-1 px-3 py-1.5 border border-gray-300 rounded text-sm hover:bg-gray-50"
                >
                  Cancel
                </button>
                <button
                  onClick={handleSubscribe}
                  disabled={!newTopic.trim() || isLoading}
                  className="flex-1 px-3 py-1.5 bg-green-600 text-white rounded text-sm hover:bg-green-700 disabled:bg-gray-400"
                >
                  Subscribe
                </button>
              </div>
            </div>
          )}

          {client.subscriptions.length === 0 ? (
            <p className="text-sm text-gray-500 italic">No subscriptions</p>
          ) : (
            <div className="space-y-2">
              {client.subscriptions
                .sort((a, b) => a.topic.localeCompare(b.topic))
                .map((sub, index) => (
                  <div
                    key={index}
                    className="bg-white rounded-lg p-3 border border-blue-200 group hover:bg-blue-50 cursor-pointer transition-colors"
                    onClick={() => onSelectAndExpand?.({ type: 'topic', topicPath: sub.topic })}
                  >
                    <div className="flex items-start justify-between gap-2">
                      <div className="flex-1 min-w-0">
                        <div className="text-sm font-mono text-blue-600 break-all hover:text-blue-700">{sub.topic}</div>
                        <div className="text-xs text-gray-500 mt-1">QoS: {sub.qos}</div>
                      </div>
                      {onUnsubscribe && (
                        <button
                          onClick={(e) => {
                            e.stopPropagation();
                            onUnsubscribe(client.name, sub.topic);
                          }}
                          disabled={isLoading}
                          className="opacity-0 group-hover:opacity-100 p-1 hover:bg-red-100 rounded transition-all"
                        >
                          <Trash2 className="w-4 h-4 text-red-600" />
                        </button>
                      )}
                    </div>
                  </div>
                ))}
            </div>
          )}
        </div>
      </div>

      {/* Actions */}
      {onDisconnect && (
        <div className="p-4 border-t border-gray-200 flex-shrink-0 space-y-2">
          <button
            onClick={() => onDisconnect(client.name)}
            disabled={isLoading}
            className="w-full px-4 py-2 bg-red-600 text-white rounded-lg hover:bg-red-700 disabled:bg-gray-400 flex items-center justify-center gap-2"
          >
            {isLoading && <Loader2 className="w-4 h-4 animate-spin" />}
            Disconnect Client
          </button>

          {onClose && (
            <button
              onClick={onClose}
              className="w-full px-4 py-2 bg-gray-600 text-white rounded-lg hover:bg-gray-700 flex items-center justify-center gap-2"
            >
              <X className="w-4 h-4" />
              Back to Overview
            </button>
          )}
        </div>
      )}

      {!onDisconnect && onClose && (
        <div className="p-4 border-t border-gray-200 flex-shrink-0">
          <button
            onClick={onClose}
            className="w-full px-4 py-2 bg-gray-600 text-white rounded-lg hover:bg-gray-700 flex items-center justify-center gap-2"
          >
            <X className="w-4 h-4" />
            Back to Overview
          </button>
        </div>
      )}
    </div>
  );
}

function TopicInspector({
  topicPath,
  subscribers,
  retainedMessage,
  onClose,
  onClosePanel,
  onSelect,
  onSelectAndExpand,
  onUnsubscribe,
  isLoading,
  topicTree,
  retainedMessages
}: {
  topicPath: string;
  subscribers: Array<{ clientName: string; qos: number }>;
  retainedMessage?: RetainedNode;
  onClose?: () => void;
  onClosePanel?: () => void;
  onSelect: (content: InspectorContent) => void;
  onSelectAndExpand?: (content: InspectorContent) => void;
  onUnsubscribe?: (clientId: string, topic: string) => void;
  isLoading: boolean;
  topicTree: TopicNode[];
  retainedMessages: RetainedNode[];
}) {
  const [copied, setCopied] = useState(false);

  const copyPath = () => {
    navigator.clipboard.writeText(topicPath);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  // Calculate topic statistics
  const calculateTopicStats = () => {
    // Find the topic in the tree
    const findTopicInTree = (nodes: TopicNode[], path: string): TopicNode | null => {
      const parts = path.split('/');
      const findNode = (nodes: TopicNode[], index: number): TopicNode | null => {
        if (index >= parts.length) return null;
        const node = nodes.find(n => n.name === parts[index] && n.type === 'topic');
        if (!node) return null;
        if (index === parts.length - 1) return node;
        if (!node.children) return null;
        return findNode(node.children, index + 1);
      };
      return findNode(nodes, 0);
    };

    const topicNode = findTopicInTree(topicTree, topicPath);

    // Count subtopics recursively
    const countSubtopics = (node: TopicNode | null): number => {
      if (!node || !node.children) return 0;
      let count = 0;
      for (const child of node.children) {
        if (child.type === 'topic') {
          count++;
          count += countSubtopics(child);
        }
      }
      return count;
    };

    // Count retained messages in subtree
    const countRetainedInSubtree = (nodes: RetainedNode[], currentPath: string): number => {
      let count = 0;
      const parts = currentPath.split('/');

      const traverse = (nodes: RetainedNode[], pathIndex: number): void => {
        if (pathIndex >= parts.length) {
          // We're at or beyond the target path, count all messages in this subtree
          nodes.forEach(node => {
            if (node.message !== undefined) count++;
            if (node.children) {
              node.children.forEach(child => {
                const countInNode = (n: RetainedNode): void => {
                  if (n.message !== undefined) count++;
                  if (n.children) n.children.forEach(countInNode);
                };
                countInNode(child);
              });
            }
          });
          return;
        }

        const node = nodes.find(n => n.name === parts[pathIndex]);
        if (!node) return;

        if (pathIndex === parts.length - 1) {
          // We found the target node
          if (node.message !== undefined) count++;
          if (node.children) {
            node.children.forEach(child => {
              const countInNode = (n: RetainedNode): void => {
                if (n.message !== undefined) count++;
                if (n.children) n.children.forEach(countInNode);
              };
              countInNode(child);
            });
          }
        } else if (node.children) {
          traverse(node.children, pathIndex + 1);
        }
      };

      traverse(nodes, 0);
      return count;
    };

    const subtopicCount = countSubtopics(topicNode);
    const retainedCount = countRetainedInSubtree(retainedMessages, topicPath);
    const subscribedTopicCount = topicNode && topicNode.children ?
      topicNode.children.filter(c => c.type === 'topic').length : 0;

    return {
      directSubtopics: subscribedTopicCount,
      totalSubtopics: subtopicCount,
      retainedMessages: retainedCount,
      directSubscribers: subscribers.length
    };
  };

  const stats = calculateTopicStats();

  return (
    <div className="flex flex-col h-full bg-white border-l border-gray-200">
      {/* Header */}
      <div className="bg-white border-b border-gray-200 px-4 py-3 h-14 flex items-center justify-between flex-shrink-0">
        <div className="flex items-center gap-3">
          <Radio className="w-5 h-5 text-gray-700" />
          <h2 className="font-semibold text-gray-900">Inspect Topic</h2>
        </div>
        {onClosePanel && (
          <button
            onClick={onClosePanel}
            className="p-1.5 hover:bg-gray-100 rounded transition-colors"
            title="Close Inspector"
          >
            <X className="w-5 h-5 text-gray-500" />
          </button>
        )}
      </div>

      <div className="p-6 space-y-6 overflow-auto flex-1">
        {/* Topic path with colored icon */}
        <div>
          <div className="flex items-center gap-3">
            <Radio className="w-5 h-5 text-blue-600 flex-shrink-0" />
            <h3 className="text-sm font-semibold font-mono text-gray-900 break-all">{topicPath}</h3>
          </div>
          <button
            onClick={copyPath}
            className="text-sm text-blue-600 hover:text-blue-700 flex items-center gap-1 ml-8 mt-1"
          >
            <Copy className="w-3 h-3" />
            {copied ? 'Copied!' : 'Copy path'}
          </button>
        </div>

        {/* Retained message indicator */}
        {retainedMessage && (
          <div className="bg-orange-50 rounded-lg p-4 border border-orange-200">
            <h4 className="text-xs font-bold text-orange-700 uppercase tracking-wide flex items-center gap-2 mb-2">
              <Database className="w-4 h-4" />
              Retained Message
            </h4>
            <div className="text-xs text-gray-600 mb-2">
              QoS: {retainedMessage.qos ?? 'Unknown'}
              {retainedMessage.size && <span> • Size: {retainedMessage.size} bytes</span>}
            </div>
            {retainedMessage.message && (
              <div className="mt-2 bg-black rounded-lg p-3 overflow-hidden">
                <div className="text-xs font-mono text-green-400 line-clamp-2 break-all">
                  {retainedMessage.message}
                </div>
              </div>
            )}
            <div className="mt-3">
              <button
                onClick={() => onSelect({ type: 'retained', topicPath })}
                className="text-xs text-orange-700 hover:text-orange-800 font-medium hover:underline cursor-pointer"
              >
                View Message →
              </button>
            </div>
          </div>
        )}

        {/* Subscribers */}
        {subscribers.length > 0 && (
          <div className="bg-purple-50 rounded-lg p-4 border border-purple-200">
            <h4 className="text-xs font-bold text-purple-700 uppercase tracking-wide mb-3 flex items-center gap-2">
              <User className="w-4 h-4" />
              Subscribers ({subscribers.length})
            </h4>
            <div className="space-y-2">
              {subscribers
                .sort((a, b) => a.clientName.localeCompare(b.clientName))
                .map((sub, index) => (
                  <div
                    key={index}
                    className="w-full bg-white rounded-lg p-3 border border-purple-200 flex items-center justify-between hover:bg-purple-50 transition-colors group"
                  >
                    <button
                      className="flex items-center gap-2 flex-1 min-w-0 cursor-pointer text-left"
                      onClick={() => onSelect({ type: 'client', clientId: sub.clientName })}
                    >
                      <User className="w-4 h-4 text-purple-600 flex-shrink-0" />
                      <span className="text-sm text-gray-900 break-words">{sub.clientName}</span>
                    </button>
                    <div className="flex items-center gap-2">
                      <span className="text-xs font-mono text-orange-600 bg-orange-50 px-2 py-1 rounded">
                        QoS: {sub.qos}
                      </span>
                      {onUnsubscribe && (
                        <button
                          onClick={(e) => {
                            e.stopPropagation();
                            onUnsubscribe(sub.clientName, topicPath);
                          }}
                          disabled={isLoading}
                          className="opacity-0 group-hover:opacity-100 p-1 hover:bg-red-100 rounded transition-all"
                          title="Unsubscribe client"
                        >
                          <Trash2 className="w-4 h-4 text-red-600" />
                        </button>
                      )}
                    </div>
                  </div>
                ))}
            </div>
          </div>
        )}

        {/* Statistics */}
        <div className="bg-blue-50 rounded-lg p-4 border border-blue-200">
          <h4 className="text-xs font-bold text-blue-700 uppercase tracking-wide mb-3 flex items-center gap-2">
            <BarChart3 className="w-4 h-4" />
            Statistics
          </h4>
          <div className="grid grid-cols-2 gap-3">
            <div className="bg-white rounded-lg p-3 border border-blue-100">
              <div className="text-xs text-blue-600 font-medium mb-1">Direct Subtopics</div>
              <div className="text-2xl font-bold text-gray-900">{stats.directSubtopics}</div>
            </div>
            <div className="bg-white rounded-lg p-3 border border-blue-100">
              <div className="text-xs text-blue-600 font-medium mb-1">Total Subtopics</div>
              <div className="text-2xl font-bold text-gray-900">{stats.totalSubtopics}</div>
            </div>
            <div className="bg-white rounded-lg p-3 border border-blue-100">
              <div className="text-xs text-purple-600 font-medium mb-1">Subscribers</div>
              <div className="text-2xl font-bold text-gray-900">{stats.directSubscribers}</div>
            </div>
            <div className="bg-white rounded-lg p-3 border border-blue-100">
              <div className="text-xs text-orange-600 font-medium mb-1">Retained Messages</div>
              <div className="text-2xl font-bold text-gray-900">{stats.retainedMessages}</div>
            </div>
          </div>
        </div>
      </div>

      {/* Close button */}
      {onClose && (
        <div className="p-4 border-t border-gray-200 flex-shrink-0">
          <button
            onClick={onClose}
            className="w-full px-4 py-2 bg-gray-600 text-white rounded-lg hover:bg-gray-700 flex items-center justify-center gap-2"
          >
            <X className="w-4 h-4" />
            Back to Overview
          </button>
        </div>
      )}
    </div>
  );
}

function RetainedInspector({
  topicPath,
  message,
  qos,
  size,
  updatedAt,
  onRelease,
  isLoading,
  onClose,
  onClosePanel,
  retainedMessages,
  topicTree,
  clients,
  onSelect,
  onSelectAndExpand
}: {
  topicPath: string;
  message: string | null;
  qos: number;
  size?: number;
  updatedAt?: string;
  onRelease?: (topic: string) => void;
  isLoading: boolean;
  onClose?: () => void;
  onClosePanel?: () => void;
  retainedMessages: RetainedNode[];
  topicTree: TopicNode[];
  clients: ClientNode[];
  onSelect: (content: InspectorContent) => void;
  onSelectAndExpand?: (content: InspectorContent) => void;
}) {
  const [copied, setCopied] = useState(false);
  const hasMessage = message !== null;

  const copyContent = () => {
    if (message) {
      navigator.clipboard.writeText(message);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    }
  };

  // Calculate retained message statistics
  const calculateRetainedStats = () => {
    // Get actual subscribers for this topic path
    const topicSubscribers = clients.flatMap(client =>
      client.subscriptions
        .filter(sub => sub.topic === topicPath)
        .map(sub => ({ clientName: client.name, qos: sub.qos }))
    );

    // Count retained messages in subtree
    const countRetainedInSubtree = (nodes: RetainedNode[], currentPath: string) => {
      let total = 0;
      let withMessages = 0;
      const parts = currentPath.split('/');

      const traverse = (nodes: RetainedNode[], pathIndex: number): void => {
        if (pathIndex >= parts.length) {
          nodes.forEach(node => {
            total++;
            if (node.message !== undefined) withMessages++;
            if (node.children) {
              const countInNode = (n: RetainedNode): void => {
                total++;
                if (n.message !== undefined) withMessages++;
                n.children?.forEach(countInNode);
              };
              node.children.forEach(countInNode);
            }
          });
          return;
        }

        const node = nodes.find(n => n.name === parts[pathIndex]);
        if (!node) return;

        if (pathIndex === parts.length - 1) {
          node.children?.forEach(child => {
            const countInNode = (n: RetainedNode): void => {
              total++;
              if (n.message !== undefined) withMessages++;
              n.children?.forEach(countInNode);
            };
            countInNode(child);
          });
        } else if (node.children) {
          traverse(node.children, pathIndex + 1);
        }
      };

      traverse(nodes, 0);
      return { total, withMessages };
    };

    // Count direct subtopics
    const countDirectSubtopics = (): number => {
      const parts = topicPath.split('/');
      let nodes = retainedMessages;

      for (const part of parts) {
        const node = nodes.find(n => n.name === part);
        if (!node) return 0;
        nodes = node.children || [];
      }

      return nodes.length;
    };

    const subtreeStats = countRetainedInSubtree(retainedMessages, topicPath);
    const directSubtopics = countDirectSubtopics();

    return {
      subscribers: topicSubscribers,
      directSubtopics,
      subtopicCount: subtreeStats.total,
      retainedSubtopicCount: subtreeStats.withMessages
    };
  };

  const stats = calculateRetainedStats();

  // Get message stats if available
  const msgStats = hasMessage && message ? getMessageStats(message, size) : null;

  return (
    <div className="flex flex-col h-full bg-white border-l border-gray-200">
      {/* Header */}
      <div className="bg-white border-b border-gray-200 px-4 py-3 h-14 flex items-center justify-between flex-shrink-0">
        <div className="flex items-center gap-3">
          <Database className="w-5 h-5 text-gray-700" />
          <h2 className="font-semibold text-gray-900">Inspect Retained Message</h2>
        </div>
        {onClosePanel && (
          <button
            onClick={onClosePanel}
            className="p-1.5 hover:bg-gray-100 rounded transition-colors"
            title="Close Inspector"
          >
            <X className="w-5 h-5 text-gray-500" />
          </button>
        )}
      </div>

      <div className="p-6 space-y-6 overflow-auto flex-1">
        {/* Topic path with colored icon */}
        <div>
          <div className="flex items-center gap-3">
            <Database className="w-5 h-5 text-orange-600 flex-shrink-0" />
            <h3 className="text-sm font-semibold font-mono text-gray-900 break-all">{topicPath}</h3>
          </div>
        </div>

        {/* Message content */}
        {hasMessage && (
          <div className="bg-gray-50 rounded-lg p-4 border border-gray-200">
            <div className="flex items-center justify-between mb-3">
              <h4 className="text-xs font-bold text-gray-700 uppercase tracking-wide">Message Content</h4>
              <button
                onClick={copyContent}
                className="text-xs text-blue-600 hover:text-blue-700 flex items-center gap-1"
              >
                <Copy className="w-3 h-3" />
                {copied ? 'Copied!' : 'Copy'}
              </button>
            </div>
            <div className="bg-gray-900 rounded-lg p-4 overflow-auto max-h-[300px]">
              <pre className="text-xs font-mono text-green-400 whitespace-pre-wrap break-all">
                {formatMessage(message || '')}
              </pre>
            </div>
          </div>
        )}

        {/* Message Details (only for leaf topics with messages) */}
        {hasMessage && msgStats && (
          <div className="bg-orange-50 rounded-lg p-4 border border-orange-200">
            <h4 className="text-xs font-bold text-orange-700 uppercase tracking-wide mb-3 flex items-center gap-2">
              <Database className="w-4 h-4" />
              Message Details
            </h4>
            <div className="grid grid-cols-2 gap-3">
              <div className="bg-white rounded-lg p-3 border border-orange-100">
                <div className="text-xs text-orange-600 font-medium mb-1">Size</div>
                <div className="text-2xl font-bold text-gray-900">
                  {formatBytes(msgStats.messageSize)}
                </div>
              </div>
              <div className="bg-white rounded-lg p-3 border border-orange-100">
                <div className="text-xs text-orange-600 font-medium mb-1">QoS Level</div>
                <div className="text-2xl font-bold text-gray-900">{qos}</div>
              </div>
              <div className="bg-white rounded-lg p-3 border border-orange-100">
                <div className="text-xs text-blue-600 font-medium mb-1">Format</div>
                <div className="text-lg font-bold text-gray-900">{msgStats.format}</div>
              </div>
              <div className="bg-white rounded-lg p-3 border border-orange-100">
                <div className="text-xs text-gray-600 font-medium mb-1">Lines</div>
                <div className="text-2xl font-bold text-gray-900">{msgStats.lineCount}</div>
              </div>
            </div>
          </div>
        )}

        {/* Metadata (only for leaf topics with messages) */}
        {hasMessage && updatedAt && (
          <div className="bg-gray-50 rounded-lg p-4 border border-gray-200">
            <h4 className="text-xs font-bold text-gray-700 uppercase tracking-wide mb-3 flex items-center gap-2">
              <Clock className="w-4 h-4" />
              Metadata
            </h4>
            <div className="text-sm">
              <span className="text-gray-600 font-medium">Last Updated:</span>
              <span className="ml-2 font-mono text-gray-900">{new Date(updatedAt).toLocaleString()}</span>
            </div>
          </div>
        )}

        {/* Statistics */}
        <div className="bg-blue-50 rounded-lg p-4 border border-blue-200">
          <h4 className="text-xs font-bold text-blue-700 uppercase tracking-wide mb-3 flex items-center gap-2">
            <BarChart3 className="w-4 h-4" />
            Statistics
          </h4>
          <div className="grid grid-cols-2 gap-3">
            <div className="bg-white rounded-lg p-3 border border-blue-100">
              <div className="text-xs text-blue-600 font-medium mb-1">Direct Subtopics</div>
              <div className="text-2xl font-bold text-gray-900">{stats.directSubtopics}</div>
            </div>
            <div className="bg-white rounded-lg p-3 border border-blue-100">
              <div className="text-xs text-blue-600 font-medium mb-1">Total Subtopics</div>
              <div className="text-2xl font-bold text-gray-900">{stats.subtopicCount}</div>
            </div>
            <div className="bg-white rounded-lg p-3 border border-blue-100">
              <div className="text-xs text-purple-600 font-medium mb-1">Subscribers</div>
              <div className="text-2xl font-bold text-gray-900">{stats.subscribers.length}</div>
            </div>
            <div className="bg-white rounded-lg p-3 border border-blue-100">
              <div className="text-xs text-orange-600 font-medium mb-1">Retained Messages</div>
              <div className="text-2xl font-bold text-gray-900">{stats.retainedSubtopicCount}</div>
            </div>
          </div>
        </div>

        {/* Subscribers Section */}
        {stats.subscribers.length > 0 && (
          <div className="bg-purple-50 rounded-lg p-4 border border-purple-200">
            <h4 className="text-xs font-bold text-purple-700 uppercase tracking-wide mb-3 flex items-center gap-2">
              <User className="w-4 h-4" />
              Subscribers ({stats.subscribers.length})
            </h4>
            <div className="space-y-2">
              {stats.subscribers
                .sort((a, b) => a.clientName.localeCompare(b.clientName))
                .map((sub, index) => (
                  <div
                    key={index}
                    className="w-full bg-white rounded-lg p-3 border border-purple-200 flex items-center justify-between hover:bg-purple-50 transition-colors group cursor-pointer"
                    onClick={() => onSelect({ type: 'client', clientId: sub.clientName })}
                  >
                    <div className="flex items-center gap-2 flex-1 min-w-0 text-left">
                      <User className="w-4 h-4 text-purple-600 flex-shrink-0" />
                      <span className="text-sm text-gray-900 break-words">{sub.clientName}</span>
                    </div>
                    <span className="text-xs font-mono text-orange-600 bg-orange-50 px-2 py-1 rounded">
                      QoS: {sub.qos}
                    </span>
                  </div>
                ))}
            </div>
          </div>
        )}
      </div>

      {/* Actions */}
      {onRelease && hasMessage && (
        <div className="p-4 border-t border-gray-200 flex-shrink-0 space-y-2">
          <button
            onClick={() => onRelease(topicPath)}
            disabled={isLoading}
            className="w-full px-4 py-2 bg-red-600 text-white rounded-lg hover:bg-red-700 disabled:bg-gray-400 flex items-center justify-center gap-2"
          >
            {isLoading && <Loader2 className="w-4 h-4 animate-spin" />}
            Release Message
          </button>

          {onClose && (
            <button
              onClick={onClose}
              className="w-full px-4 py-2 bg-gray-600 text-white rounded-lg hover:bg-gray-700 flex items-center justify-center gap-2"
            >
              <X className="w-4 h-4" />
              Back to Overview
            </button>
          )}
        </div>
      )}

      {(!onRelease || !hasMessage) && onClose && (
        <div className="p-4 border-t border-gray-200 flex-shrink-0">
          <button
            onClick={onClose}
            className="w-full px-4 py-2 bg-gray-600 text-white rounded-lg hover:bg-gray-700 flex items-center justify-center gap-2"
          >
            <X className="w-4 h-4" />
            Back to Overview
          </button>
        </div>
      )}
    </div>
  );
}

function NotFoundPanel({ type, onClose, onClosePanel }: { type: string; onClose?: () => void; onClosePanel?: () => void }) {
  return (
    <div className="flex flex-col h-full bg-white border-l border-gray-200">
      <div className="bg-white border-b border-gray-200 px-4 py-3 h-14 flex items-center justify-between flex-shrink-0">
        <h2 className="font-semibold text-gray-900">{type} Not Found</h2>
        {onClosePanel && (
          <button
            onClick={onClosePanel}
            className="p-1.5 hover:bg-gray-100 rounded transition-colors"
            title="Close Inspector"
          >
            <X className="w-5 h-5 text-gray-500" />
          </button>
        )}
      </div>

      <div className="flex-1 flex items-center justify-center p-6">
        <div className="text-center">
          <div className="w-16 h-16 bg-gray-100 rounded-full flex items-center justify-center mx-auto mb-4">
            <Activity className="w-8 h-8 text-gray-400" />
          </div>
          <h3 className="font-bold text-gray-900 mb-2">{type} Not Found</h3>
          <p className="text-sm text-gray-500">The {type.toLowerCase()} you're looking for doesn't exist anymore.</p>
        </div>
      </div>

      {/* Close button */}
      {onClose && (
        <div className="p-4 border-t border-gray-200 flex-shrink-0">
          <button
            onClick={onClose}
            className="w-full px-4 py-2 bg-gray-600 text-white rounded-lg hover:bg-gray-700 flex items-center justify-center gap-2"
          >
            <X className="w-4 h-4" />
            Back to Overview
          </button>
        </div>
      )}
    </div>
  );
}

// Helper functions
function getTopicSubscribers(topicPath: string, tree: TopicNode[]): Array<{ clientName: string; qos: number }> {
  const parts = topicPath.split('/');

  const findTopic = (nodes: TopicNode[], index: number): TopicNode | null => {
    if (index >= parts.length) return null;

    const node = nodes.find(n => n.name === parts[index] && n.type === 'topic');
    if (!node) return null;

    if (index === parts.length - 1) return node;
    if (!node.children) return null;

    return findTopic(node.children, index + 1);
  };

  const topicNode = findTopic(tree, 0);
  if (!topicNode || !topicNode.children) return [];

  return topicNode.children
    .filter(c => c.type === 'client')
    .map(c => ({ clientName: c.name, qos: c.qos || 0 }));
}

function getRetainedMessage(topicPath: string, tree: RetainedNode[]): RetainedNode | null {
  const parts = topicPath.split('/');

  const findMessage = (nodes: RetainedNode[], index: number): RetainedNode | null => {
    if (index >= parts.length) return null;

    const node = nodes.find(n => n.name === parts[index]);
    if (!node) return null;

    if (index === parts.length - 1) {
      return node.message !== undefined ? node : null;
    }

    if (!node.children) return null;
    return findMessage(node.children, index + 1);
  };

  return findMessage(tree, 0);
}