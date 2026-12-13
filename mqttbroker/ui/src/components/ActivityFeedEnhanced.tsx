import React, { useState } from 'react';
import { Pause, Play, Trash2, Download, Activity } from 'lucide-react';
import { ActivityEvent, InspectorContent } from '../types';
import { formatRelativeTime } from '../utils/formatters';
import { exportActivityLog } from '../utils/export';
import { EVENT_TYPES, getEventCounts } from '../utils/eventUtils';
import { getEventCardConfig } from '../utils/eventCardConfig';
import { getFilterPillClasses, getFilterBadgeClasses } from '../utils/filterPillStyles';
import { ScrollableActivityFeed } from './ScrollableActivityFeed';

interface ActivityFeedProps {
  events: ActivityEvent[];
  onClearEvents: () => void;
  onSelectFromEvent: (content: InspectorContent) => void;
  onOpenInspectorFromEvent: (content: InspectorContent) => void;
  filterType: string;
}

export function ActivityFeed({ events, onClearEvents, onSelectFromEvent, onOpenInspectorFromEvent, filterType }: ActivityFeedProps) {
  const [isPaused, setIsPaused] = useState(false);
  const [selectedFilters, setSelectedFilters] = useState<Set<string>>(new Set(['all']));

  const toggleFilter = (filter: string) => {
    if (filter === 'all') {
      setSelectedFilters(new Set(['all']));
    } else {
      const newFilters = new Set(selectedFilters);
      newFilters.delete('all');
      if (newFilters.has(filter)) {
        newFilters.delete(filter);
      } else {
        newFilters.add(filter);
      }
      if (newFilters.size === 0) {
        setSelectedFilters(new Set(['all']));
      } else {
        setSelectedFilters(newFilters);
      }
    }
  };

  const filteredEvents = selectedFilters.has('all')
    ? events
    : events.filter(e => selectedFilters.has(e.type));

  // Get event type counts
  const eventCounts = getEventCounts(events);

  const handleExport = () => {
    exportActivityLog(filteredEvents, 'json');
  };

  const emptyState = (
    <div className="text-center py-20">
      <Activity className="w-16 h-16 text-gray-300 mx-auto mb-4" />
      <p className="text-gray-500">No activity yet</p>
      <p className="text-sm text-gray-400 mt-1">
        {events.length > 0 ? 'Try adjusting your filters' : 'Events will appear here in real-time'}
      </p>
    </div>
  );

  return (
    <div className="flex flex-col h-full bg-gray-50">
      {/* Header */}
      <div className="bg-white border-b border-gray-200 px-4 py-3 flex-shrink-0">
        <div className="flex items-center gap-3 mb-3">
          <Activity className="w-5 h-5 text-gray-700" />
          <h2 className="font-semibold text-gray-900">Live Activity Feed</h2>
          <span className="text-xs text-gray-500">
            {filteredEvents.length} {filteredEvents.length === 1 ? 'event' : 'events'}
          </span>
        </div>

        {/* Filter Pills */}
        <div className="flex items-center gap-2 flex-wrap mb-3">
          {EVENT_TYPES.map(type => {
            const count = eventCounts[type.value] || 0;
            const isActive = selectedFilters.has(type.value);

            return (
              <button
                key={type.value}
                onClick={() => toggleFilter(type.value)}
                disabled={count === 0}
                className={`flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-medium transition-all ${getFilterPillClasses(isActive, type.color, count)}`}
              >
                <span>{type.label}</span>
                {count > 0 && (
                  <span className={`${getFilterBadgeClasses(isActive, type.color)} px-1.5 py-0.5 rounded-full text-xs`}>
                    {count}
                  </span>
                )}
              </button>
            );
          })}
        </div>

        {/* Actions */}
        <div className="flex items-center gap-2">
          <button
            onClick={() => setIsPaused(!isPaused)}
            className={`px-3 py-1.5 rounded-lg text-sm font-medium transition-colors flex items-center gap-1.5 ${
              isPaused
                ? 'bg-green-100 text-green-700 hover:bg-green-200'
                : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
            }`}
            title={isPaused ? 'Resume live updates' : 'Pause live updates'}
            aria-label={isPaused ? 'Resume live updates' : 'Pause live updates'}
            aria-pressed={isPaused}
          >
            {isPaused ? (
              <>
                <Play className="w-3.5 h-3.5" />
                Resume
              </>
            ) : (
              <>
                <Pause className="w-3.5 h-3.5" />
                Pause
              </>
            )}
          </button>
          <button
            onClick={handleExport}
            disabled={filteredEvents.length === 0}
            className="px-3 py-1.5 bg-blue-100 text-blue-700 rounded-lg text-sm font-medium hover:bg-blue-200 transition-colors flex items-center gap-1.5 disabled:opacity-50 disabled:cursor-not-allowed"
            title="Export filtered events as JSON"
            aria-label="Export filtered events as JSON"
          >
            <Download className="w-3.5 h-3.5" />
            Export
          </button>
          <button
            onClick={onClearEvents}
            className="px-3 py-1.5 bg-gray-100 text-gray-700 rounded-lg text-sm font-medium hover:bg-gray-200 transition-colors flex items-center gap-1.5"
            title="Clear all events (Cmd+Shift+C)"
            aria-label="Clear all events"
          >
            <Trash2 className="w-3.5 h-3.5" />
            Clear
          </button>
        </div>
      </div>

      {/* Feed - Using ScrollableActivityFeed for robust auto-scroll */}
      <div className="flex-1 min-h-0">
        <ScrollableActivityFeed
          itemCount={filteredEvents.length}
          isPaused={isPaused}
          events={filteredEvents}
        >
          {filteredEvents.length === 0 ? (
            <div className="py-20">
              {emptyState}
            </div>
          ) : (
            <div className="px-4 pt-4 pb-3 flex flex-col gap-3">
              {filteredEvents.map((event) => (
                <EventCard
                  key={event.id}
                  event={event}
                  timeLabel={formatRelativeTime(event.timestamp)}
                  onSelect={onSelectFromEvent}
                  onOpenInspector={onOpenInspectorFromEvent}
                />
              ))}
            </div>
          )}
        </ScrollableActivityFeed>
      </div>
    </div>
  );
};

