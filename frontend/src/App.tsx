import { useState, useEffect } from 'react'
import { Sidebar } from './components/Sidebar/Sidebar'
import { ChatWindow } from './components/Chat/ChatWindow'
import { ThreatFeed } from './components/Dashboard/ThreatFeed'
import { NetworkGraph } from './components/Dashboard/NetworkGraph'
import { LoginPage } from './pages/LoginPage'
import { useStore } from './store'
import { api } from './lib/api'

export default function App() {
  const [showThreatFeed, setShowThreatFeed] = useState(false)
  const [showGraph, setShowGraph] = useState(false)
  const [graphData, setGraphData] = useState<{ nodes: any[]; links: any[] }>({ nodes: [], links: [] })
  const { isAuthenticated, setUser, logout } = useStore()
  const [authChecked, setAuthChecked] = useState(false)

  useEffect(() => {
    const token = localStorage.getItem('darklens_token')
    if (token) {
      api
        .get('/api/auth/me')
        .then((res) => {
          setUser(res.data, token)
        })
        .catch(() => {
          logout()
        })
        .finally(() => setAuthChecked(true))
    } else {
      setAuthChecked(true)
    }
  }, [])

  useEffect(() => {
    if (!showGraph) return
    api
      .get('/api/graph')
      .then((res) => setGraphData(res.data))
      .catch(() => {})
  }, [showGraph])

  if (!authChecked) {
    return (
      <div className="flex h-screen w-screen items-center justify-center bg-dark-bg">
        <div className="w-6 h-6 border-2 border-accent border-t-transparent rounded-full animate-spin" />
      </div>
    )
  }

  if (!isAuthenticated) {
    return <LoginPage />
  }

  return (
    <div className="flex h-screen w-screen overflow-hidden bg-dark-bg">
      {/* Sidebar — fixed 260px */}
      <Sidebar />

      {/* Main chat area — flex-1 */}
      <main className="flex-1 flex flex-col min-w-0">
        <ChatWindow
          onToggleThreatFeed={() => setShowThreatFeed(!showThreatFeed)}
          showThreatFeed={showThreatFeed}
          onToggleGraph={() => setShowGraph(!showGraph)}
          showGraph={showGraph}
        />

        {/* Graph overlay */}
        {showGraph && (
          <div className="px-4 pb-4">
            <NetworkGraph
              nodes={graphData.nodes}
              links={graphData.links}
              height={350}
            />
          </div>
        )}
      </main>

      {/* Threat feed drawer — 320px, toggleable */}
      {showThreatFeed && (
        <aside className="w-80 border-l border-dark-border bg-dark-surface flex-shrink-0 overflow-y-auto">
          <ThreatFeed onClose={() => setShowThreatFeed(false)} />
        </aside>
      )}
    </div>
  )
}
