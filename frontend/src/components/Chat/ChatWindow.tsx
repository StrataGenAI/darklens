import { useEffect, useRef } from 'react'
import { useChat } from '../../hooks/useChat'
import { useStore } from '../../store'
import { MessageBubble } from './MessageBubble'
import { InputBar } from './InputBar'
import { TypingIndicator } from './TypingIndicator'
import { Shield, Activity, Network } from 'lucide-react'

const EXAMPLE_QUERIES = [
  'Find leaked credentials from financial sector',
  'Monitor ransomware group chatter this week',
  'Search for exposed databases mentioning healthcare',
  'Summarize latest dark web marketplace activity',
]

interface ChatWindowProps {
  onToggleThreatFeed: () => void
  showThreatFeed: boolean
  onToggleGraph?: () => void
  showGraph?: boolean
}

export function ChatWindow({ onToggleThreatFeed, showThreatFeed, onToggleGraph, showGraph }: ChatWindowProps) {
  const { messages, sendMessage } = useChat()
  const { isTyping, statusMessage } = useStore()
  const scrollRef = useRef<HTMLDivElement>(null)
  const inputRef = useRef<HTMLTextAreaElement>(null)

  // Scroll to bottom on new messages
  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight
    }
  }, [messages, isTyping])

  // Cmd/Ctrl+K to focus input
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key === 'k') {
        e.preventDefault()
        inputRef.current?.focus()
      }
    }
    window.addEventListener('keydown', handleKeyDown)
    return () => window.removeEventListener('keydown', handleKeyDown)
  }, [])

  const isEmpty = messages.length === 0

  return (
    <div className="flex flex-col h-full relative">
      {/* Header bar */}
      <div className="flex items-center justify-between px-6 py-3 border-b border-dark-border">
        <div className="flex items-center gap-2">
          <Shield className="w-5 h-5 text-accent" />
          <span className="text-sm font-medium text-text-primary">Research Agent</span>
        </div>
        <div className="flex items-center gap-2">
          {onToggleGraph && (
            <button
              onClick={onToggleGraph}
              className={`flex items-center gap-2 px-3 py-1.5 rounded-lg text-xs transition-colors ${
                showGraph
                  ? 'bg-accent/20 text-accent'
                  : 'text-text-secondary hover:text-text-primary hover:bg-dark-surface'
              }`}
            >
              <Network className="w-4 h-4" />
              Graph
            </button>
          )}
          <button
            onClick={onToggleThreatFeed}
            className={`flex items-center gap-2 px-3 py-1.5 rounded-lg text-xs transition-colors ${
              showThreatFeed
                ? 'bg-accent/20 text-accent'
                : 'text-text-secondary hover:text-text-primary hover:bg-dark-surface'
            }`}
          >
            <Activity className="w-4 h-4" />
            Threat Feed
          </button>
        </div>
      </div>

      {/* Messages area */}
      <div ref={scrollRef} className="flex-1 overflow-y-auto px-4 py-6">
        <div className="max-w-[720px] mx-auto">
          {isEmpty ? (
            <div className="flex flex-col items-center justify-center h-full min-h-[60vh]">
              <div className="w-16 h-16 rounded-2xl bg-accent/10 flex items-center justify-center mb-6">
                <Shield className="w-8 h-8 text-accent" />
              </div>
              <h1 className="text-2xl font-semibold text-text-primary mb-2">
                DarkLens Research Agent
              </h1>
              <p className="text-text-secondary text-center mb-8 max-w-md">
                AI-powered dark web and deep web intelligence research.
                Ask questions, initiate crawls, and analyze threats.
              </p>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 w-full max-w-lg">
                {EXAMPLE_QUERIES.map((query) => (
                  <button
                    key={query}
                    onClick={() => sendMessage(query)}
                    className="text-left text-sm px-4 py-3 rounded-xl border border-dark-border bg-dark-surface hover:border-accent/40 hover:bg-accent/5 text-text-secondary hover:text-text-primary transition-all"
                  >
                    {query}
                  </button>
                ))}
              </div>
            </div>
          ) : (
            <div className="space-y-4">
              {messages.map((msg) => (
                <MessageBubble key={msg.id} message={msg} />
              ))}
              {isTyping && (
                <div className="flex items-start gap-3">
                  <div className="w-8 h-8 rounded-full bg-accent/10 flex items-center justify-center flex-shrink-0">
                    <Shield className="w-4 h-4 text-accent" />
                  </div>
                  <div>
                    {statusMessage && (
                      <div className="text-xs text-text-secondary mb-2">{statusMessage}</div>
                    )}
                    <TypingIndicator />
                  </div>
                </div>
              )}
            </div>
          )}
        </div>
      </div>

      {/* Input bar */}
      <InputBar onSend={sendMessage} inputRef={inputRef} />
    </div>
  )
}
