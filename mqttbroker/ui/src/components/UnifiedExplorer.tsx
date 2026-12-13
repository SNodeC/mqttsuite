import React, { useState, useEffect, useRef } from 'react';
import { ChevronDown, ChevronRight, Radio, User, Database, Trash2, Plug, Eye } from 'lucide-react';
import { ExplorerTopicNode, ExplorerClientNode, ExplorerRetainedNode, InspectorContent, ClientNode, TopicNode } from '../types';
import { formatActivityTime } from '../utils/formatters';

// Highlight matching text
function HighlightText({ text, query }: { text: string; query: string }) {
  if (!query) return <>{text}</>;
  const parts = text.split(new RegExp(`(${query})`, 'gi'));
  return <>{parts.map((part, i) =>
    part.toLowerCase() === query.toLowerCase() ?
      <span key={i} className="bg-yellow-200">{part}</span> :
      <span key={i}>{part}</span>
  )}</>;
}

interface UnifiedExplorerProps {
  topics: ExplorerTopicNode[];
  clients: ExplorerClientNode[];
  retained: ExplorerRetainedNode[];
  selectedContent: InspectorContent;
  onSelect: (content: InspectorContent) => void;
  onSelectAndExpand: (content: InspectorContent) => void;
  onInspectorOpen: (content: InspectorContent) => void;
  searchQuery: string;
  allClients: ClientNode[];
  topicTree: TopicNode[];
  onUnsubscribe?: (clientId: string, topic: string) => void;
  onDisconnect?: (clientId: string) => void;
  onRelease?: (topic: string) => void;
  expandTopicPath: string | null;
  expandRetainedPath: string | null;
  expandClientId: string | null;
}

