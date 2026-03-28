import { useState, useEffect } from 'react'
import { api } from '../lib/api'

interface Stats {
  indexed: number
  threats: number
  active_crawls: number
}

export function useStats() {
  const [stats, setStats] = useState<Stats>({ indexed: 0, threats: 0, active_crawls: 0 })

  useEffect(() => {
    const fetchStats = async () => {
      try {
        const res = await api.get('/api/stats')
        setStats(res.data)
      } catch {
        // silently ignore — stats are non-critical
      }
    }

    fetchStats()
    const interval = setInterval(fetchStats, 10000)
    return () => clearInterval(interval)
  }, [])

  return stats
}
