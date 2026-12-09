import { useState, useEffect } from 'react'
import { useNavigate, useLocation } from 'react-router-dom'
import { useAuth } from '../../contexts/AuthContext'
import {
  Activity,
  Lock,
  Mail,
  Eye,
  EyeOff,
  AlertCircle,
  Loader2,
  ArrowRight,
  ShieldCheck,
  Building2,
  Cpu,
  Radio,
} from 'lucide-react'
import { Input, Button, Alert } from '../../components/common'
import axios from 'axios'

const DEMO_ACCOUNTS = [
  {
    key: 'superadmin',
    label: 'Super Admin',
    role: 'SUPER_ADMIN',
    email: 'superadmin@medichain.ai',
    password: 'superadmin123',
    scope: 'Full network & system control',
  },
  {
    key: 'networkadmin',
    label: 'Network Admin',
    role: 'NETWORK_ADMIN',
    email: 'networkadmin@medichain.ai',
    password: 'networkadmin123',
    scope: 'Approvals, transfers, simulations',
  },
  {
    key: 'hospitalmgr',
    label: 'Hospital Manager',
    role: 'HOSPITAL_MANAGER',
    email: 'hospitalmgr@medichain.ai',
    password: 'hospitalmgr123',
    scope: 'Facility inventory & transfers',
  },
  {
    key: 'pharmacist',
    label: 'Pharmacy Staff',
    role: 'PHARMACY_STAFF',
    email: 'pharmacist@medichain.ai',
    password: 'pharmacist123',
    scope: 'Batch stock & daily dispensing',
  },
  {
    key: 'viewer',
    label: 'Clinical Viewer',
    role: 'VIEWER',
    email: 'viewer@medichain.ai',
    password: 'viewer123',
    scope: 'Read-only telemetry & maps',
  },
]

