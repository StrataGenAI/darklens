import { useState } from 'react'
import ReactMarkdown from 'react-markdown'
import rehypeHighlight from 'rehype-highlight'
import { Copy, Check, Shield } from 'lucide-react'
import { Message } from '../../store'
import { SourceCard } from './SourceCard'

interface MessageBubbleProps {
  message: Message
}

export function MessageBubble({ message }: MessageBubbleProps) {
  const [copied, setCopied] = useState(false)
  const isUser = message.role === 'user'

  const handleCopy = async () => {
    await navigator.clipboard.writeText(message.content)
    setCopied(true)
    setTimeout(() => setCopied(false), 2000)
  }

  if (isUser) {
    return (
      <div className="flex justify-end">
        <div className="max-w-[85%] group relative">
          <div className="bg-accent text-white px-4 py-3 rounded-2xl rounded-br-md">
            <p className="text-sm whitespace-pre-wrap">{message.content}</p>
          </div>
        </div>
      </div>
    )
  }

  return (
    <div className="flex items-start gap-3">
      <div className="w-8 h-8 rounded-full bg-accent/10 flex items-center justify-center flex-shrink-0 mt-1">
        <Shield className="w-4 h-4 text-accent" />
      </div>
      <div className="max-w-[85%] group relative">
        <div className="bg-dark-surface border border-dark-border px-4 py-3 rounded-2xl rounded-bl-md">
          {message.content ? (
            <div className="prose prose-invert prose-sm max-w-none text-text-primary">
              <ReactMarkdown rehypePlugins={[rehypeHighlight]}>
                {message.content}
              </ReactMarkdown>
            </div>
          ) : (
            message.isStreaming && (
              <span className="inline-block w-2 h-4 bg-accent/60 animate-pulse rounded-sm" />
            )
          )}
        </div>

        {/* Copy button on hover */}
        {message.content && (
          <button
            onClick={handleCopy}
            className="absolute -right-10 top-2 opacity-0 group-hover:opacity-100 transition-opacity p-1.5 rounded-lg hover:bg-dark-surface text-text-secondary hover:text-text-primary"
            title="Copy message"
          >
            {copied ? <Check className="w-4 h-4 text-green-400" /> : <Copy className="w-4 h-4" />}
          </button>
        )}

        {/* Source citations */}
        {message.sources && message.sources.length > 0 && (
          <div className="mt-3 space-y-2">
            {message.sources.map((source, i) => (
              <SourceCard key={i} source={source} index={i + 1} />
            ))}
          </div>
        )}
      </div>
    </div>
  )
}
