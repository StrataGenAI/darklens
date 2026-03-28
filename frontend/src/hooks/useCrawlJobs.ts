import { useEffect, useRef } from 'react'
import { useStore } from '../store'
import { api } from '../lib/api'

const POLL_INTERVAL = 5000

export function useCrawlJobs() {
  const { crawlJobs, setCrawlJobs } = useStore()
  const intervalRef = useRef<ReturnType<typeof setInterval>>()

  useEffect(() => {
    const fetchJobs = async () => {
      try {
        const response = await api.get('/api/crawl')
        setCrawlJobs(response.data)
      } catch (err) {
        // Silently ignore polling errors
      }
    }

    fetchJobs()
    intervalRef.current = setInterval(fetchJobs, POLL_INTERVAL)

    return () => {
      if (intervalRef.current) {
        clearInterval(intervalRef.current)
      }
    }
  }, [setCrawlJobs])

  const hasActiveJobs = crawlJobs.some(
    (j) => j.status === 'pending' || j.status === 'running'
  )

  return { crawlJobs, hasActiveJobs }
}
