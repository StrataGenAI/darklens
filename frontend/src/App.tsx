import { useState } from 'react'
import { Sidebar } from './components/Sidebar/Sidebar'
import { ChatWindow } from './components/Chat/ChatWindow'
import { ThreatFeed } from './components/Dashboard/ThreatFeed'

export default function App() {
  const [showThreatFeed, setShowThreatFeed] = useState(false)

  return (
    <div className="flex h-screen w-screen overflow-hidden bg-dark-bg">
      {/* Sidebar — fixed 260px */}
      <Sidebar />

      {/* Main chat area — flex-1 */}
      <main className="flex-1 flex flex-col min-w-0">
        <ChatWindow
          onToggleThreatFeed={() => setShowThreatFeed(!showThreatFeed)}
          showThreatFeed={showThreatFeed}
        />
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
