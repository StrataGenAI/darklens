import { formatDistanceToNow, format } from 'date-fns'

export function timeAgo(date: string | Date): string {
  return formatDistanceToNow(new Date(date), { addSuffix: true })
}

export function formatDate(date: string | Date): string {
  return format(new Date(date), 'MMM d, yyyy HH:mm')
}

export function truncate(text: string, maxLen: number): string {
  if (text.length <= maxLen) return text
  return text.slice(0, maxLen - 3) + '...'
}

export function formatBytes(bytes: number): string {
  if (bytes === 0) return '0 B'
  const k = 1024
  const sizes = ['B', 'KB', 'MB', 'GB']
  const i = Math.floor(Math.log(bytes) / Math.log(k))
  return `${parseFloat((bytes / Math.pow(k, i)).toFixed(1))} ${sizes[i]}`
}

export function threatColor(level: string | undefined): string {
  switch (level) {
    case 'critical':
      return 'text-threat-critical bg-threat-critical/10 border-threat-critical/30'
    case 'high':
      return 'text-threat-high bg-threat-high/10 border-threat-high/30'
    case 'medium':
      return 'text-threat-medium bg-threat-medium/10 border-threat-medium/30'
    case 'low':
      return 'text-threat-low bg-threat-low/10 border-threat-low/30'
    default:
      return 'text-threat-info bg-threat-info/10 border-threat-info/30'
  }
}
