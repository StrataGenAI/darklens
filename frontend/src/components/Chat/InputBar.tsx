import { useState, useCallback, KeyboardEvent } from 'react'
import { Send } from 'lucide-react'

interface InputBarProps {
  onSend: (content: string) => void
  inputRef: React.RefObject<HTMLTextAreaElement>
}

export function InputBar({ onSend, inputRef }: InputBarProps) {
  const [input, setInput] = useState('')

  const handleSend = useCallback(() => {
    if (input.trim()) {
      onSend(input.trim())
      setInput('')
      // Reset textarea height
      if (inputRef.current) {
        inputRef.current.style.height = 'auto'
      }
    }
  }, [input, onSend, inputRef])

  const handleKeyDown = (e: KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSend()
    }
  }

  const handleInput = (e: React.ChangeEvent<HTMLTextAreaElement>) => {
    setInput(e.target.value)
    // Auto-resize textarea
    const target = e.target
    target.style.height = 'auto'
    target.style.height = `${Math.min(target.scrollHeight, 200)}px`
  }

  return (
    <div className="p-4 border-t border-dark-border">
      <div className="max-w-[720px] mx-auto">
        <div className="frosted-glass rounded-full border border-dark-border flex items-end gap-2 px-4 py-2 focus-within:border-accent/50 transition-colors">
          <textarea
            ref={inputRef}
            value={input}
            onChange={handleInput}
            onKeyDown={handleKeyDown}
            placeholder="Ask about dark web intelligence..."
            rows={1}
            className="flex-1 bg-transparent text-text-primary placeholder-text-secondary text-sm resize-none outline-none py-1.5 max-h-[200px]"
          />
          <button
            onClick={handleSend}
            disabled={!input.trim()}
            className="p-2 rounded-full bg-accent hover:bg-accent-hover disabled:opacity-30 disabled:hover:bg-accent transition-colors flex-shrink-0"
          >
            <Send className="w-4 h-4 text-white" />
          </button>
        </div>
        <p className="text-xs text-text-secondary text-center mt-2">
          <kbd className="px-1.5 py-0.5 bg-dark-surface rounded text-[10px] border border-dark-border">
            {navigator.platform.includes('Mac') ? '⌘' : 'Ctrl'}+K
          </kbd>{' '}
          to focus &middot; Ethical research use only
        </p>
      </div>
    </div>
  )
}
