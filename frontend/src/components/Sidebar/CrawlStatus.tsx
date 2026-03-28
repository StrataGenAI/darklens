import { X, Loader2, CheckCircle, AlertCircle } from 'lucide-react'
import { CrawlJob } from '../../store'
import { truncate } from '../../lib/formatters'

interface CrawlStatusProps {
  jobs: CrawlJob[]
  onClose: () => void
}

export function CrawlStatus({ jobs, onClose }: CrawlStatusProps) {
  const activeJobs = jobs.filter((j) => j.status === 'pending' || j.status === 'running')

  return (
    <div className="p-3">
      <div className="flex items-center justify-between mb-2">
        <h3 className="text-xs font-semibold text-text-primary">Active Crawls</h3>
        <button
          onClick={onClose}
          className="text-text-secondary hover:text-text-primary transition-colors"
        >
          <X className="w-3.5 h-3.5" />
        </button>
      </div>

      <div className="space-y-2">
        {activeJobs.map((job) => (
          <div key={job.id} className="bg-dark-bg rounded-lg p-2.5 border border-dark-border">
            <div className="flex items-center gap-2 mb-1.5">
              <StatusIcon status={job.status} />
              <span className="text-[10px] text-text-secondary truncate flex-1">
                {truncate(job.target_url, 30)}
              </span>
            </div>

            {/* Progress bar */}
            <div className="w-full h-1.5 bg-dark-surface rounded-full overflow-hidden mb-1.5">
              <div
                className="h-full bg-accent rounded-full transition-all duration-500"
                style={{
                  width: job.pages_found
                    ? `${Math.round((job.pages_indexed / Math.max(job.pages_found, 1)) * 100)}%`
                    : job.status === 'running'
                    ? '30%'
                    : '0%',
                }}
              />
            </div>

            <div className="flex justify-between text-[10px] text-text-secondary">
              <span>
                {job.pages_indexed}/{job.pages_found || '?'} pages
              </span>
              <span className="capitalize">{job.status}</span>
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}

function StatusIcon({ status }: { status: string }) {
  switch (status) {
    case 'running':
      return <Loader2 className="w-3.5 h-3.5 text-accent animate-spin" />
    case 'completed':
      return <CheckCircle className="w-3.5 h-3.5 text-green-500" />
    case 'failed':
      return <AlertCircle className="w-3.5 h-3.5 text-red-500" />
    default:
      return <div className="w-3.5 h-3.5 rounded-full border-2 border-text-secondary" />
  }
}
