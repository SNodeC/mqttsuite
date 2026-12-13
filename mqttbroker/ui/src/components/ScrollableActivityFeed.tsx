import React, { useRef, useState, useLayoutEffect, useCallback } from 'react';
import { ChevronDown } from 'lucide-react';

interface ScrollableActivityFeedProps {
  children: React.ReactNode;
  itemCount: number;
  isPaused: boolean;
  onScrollToBottom?: () => void;
  events?: any[];
}

export function ScrollableActivityFeed({
  children,
  itemCount,
  isPaused,
  onScrollToBottom,
  events
}: ScrollableActivityFeedProps) {
  const scrollerRef = useRef<HTMLDivElement>(null);
  const [showButton, setShowButton] = useState(false);
  const [newCount, setNewCount] = useState(0);
  const prevItemCountRef = useRef(0);
  const wasAtBottomRef = useRef(true);

  const THRESHOLD = 1;

  const isNearBottom = useCallback(() => {
    const el = scrollerRef.current;
    if (!el) return true;
    const dist = el.scrollHeight - (el.scrollTop + el.clientHeight);
    return dist <= THRESHOLD;
  }, []);

  const handleScroll = useCallback(() => {
    const nearBottom = isNearBottom();
    wasAtBottomRef.current = nearBottom;

    setShowButton(!nearBottom);
    if (nearBottom) {
      setNewCount(0);
    }
  }, [isNearBottom]);

  // Scroll to bottom on initial mount
  useLayoutEffect(() => {
    const container = scrollerRef.current;
    if (container && itemCount > 0) {
      container.scrollTop = container.scrollHeight;
      wasAtBottomRef.current = true;
    }
  }, []); // Only run once on mount

  // Scroll to bottom when container becomes visible (e.g., tab switch)
  useLayoutEffect(() => {
    const container = scrollerRef.current;
    if (!container) return;

    const resizeObserver = new ResizeObserver(() => {
      // When container gets height (becomes visible), scroll to bottom
      if (container.clientHeight > 0 && itemCount > 0 && wasAtBottomRef.current) {
        requestAnimationFrame(() => {
          container.scrollTop = container.scrollHeight;
        });
      }
    });

    resizeObserver.observe(container);

    return () => {
      resizeObserver.disconnect();
    };
  }, [itemCount]);

  // Handle new items arriving
  useLayoutEffect(() => {
    const prevCount = prevItemCountRef.current;
    const nextCount = itemCount;
    prevItemCountRef.current = nextCount;

    // Only process if items increased
    if (nextCount <= prevCount) return;

    const container = scrollerRef.current;
    if (!container) return;

    const itemsAdded = nextCount - prevCount;

    // If paused, increment counter and show button
    if (isPaused) {
      setNewCount((c) => c + itemsAdded);
      setShowButton(true);
      return;
    }

    // Check if user WAS at bottom before this render
    // We check wasAtBottomRef which was set by the last scroll event
    if (wasAtBottomRef.current) {
      // User was at bottom - scroll to new bottom
      requestAnimationFrame(() => {
        if (container) {
          container.scrollTop = container.scrollHeight;
        }
      });
    } else {
      // User was NOT at bottom - show button and increment counter
      setNewCount((c) => c + itemsAdded);
      setShowButton(true);
    }
  }, [itemCount, isPaused]);

  const handleButtonClick = () => {
    const container = scrollerRef.current;
    if (container) {
      container.scrollTo({ top: container.scrollHeight, behavior: 'smooth' });
    }
    setNewCount(0);
    setShowButton(false);
    wasAtBottomRef.current = true;
    onScrollToBottom?.();
  };

  return (
    <div className="relative h-full">
      <div
        ref={scrollerRef}
        onScroll={handleScroll}
        className="h-full overflow-y-auto"
        style={{ overflowAnchor: 'none' }}
      >
        {children}
      </div>

      {showButton && (
        <div className="absolute bottom-4 left-1/2 -translate-x-1/2 z-30">
          <button
            onClick={handleButtonClick}
            className="flex items-center gap-2 px-4 py-2 bg-blue-600 text-white rounded-full shadow-lg hover:bg-blue-700 transition-colors"
          >
            <ChevronDown className="w-4 h-4" />
            {newCount > 0 ? (
              <span>Jump to latest ({newCount})</span>
            ) : (
              <span>Jump to latest</span>
            )}
          </button>
        </div>
      )}
    </div>
  );
}