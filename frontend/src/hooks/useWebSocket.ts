import { useEffect, useRef, useCallback } from 'react'
import { useStore } from '../store'

interface WSMessage {
  type: 'token' | 'sources' | 'status' | 'end' | 'error'
  data: any
}

export function useWebSocket(sessionId: string | null) {
  const wsRef = useRef<WebSocket | null>(null)
  const reconnectTimeoutRef = useRef<ReturnType<typeof setTimeout>>()
  const reconnectAttempts = useRef(0)
  const pendingRef = useRef<string | null>(null)

  const {
    setConnected,
    appendToLastMessage,
    setMessageSources,
    finishStreaming,
    setIsTyping,
    setStatusMessage,
    messages,
  } = useStore()

  const connect = useCallback(() => {
    if (!sessionId) return

    // Close existing connection if any
    if (wsRef.current) {
      wsRef.current.onclose = null
      wsRef.current.close()
    }

    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
    const host = window.location.host
    const url = `${protocol}//${host}/ws/chat/${sessionId}`

    const ws = new WebSocket(url)
    wsRef.current = ws

    ws.onopen = () => {
      setConnected(true)
      reconnectAttempts.current = 0
      // Flush any pending message that was sent before the connection was ready
      if (pendingRef.current) {
        ws.send(JSON.stringify({ content: pendingRef.current }))
        pendingRef.current = null
      }
    }

    ws.onmessage = (event) => {
      const msg: WSMessage = JSON.parse(event.data)
      const lastMsg = useStore.getState().messages
      const lastAssistant = lastMsg[lastMsg.length - 1]

      switch (msg.type) {
        case 'token':
          setIsTyping(false)
          appendToLastMessage(msg.data)
          break

        case 'sources':
          if (lastAssistant) {
            setMessageSources(lastAssistant.id, msg.data)
          }
          break

        case 'status':
          setStatusMessage(msg.data)
          break

        case 'end':
          setIsTyping(false)
          setStatusMessage(null)
          if (lastAssistant) {
            finishStreaming(lastAssistant.id)
          }
          break

        case 'error':
          setIsTyping(false)
          setStatusMessage(null)
          if (lastAssistant) {
            appendToLastMessage(`\n\n⚠️ ${msg.data}`)
            finishStreaming(lastAssistant.id)
          }
          console.error('WS error:', msg.data)
          break
      }
    }

    ws.onclose = () => {
      setConnected(false)
      // Exponential backoff reconnect
      const delay = Math.min(1000 * 2 ** reconnectAttempts.current, 30000)
      reconnectTimeoutRef.current = setTimeout(() => {
        reconnectAttempts.current++
        connect()
      }, delay)
    }

    ws.onerror = () => {
      ws.close()
    }
  }, [sessionId, setConnected, appendToLastMessage, setMessageSources, finishStreaming, setIsTyping, setStatusMessage])

  useEffect(() => {
    connect()
    return () => {
      if (reconnectTimeoutRef.current) {
        clearTimeout(reconnectTimeoutRef.current)
      }
      if (wsRef.current) {
        wsRef.current.onclose = null
        wsRef.current.close()
      }
    }
  }, [connect])

  const sendMessage = useCallback((content: string) => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify({ content }))
    } else {
      // Queue the message — it will be sent when the connection opens
      pendingRef.current = content
    }
  }, [])

  return { sendMessage }
}
