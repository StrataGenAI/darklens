import { useState, useEffect } from 'react'
import { MessageSquare, Search, Trash2 } from 'lucide-react'
import { useStore, Conversation } from '../../store'
import { api } from '../../lib/api'
import { timeAgo, truncate } from '../../lib/formatters'

export function ConversationList() {
  const { conversations, setConversations, activeSessionId, setActiveSessionId, clearMessages } =
    useStore()
  const [searchQuery, setSearchQuery] = useState('')

  useEffect(() => {
    const fetchConversations = async () => {
      try {
        const response = await api.get('/api/conversations')
        setConversations(response.data)
      } catch {
        // Ignore errors on initial load
      }
    }
    fetchConversations()
  }, [setConversations])

  const filtered = conversations.filter((c) =>
    c.title?.toLowerCase().includes(searchQuery.toLowerCase())
  )

  const handleSelect = (conv: Conversation) => {
    clearMessages()
    setActiveSessionId(conv.session_id)
  }

  return (
    <div className="px-3">
      {/* Search */}
      <div className="relative mb-2">
        <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-3.5 h-3.5 text-text-secondary" />
        <input
          type="text"
          value={searchQuery}
          onChange={(e) => setSearchQuery(e.target.value)}
          placeholder="Search conversations..."
          className="w-full bg-dark-bg border border-dark-border rounded-lg pl-9 pr-3 py-2 text-xs text-text-primary placeholder-text-secondary outline-none focus:border-accent/40 transition-colors"
        />
      </div>

      {/* List */}
      <div className="space-y-1">
        {filtered.length === 0 ? (
          <p className="text-xs text-text-secondary text-center py-4">
            No conversations yet
          </p>
        ) : (
          filtered.map((conv) => (
            <button
              key={conv.id}
              onClick={() => handleSelect(conv)}
              className={`w-full flex items-start gap-2.5 px-3 py-2.5 rounded-lg text-left transition-colors group ${
                activeSessionId === conv.session_id
                  ? 'bg-accent/10 text-text-primary'
                  : 'text-text-secondary hover:bg-dark-surface hover:text-text-primary'
              }`}
            >
              <MessageSquare className="w-4 h-4 mt-0.5 flex-shrink-0" />
              <div className="flex-1 min-w-0">
                <p className="text-xs font-medium truncate">
                  {truncate(conv.title || 'Untitled', 30)}
                </p>
                <p className="text-[10px] text-text-secondary mt-0.5">
                  {timeAgo(conv.updated_at)}
                </p>
              </div>
              <Trash2 className="w-3.5 h-3.5 opacity-0 group-hover:opacity-50 hover:!opacity-100 hover:text-red-400 transition-all flex-shrink-0 mt-0.5" />
            </button>
          ))
        )}
      </div>
    </div>
  )
}
