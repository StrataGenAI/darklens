import { ExternalLink } from 'lucide-react'
import { SourceCitation } from '../../store'
import { threatColor, truncate } from '../../lib/formatters'

interface SourceCardProps {
  source: SourceCitation
  index: number
}

export function SourceCard({ source, index }: SourceCardProps) {
  return (
    <div className="flex items-start gap-3 p-3 rounded-xl bg-dark-bg border border-dark-border hover:border-dark-border/80 transition-colors">
      <span className="text-xs font-mono text-text-secondary bg-dark-surface px-2 py-1 rounded flex-shrink-0">
        [{index}]
      </span>
      <div className="flex-1 min-w-0">
        <div className="flex items-center gap-2 mb-1">
          <span className="text-sm font-medium text-text-primary truncate">
            {source.title}
          </span>
          {source.threat_level && (
            <span
              className={`text-[10px] font-semibold uppercase px-2 py-0.5 rounded-full border ${threatColor(
                source.threat_level
              )}`}
            >
              {source.threat_level}
            </span>
          )}
        </div>
        <p className="text-xs text-text-secondary mb-1">
          {truncate(source.excerpt, 150)}
        </p>
        <div className="flex items-center gap-1 text-xs text-accent">
          <ExternalLink className="w-3 h-3" />
          <span className="truncate">{truncate(source.url, 60)}</span>
        </div>
      </div>
    </div>
  )
}
