import { useState, useEffect } from 'react'
import * as Dialog from '@radix-ui/react-dialog'
import { X, User, Sliders, Info, LogOut } from 'lucide-react'
import { useStore } from '../../store'

interface SettingsModalProps {
  open: boolean
  onClose: () => void
}

interface Preferences {
  defaultCrawlDepth: number
  defaultSeverityFilter: number
}

function loadPreferences(): Preferences {
  try {
    const saved = localStorage.getItem('darklens_preferences')
    if (saved) return JSON.parse(saved)
  } catch {}
  return { defaultCrawlDepth: 2, defaultSeverityFilter: 4 }
}

function savePreferences(prefs: Preferences) {
  localStorage.setItem('darklens_preferences', JSON.stringify(prefs))
}

export function SettingsModal({ open, onClose }: SettingsModalProps) {
  const { user, logout } = useStore()
  const [tab, setTab] = useState<'profile' | 'preferences' | 'about'>('profile')
  const [prefs, setPrefs] = useState(loadPreferences)

  useEffect(() => {
    savePreferences(prefs)
  }, [prefs])

  const handleLogout = () => {
    logout()
    onClose()
  }

  return (
    <Dialog.Root open={open} onOpenChange={(o) => !o && onClose()}>
      <Dialog.Portal>
        <Dialog.Overlay className="fixed inset-0 bg-black/60 z-50" />
        <Dialog.Content className="fixed top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-full max-w-md bg-dark-surface border border-dark-border rounded-xl z-50 shadow-2xl">
          {/* Header */}
          <div className="flex items-center justify-between px-5 py-4 border-b border-dark-border">
            <Dialog.Title className="text-sm font-semibold text-text-primary">
              Settings
            </Dialog.Title>
            <Dialog.Close asChild>
              <button className="text-text-secondary hover:text-text-primary transition-colors">
                <X className="w-4 h-4" />
              </button>
            </Dialog.Close>
          </div>

          {/* Tabs */}
          <div className="flex border-b border-dark-border">
            {[
              { key: 'profile' as const, icon: User, label: 'Profile' },
              { key: 'preferences' as const, icon: Sliders, label: 'Preferences' },
              { key: 'about' as const, icon: Info, label: 'About' },
            ].map(({ key, icon: Icon, label }) => (
              <button
                key={key}
                onClick={() => setTab(key)}
                className={`flex-1 flex items-center justify-center gap-1.5 py-2.5 text-xs transition-colors ${
                  tab === key
                    ? 'text-accent border-b-2 border-accent'
                    : 'text-text-secondary hover:text-text-primary'
                }`}
              >
                <Icon className="w-3.5 h-3.5" />
                {label}
              </button>
            ))}
          </div>

          {/* Content */}
          <div className="p-5 min-h-[200px]">
            {tab === 'profile' && (
              <div className="space-y-4">
                <div className="space-y-3">
                  <Field label="Username" value={user?.username || 'N/A'} />
                  <Field label="Email" value={user?.email || 'N/A'} />
                  <Field label="Role" value={user?.role || 'researcher'} />
                </div>
                <button
                  onClick={handleLogout}
                  className="flex items-center gap-2 px-4 py-2 rounded-lg border border-red-500/30 text-red-400 hover:bg-red-500/10 text-xs transition-colors"
                >
                  <LogOut className="w-3.5 h-3.5" />
                  Sign Out
                </button>
              </div>
            )}

            {tab === 'preferences' && (
              <div className="space-y-5">
                <div>
                  <label className="text-xs text-text-secondary mb-2 block">
                    Default Crawl Depth ({prefs.defaultCrawlDepth})
                  </label>
                  <input
                    type="range"
                    min={1}
                    max={5}
                    value={prefs.defaultCrawlDepth}
                    onChange={(e) =>
                      setPrefs((p) => ({ ...p, defaultCrawlDepth: parseInt(e.target.value) }))
                    }
                    className="w-full accent-accent"
                  />
                  <div className="flex justify-between text-[9px] text-text-secondary mt-1">
                    <span>1 (shallow)</span>
                    <span>5 (deep)</span>
                  </div>
                </div>

                <div>
                  <label className="text-xs text-text-secondary mb-2 block">
                    Threat Feed Min Severity ({prefs.defaultSeverityFilter})
                  </label>
                  <input
                    type="range"
                    min={1}
                    max={10}
                    value={prefs.defaultSeverityFilter}
                    onChange={(e) =>
                      setPrefs((p) => ({ ...p, defaultSeverityFilter: parseInt(e.target.value) }))
                    }
                    className="w-full accent-accent"
                  />
                  <div className="flex justify-between text-[9px] text-text-secondary mt-1">
                    <span>1 (all)</span>
                    <span>10 (critical only)</span>
                  </div>
                </div>
              </div>
            )}

            {tab === 'about' && (
              <div className="space-y-3">
                <Field label="Version" value="1.0.0" />
                <Field label="Engine" value="LangGraph + Claude" />
                <p className="text-[10px] text-text-secondary leading-relaxed mt-4">
                  DarkLens is designed exclusively for authorized security research,
                  threat intelligence, and incident response. Misuse for illegal activities
                  is strictly prohibited.
                </p>
              </div>
            )}
          </div>
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  )
}

function Field({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex items-center justify-between py-2 px-3 rounded-lg bg-dark-bg border border-dark-border">
      <span className="text-xs text-text-secondary">{label}</span>
      <span className="text-xs text-text-primary font-medium">{value}</span>
    </div>
  )
}
