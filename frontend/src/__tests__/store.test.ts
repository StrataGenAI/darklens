import { describe, it, expect, beforeEach } from 'vitest'
import { useStore } from '../store'

describe('Zustand store', () => {
  beforeEach(() => {
    useStore.setState({
      messages: [],
      user: null,
      isAuthenticated: false,
      connected: false,
      conversations: [],
      activeSessionId: null,
      crawlJobs: [],
      threatFeed: [],
      isTyping: false,
      statusMessage: null,
    })
  })

  it('adds a message', () => {
    const msg = {
      id: '1',
      role: 'user' as const,
      content: 'test message',
      timestamp: new Date(),
    }
    useStore.getState().addMessage(msg)
    expect(useStore.getState().messages).toHaveLength(1)
    expect(useStore.getState().messages[0].content).toBe('test message')
  })

  it('appends to last assistant message', () => {
    useStore.getState().addMessage({
      id: '1',
      role: 'assistant',
      content: 'Hello',
      timestamp: new Date(),
    })
    useStore.getState().appendToLastMessage(' world')
    expect(useStore.getState().messages[0].content).toBe('Hello world')
  })

  it('clears messages', () => {
    useStore.getState().addMessage({
      id: '1',
      role: 'user',
      content: 'test',
      timestamp: new Date(),
    })
    useStore.getState().clearMessages()
    expect(useStore.getState().messages).toHaveLength(0)
  })

  it('sets user and marks authenticated', () => {
    const user = {
      id: 1,
      email: 'test@example.com',
      username: 'testuser',
      role: 'researcher',
      created_at: '2024-01-01T00:00:00Z',
    }
    useStore.getState().setUser(user, 'fake-token')
    expect(useStore.getState().isAuthenticated).toBe(true)
    expect(useStore.getState().user?.username).toBe('testuser')
  })

  it('logs out and clears auth', () => {
    useStore.getState().setUser(
      { id: 1, email: 'a@b.com', username: 'a', role: 'researcher', created_at: null },
      'token',
    )
    useStore.getState().logout()
    expect(useStore.getState().isAuthenticated).toBe(false)
    expect(useStore.getState().user).toBeNull()
  })

  it('sets connection status', () => {
    useStore.getState().setConnected(true)
    expect(useStore.getState().connected).toBe(true)
  })

  it('sets crawl jobs', () => {
    useStore.getState().setCrawlJobs([
      {
        id: 1,
        target_url: 'http://test.onion',
        depth: 1,
        status: 'running',
        pages_found: 5,
        pages_indexed: 3,
      },
    ])
    expect(useStore.getState().crawlJobs).toHaveLength(1)
  })
})
