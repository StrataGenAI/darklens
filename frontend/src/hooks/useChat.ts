import { useCallback } from 'react'
import { useStore, Message } from '../store'
import { useWebSocket } from './useWebSocket'

function generateId(): string {
  return Math.random().toString(36).substring(2, 12)
}

export function useChat() {
  const {
    messages,
    addMessage,
    setIsTyping,
    activeSessionId,
    clearMessages,
    setActiveSessionId,
  } = useStore()

  const { sendMessage: wsSend } = useWebSocket(activeSessionId)

  const sendMessage = useCallback(
    (content: string) => {
      if (!content.trim()) return

      // Ensure we have a session
      let sessionId = activeSessionId
      if (!sessionId) {
        sessionId = `session-${generateId()}`
        setActiveSessionId(sessionId)
      }

      // Add user message
      const userMsg: Message = {
        id: generateId(),
        role: 'user',
        content: content.trim(),
        timestamp: new Date(),
      }
      addMessage(userMsg)

      // Add placeholder for assistant response
      const assistantMsg: Message = {
        id: generateId(),
        role: 'assistant',
        content: '',
        isStreaming: true,
        timestamp: new Date(),
      }
      addMessage(assistantMsg)
      setIsTyping(true)

      // Send via WebSocket
      wsSend(content.trim())
    },
    [activeSessionId, setActiveSessionId, addMessage, setIsTyping, wsSend]
  )

  const startNewChat = useCallback(() => {
    clearMessages()
    const sessionId = `session-${generateId()}`
    setActiveSessionId(sessionId)
  }, [clearMessages, setActiveSessionId])

  return {
    messages,
    sendMessage,
    startNewChat,
    activeSessionId,
  }
}
