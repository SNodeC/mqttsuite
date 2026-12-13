/**
 * Utility functions for filter pill styling
 */

export function getFilterPillClasses(isActive: boolean, color: string, count: number): string {
  if (!isActive) {
    return count > 0
      ? 'bg-gray-100 text-gray-600 hover:bg-gray-200'
      : 'bg-gray-50 text-gray-400 cursor-not-allowed';
  }

  const colorMap: Record<string, string> = {
    gray: 'bg-gray-100 text-gray-700 ring-2 ring-gray-300',
    green: 'bg-green-100 text-green-700 ring-2 ring-green-300',
    red: 'bg-red-100 text-red-700 ring-2 ring-red-300',
    blue: 'bg-blue-100 text-blue-700 ring-2 ring-blue-300',
    orange: 'bg-orange-100 text-orange-700 ring-2 ring-orange-300',
    purple: 'bg-purple-100 text-purple-700 ring-2 ring-purple-300',
    pink: 'bg-pink-100 text-pink-700 ring-2 ring-pink-300',
    slate: 'bg-slate-100 text-slate-700 ring-2 ring-slate-300'
  };

  return colorMap[color] || colorMap.gray;
}

export function getFilterBadgeClasses(isActive: boolean, color: string): string {
  if (!isActive) return 'bg-gray-200';

  const colorMap: Record<string, string> = {
    gray: 'bg-gray-200',
    green: 'bg-green-200',
    red: 'bg-red-200',
    blue: 'bg-blue-200',
    orange: 'bg-orange-200',
    purple: 'bg-purple-200',
    pink: 'bg-pink-200',
    slate: 'bg-slate-200'
  };

  return colorMap[color] || 'bg-gray-200';
}
