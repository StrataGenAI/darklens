import { useState } from 'react'
import { Plus, Settings } from 'lucide-react'
import { useStore } from '../../store'
import { useChat } from '../../hooks/useChat'
import { useCrawlJobs } from '../../hooks/useCrawlJobs'
import { ConversationList } from './ConversationList'
import { CrawlStatus } from './CrawlStatus'
import { StatsBar } from '../Dashboard/StatsBar'
import { SettingsModal } from '../Settings/SettingsModal'

export function Sidebar() {
  const { connected } = useStore()
  const { startNewChat } = useChat()
  const { crawlJobs, hasActiveJobs } = useCrawlJobs()
  const [showCrawlPanel, setShowCrawlPanel] = useState(true)
  const [showSettings, setShowSettings] = useState(false)

  return (
    <aside className="w-[260px] h-full bg-dark-sidebar border-r border-dark-border flex flex-col flex-shrink-0">
      {/* Logo */}
      <div className="px-4 py-4 flex items-center gap-3 border-b border-dark-border">
        <div className="relative">
          <div className="w-8 h-8 rounded-lg bg-accent/20 flex items-center justify-center">
            <span className="text-accent font-bold text-sm">DL</span>
          </div>
          <span
            className={`absolute -bottom-0.5 -right-0.5 w-2.5 h-2.5 rounded-full border-2 border-dark-sidebar pulse-dot ${
              connected ? 'bg-green-500' : 'bg-red-500'
            }`}
          />
        </div>
        <div>
          <h1 className="text-sm font-semibold text-text-primary">DarkLens</h1>
          <p className="text-[10px] text-text-secondary">
            {connected ? 'Connected' : 'Disconnected'}
          </p>
        </div>
      </div>

      {/* New Chat Button */}
      <div className="p-3">
        <button
          onClick={startNewChat}
          className="w-full flex items-center gap-2 px-3 py-2.5 rounded-xl border border-dark-border hover:border-accent/40 hover:bg-accent/5 text-text-primary text-sm transition-all"
        >
          <Plus className="w-4 h-4" />
          New Research Chat
        </button>
      </div>

      {/* Stats */}
      <StatsBar />

      {/* Conversation List */}
      <div className="flex-1 overflow-y-auto">
        <ConversationList />
      </div>

      {/* Crawl Status Panel */}
      {hasActiveJobs && showCrawlPanel && (
        <div className="border-t border-dark-border">
          <CrawlStatus jobs={crawlJobs} onClose={() => setShowCrawlPanel(false)} />
        </div>
      )}

      {/* Settings */}
      <div className="p-3 border-t border-dark-border">
        <button
          onClick={() => setShowSettings(true)}
          className="flex items-center gap-2 text-text-secondary hover:text-text-primary text-xs transition-colors"
        >
          <Settings className="w-4 h-4" />
          Settings
        </button>
      </div>

      <SettingsModal open={showSettings} onClose={() => setShowSettings(false)} />
    </aside>
  )
}
