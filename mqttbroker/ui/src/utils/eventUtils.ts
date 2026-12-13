import { ActivityEvent, InspectorContent } from '../types';
import { UserPlus, UserMinus, Radio, Database, MessageSquare } from 'lucide-react';

/**
 * Event utility functions for ActivityFeed
 */

export interface EventTypeConfig {
  value: string;
  label: string;
  color: string;
  icon?: any;
}

export const EVENT_TYPE_CONFIG: Record<string, EventTypeConfig> = {
  'all': { value: 'all', label: 'All Events', color: 'gray' },
  'client-connected': { value: 'client-connected', label: 'Connections', color: 'green', icon: UserPlus },
  'client-disconnected': { value: 'client-disconnected', label: 'Disconnections', color: 'red', icon: UserMinus },
  'client-subscribed': { value: 'client-subscribed', label: 'Subscriptions', color: 'blue', icon: Radio },
  'client-unsubscribed': { value: 'client-unsubscribed', label: 'Unsubscriptions', color: 'orange', icon: Radio },
  'retained-message-set': { value: 'retained-message-set', label: 'Retained Set', color: 'purple', icon: Database },
  'retained-message-deleted': { value: 'retained-message-deleted', label: 'Retained Deleted', color: 'pink', icon: Database },
  'log-message': { value: 'log-message', label: 'Logs', color: 'slate', icon: MessageSquare }
};

export const EVENT_TYPES = Object.values(EVENT_TYPE_CONFIG);

/**
 * Get color classes for an event type
 */
export function getEventColors(type: string) {
  const config = EVENT_TYPE_CONFIG[type] || EVENT_TYPE_CONFIG['all'];
  const colorMap: Record<string, { bg: string; text: string; border: string }> = {
    green: { bg: 'bg-green-50', text: 'text-green-700', border: 'border-green-200' },
    red: { bg: 'bg-red-50', text: 'text-red-700', border: 'border-red-200' },
    blue: { bg: 'bg-blue-50', text: 'text-blue-700', border: 'border-blue-200' },
    orange: { bg: 'bg-orange-50', text: 'text-orange-700', border: 'border-orange-200' },
    purple: { bg: 'bg-purple-50', text: 'text-purple-700', border: 'border-purple-200' },
    pink: { bg: 'bg-pink-50', text: 'text-pink-700', border: 'border-pink-200' },
    slate: { bg: 'bg-slate-50', text: 'text-slate-700', border: 'border-slate-200' },
    gray: { bg: 'bg-gray-50', text: 'text-gray-700', border: 'border-gray-200' }
  };
  return colorMap[config.color] || colorMap.gray;
}

/**
 * Get event title based on event type
 */
export function getEventTitle(event: ActivityEvent): string {
  switch (event.type) {
    case 'client-connected':
      return 'Client Connected';
    case 'client-disconnected':
      return 'Client Disconnected';
    case 'client-subscribed':
      return 'Subscription Added';
    case 'client-unsubscribed':
      return 'Subscription Removed';
    case 'retained-message-set':
      return 'Retained Message Set';
    case 'retained-message-deleted':
      return 'Retained Message Deleted';
    case 'log-message':
      return 'Log Message';
    default:
      return 'Unknown Event';
  }
}

/**
 * Get inspector content from event
 */
export function getContentFromEvent(event: ActivityEvent): InspectorContent | null {
  switch (event.type) {
    case 'client-connected':
    case 'client-disconnected':
    case 'client-subscribed':
    case 'client-unsubscribed':
      return { type: 'client', clientId: event.clientId };
    case 'retained-message-set':
    case 'retained-message-deleted':
      return { type: 'retained', topicPath: event.topic };
    default:
      return null;
  }
}

/**
 * Count events by type
 */
export function getEventCounts(events: ActivityEvent[]): Record<string, number> {
  return EVENT_TYPES.reduce((acc, type) => {
    acc[type.value] = type.value === 'all'
      ? events.length
      : events.filter(e => e.type === type.value).length;
    return acc;
  }, {} as Record<string, number>);
}

/**
 * Filter events by type
 */
export function filterEvents(events: ActivityEvent[], selectedFilters: Set<string>): ActivityEvent[] {
  if (selectedFilters.has('all')) {
    return events;
  }
  return events.filter(e => selectedFilters.has(e.type));
}
