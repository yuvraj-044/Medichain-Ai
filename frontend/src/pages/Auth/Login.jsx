import { useState } from 'react'
import { useNavigate, useLocation } from 'react-router-dom'
import { useAuth } from '../../contexts/AuthContext'
import {
  Building2,
  Pill,
  Lock,
  User,
  Mail,
  Eye,
  EyeOff,
  AlertCircle,
  CheckCircle,
  Loader2,
} from 'lucide-react'
import { clsx } from 'clsx'
import { Card, Button, Input, Alert } from '../../components/common'

export default function Login() {
  const navigate = useNavigate()
  const location = useLocation()
  const { login } = useAuth()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [rememberMe, setRememberMe] = useState(false)
  const [showPassword, setShowPassword] = useState(false)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)

  const from = location.state?.from?.pathname || '/'

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError(null)
    setLoading(true)

    try {
      await login(email, password, rememberMe)
      navigate(from, { replace: true })
    } catch (err) {
      setError(err.response?.data?.detail || 'Invalid email or password')
    } finally {
      setLoading(false)
    }
  }

  const handleDemoLogin = async (role) => {
    setError(null)
    setLoading(true)

    const demoCredentials = {
      admin: { email: 'admin@medichain.ai', password: 'demo123' },
      manager: { email: 'manager@medichain.ai', password: 'demo123' },
      staff: { email: 'staff@medichain.ai', password: 'demo123' },
    }

    try {
      await login(demoCredentials[role].email, demoCredentials[role].password, true)
      navigate(from, { replace: true })
    } catch (err) {
      setError(err.response?.data?.detail || 'Demo login failed')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-neutral-50 dark:bg-neutral-900 px-4">
      <div className="w-full max-w-md">
        {/* Logo */}
        <div className="text-center mb-8">
          <div className="inline-flex items-center justify-center w-16 h-16 rounded-2xl bg-primary-500 mb-4">
            <Building2 className="w-8 h-8 text-white" />
          </div>
          <h1 className="text-3xl font-bold text-neutral-900 dark:text-white">MediChain AI</h1>
          <p className="text-neutral-500 dark:text-neutral-400 mt-2">Healthcare Medicine Supply Intelligence</p>
        </div>

        {/* Login Card */}
        <Card className="p-8">
          <div className="mb-6">
            <h2 className="text-xl font-semibold text-neutral-900 dark:text-white">Welcome back</h2>
            <p className="text-neutral-500 dark:text-neutral-400 mt-1">Sign in to access your dashboard</p>
          </div>

          {error && (
            <Alert variant="danger" className="mb-6" onClose={() => setError(null)}>
              <AlertCircle className="w-5 h-5" />
              {error}
            </Alert>
          )}

          <form onSubmit={handleSubmit} className="space-y-5">
            <Input
              label="Email"
              type="email"
              name="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="Enter your email"
              leftIcon={<Mail className="w-4 h-4" />}
              required
              autoComplete="email"
              disabled={loading}
            />

            <Input
              label="Password"
              type={showPassword ? 'text' : 'password'}
              name="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Enter your password"
              leftIcon={<Lock className="w-4 h-4" />}
              rightIcon={
                <button
                  type="button"
                  onClick={() => setShowPassword(!showPassword)}
                  className="text-neutral-400 hover:text-neutral-600 dark:hover:text-neutral-300"
                >
                  {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                </button>
              }
              required
              autoComplete="current-password"
              disabled={loading}
            />

            <div className="flex items-center justify-between">
              <label className="flex items-center gap-2 cursor-pointer">
                <input
                  type="checkbox"
                  checked={rememberMe}
                  onChange={(e) => setRememberMe(e.target.checked)}
                  className="w-4 h-4 text-primary-500 border-neutral-300 rounded focus:ring-primary-500"
                />
                <span className="text-sm text-neutral-700 dark:text-neutral-300">Remember me</span>
              </label>
              <a href="/forgot-password" className="text-sm text-primary-600 hover:underline">Forgot password?</a>
            </div>

            <Button type="submit" className="w-full" loading={loading} leftIcon={loading ? <Loader2 className="w-4 h-4 animate-spin" /> : null}>
              {loading ? 'Signing in...' : 'Sign In'}
            </Button>
          </form>

          {/* Demo Accounts */}
          <div className="mt-8 pt-6 border-t border-neutral-200 dark:border-neutral-700">
            <p className="text-sm text-neutral-500 dark:text-neutral-400 text-center mb-4">Demo Accounts</p>
            <div className="grid grid-cols-3 gap-3">
              <button
                type="button"
                onClick={() => handleDemoLogin('admin')}
                disabled={loading}
                className="p-3 text-center border border-neutral-200 dark:border-neutral-700 rounded-lg hover:bg-primary-50 dark:hover:bg-primary-900/20 transition-colors disabled:opacity-50"
              >
                <div className="font-medium text-neutral-900 dark:text-white">Admin</div>
                <div className="text-xs text-neutral-500 dark:text-neutral-400">Full Access</div>
              </button>
              <button
                type="button"
                onClick={() => handleDemoLogin('manager')}
                disabled={loading}
                className="p-3 text-center border border-neutral-200 dark:border-neutral-700 rounded-lg hover:bg-primary-50 dark:hover:bg-primary-900/20 transition-colors disabled:opacity-50"
              >
                <div className="font-medium text-neutral-900 dark:text-white">Manager</div>
                <div className="text-xs text-neutral-500 dark:text-neutral-400">Network Manager</div>
              </button>
              <button
                type="button"
                onClick={() => handleDemoLogin('staff')}
                disabled={loading}
                className="p-3 text-center border border-neutral-200 dark:border-neutral-700 rounded-lg hover:bg-primary-50 dark:hover:bg-primary-900/20 transition-colors disabled:opacity-50"
              >
                <div className="font-medium text-neutral-900 dark:text-white">Staff</div>
                <div className="text-xs text-neutral-500 dark:text-neutral-400">Pharmacy Staff</div>
              </button>
            </div>
          </div>
        </Card>

        {/* Footer */}
        <div className="text-center mt-6 text-sm text-neutral-500 dark:text-neutral-400">
          <p>MediChain AI - Hackathon Prototype</p>
          <p className="mt-1">Built with React, FastAPI, and AI/ML</p>
        </div>
      </div>
    </div>
  )
}