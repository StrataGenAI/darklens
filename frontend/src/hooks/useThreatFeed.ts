import { useEffect } from 'react'
import { api } from '../lib/api'
import { useStore } from '../store'

export function useThreatFeed() {
  const setThreatFeed = useStore((s) => s.setThreatFeed)

  useEffect(() => {
    const fetchFeed = async () => {
      try {
        const res = await api.get('/api/threats/feed')
        setThreatFeed(res.data)
      } catch {
        // silently ignore
      }
    }

    fetchFeed()
    const interval = setInterval(fetchFeed, 15000)
    return () => clearInterval(interval)
  }, [setThreatFeed])
}
