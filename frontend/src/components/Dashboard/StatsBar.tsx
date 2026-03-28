import { Database, AlertTriangle, Wifi } from 'lucide-react'
import { useStats } from '../../hooks/useStats'

export function StatsBar() {
  const stats = useStats()

  return (
    <div className="px-3 pb-3">
      <div className="grid grid-cols-3 gap-1.5">
        <StatItem icon={<Database className="w-3 h-3" />} value={stats.indexed} label="Indexed" />
        <StatItem
          icon={<AlertTriangle className="w-3 h-3" />}
          value={stats.threats}
          label="Threats"
        />
        <StatItem icon={<Wifi className="w-3 h-3" />} value={stats.active_crawls} label="Crawls" />
      </div>
    </div>
  )
}

function StatItem({
  icon,
  value,
  label,
}: {
  icon: React.ReactNode
  value: number
  label: string
}) {
  return (
    <div className="flex flex-col items-center py-2 px-1 rounded-lg bg-dark-bg border border-dark-border">
      <div className="text-text-secondary mb-1">{icon}</div>
      <span className="text-sm font-semibold text-text-primary">{value}</span>
      <span className="text-[9px] text-text-secondary">{label}</span>
    </div>
  )
}
