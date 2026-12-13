import React from 'react';
import type { RetainedMessage } from '../../types';

export function BinaryBadge() {
  return (
    <span className="text-xs font-bold text-orange-700 bg-orange-100 px-2 py-1 rounded" title="Binary content is not shown">
      BINARY
    </span>
  );
}

export function RetainedPreview({ data }: { data: Partial<RetainedMessage> }) {
  return (
    <>
      <div className="text-xs text-gray-600 mt-1">
        QoS: {data.qos ?? 'Unknown'}
        {data.size !== undefined && <span> • Size: {data.size} bytes</span>}
        {data.messageBinary && <span className="ml-2"><BinaryBadge /></span>}
      </div>
      {data.message && !data.messageBinary && (
        <div className="mt-2 bg-black rounded-lg p-3 overflow-hidden">
          <div className="text-xs font-mono text-green-400 line-clamp-2 break-all">
            {data.message}
          </div>
        </div>
      )}
    </>
  );
}

/**
 * Shared UI components for Inspector panels
 */

interface InfoRowProps {
  label: string;
  value: string | number | null | undefined;
  icon?: React.ReactNode;
  copyable?: boolean;
}

export function InfoRow({ label, value, icon, copyable }: InfoRowProps) {
  const displayValue = value ?? '—';

  const handleCopy = () => {
    if (copyable && value) {
      navigator.clipboard.writeText(String(value));
    }
  };

  return (
    <div className="flex justify-between items-center py-2 border-b border-gray-100 last:border-0">
      <span className="text-sm text-gray-600 flex items-center gap-2">
        {icon}
        {label}
      </span>
      <span
        className={`text-sm font-mono text-gray-900 ${copyable ? 'cursor-pointer hover:text-blue-600' : ''}`}
        onClick={copyable ? handleCopy : undefined}
      >
        {displayValue}
      </span>
    </div>
  );
}

interface SectionHeaderProps {
  title: string;
  icon: React.ReactNode;
  subtitle?: string;
  action?: React.ReactNode;
}

export function SectionHeader({ title, icon, subtitle, action }: SectionHeaderProps) {
  return (
    <div className="flex items-center justify-between mb-4">
      <div className="flex items-center gap-3">
        <div className="w-10 h-10 bg-gradient-to-br from-blue-500 to-purple-600 rounded-lg flex items-center justify-center flex-shrink-0">
          {icon}
        </div>
        <div>
          <h3 className="font-bold text-gray-900">{title}</h3>
          {subtitle && <p className="text-xs text-gray-500">{subtitle}</p>}
        </div>
      </div>
      {action}
    </div>
  );
}

interface StatGridProps {
  stats: Array<{
    label: string;
    value: string | number;
    color?: string;
  }>;
}

export function StatGrid({ stats }: StatGridProps) {
  return (
    <div className="grid grid-cols-2 gap-3">
      {stats.map((stat, idx) => (
        <div key={idx} className={`bg-white rounded-lg p-3 border ${stat.color || 'border-gray-200'}`}>
          <div className="text-xs text-gray-600 font-medium mb-1">{stat.label}</div>
          <div className="text-2xl font-bold text-gray-900">{stat.value}</div>
        </div>
      ))}
    </div>
  );
}

interface EmptyStateProps {
  icon: React.ReactNode;
  title: string;
  message: string;
}

export function EmptyState({ icon, title, message }: EmptyStateProps) {
  return (
    <div className="flex flex-col items-center justify-center py-8 text-center">
      <div className="w-16 h-16 bg-gray-100 rounded-full flex items-center justify-center mb-4 text-gray-400">
        {icon}
      </div>
      <h4 className="font-semibold text-gray-700 mb-2">{title}</h4>
      <p className="text-sm text-gray-500">{message}</p>
    </div>
  );
}
