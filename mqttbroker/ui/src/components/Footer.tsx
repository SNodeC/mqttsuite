import React, { useEffect, useState } from 'react';
import { Link } from '../types';

interface FooterProps {
  broker?: Link;
  suite?: Link;
  snodec?: Link;
  creator?: Link;
  since?: string;
  initialDuration?: string;
}

export function Footer({ broker, suite, snodec, creator, since, initialDuration }: FooterProps) {
  const [duration, setDuration] = useState(initialDuration || '00:00:00');
  const [startTime, setStartTime] = useState<Date | null>(null);

  // Parse the since timestamp when it's available
  useEffect(() => {
    if (since) {
      // Parse "2025-12-25 10:30:00 UTC" format
      const timeMatch = since.match(/(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})/);
      if (timeMatch) {
        setStartTime(new Date(timeMatch[1] + 'Z')); // Add Z for UTC
      }
    }
  }, [since]);

  // Update duration every second
  useEffect(() => {
    if (!startTime) return;

    const updateDuration = () => {
      const now = new Date();
      const diff = Math.floor((now.getTime() - startTime.getTime()) / 1000); // Total seconds

      const days = Math.floor(diff / 86400);
      const remainder = diff % 86400;
      const hours = Math.floor(remainder / 3600);
      const minutes = Math.floor((remainder % 3600) / 60);
      const seconds = remainder % 60;

      let formatted = '';
      if (days > 0) {
        formatted = `${days} day${days === 1 ? '' : 's'}, `;
      }
      formatted += `${String(hours).padStart(2, '0')}:${String(minutes).padStart(2, '0')}:${String(seconds).padStart(2, '0')}`;

      setDuration(formatted);
    };

    updateDuration(); // Initial update
    const interval = setInterval(updateDuration, 1000);

    return () => clearInterval(interval);
  }, [startTime]);

  return (
    <footer className="bg-slate-800 text-slate-300 text-xs py-3 px-6 border-t border-slate-700 flex-shrink-0">
      <div className="flex items-center justify-between gap-4">
        {/* Left side: Links */}
        <div className="flex items-center gap-3 flex-wrap">
          {creator && (
            <a
              href={creator.url}
              target="_blank"
              rel="noopener noreferrer"
              className="hover:text-blue-400 transition-colors"
            >
              © {creator.name}
            </a>
          )}

          {creator && (broker || suite || snodec) && (
            <span className="text-slate-600">|</span>
          )}

          {broker && (
            <a
              href={broker.url}
              target="_blank"
              rel="noopener noreferrer"
              className="hover:text-blue-400 transition-colors"
            >
              {broker.name}
            </a>
          )}

          {suite && (
            <>
              <span className="text-slate-600">•</span>
              <a
                href={suite.url}
                target="_blank"
                rel="noopener noreferrer"
                className="hover:text-blue-400 transition-colors"
              >
                {suite.name}
              </a>
            </>
          )}

          {snodec && (
            <>
              <span className="text-slate-600">•</span>
              <span className="text-slate-400">Powered by</span>
              <a
                href={snodec.url}
                target="_blank"
                rel="noopener noreferrer"
                className="hover:text-blue-400 transition-colors font-medium"
              >
                {snodec.name}
              </a>
            </>
          )}
        </div>

        {/* Right side: Uptime */}
        {since && (
          <div className="flex items-center gap-3 text-slate-400">
            <span>Online since: <span className="text-slate-200 font-medium">{since}</span></span>
            <span className="text-slate-600">|</span>
            <span>Elapsed: <span className="text-green-400 font-mono font-medium">{duration}</span></span>
          </div>
        )}
      </div>
    </footer>
  );
}