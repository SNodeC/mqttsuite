import { ActivityEvent, ClientNode, TopicNode, RetainedNode } from '../types';

export function exportActivityLog(events: ActivityEvent[], format: 'json' | 'csv' = 'json') {
  const timestamp = new Date().toISOString().replace(/:/g, '-').split('.')[0];
  const filename = `mqtt-activity-${timestamp}.${format}`;

  if (format === 'json') {
    const data = JSON.stringify(events, null, 2);
    downloadFile(data, filename, 'application/json');
  } else if (format === 'csv') {
    const csv = convertToCSV(events);
    downloadFile(csv, filename, 'text/csv');
  }
}

export function exportSystemSnapshot(data: {
  clients: ClientNode[];
  topics: TopicNode[];
  retained: RetainedNode[];
  timestamp: string;
}) {
  const timestamp = new Date().toISOString().replace(/:/g, '-').split('.')[0];
  const filename = `mqtt-snapshot-${timestamp}.json`;
  const json = JSON.stringify(data, null, 2);
  downloadFile(json, filename, 'application/json');
}

function convertToCSV(events: ActivityEvent[]): string {
  const headers = ['Timestamp', 'Type', 'Details'];
  const rows = events.map(event => {
    const details = getEventDetails(event);
    return [
      event.timestamp,
      event.type,
      details
    ].map(escapeCSV).join(',');
  });

  return [headers.join(','), ...rows].join('\n');
}

function getEventDetails(event: ActivityEvent): string {
  switch (event.type) {
    case 'client-connected':
      return `Client: ${event.clientId}${event.ipAddress ? `, IP: ${event.ipAddress}` : ''}${event.protocol ? `, Protocol: ${event.protocol}` : ''}`;
    case 'client-disconnected':
      return `Client: ${event.clientId}`;
    case 'client-subscribed':
      return `Client: ${event.clientId}, Topic: ${event.topic}, QoS: ${event.qos}`;
    case 'client-unsubscribed':
      return `Client: ${event.clientId}, Topic: ${event.topic}`;
    case 'retained-message-set':
      return `Topic: ${event.topic}, QoS: ${event.qos}, Size: ${event.size || 'N/A'}`;
    case 'retained-message-deleted':
      return `Topic: ${event.topic}`;
    case 'log-message':
      return `${event.level ? `[${event.level}] ` : ''}${event.message}`;
    default:
      return '';
  }
}

function escapeCSV(value: string): string {
  if (value.includes(',') || value.includes('"') || value.includes('\n')) {
    return `"${value.replace(/"/g, '""')}"`;
  }
  return value;
}

function downloadFile(content: string, filename: string, mimeType: string) {
  const blob = new Blob([content], { type: mimeType });
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  URL.revokeObjectURL(url);
}

export function copyToClipboard(text: string): Promise<void> {
  return navigator.clipboard.writeText(text);
}
