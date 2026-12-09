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

const IS_DEMO_ENABLED =
  import.meta.env.DEV || import.meta.env.VITE_ENABLE_DEMO_PANEL === 'true'

const DEMO_ACCOUNTS = [
  {
    key: 'superadmin',
    label: 'System Administrator',
    role: 'SUPER_ADMIN',
    email: 'superadmin@medichain.ai',
    password: import.meta.env.VITE_DEMO_PASSWORD_SYSTEM_ADMIN || 'superadmin123',
    scope: 'Full platform, hospitals & user administration',
  },
  {
    key: 'hospitalmgr',
    label: 'Hospital Administrator',
    role: 'HOSPITAL_MANAGER',
    email: 'hospitalmgr@medichain.ai',
    password: import.meta.env.VITE_DEMO_PASSWORD_HOSPITAL_ADMIN || 'hospitalmgr123',
    scope: 'City General Hospital · alerts, inventory & approvals',
  },
  {
    key: 'pharmacist',
    label: 'Inventory Manager',
    role: 'PHARMACY_STAFF',
    email: 'pharmacist@medichain.ai',
    password: import.meta.env.VITE_DEMO_PASSWORD_INVENTORY_MANAGER || 'pharmacist123',
    scope: 'City General Hospital · batches, dispensing & receipt',
  },
  {
    key: 'procurement',
    label: 'Procurement Officer',
    role: 'PROCUREMENT_OFFICER',
    email: 'procurement@medichain.ai',
    password: import.meta.env.VITE_DEMO_PASSWORD_PROCUREMENT_OFFICER || 'procurement123',
    scope: 'Suppliers, purchase plans & transfer comparison',
  },
  {
    key: 'networkadmin',
    label: 'Network Coordinator',
    role: 'NETWORK_ADMIN',
    email: 'networkadmin@medichain.ai',
    password: import.meta.env.VITE_DEMO_PASSWORD_NETWORK_ADMIN || 'networkadmin123',
    scope: 'Network approvals, transfers & simulations',
  },
  {
    key: 'viewer',
    label: 'Clinical Viewer',
    role: 'VIEWER',
    email: 'viewer@medichain.ai',
    password: import.meta.env.VITE_DEMO_PASSWORD_VIEWER || 'viewer123',
    scope: 'Read-only facility overview & reports',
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
    <div className="min-h-screen bg-[#FAF7F2] text-[#221A1D] grid grid-cols-1 lg:grid-cols-12">
      {/* Left Deep Burgundy Editorial Manifesto */}
      <div className="lg:col-span-7 p-8 sm:p-12 lg:p-16 flex flex-col justify-between bg-[#542B35] text-[#FAF7F2]">
        <div>
          <div className="flex items-center justify-between gap-4 flex-wrap">
            <div className="flex items-center gap-3.5">
              <div className="w-11 h-11 rounded-xl bg-[#C87555] flex items-center justify-center">
                <Activity className="w-5 h-5 text-white" />
              </div>
              <div>
                <div className="font-display font-bold text-xl tracking-tight text-white">
                  MediChain <span className="text-[#D6A34D]">AI</span>
                </div>
                <div className="text-xs text-[#F0E5D8]/75">
                  Clinical Supply Chain Intelligence Network
                </div>
              </div>
            </div>

            <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-xl border border-white/15 bg-[#44212A] text-xs font-medium text-[#F0E5D8]">
              <Radio className="w-3.5 h-3.5 text-[#D6A34D]" />
              <span>{healthInfo?.status === 'healthy' ? 'Network Online' : 'Connecting...'}</span>
            </div>
          </div>

          <div className="mt-14 max-w-2xl">
            <div className="text-xs font-semibold uppercase tracking-[0.18em] text-[#D6A34D] mb-4">
              Multi-Hospital Logistics Architecture
            </div>
            <h1 className="font-display text-3xl sm:text-5xl font-bold tracking-tight leading-[1.12] text-white">
              Zero preventable stockouts across every hospital ward.
            </h1>
            <p className="mt-5 text-base sm:text-lg text-[#F0E5D8]/85 leading-relaxed">
              Deterministic demand forecasting, FEFO expiry governance, protected-stock redistribution matching, EOQ procurement planning, and isolated crisis stress-testing in one unified editorial platform.
            </p>
          </div>
        </div>

        {/* Bottom Warm Burgundy Metrics Strip */}
        <div className="mt-12 grid grid-cols-1 sm:grid-cols-3 border border-white/15 rounded-2xl overflow-hidden bg-[#44212A] divide-y sm:divide-y-0 sm:divide-x divide-white/10">
          <div className="p-5">
            <div className="flex items-center gap-2 text-xs font-medium uppercase tracking-wider text-[#F0E5D8]/75">
              <Building2 className="w-4 h-4 text-[#D6A34D]" />
              Connected Facilities
            </div>
            <div className="font-display text-3xl font-bold tabular-nums text-white mt-2">
              {hospitalCount}
            </div>
            <div className="text-xs text-[#F0E5D8]/70 mt-1">Regional & teaching hospitals</div>
          </div>
          <div className="p-5">
            <div className="flex items-center gap-2 text-xs font-medium uppercase tracking-wider text-[#F0E5D8]/75">
              <Cpu className="w-4 h-4 text-[#C87555]" />
              Forecast Ensemble
            </div>
            <div className="font-display text-3xl font-bold tabular-nums text-white mt-2">
              4 Models
            </div>
            <div className="text-xs text-[#F0E5D8]/70 mt-1">SMA · WMA · Holt-Winters · AR(1)</div>
          </div>
          <div className="p-5">
            <div className="flex items-center gap-2 text-xs font-medium uppercase tracking-wider text-[#F0E5D8]/75">
              <ShieldCheck className="w-4 h-4 text-[#D6A34D]" />
              Safety Protocol
            </div>
            <div className="font-display text-3xl font-bold tabular-nums text-white mt-2">
              FEFO + 7d
            </div>
            <div className="text-xs text-[#F0E5D8]/70 mt-1">Protected donor stock buffer</div>
          </div>
        </div>
      </div>

      {/* Right Ivory Sign-In Workspace */}
      <div className="lg:col-span-5 p-6 sm:p-10 lg:p-12 flex flex-col justify-center bg-[#FAF7F2]">
        <div className="w-full max-w-md mx-auto bg-white border border-[#E4D9CB] rounded-2xl p-6 sm:p-8 shadow-sm">
          <div className="mb-6">
            <div className="text-xs font-semibold uppercase tracking-[0.14em] text-[#C87555]">
              Authorized Access
            </div>
            <h2 className="font-display text-2xl font-bold text-[#221A1D] mt-1">
              Sign in to MediChain AI
            </h2>
          </div>

          {error && (
            <Alert variant="danger" className="mb-5" onClose={() => setError(null)}>
              <div className="flex items-center gap-2">
                <AlertCircle className="w-4 h-4 flex-shrink-0" />
                <span>{error}</span>
              </div>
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
              label="Password"
              type={showPassword ? 'text' : 'password'}
              name="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Enter password"
              leftIcon={<Lock className="w-4 h-4" />}
              rightIcon={
                <button
                  type="button"
                  onClick={() => setShowPassword(!showPassword)}
                  className="text-[#766A68] hover:text-[#221A1D]"
                  aria-label="Toggle password visibility"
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
                  className="w-4 h-4 accent-[#C87555] rounded"
                />
                <span className="text-xs text-[#5B5052]">Keep session active</span>
              </label>
            </div>

            <Button
              type="submit"
              variant="primary"
              className="w-full py-3"
              disabled={loading}
              leftIcon={loading ? <Loader2 className="w-4 h-4 animate-spin" /> : null}
            >
              {loading ? 'Signing in...' : 'Sign In'}
              {!loading && <ArrowRight className="w-4 h-4 ml-1" />}
            </Button>
          </form>

          {/* Warm Sand Demo Presets (Local Development / Explicit Demo Flag Only) */}
          {IS_DEMO_ENABLED && (
            <div className="mt-7 pt-6 border-t border-[#E4D9CB]">
              <div className="flex items-center justify-between mb-3">
                <span className="text-xs font-semibold uppercase tracking-wider text-[#542B35]">
                  Simulated Demo Accounts
                </span>
                <span className="text-[11px] font-medium text-[#766A68]">Dev Only · 1-Click</span>
              </div>

              <div className="space-y-2">
                {DEMO_ACCOUNTS.map((acc) => (
                  <button
                    key={acc.key}
                    type="button"
                    disabled={loading}
                    onClick={() => handleDemoLogin(acc)}
                    className="w-full text-left px-3.5 py-2.5 rounded-xl border border-[#E4D9CB] bg-[#FAF7F2] hover:bg-[#F0E5D8] hover:border-[#C87555] transition-colors flex items-center justify-between gap-3 group disabled:opacity-50"
                  >
                    <div className="min-w-0">
                      <div className="flex items-center gap-2">
                        <span className="text-xs font-semibold text-[#221A1D]">{acc.label}</span>
                        <span className="text-[10px] font-semibold px-2 py-0.5 rounded-lg bg-[#F0E5D8] text-[#542B35]">
                          {acc.role}
                        </span>
                      </div>
                      <div className="text-[11px] text-[#5B5052] truncate mt-0.5">
                        {acc.email} · {acc.scope}
                      </div>
                    </div>
                    <ArrowRight className="w-3.5 h-3.5 text-[#766A68] group-hover:text-[#C87555] flex-shrink-0" />
                  </button>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