export function UnifiedExplorer({
  topics, clients, retained, selectedContent, onSelect, onSelectAndExpand, onInspectorOpen,
  searchQuery, allClients, topicTree,
  onUnsubscribe, onDisconnect, onRelease, expandTopicPath, expandRetainedPath, expandClientId
}: UnifiedExplorerProps) {
  const [expandedSections, setExpandedSections] = useState<Set<string>>(new Set(['topics', 'clients', 'retained']));
  const [expandedTopics, setExpandedTopics] = useState<Set<string>>(new Set());
  const [expandedClients, setExpandedClients] = useState<Set<string>>(new Set());
  const [expandedRetained, setExpandedRetained] = useState<Set<string>>(new Set());
  const [autoExpandedTopics, setAutoExpandedTopics] = useState<Set<string>>(new Set());
  const [autoExpandedClients, setAutoExpandedClients] = useState<Set<string>>(new Set());
  const [autoExpandedRetained, setAutoExpandedRetained] = useState<Set<string>>(new Set());
  const [internalSelection, setInternalSelection] = useState<InspectorContent | null>(null);
  const [lastExpandTopicPath, setLastExpandTopicPath] = useState<string | null>(null);
  const [lastExpandRetainedPath, setLastExpandRetainedPath] = useState<string | null>(null);
  const containerRef = useRef<HTMLDivElement>(null);
  const lastScrolledQueryRef = useRef<string>('');
  const lastSelectedContentRef = useRef<InspectorContent | null>(null);

  // Helpers
  const isSameContent = (a: InspectorContent | null, b: InspectorContent): boolean => {
    if (!a || a.type !== b.type) return false;
    if (a.type === 'client' && b.type === 'client') return a.clientId === b.clientId;
    if (a.type === 'topic' && b.type === 'topic') return a.topicPath === b.topicPath;
    if (a.type === 'retained' && b.type === 'retained') return a.topicPath === b.topicPath;
    return a.type === 'overview' && b.type === 'overview';
  };

  const matches = (text: string) => searchQuery && text.toLowerCase().includes(searchQuery.toLowerCase());
  const getParentPaths = (path: string) => {
    const parts = path.split('/');
    return parts.slice(0, -1).map((_, i) => parts.slice(0, i + 1).join('/'));
  };

  const getTopicSubscribers = (topicPath: string): Array<{ clientName: string; qos: number }> => {
    const parts = topicPath.split('/');
    const findTopic = (nodes: TopicNode[], index: number): TopicNode | null => {
      if (index >= parts.length) return null;
      const node = nodes.find(n => n.name === parts[index] && n.type === 'topic');
      if (!node) return null;
      if (index === parts.length - 1) return node;
      return node.children ? findTopic(node.children, index + 1) : null;
    };
    const topicNode = findTopic(topicTree, 0);
    return topicNode?.children?.filter(c => c.type === 'client').map(c => ({ clientName: c.name, qos: c.qos || 0 })) || [];
  };

  // Toggle functions
  const createToggle = (setter: React.Dispatch<React.SetStateAction<Set<string>>>, autoSetter?: React.Dispatch<React.SetStateAction<Set<string>>>) =>
    (key: string) => {
      setter(prev => {
        const next = new Set(prev);
        next.has(key) ? next.delete(key) : next.add(key);
        return next;
      });
      autoSetter?.(prev => { const next = new Set(prev); next.delete(key); return next; });
    };

  const toggleSection = createToggle(setExpandedSections);
  const toggleTopic = createToggle(setExpandedTopics, setAutoExpandedTopics);
  const toggleClient = createToggle(setExpandedClients, setAutoExpandedClients);
  const toggleRetained = createToggle(setExpandedRetained, setAutoExpandedRetained);

  // Handle cross-reference clicks (e.g., topic in Clients section, client in Topics section)
  // These should select the item and expand its parent path, but NOT expand the item itself
  const handleCrossReferenceClick = (content: InspectorContent) => {
    // Select the item immediately (bypass double-click logic)
    setInternalSelection(content);
    onSelect(content); // Call onSelect, NOT onSelectAndExpand (we don't want to expand the item itself!)

    // Expand parent path to make the item visible
    if (content.type === 'topic') {
      const parentPaths = getParentPaths(content.topicPath);
      setExpandedTopics(prev => new Set([...prev, ...parentPaths]));
      setExpandedSections(prev => new Set([...prev, 'topics']));
    } else if (content.type === 'client') {
      setExpandedSections(prev => new Set([...prev, 'clients']));
    } else if (content.type === 'retained') {
      const parentPaths = getParentPaths(content.topicPath);
      setExpandedRetained(prev => new Set([...prev, ...parentPaths]));
      setExpandedSections(prev => new Set([...prev, 'retained']));
    }
  };

  // Handle item click
  const handleItemClick = (content: InspectorContent) => {
    if (isSameContent(internalSelection, content)) {
      // Second click → expand and call onSelectAndExpand
      onSelectAndExpand(content);
      if (content.type === 'topic') toggleTopic(content.topicPath);
      else if (content.type === 'client') toggleClient(content.clientId);
      else if (content.type === 'retained') toggleRetained(content.topicPath);
    } else {
      // First click → just select (no expansion)
      setInternalSelection(content);
      onSelect(content);
    }
  };

  const handleOpenInspector = (content: InspectorContent) => {
    setInternalSelection(content);
    onInspectorOpen(content);
  };

  // Auto-expand path helpers
  const autoExpandPath = (path: string | null, lastPath: string | null, setExpanded: React.Dispatch<React.SetStateAction<Set<string>>>, setLast: React.Dispatch<React.SetStateAction<string | null>>, section: string) => {
    if (path && path !== lastPath) {
      const paths = path.split('/').map((_, i, arr) => arr.slice(0, i + 1).join('/'));
      setExpanded(prev => new Set([...prev, ...paths]));
      setExpandedSections(prev => new Set([...prev, section]));
      setLast(path);
    }
  };

  useEffect(() => {
    autoExpandPath(expandTopicPath, lastExpandTopicPath, setExpandedTopics, setLastExpandTopicPath, 'topics');
  }, [expandTopicPath, lastExpandTopicPath]);

  useEffect(() => {
    autoExpandPath(expandRetainedPath, lastExpandRetainedPath, setExpandedRetained, setLastExpandRetainedPath, 'retained');
  }, [expandRetainedPath, lastExpandRetainedPath]);

  // Auto-expand client when triggered externally
  useEffect(() => {
    if (expandClientId) {
      setExpandedClients(prev => new Set([...prev, expandClientId]));
      setExpandedSections(prev => new Set([...prev, 'clients']));
    }
  }, [expandClientId]);

  // Auto-expand matching items during search
  useEffect(() => {
    if (!searchQuery) {
      // Clear auto-expansions
      setExpandedTopics(prev => new Set([...prev].filter(p => !autoExpandedTopics.has(p))));
      setExpandedClients(prev => new Set([...prev].filter(c => !autoExpandedClients.has(c))));
      setExpandedRetained(prev => new Set([...prev].filter(p => !autoExpandedRetained.has(p))));
      setAutoExpandedTopics(new Set());
      setAutoExpandedClients(new Set());
      setAutoExpandedRetained(new Set());
      // Reset scroll tracking when search is cleared
      lastScrolledQueryRef.current = '';
      return;
    }

    // Scan topics - match topic name OR subscriber names
    const newAutoExpandTopics = new Set<string>();
    const scanTopicsWithChildCheck = (nodes: ExplorerTopicNode[], expandSet: Set<string>): boolean => {
      let hasMatch = false;
      nodes.forEach(node => {
        const nodeMatches = matches(node.name);
        const subscriberMatches = getTopicSubscribers(node.path).some(sub => matches(sub.clientName));

        if (nodeMatches) {
          hasMatch = true;
          // Topic name matches → expand only parents, NOT the matching node itself
          getParentPaths(node.path).forEach(p => expandSet.add(p));
        }

        if (subscriberMatches) {
          hasMatch = true;
          // Subscriber matches → expand parents AND the topic itself to show the subscriber
          getParentPaths(node.path).forEach(p => expandSet.add(p));
          expandSet.add(node.path);
        }

        if (node.children) {
          const childMatchFound = scanTopicsWithChildCheck(node.children, expandSet);
          if (childMatchFound) {
            hasMatch = true;
            // Expand this node to show matching children
            expandSet.add(node.path);
          }
        }
      });
      return hasMatch;
    };

    scanTopicsWithChildCheck(topics, newAutoExpandTopics);

    // Scan clients - match client name OR subscription topics
    const newAutoExpandClients = new Set<string>();
    clients.forEach(client => {
      const clientInfo = allClients.find(c => c.name === client.name);
      const subscriptionMatches = clientInfo?.subscriptions.some(sub => matches(sub.topic));
      // Only expand client if a subscription matches (to show the matching subscription)
      // Don't expand if just the client name matches
      if (subscriptionMatches) newAutoExpandClients.add(client.name);
    });

    // Scan retained - match message name only
    const newAutoExpandRetained = new Set<string>();
    const scanRetained = (nodes: ExplorerRetainedNode[]) => {
      nodes.forEach(node => {
        const nodeMatches = matches(node.name);

        // Expand parents if this node matches (but NOT the node itself!)
        if (nodeMatches) {
          getParentPaths(node.fullPath).forEach(p => newAutoExpandRetained.add(p));
          // DO NOT add node.fullPath itself!
        }

        // Recursively scan children and expand this node ONLY if a child matches
        if (node.children) {
          const childMatchFound = scanRetainedWithChildCheck(node.children, newAutoExpandRetained);
          if (childMatchFound) {
            newAutoExpandRetained.add(node.fullPath);
          }
        }
      });
    };

    const scanRetainedWithChildCheck = (nodes: ExplorerRetainedNode[], expandSet: Set<string>): boolean => {
      let hasMatch = false;
      nodes.forEach(node => {
        const nodeMatches = matches(node.name);

        if (nodeMatches) {
          hasMatch = true;
          // Expand parents to make this visible (but NOT the node itself!)
          getParentPaths(node.fullPath).forEach(p => expandSet.add(p));
          // DO NOT add node.fullPath itself!
        }

        if (node.children) {
          const childMatchFound = scanRetainedWithChildCheck(node.children, expandSet);
          if (childMatchFound) {
            hasMatch = true;
            expandSet.add(node.fullPath);
          }
        }
      });
      return hasMatch;
    };

    scanRetained(retained);

    // Update auto-expanded sets
    setAutoExpandedTopics(newAutoExpandTopics);
    setAutoExpandedClients(newAutoExpandClients);
    setAutoExpandedRetained(newAutoExpandRetained);

    // Update expanded sets (keep manual, add auto)
    setExpandedTopics(prev => new Set([...[...prev].filter(p => !autoExpandedTopics.has(p)), ...newAutoExpandTopics]));
    setExpandedClients(prev => new Set([...[...prev].filter(c => !autoExpandedClients.has(c)), ...newAutoExpandClients]));
    setExpandedRetained(prev => new Set([...[...prev].filter(p => !autoExpandedRetained.has(p)), ...newAutoExpandRetained]));
  }, [searchQuery, topics, clients, retained, allClients, topicTree]);

  // Scroll to first search match
  useEffect(() => {
    if (!searchQuery || searchQuery === lastScrolledQueryRef.current) return;

    // Mark this query as scrolled
    lastScrolledQueryRef.current = searchQuery;

    // Wait for DOM to update after expansion
    const timeoutId = setTimeout(() => {
      const container = containerRef.current?.querySelector('.flex-1.overflow-auto');
      if (!container) return;

      // Find all highlighted elements
      const allMatches = Array.from(container.querySelectorAll('.bg-yellow-200'));
      if (allMatches.length === 0) return;

      // Get current scroll position
      const scrollTop = container.scrollTop;
      const containerTop = container.getBoundingClientRect().top;

      // Find first match at or below current scroll position
      let targetMatch = allMatches.find(match => {
        const matchTop = match.getBoundingClientRect().top;
        const relativeTop = matchTop - containerTop;
        return relativeTop >= -20; // Small offset to include items just slightly above viewport
      });

      // If no match found below, wrap to first match from top
      if (!targetMatch) {
        targetMatch = allMatches[0];
      }

      // Scroll the match into view
      (targetMatch as HTMLElement).scrollIntoView({ behavior: 'smooth', block: 'center' });
    }, 100);

    return () => clearTimeout(timeoutId);
  }, [searchQuery]);

  // Clear selection if no longer matches search
  useEffect(() => {
    if (!searchQuery || !internalSelection) return;
    let shouldClear = false;

    if (internalSelection.type === 'topic') {
      const nameMatches = matches(internalSelection.topicPath.split('/').pop() || '');
      const subscriberMatches = getTopicSubscribers(internalSelection.topicPath).some(sub => matches(sub.clientName));
      shouldClear = !nameMatches && !subscriberMatches;
    } else if (internalSelection.type === 'client') {
      const clientInfo = allClients.find(c => c.name === internalSelection.clientId);
      const nameMatches = matches(internalSelection.clientId);
      const subscriptionMatches = clientInfo?.subscriptions.some(sub => matches(sub.topic));
      shouldClear = !nameMatches && !subscriptionMatches;
    } else if (internalSelection.type === 'retained') {
      const nameMatches = matches(internalSelection.topicPath.split('/').pop() || '');
      shouldClear = !nameMatches;
    }

    if (shouldClear) setInternalSelection(null);
  }, [searchQuery, internalSelection, allClients]);

  // Sync external selectedContent changes to internalSelection and scroll into view
  useEffect(() => {
    // Check if selectedContent has changed from what we last handled
    if (!selectedContent || isSameContent(lastSelectedContentRef.current, selectedContent)) return;

    lastSelectedContentRef.current = selectedContent;
    setInternalSelection(selectedContent);

    // Wait for DOM to update and scroll the selected item into view
    setTimeout(() => {
      const container = containerRef.current?.querySelector('.flex-1.overflow-auto');
      if (!container) return;

      // Find the selected item based on its type and unique identifier
      let selectedElement: Element | null = null;

      if (selectedContent.type === 'client') {
        // For clients, find ALL purple backgrounds and check which one has the matching client name
        const allPurpleItems = Array.from(container.querySelectorAll('.bg-purple-100'));
        selectedElement = allPurpleItems.find(el => {
          const text = el.textContent || '';
          // Check if this is in the Clients section by looking for the client name with User icon (not in topic subscribers)
          // The main client item will have the chevron, status dot, and user icon, while subscribers just have user icon
          const hasChevron = el.querySelector('.w-4.h-4'); // Chevron container
          return hasChevron && text.includes(selectedContent.clientId);
        }) || null;
      } else if (selectedContent.type === 'topic') {
        // For topics, find ALL blue backgrounds and check which one is in the Topics section (has Radio icon in parent)
        const allBlueItems = Array.from(container.querySelectorAll('.bg-blue-100'));
        selectedElement = allBlueItems.find(el => {
          const text = el.textContent || '';
          // The main topic item will have chevron and Radio icon
          const hasChevron = el.querySelector('.w-4.h-4'); // Chevron container
          return hasChevron && text.includes(selectedContent.topicPath.split('/').pop() || '');
        }) || null;
      } else if (selectedContent.type === 'retained') {
        selectedElement = container.querySelector('.bg-orange-100');
      }

      if (selectedElement) {
        // Check if element is already fully visible in the viewport
        const containerRect = container.getBoundingClientRect();
        const elementRect = selectedElement.getBoundingClientRect();

        const isFullyVisible =
          elementRect.top >= containerRect.top &&
          elementRect.bottom <= containerRect.bottom;

        // Only scroll if not already visible (scroll "not viewed" items to center)
        if (!isFullyVisible) {
          (selectedElement as HTMLElement).scrollIntoView({ behavior: 'smooth', block: 'center' });
        }
      }
    }, 150);
  }, [selectedContent]);

  // Count topics with subscribers
  const countSubscribedTopics = (nodes: ExplorerTopicNode[]): number =>
    nodes.reduce((count, node) => count + (node.subscriberCount > 0 ? 1 : 0) + (node.children ? countSubscribedTopics(node.children) : 0), 0);

  // Count retained messages
  const countRetainedMessages = (nodes: ExplorerRetainedNode[]): number =>
    nodes.reduce((count, node) => count + (node.hasMessage ? 1 : 0) + (node.children ? countRetainedMessages(node.children) : 0), 0);

  return (
    <div className="flex flex-col h-full bg-white border-r border-gray-200" ref={containerRef}>
      <div className="flex-1 overflow-auto">
        <Section title="Topics" icon={<Radio className="w-4 h-4 text-blue-600" />} count={countSubscribedTopics(topics)}
          isExpanded={expandedSections.has('topics')} onToggle={() => toggleSection('topics')}>
          {topics.length === 0 ? <Empty text="No topics yet" /> : topics.map(topic => (
            <TopicItem key={topic.path} topic={topic} level={0} expandedPaths={expandedTopics} onToggle={toggleTopic}
              onSelect={handleItemClick} onSelectAndExpand={onSelectAndExpand} onCrossReferenceClick={handleCrossReferenceClick}
              getSubscribers={getTopicSubscribers} onUnsubscribe={onUnsubscribe}
              internalSelection={internalSelection} searchQuery={searchQuery} onOpenInspector={handleOpenInspector} />
          ))}
        </Section>

        <Section title="Clients" icon={<User className="w-4 h-4 text-purple-600" />} count={clients.length}
          isExpanded={expandedSections.has('clients')} onToggle={() => toggleSection('clients')}>
          {clients.length === 0 ? <Empty text="No clients connected" /> : clients.map(client => (
            <ClientItem key={client.name} client={client} onSelect={handleItemClick} onSelectAndExpand={onSelectAndExpand}
              onCrossReferenceClick={handleCrossReferenceClick} internalSelection={internalSelection}
              allClients={allClients} expandedClients={expandedClients} onToggleExpand={toggleClient}
              onUnsubscribe={onUnsubscribe} onDisconnect={onDisconnect} searchQuery={searchQuery} onOpenInspector={handleOpenInspector} />
          ))}
        </Section>

        <Section title="Retained Messages" icon={<Database className="w-4 h-4 text-orange-600" />} count={countRetainedMessages(retained)}
          isExpanded={expandedSections.has('retained')} onToggle={() => toggleSection('retained')}>
          {retained.length === 0 ? <Empty text="No retained messages" /> : retained.map(msg => (
            <RetainedItem key={msg.fullPath} message={msg} level={0} expandedPaths={expandedRetained} onToggle={toggleRetained}
              onSelect={handleItemClick} onRelease={onRelease} internalSelection={internalSelection}
              searchQuery={searchQuery} onOpenInspector={handleOpenInspector} />
          ))}
        </Section>
      </div>
    </div>
  );
}

