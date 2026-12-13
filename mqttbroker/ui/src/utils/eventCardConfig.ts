import React from 'react';
import { UserPlus, UserMinus, Radio, Database, MessageSquare } from 'lucide-react';

/**
 * Event card configuration for rendering event cards
 */

interface EventCardConfig {
  color: string;
  icon: React.ReactNode;
  title: string;
  titleColor: string;
}

export function getEventCardConfig(type: string): EventCardConfig {
  const configs: Record<string, EventCardConfig> = {
    'client-connected': {
      color: 'bg-green-50 border-green-200',
      icon: React.createElement(UserPlus, { className: 'w-5 h-5 text-green-600' }),
      title: 'CLIENT CONNECTED',
      titleColor: 'text-green-700'
    },
    'client-disconnected': {
      color: 'bg-red-50 border-red-200',
      icon: React.createElement(UserMinus, { className: 'w-5 h-5 text-red-600' }),
      title: 'CLIENT DISCONNECTED',
      titleColor: 'text-red-700'
    },
    'client-subscribed': {
      color: 'bg-blue-50 border-blue-200',
      icon: React.createElement(Radio, { className: 'w-5 h-5 text-blue-600' }),
      title: 'CLIENT SUBSCRIBED',
      titleColor: 'text-blue-700'
    },
    'client-unsubscribed': {
      color: 'bg-orange-50 border-orange-200',
      icon: React.createElement(Radio, { className: 'w-5 h-5 text-orange-600' }),
      title: 'CLIENT UNSUBSCRIBED',
      titleColor: 'text-orange-700'
    },
    'retained-message-set': {
      color: 'bg-purple-50 border-purple-200',
      icon: React.createElement(Database, { className: 'w-5 h-5 text-purple-600' }),
      title: 'RETAINED MESSAGE SET',
      titleColor: 'text-purple-700'
    },
    'retained-message-deleted': {
      color: 'bg-pink-50 border-pink-200',
      icon: React.createElement(Database, { className: 'w-5 h-5 text-pink-600' }),
      title: 'RETAINED MESSAGE DELETED',
      titleColor: 'text-pink-700'
    },
    'log-message': {
      color: 'bg-gray-50 border-gray-200',
      icon: React.createElement(MessageSquare, { className: 'w-5 h-5 text-gray-600' }),
      title: 'LOG MESSAGE',
      titleColor: 'text-gray-700'
    }
  };

  return configs[type] || configs['log-message'];
}
