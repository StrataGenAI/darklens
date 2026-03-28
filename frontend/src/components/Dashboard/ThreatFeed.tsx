import { X, AlertTriangle, Shield } from 'lucide-react'
import { useStore } from '../../store'
import { threatColor, timeAgo } from '../../lib/formatters'
import { useThreatFeed } from '../../hooks/useThreatFeed'

interface ThreatFeedProps {
  onClose: () => void
}

export function ThreatFeed({ onClose }: ThreatFeedProps) {
  useThreatFeed()
  const { threatFeed } = useStore()

  return (
    <div className="h-full flex flex-col">
      {/* Header */}
      <div className="flex items-center justify-between px-4 py-3 border-b border-dark-border">
        <div className="flex items-center gap-2">
          <AlertTriangle className="w-4 h-4 text-threat-high" />
          <h2 className="text-sm font-semibold text-text-primary">Threat Feed</h2>
        </div>
        <button
          onClick={onClose}
          className="text-text-secondary hover:text-text-primary transition-colors"
        >
          <X className="w-4 h-4" />
        </button>
      </div>

      {/* Feed */}
      <div className="flex-1 overflow-y-auto p-3 space-y-2">
        {threatFeed.length === 0 ? (
          <div className="flex flex-col items-center justify-center h-full text-text-secondary">
            <Shield className="w-8 h-8 mb-3 opacity-50" />
            <p className="text-xs text-center">No threat intelligence data yet.</p>
            <p className="text-[10px] text-center mt-1">
              Start a crawl to begin collecting data.
            </p>
          </div>
        ) : (
          threatFeed.map((item) => (
            <div
              key={item.id}
              className="p-3 rounded-xl bg-dark-bg border border-dark-border hover:border-dark-border/80 transition-colors"
            >
              <div className="flex items-start justify-between gap-2 mb-1.5">
                <span className="text-xs font-medium text-text-primary line-clamp-2">
                  {item.title}
                </span>
                <span
                  className={`text-[9px] font-bold uppercase px-1.5 py-0.5 rounded border flex-shrink-0 ${threatColor(
                    item.severity >= 8
                      ? 'critical'
                      : item.severity >= 6
                      ? 'high'
                      : item.severity >= 4
                      ? 'medium'
                      : 'low'
                  )}`}
                >
                  {item.severity}/10
                </span>
              </div>
              <p className="text-[10px] text-text-secondary line-clamp-2 mb-1.5">
                {item.summary}
              </p>
              <div className="flex items-center justify-between">
                <span className="text-[9px] text-accent">{item.threat_type}</span>
                <span className="text-[9px] text-text-secondary">{timeAgo(item.timestamp)}</span>
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  )
}