function Section({ title, icon, count, isExpanded, onToggle, children }: {
  title: string; icon: React.ReactNode; count: number; isExpanded: boolean; onToggle: () => void; children: React.ReactNode;
}) {
  return (
    <div className="border-b border-gray-200">
      <button onClick={onToggle} className="w-full flex items-center justify-between px-4 py-3 hover:bg-gray-50 transition-colors">
        <div className="flex items-center gap-2">
          {icon}
          <span className="font-semibold text-gray-900">{title}</span>
          <span className="text-xs text-gray-500">({count})</span>
        </div>
        {isExpanded ? <ChevronDown className="w-4 h-4 text-gray-500" /> : <ChevronRight className="w-4 h-4 text-gray-500" />}
      </button>
      {isExpanded && <div className="pb-2">{children}</div>}
    </div>
  );
}

function Empty({ text }: { text: string }) {
  return <div className="px-4 py-2 text-sm text-gray-500 italic">{text}</div>;
}

function TopicItem({ topic, level, expandedPaths, onToggle, onSelect, onSelectAndExpand, onCrossReferenceClick, getSubscribers, onUnsubscribe, internalSelection, searchQuery, onOpenInspector }: {
  topic: ExplorerTopicNode; level: number; expandedPaths: Set<string>; onToggle: (path: string) => void;
  onSelect: (content: InspectorContent) => void; onSelectAndExpand: (content: InspectorContent) => void;
  onCrossReferenceClick: (content: InspectorContent) => void;
  getSubscribers: (topicPath: string) => Array<{ clientName: string; qos: number }>;
  onUnsubscribe?: (clientId: string, topic: string) => void; internalSelection: InspectorContent | null;
  searchQuery: string; onOpenInspector: (content: InspectorContent) => void;
}) {
  const hasChildren = topic.children && topic.children.length > 0;
  const isExpanded = expandedPaths.has(topic.path);
  const subscribers = getSubscribers(topic.path);
  const isSelected = internalSelection?.type === 'topic' && internalSelection.topicPath === topic.path;

  return (
    <div>
      <div className={`flex items-center gap-2 px-4 py-1.5 hover:bg-blue-50 cursor-pointer transition-colors group ${isSelected ? 'bg-blue-100' : ''}`}
        style={{ paddingLeft: `${level * 16 + 16}px` }}
        onClick={() => onSelect({ type: 'topic', topicPath: topic.path })}>
        <div className="w-4 h-4 flex items-center justify-center flex-shrink-0 cursor-pointer" onClick={(e) => { e.stopPropagation(); onToggle(topic.path); }}>
          {hasChildren || subscribers.length > 0 ?
            (isExpanded ? <ChevronDown className="w-3.5 h-3.5 text-gray-500" /> : <ChevronRight className="w-3.5 h-3.5 text-gray-500" />) :
            <div className="w-1 h-1 bg-gray-300 rounded-full" />
          }
        </div>
        <div className="flex-1 min-w-0 flex items-center gap-2">
          <Radio className="w-3.5 h-3.5 text-blue-600 flex-shrink-0" />
          <div className="flex-1 min-w-0"><HighlightText text={topic.name} query={searchQuery} /></div>
          {topic.subscriberCount > 0 && <span className="text-xs bg-purple-100 text-purple-700 px-1.5 py-0.5 rounded-full flex-shrink-0 cursor-help" title="Number of direct subscribers to this topic">{topic.subscriberCount}</span>}
          {topic.hasRetainedMessage && <Database className="w-3 h-3 text-orange-500 flex-shrink-0" />}
        </div>
        <button onClick={(e) => { e.stopPropagation(); onOpenInspector({ type: 'topic', topicPath: topic.path }); }}
          className={`p-0.5 hover:bg-blue-100 rounded transition-all flex-shrink-0 ${isSelected ? 'opacity-100' : 'opacity-0 group-hover:opacity-100'}`} title="Open in Inspector">
          <Eye className="w-3 h-3 text-blue-600" />
        </button>
      </div>

      {isExpanded && subscribers.length > 0 && (
        <div style={{ paddingLeft: `${level * 16 + 36}px` }} className="bg-purple-50/50">
          {subscribers.map((sub) => {
            return (
              <div key={sub.clientName} className="flex items-center gap-2 px-4 py-1 hover:bg-purple-100 cursor-pointer transition-colors group">
                <User className="w-3 h-3 text-purple-600" />
                <span className="text-xs text-gray-700 flex-1" onClick={() => onCrossReferenceClick({ type: 'client', clientId: sub.clientName })}>
                  <HighlightText text={sub.clientName} query={searchQuery} />
                </span>
                <span className="text-xs text-gray-500 w-12 text-right">QoS: {sub.qos}</span>
                {onUnsubscribe && (
                  <button onClick={(e) => { e.stopPropagation(); onUnsubscribe(sub.clientName, topic.path); }}
                    className="opacity-0 group-hover:opacity-100 p-0.5 hover:bg-red-100 rounded transition-all" title="Unsubscribe">
                    <Trash2 className="w-3 h-3 text-red-600" />
                  </button>
                )}
                <button onClick={(e) => { e.stopPropagation(); onOpenInspector({ type: 'client', clientId: sub.clientName }); }}
                  className="opacity-0 group-hover:opacity-100 p-0.5 hover:bg-purple-100 rounded transition-all" title="Open in Inspector">
                  <Eye className="w-3 h-3 text-purple-600" />
                </button>
              </div>
            );
          })}
        </div>
      )}

      {isExpanded && hasChildren && (
        <div>
          {topic.children!.map(child => (
            <TopicItem key={child.path} topic={child} level={level + 1} expandedPaths={expandedPaths} onToggle={onToggle}
              onSelect={onSelect} onSelectAndExpand={onSelectAndExpand} onCrossReferenceClick={onCrossReferenceClick}
              getSubscribers={getSubscribers} onUnsubscribe={onUnsubscribe}
              internalSelection={internalSelection} searchQuery={searchQuery} onOpenInspector={onOpenInspector} />
          ))}
        </div>
      )}
    </div>
  );
}