const EventCard = React.memo(({
  event,
  timeLabel,
  onSelect,
  onOpenInspector
}: {
  event: ActivityEvent;
  timeLabel: string;
  onSelect: (content: InspectorContent) => void;
  onOpenInspector: (content: InspectorContent) => void;
}) => {
  const config = getEventCardConfig(event.type);

  return (
    <div className={`${config.color} border rounded-lg p-4 transition-all hover:shadow-md max-w-full overflow-hidden`}>
      {/* Header */}
      <div className="flex items-start justify-between mb-3 gap-2">
        <div className="flex items-center gap-2 min-w-0 flex-1">
          {config.icon}
          <span className={`text-xs font-bold ${config.titleColor} uppercase tracking-wide`}>
            {config.title}
          </span>
        </div>
        <span className="text-xs text-gray-500">{timeLabel}</span>
      </div>

      {/* Content */}
      <div className="space-y-2">
        {event.type === 'client-connected' && (
          <div>
            <div className="text-sm font-semibold text-gray-900 font-mono break-all">{event.clientId}</div>
            <div className="flex items-center gap-3 mt-1 text-xs text-gray-600 flex-wrap">
              {event.ipAddress && <span className="break-all">IP: {event.ipAddress}</span>}
              {event.protocol && <span>• {event.protocol}</span>}
            </div>
            <div className="mt-3">
              <button
                onClick={() => onOpenInspector({ type: 'client', clientId: event.clientId })}
                className="text-xs text-green-700 hover:text-green-800 font-medium hover:underline cursor-pointer"
              >
                View Client →
              </button>
            </div>
          </div>
        )}

        {event.type === 'client-disconnected' && (
          <div>
            <div className="text-sm font-semibold text-gray-900 font-mono break-all">{event.clientId}</div>
          </div>
        )}

        {event.type === 'client-subscribed' && (
          <div>
            <div className="text-sm text-gray-900 break-all">
              <span className="font-mono font-semibold">{event.clientId}</span>
              <span className="text-gray-600"> → </span>
              <span className="font-mono">{event.topic}</span>
            </div>
            <div className="text-xs text-gray-600 mt-1">QoS: {event.qos}</div>
            <div className="mt-3 flex gap-2">
              <button
                onClick={() => onOpenInspector({ type: 'client', clientId: event.clientId })}
                className="text-xs text-blue-700 hover:text-blue-800 font-medium hover:underline cursor-pointer"
              >
                View Client →
              </button>
              <button
                onClick={() => onOpenInspector({ type: 'topic', topicPath: event.topic })}
                className="text-xs text-blue-700 hover:text-blue-800 font-medium hover:underline cursor-pointer"
              >
                View Topic →
              </button>
            </div>
          </div>
        )}

        {event.type === 'client-unsubscribed' && (
          <div>
            <div className="text-sm text-gray-900 break-all">
              <span className="font-mono font-semibold">{event.clientId}</span>
              <span className="text-gray-600"> × </span>
              <span className="font-mono">{event.topic}</span>
            </div>
          </div>
        )}

        {event.type === 'retained-message-set' && (
          <div>
            <div className="text-sm font-mono text-gray-900 break-all">{event.topic}</div>
            <div className="text-xs text-gray-600 mt-1">
              QoS: {event.qos}
              {event.size && <span> • Size: {event.size} bytes</span>}
            </div>
            {event.message && (
              <div className="mt-2 bg-black rounded-lg p-3 overflow-hidden">
                <div className="text-xs font-mono text-green-400 line-clamp-2 break-all">
                  {event.message}
                </div>
              </div>
            )}
            <div className="mt-3">
              <button
                onClick={() => onOpenInspector({ type: 'retained', topicPath: event.topic })}
                className="text-xs text-purple-700 hover:text-purple-800 font-medium hover:underline cursor-pointer"
              >
                View Message →
              </button>
            </div>
          </div>
        )}

        {event.type === 'retained-message-deleted' && (
          <div>
            <div className="text-sm font-mono text-gray-900 break-all">{event.topic}</div>
          </div>
        )}

        {event.type === 'log-message' && (
          <div>
            {event.level && (
              <div className="mb-2">
                <span className={`inline-block text-xs font-bold px-2 py-0.5 rounded ${
                  event.level === 'ERROR' ? 'bg-red-200 text-red-800' :
                  event.level === 'WARN' ? 'bg-yellow-200 text-yellow-800' :
                  'bg-gray-200 text-gray-800'
                }`}>
                  {event.level}
                </span>
              </div>
            )}
            <div className="text-sm text-gray-900 break-words">{event.message}</div>
          </div>
        )}
      </div>
    </div>
  );
});