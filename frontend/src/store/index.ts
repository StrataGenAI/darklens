import { create } from 'zustand'

export interface Message {
  id: string
  role: 'user' | 'assistant'
  content: string
  sources?: SourceCitation[]
  isStreaming?: boolean
  timestamp: Date
}

export interface SourceCitation {
  url: string
  title: string
  excerpt: string
  score: number
  threat_level?: string
}

export interface Conversation {
  id: string
  session_id: string
  title: string
  created_at: string
  updated_at: string
}

export interface CrawlJob {
  id: number
  target_url: string
  depth: number
  category?: string
  status: 'pending' | 'running' | 'completed' | 'failed' | 'cancelled'
  pages_found: number
  pages_indexed: number
  started_at?: string
  completed_at?: string
}

export interface ThreatItem {
  id: string
  title: string
  threat_type: string
  severity: number
  url: string
  summary: string
  timestamp: string
}

export interface AuthUser {
  id: number
  email: string
  username: string
  role: string
  created_at: string | null
}

interface AppState {
  // Auth
  user: AuthUser | null
  isAuthenticated: boolean
  setUser: (user: AuthUser, token: string) => void
  logout: () => void
  checkAuth: () => boolean

  // Connection
  connected: boolean
  setConnected: (connected: boolean) => void

  // Conversations
  conversations: Conversation[]
  setConversations: (conversations: Conversation[]) => void
  activeSessionId: string | null
  setActiveSessionId: (id: string | null) => void

  // Messages
  messages: Message[]
  addMessage: (message: Message) => void
  appendToLastMessage: (token: string) => void
  setMessageSources: (messageId: string, sources: SourceCitation[]) => void
  finishStreaming: (messageId: string) => void
  clearMessages: () => void
  setMessages: (messages: Message[]) => void

  // Crawl jobs
  crawlJobs: CrawlJob[]
  setCrawlJobs: (jobs: CrawlJob[]) => void

  // Threat feed
  threatFeed: ThreatItem[]
  setThreatFeed: (items: ThreatItem[]) => void

  // UI state
  isTyping: boolean
  setIsTyping: (isTyping: boolean) => void
  statusMessage: string | null
  setStatusMessage: (msg: string | null) => void
}

function generateSessionId(): string {
  return `session-${Math.random().toString(36).substring(2, 12)}`
}

export const useStore = create<AppState>((set) => ({
  // Auth
  user: null,
  isAuthenticated: !!localStorage.getItem('darklens_token'),
  setUser: (user, token) => {
    localStorage.setItem('darklens_token', token)
    set({ user, isAuthenticated: true })
  },
  logout: () => {
    localStorage.removeItem('darklens_token')
    set({ user: null, isAuthenticated: false })
  },
  checkAuth: () => !!localStorage.getItem('darklens_token'),

  // Connection
  connected: false,
  setConnected: (connected) => set({ connected }),

  // Conversations
  conversations: [],
  setConversations: (conversations) => set({ conversations }),
  activeSessionId: generateSessionId(),
  setActiveSessionId: (id) => set({ activeSessionId: id }),

  // Messages
  messages: [],
  addMessage: (message) =>
    set((state) => ({ messages: [...state.messages, message] })),
  appendToLastMessage: (token) =>
    set((state) => {
      const msgs = [...state.messages]
      const last = msgs[msgs.length - 1]
      if (last && last.role === 'assistant') {
        msgs[msgs.length - 1] = { ...last, content: last.content + token }
      }
      return { messages: msgs }
    }),
  setMessageSources: (messageId, sources) =>
    set((state) => ({
      messages: state.messages.map((m) =>
        m.id === messageId ? { ...m, sources } : m
      ),
    })),
  finishStreaming: (messageId) =>
    set((state) => ({
      messages: state.messages.map((m) =>
        m.id === messageId ? { ...m, isStreaming: false } : m
      ),
    })),
  clearMessages: () => set({ messages: [] }),
  setMessages: (messages) => set({ messages }),

  // Crawl jobs
  crawlJobs: [],
  setCrawlJobs: (crawlJobs) => set({ crawlJobs }),

  // Threat feed
  threatFeed: [],
  setThreatFeed: (threatFeed) => set({ threatFeed }),

  // UI state
  isTyping: false,
  setIsTyping: (isTyping) => set({ isTyping }),
  statusMessage: null,
  setStatusMessage: (statusMessage) => set({ statusMessage }),
}))
