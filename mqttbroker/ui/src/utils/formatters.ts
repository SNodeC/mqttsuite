/**
 * Shared formatting utilities for the MQTT Dashboard
 */

/**
 * Format a timestamp into a relative time label (e.g., "5m ago", "2h ago")
 */
export function formatRelativeTime(timestamp: string | Date): string {
  const ms = Date.now() - new Date(timestamp).getTime();
  const seconds = Math.floor(ms / 1000);

  if (seconds < 5) return 'Just now';
  if (seconds < 60) return `${seconds}s ago`;

  const minutes = Math.floor(seconds / 60);
  if (minutes < 60) return `${minutes}m ago`;

  const hours = Math.floor(minutes / 60);
  if (hours < 24) return `${hours}h ago`;

  const days = Math.floor(hours / 24);
  return `${days}d ago`;
}

/**
 * Format a timestamp into a short activity time (e.g., "5m", "2h", "active")
 */
export function formatActivityTime(timestamp: string | Date | undefined): string | null {
  if (!timestamp) return null;

  const ms = Date.now() - new Date(timestamp).getTime();
  const seconds = Math.floor(ms / 1000);
  const minutes = Math.floor(seconds / 60);

  if (minutes === 0) return 'active';
  if (minutes < 60) return `${minutes}m`;

  const hours = Math.floor(minutes / 60);
  return `${hours}h`;
}

/**
 * Format uptime in milliseconds to a human-readable string (e.g., "2h 30m", "45m")
 */
export function formatUptime(ms: number): string {
  const seconds = Math.floor(ms / 1000);
  const minutes = Math.floor(seconds / 60);
  const hours = Math.floor(minutes / 60);
  const days = Math.floor(hours / 24);

  if (days > 0) return `${days}d ${hours % 24}h`;
  if (hours > 0) return `${hours}h ${minutes % 60}m`;
  if (minutes > 0) return `${minutes}m`;
  return `${seconds}s`;
}

/**
 * Format byte size to human-readable format (e.g., "1.5 KB", "234 B")
 */
export function formatBytes(bytes: number | undefined): string {
  if (!bytes) return '0 B';
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

/**
 * Legacy alias for formatBytes
 */
export function formatSize(bytes: number | undefined): string {
  return formatBytes(bytes);
}

/**
 * Format QoS level with label
 */
export function formatQoS(qos: number): string {
  return `QoS: ${qos}`;
}

/**
 * Detect message format (JSON, XML, plain text)
 */
export function detectMessageFormat(message: string): 'json' | 'xml' | 'text' {
  const trimmed = message.trim();
  if (trimmed.startsWith('{') || trimmed.startsWith('[')) {
    try {
      JSON.parse(trimmed);
      return 'json';
    } catch {
      return 'text';
    }
  }
  if (trimmed.startsWith('<')) return 'xml';
  return 'text';
}

/**
 * Format message content for display
 */
export function formatMessage(message: string): string {
  const format = detectMessageFormat(message);
  if (format === 'json') {
    try {
      return JSON.stringify(JSON.parse(message), null, 2);
    } catch {
      return message;
    }
  }
  return message;
}

/**
 * Get message statistics
 */
export function getMessageStats(message: string, size?: number) {
  const format = detectMessageFormat(message);
  const lineCount = message.split('\n').length;
  const messageSize = size ?? new Blob([message]).size;

  return {
    format: format.toUpperCase(),
    lineCount,
    messageSize,
  };
}