function ClientItem({ client, onSelect, onSelectAndExpand, onCrossReferenceClick, internalSelection, allClients, expandedClients, onToggleExpand, onUnsubscribe, onDisconnect, searchQuery, onOpenInspector }: {
  client: ExplorerClientNode; onSelect: (content: InspectorContent) => void; onSelectAndExpand: (content: InspectorContent) => void;
  onCrossReferenceClick: (content: InspectorContent) => void; internalSelection: InspectorContent | null;
  allClients: ClientNode[]; expandedClients: Set<string>; onToggleExpand: (name: string) => void;
  onUnsubscribe?: (clientId: string, topic: string) => void; onDisconnect?: (clientId: string) => void;
  searchQuery: string; onOpenInspector: (content: InspectorContent) => void;
}) {
  const activityTime = formatActivityTime(client.lastActivityTime);
  const clientInfo = allClients.find(c => c.name === client.name);
  const subscriptions = clientInfo?.subscriptions || [];
  const isExpanded = expandedClients.has(client.name);
  const isSelected = internalSelection?.type === 'client' && internalSelection.clientId === client.name;

  return (
    <div>
      <div className={`flex items-center gap-2 px-4 py-1.5 hover:bg-purple-50 cursor-pointer transition-colors group ${isSelected ? 'bg-purple-100' : ''}`}
        onClick={() => onSelect({ type: 'client', clientId: client.name })}>
        <div className="w-4 h-4 flex items-center justify-center cursor-pointer flex-shrink-0" onClick={(e) => { e.stopPropagation(); onToggleExpand(client.name); }}>
          {subscriptions.length > 0 ?
            (isExpanded ? <ChevronDown className="w-3.5 h-3.5 text-gray-500" /> : <ChevronRight className="w-3.5 h-3.5 text-gray-500" />) :
            <div className="w-1 h-1 bg-gray-300 rounded-full" />
          }
        </div>
        <div className="flex items-center gap-2 flex-1 min-w-0">
          <div className={`w-2 h-2 rounded-full ${client.isActive ? 'bg-green-500' : 'bg-gray-300'} flex-shrink-0`} />
          <User className="w-3.5 h-3.5 text-purple-600" />
          <div className="flex-1 min-w-0"><HighlightText text={client.name} query={searchQuery} /></div>
          {client.subscriptionCount > 0 && <span className="text-xs text-gray-500">{client.subscriptionCount}</span>}
          {activityTime && activityTime !== 'active' && <span className="text-xs text-gray-400 w-12 text-right">{activityTime}</span>}
          {onDisconnect && (
            <button onClick={(e) => { e.stopPropagation(); onDisconnect(client.name); }}
              className={`p-0.5 hover:bg-red-100 rounded transition-all ${isSelected ? 'opacity-100' : 'opacity-0 group-hover:opacity-100'}`} title="Disconnect client">
              <Plug className="w-3 h-3 text-red-600" />
            </button>
          )}
          <button onClick={(e) => { e.stopPropagation(); onOpenInspector({ type: 'client', clientId: client.name }); }}
            className={`p-0.5 hover:bg-purple-100 rounded transition-all ${isSelected ? 'opacity-100' : 'opacity-0 group-hover:opacity-100'}`} title="Open in Inspector">
            <Eye className="w-3 h-3 text-purple-600" />
          </button>
        </div>
      </div>

      {isExpanded && subscriptions.length > 0 && (
        <div className="bg-blue-50/50" style={{ paddingLeft: '36px' }}>
          {subscriptions.map((sub) => {
            return (
              <div key={sub.topic} className="flex items-center gap-2 px-4 py-1 hover:bg-blue-100 cursor-pointer transition-colors group">
                <Radio className="w-3 h-3 text-blue-600" />
                <span className="text-xs text-gray-700 flex-1 font-mono truncate" title={sub.topic}
                  onClick={() => onCrossReferenceClick({ type: 'topic', topicPath: sub.topic })}>
                  <HighlightText text={sub.topic} query={searchQuery} />
                </span>
                <span className="text-xs text-gray-500 w-12 text-right">QoS: {sub.qos}</span>
                {onUnsubscribe && (
                  <button onClick={(e) => { e.stopPropagation(); onUnsubscribe(client.name, sub.topic); }}
                    className="opacity-0 group-hover:opacity-100 p-0.5 hover:bg-red-100 rounded transition-all" title="Unsubscribe">
                    <Trash2 className="w-3 h-3 text-red-600" />
                  </button>
                )}
                <button onClick={(e) => { e.stopPropagation(); onOpenInspector({ type: 'topic', topicPath: sub.topic }); }}
                  className="opacity-0 group-hover:opacity-100 p-0.5 hover:bg-blue-100 rounded transition-all" title="Open in Inspector">
                  <Eye className="w-3 h-3 text-blue-600" />
                </button>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}

function RetainedItem({ message, level, expandedPaths, onToggle, onSelect, onRelease, internalSelection, searchQuery, onOpenInspector }: {
  message: ExplorerRetainedNode; level: number; expandedPaths: Set<string>; onToggle: (path: string) => void;
  onSelect: (content: InspectorContent) => void; onRelease?: (topic: string) => void;
  internalSelection: InspectorContent | null; searchQuery: string; onOpenInspector: (content: InspectorContent) => void;
}) {
  const hasChildren = message.children && message.children.length > 0;
  const isExpanded = expandedPaths.has(message.fullPath);
  const isSelected = internalSelection?.type === 'retained' && internalSelection.topicPath === message.fullPath;
  const formatSize = (bytes?: number) => !bytes ? '' : bytes < 1024 ? `${bytes}B` : `${(bytes / 1024).toFixed(1)}KB`;

  return (
    <div>
      <div className={`flex items-center gap-2 px-4 py-1.5 hover:bg-orange-50 cursor-pointer transition-colors group ${isSelected ? 'bg-orange-100' : ''}`}
        style={{ paddingLeft: `${level * 16 + 16}px` }}
        onClick={() => onSelect({ type: 'retained', topicPath: message.fullPath })}>
        <div className="w-4 h-4 flex items-center justify-center flex-shrink-0 cursor-pointer" onClick={(e) => { e.stopPropagation(); onToggle(message.fullPath); }}>
          {hasChildren ?
            (isExpanded ? <ChevronDown className="w-3.5 h-3.5 text-gray-500" /> : <ChevronRight className="w-3.5 h-3.5 text-gray-500" />) :
            <div className="w-1 h-1 bg-gray-300 rounded-full" />
          }
        </div>
        <div className="flex-1 min-w-0 flex items-center gap-2">
          <Database className={`w-3.5 h-3.5 ${message.hasMessage ? 'text-orange-600' : 'text-gray-400'} flex-shrink-0`} />
          <div className="flex-1 min-w-0"><HighlightText text={message.name} query={searchQuery} /></div>
          {message.size !== undefined && <span className="text-xs text-gray-500 flex-shrink-0">{formatSize(message.size)}</span>}
          {message.hasMessage && onRelease && (
            <button onClick={(e) => { e.stopPropagation(); onRelease(message.fullPath); }}
              className={`p-1 hover:bg-red-100 rounded transition-all ${isSelected ? 'opacity-100' : 'opacity-0 group-hover:opacity-100'}`} title="Release message">
              <Trash2 className="w-3.5 h-3.5 text-red-600" />
            </button>
          )}
        </div>
        <button onClick={(e) => { e.stopPropagation(); onOpenInspector({ type: 'retained', topicPath: message.fullPath }); }}
          className="opacity-0 group-hover:opacity-100 p-0.5 hover:bg-orange-100 rounded transition-all flex-shrink-0" title="Open in Inspector">
          <Eye className="w-3 h-3 text-orange-600" />
        </button>
      </div>
      {isExpanded && hasChildren && (
        <div>
          {message.children!.map(child => (
            <RetainedItem key={child.fullPath} message={child} level={level + 1} expandedPaths={expandedPaths} onToggle={onToggle}
              onSelect={onSelect} onRelease={onRelease} internalSelection={internalSelection}
              searchQuery={searchQuery} onOpenInspector={onOpenInspector} />
          ))}
        </div>
      )}
    </div>
  );
}