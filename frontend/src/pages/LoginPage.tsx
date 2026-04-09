import { useState } from 'react'
import { Shield, Zap } from 'lucide-react'
import { LoginForm } from '../components/Auth/LoginForm'
import { RegisterForm } from '../components/Auth/RegisterForm'
import { useStore } from '../store'
import { api } from '../lib/api'

export function LoginPage() {
  const [mode, setMode] = useState<'login' | 'register'>('login')
  const setUser = useStore((s) => s.setUser)
  const [demoLoading, setDemoLoading] = useState(false)

  const handleDemoLogin = async () => {
    setDemoLoading(true)
    try {
      // Debug mode returns dev-researcher without a real token
      const res = await api.get('/api/auth/me')
      setUser(res.data, 'demo')
    } catch {
      // If /me fails without token, set a dummy user for debug mode
      setUser(
        { id: 0, email: 'dev@darklens.local', username: 'dev-researcher', role: 'researcher', created_at: null },
        'demo'
      )
    } finally {
      setDemoLoading(false)
    }
  }

  return (
    <div className="flex h-screen w-screen items-center justify-center bg-dark-bg">
      <div className="w-full max-w-sm mx-4">
        {/* Logo */}
        <div className="flex flex-col items-center mb-8">
          <div className="w-12 h-12 bg-accent/10 rounded-xl flex items-center justify-center mb-4">
            <Shield className="w-6 h-6 text-accent" />
          </div>
          <h1 className="text-xl font-bold text-text-primary">DarkLens</h1>
          <p className="text-text-secondary text-xs mt-1">
            AI-Powered Threat Intelligence
          </p>
        </div>

        {/* Form Card */}
        <div className="bg-dark-surface border border-dark-border rounded-xl p-6">
          <h2 className="text-text-primary text-sm font-medium mb-4">
            {mode === 'login' ? 'Sign in to your account' : 'Create a new account'}
          </h2>

          {mode === 'login' ? (
            <LoginForm onSwitchToRegister={() => setMode('register')} />
          ) : (
            <RegisterForm onSwitchToLogin={() => setMode('login')} />
          )}

          {/* Demo Login */}
          <div className="mt-4 pt-4 border-t border-dark-border">
            <button
              onClick={handleDemoLogin}
              disabled={demoLoading}
              className="w-full flex items-center justify-center gap-2 py-2.5 rounded-lg border border-dark-border hover:border-accent/40 hover:bg-accent/5 text-text-secondary hover:text-text-primary text-xs transition-all disabled:opacity-50"
            >
              <Zap className="w-3.5 h-3.5" />
              Demo Login (no credentials)
            </button>
          </div>
        </div>

        {/* Footer */}
        <p className="text-text-secondary text-[10px] text-center mt-4">
          Authorized security research use only
        </p>
      </div>
    </div>
  )
}
