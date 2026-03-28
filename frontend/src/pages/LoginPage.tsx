import { useState } from 'react'
import { Shield } from 'lucide-react'
import { LoginForm } from '../components/Auth/LoginForm'
import { RegisterForm } from '../components/Auth/RegisterForm'

export function LoginPage() {
  const [mode, setMode] = useState<'login' | 'register'>('login')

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
        </div>

        {/* Footer */}
        <p className="text-text-secondary text-[10px] text-center mt-4">
          Authorized security research use only
        </p>
      </div>
    </div>
  )
}