export default function Login() {
  const navigate = useNavigate()
  const location = useLocation()
  const { login, isAuthenticated } = useAuth()

  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [rememberMe, setRememberMe] = useState(true)
  const [showPassword, setShowPassword] = useState(false)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)
  const [healthInfo, setHealthInfo] = useState(null)

  const from = location.state?.from?.pathname || '/'

  useEffect(() => {
    if (isAuthenticated) {
      navigate(from, { replace: true })
    }
  }, [isAuthenticated, navigate, from])

  useEffect(() => {
    axios
      .get('/health')
      .then((res) => setHealthInfo(res.data))
      .catch(() => {})
  }, [])

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError(null)
    setLoading(true)
    try {
      await login(email, password, rememberMe)
      navigate(from, { replace: true })
    } catch (err) {
      setError(err.response?.data?.detail || 'Invalid credentials. Check email and password.')
    } finally {
      setLoading(false)
    }
  }

  const handleDemoLogin = async (account) => {
    setError(null)
    setEmail(account.email)
    setPassword(account.password)
    setLoading(true)
    try {
      await login(account.email, account.password, true)
      navigate(from, { replace: true })
    } catch (err) {
      setError(err.response?.data?.detail || 'Demo login failed. Ensure backend is running.')
    } finally {
      setLoading(false)
    }
  }

  const hospitalCount =
    healthInfo?.checks?.find((c) => c.name === 'database')?.details?.hospital_count ?? 11

  return (
    <div className="min-h-screen bg-neutral-50 dark:bg-neutral-950 text-neutral-900 dark:text-neutral-50 bg-telemetry-grid grid grid-cols-1 lg:grid-cols-12">
      {/* Left Editorial Telemetry Manifesto */}
      <div className="lg:col-span-7 p-8 sm:p-12 lg:p-16 flex flex-col justify-between border-b lg:border-b-0 lg:border-r border-neutral-200 dark:border-neutral-800 bg-neutral-0/75 dark:bg-neutral-900/75 backdrop-blur-sm">
        <div>
          <div className="flex items-center justify-between gap-4">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 rounded-md bg-primary-500 dark:bg-success-400 flex items-center justify-center">
                <Activity className="w-5 h-5 text-white dark:text-neutral-950" />
              </div>
              <div>
                <div className="font-display font-bold text-lg tracking-tight">
                  MEDICHAIN<span className="text-danger-500">.AI</span>
                </div>
                <div className="font-mono text-[10px] uppercase tracking-widest text-neutral-500">
                  Bio-Supply Telemetry & Redistribution
                </div>
              </div>
            </div>

            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-sm border border-neutral-200 dark:border-neutral-700 bg-neutral-50 dark:bg-neutral-950 font-mono text-[11px]">
              <Radio className="w-3.5 h-3.5 text-success-500 animate-pulse" />
              <span>{healthInfo?.status === 'healthy' ? 'BACKEND ONLINE' : 'CONNECTING...'}</span>
            </div>
          </div>

          <div className="mt-14 max-w-2xl">
            <div className="font-mono text-xs uppercase tracking-[0.2em] text-primary-500 dark:text-success-400 mb-4">
              Clinical Logistics Operating System
            </div>
            <h1 className="font-display text-4xl sm:text-5xl font-bold tracking-tight leading-[1.06] text-neutral-900 dark:text-neutral-50">
              Zero preventable stockouts across every hospital ward.
            </h1>
            <p className="mt-5 text-base sm:text-lg text-neutral-600 dark:text-neutral-400 leading-relaxed">
              Deterministic demand forecasting, FEFO expiry prevention, protected-stock redistribution matching, EOQ procurement planning, and isolated crisis stress-testing in one unified ledger.
            </p>
          </div>
        </div>

        {/* Live Telemetry Specs Strip */}
        <div className="mt-12 grid grid-cols-1 sm:grid-cols-3 border border-neutral-200 dark:border-neutral-800 rounded-md overflow-hidden bg-neutral-50 dark:bg-neutral-950/70 divide-y sm:divide-y-0 sm:divide-x divide-neutral-200 dark:divide-neutral-800">
          <div className="p-5">
            <div className="flex items-center gap-2 font-mono text-[11px] uppercase tracking-wider text-neutral-500">
              <Building2 className="w-3.5 h-3.5 text-primary-500 dark:text-success-400" />
              Connected Facilities
            </div>
            <div className="font-display text-3xl font-bold tabular-nums mt-2">{hospitalCount}</div>
            <div className="text-xs text-neutral-500 mt-1">Regional & teaching hospitals</div>
          </div>
          <div className="p-5">
            <div className="flex items-center gap-2 font-mono text-[11px] uppercase tracking-wider text-neutral-500">
              <Cpu className="w-3.5 h-3.5 text-info-500 dark:text-info-400" />
              Forecast Ensemble
            </div>
            <div className="font-display text-3xl font-bold tabular-nums mt-2">4 Models</div>
            <div className="text-xs text-neutral-500 mt-1">SMA · WMA · Holt-Winters · AR(1)</div>
          </div>
          <div className="p-5">
            <div className="flex items-center gap-2 font-mono text-[11px] uppercase tracking-wider text-neutral-500">
              <ShieldCheck className="w-3.5 h-3.5 text-danger-500" />
              Safety Protocol
            </div>
            <div className="font-display text-3xl font-bold tabular-nums mt-2">FEFO + 7d</div>
            <div className="text-xs text-neutral-500 mt-1">Donor protected stock lock</div>
          </div>
        </div>
      </div>

      {/* Right Operator Sign-In Panel */}
      <div className="lg:col-span-5 p-8 sm:p-12 flex flex-col justify-center">
        <div className="w-full max-w-md mx-auto">
          <div className="mb-8">
            <div className="font-mono text-xs uppercase tracking-widest text-neutral-500">
              Operator Authentication
            </div>
            <h2 className="font-display text-2xl font-bold mt-1">Sign in to Command</h2>
          </div>

          {error && (
            <Alert variant="danger" className="mb-6" onClose={() => setError(null)}>
              <AlertCircle className="w-4 h-4" />
              <span>{error}</span>
            </Alert>
          )}

          <form onSubmit={handleSubmit} className="space-y-4">
            <Input
              label="Operator Email"
              type="email"
              name="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="superadmin@medichain.ai"
              leftIcon={<Mail className="w-4 h-4" />}
              required
              autoComplete="email"
              disabled={loading}
            />

            <Input
              label="Passphrase"
              type={showPassword ? 'text' : 'password'}
              name="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Enter passphrase"
              leftIcon={<Lock className="w-4 h-4" />}
              rightIcon={
                <button
                  type="button"
                  onClick={() => setShowPassword(!showPassword)}
                  className="text-neutral-400 hover:text-neutral-700 dark:hover:text-neutral-200"
                >
                  {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                </button>
              }
              required
              autoComplete="current-password"
              disabled={loading}
            />

            <div className="flex items-center justify-between pt-1">
              <label className="flex items-center gap-2 cursor-pointer">
                <input
                  type="checkbox"
                  checked={rememberMe}
                  onChange={(e) => setRememberMe(e.target.checked)}
                  className="w-4 h-4 accent-primary-500 rounded"
                />
                <span className="text-xs text-neutral-600 dark:text-neutral-400">
                  Keep session persistent
                </span>
              </label>
            </div>

            <Button
              type="submit"
              className="w-full py-2.5"
              disabled={loading}
              leftIcon={loading ? <Loader2 className="w-4 h-4 animate-spin" /> : null}
            >
              {loading ? 'Authenticating...' : 'Enter Command Center'}
              {!loading && <ArrowRight className="w-4 h-4 ml-1" />}
            </Button>
          </form>

          {/* 1-Click Seeded Operator Presets */}
          <div className="mt-8 pt-6 border-t border-neutral-200 dark:border-neutral-800">
            <div className="flex items-center justify-between mb-3">
              <span className="font-mono text-[11px] uppercase tracking-wider text-neutral-500">
                1-Click Demo Clearance
              </span>
              <span className="font-mono text-[10px] text-neutral-400">SQLite Seeded</span>
            </div>

            <div className="space-y-2">
              {DEMO_ACCOUNTS.map((acc) => (
                <button
                  key={acc.key}
                  type="button"
                  disabled={loading}
                  onClick={() => handleDemoLogin(acc)}
                  className="w-full text-left px-3.5 py-2.5 rounded-md border border-neutral-200 dark:border-neutral-800 bg-neutral-0 dark:bg-neutral-900 hover:border-primary-500 dark:hover:border-success-400 transition-colors flex items-center justify-between gap-3 group disabled:opacity-50"
                >
                  <div className="min-w-0">
                    <div className="flex items-center gap-2">
                      <span className="text-xs font-semibold text-neutral-900 dark:text-neutral-100">
                        {acc.label}
                      </span>
                      <span className="font-mono text-[10px] px-1.5 py-0.5 rounded bg-neutral-100 dark:bg-neutral-800 text-neutral-600 dark:text-neutral-300">
                        {acc.role}
                      </span>
                    </div>
                    <div className="font-mono text-[11px] text-neutral-500 dark:text-neutral-400 truncate mt-0.5">
                      {acc.email} · {acc.scope}
                    </div>
                  </div>
                  <ArrowRight className="w-3.5 h-3.5 text-neutral-400 group-hover:text-primary-500 dark:group-hover:text-success-400 flex-shrink-0" />
                </button>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
