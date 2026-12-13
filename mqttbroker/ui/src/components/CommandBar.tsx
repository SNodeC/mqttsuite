import React, { useState } from 'react';
import { Search, Activity, Users, Radio, Hash, Database } from 'lucide-react';
import { formatUptime } from '../utils/formatters';

interface CommandBarProps {
  connectionStatus: 'connecting' | 'connected' | 'disconnected';
  clientCount: number;
  topicCount: number;
  subscriptionCount: number;
  retainedCount: number;
  uptime?: number;
  onSearchChange: (query: string) => void;
  searchInputRef?: React.RefObject<HTMLInputElement>;
  title?: string;
  version?: string;
}

export function CommandBar({
  connectionStatus,
  clientCount,
  topicCount,
  subscriptionCount,
  retainedCount,
  uptime = 0,
  onSearchChange,
  searchInputRef,
  title = 'MQTT Dashboard',
  version
}: CommandBarProps) {
  const [searchQuery, setSearchQuery] = useState('');

  const statusConfig = {
    connected: { color: 'bg-green-500', text: 'Connected', pulse: '' },
    connecting: { color: 'bg-yellow-500', text: 'Connecting...', pulse: 'animate-pulse' },
    disconnected: { color: 'bg-red-500', text: 'Disconnected', pulse: '' }
  };

  const status = statusConfig[connectionStatus];

  const handleSearch = (value: string) => {
    setSearchQuery(value);
    onSearchChange(value);
  };

  return (
    <div className="bg-gradient-to-r from-slate-800 to-slate-900 text-white shadow-lg flex-shrink-0">
      <div className="px-6 py-4">
        {/* Top row */}
        <div className="flex items-center justify-between gap-6">
          {/* Left: Title and search */}
          <div className="flex items-center gap-4 flex-1 min-w-0">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 bg-blue-600 rounded-lg flex items-center justify-center">
                <Activity className="w-6 h-6" />
              </div>
              <div>
                <h1 className="text-xl font-bold">{title}</h1>
                <div className="flex items-center justify-between gap-2">
                  <p className="text-xs text-slate-400">Real-time monitoring</p>
                  {version && (
                    <div className="px-2 py-0.5 bg-slate-700/50 border border-slate-600 rounded text-xs text-slate-300 font-medium">
                      {version}
                    </div>
                  )}
                </div>
              </div>
            </div>

            {/* Search */}
            <div className="flex-1 max-w-md">
              <div className="relative flex items-center gap-2">
                <div className="relative flex-1">
                  <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" />
                  <input
                    ref={searchInputRef}
                    type="text"
                    placeholder="Search anything... (Cmd+K)"
                    value={searchQuery}
                    onChange={(e) => handleSearch(e.target.value)}
                    className="w-full pl-10 pr-4 py-2 bg-slate-700/50 border border-slate-600 rounded-lg text-sm text-white placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                  />
                </div>
              </div>
            </div>
          </div>

          {/* Right: Connection status */}
          <div className="flex items-center gap-2 bg-slate-700/50 px-3 py-2 rounded-lg border border-slate-600">
            <div className={`w-2 h-2 rounded-full ${status.color} ${status.pulse}`} />
            <span className="text-sm font-medium">{status.text}</span>
            {connectionStatus === 'connected' && uptime > 0 && (
              <span className="text-xs text-slate-400 ml-1">• {formatUptime(uptime)}</span>
            )}
          </div>
        </div>

        {/* Stats row */}
        <div className="mt-4 pt-4 border-t border-slate-700">
          <div className="flex items-center gap-6 text-sm flex-wrap">
            <StatBadge
              icon={<Users className="w-3.5 h-3.5" />}
              label="Clients"
              value={clientCount}
              color="text-purple-400"
            />
            <StatBadge
              icon={<Radio className="w-3.5 h-3.5" />}
              label="Topics"
              value={topicCount}
              color="text-blue-400"
            />
            <StatBadge
              icon={<Hash className="w-3.5 h-3.5" />}
              label="Subscriptions"
              value={subscriptionCount}
              color="text-green-400"
            />
            <StatBadge
              icon={<Database className="w-3.5 h-3.5" />}
              label="Retained"
              value={retainedCount}
              color="text-orange-400"
            />
          </div>
        </div>
      </div>
    </div>
  );
}

function StatBadge({
  icon,
  label,
  value,
  color
}: {
  icon: React.ReactNode;
  label: string;
  value: number | string;
  color: string;
}) {
  return (
    <div className="flex items-center gap-2">
      <div className={color}>{icon}</div>
      <div className="flex items-baseline gap-1">
        <span className="text-xs text-slate-400">{label}:</span>
        <span className="font-semibold">{value}</span>
      </div>
    </div>
  );
}