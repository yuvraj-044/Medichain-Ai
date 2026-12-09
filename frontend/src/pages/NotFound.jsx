import { useLocation } from 'react-router-dom'
import { Link } from 'react-router-dom'
import { Home, Search, RotateCcw, Building2, Pill, Package, TrendingUp, AlertTriangle, MapPin, Zap, Activity, BarChart2, Bot, Settings, User } from 'lucide-react'
import { Card, Button } from '../components/common'

const QUICK_LINKS = [
  { path: '/', label: 'Dashboard', icon: Home },
  { path: '/hospitals', label: 'Hospitals', icon: Building2 },
  { path: '/medicines', label: 'Medicines', icon: Pill },
  { path: '/inventory', label: 'Inventory', icon: Package },
  { path: '/forecasting', label: 'Forecasting', icon: TrendingUp },
  { path: '/expiry', label: 'Expiry', icon: AlertTriangle },
  { path: '/redistribution', label: 'Redistribution', icon: MapPin },
  { path: '/transfers', label: 'Transfers', icon: Zap },
  { path: '/procurement', label: 'Procurement', icon: Activity },
  { path: '/simulator', label: 'Simulator', icon: Zap },
  { path: '/network-map', label: 'Network Map', icon: MapPin },
  { path: '/analytics', label: 'Analytics', icon: BarChart2 },
  { path: '/ai-assistant', label: 'AI Assistant', icon: Bot },
  { path: '/settings', label: 'Settings', icon: Settings },
  { path: '/profile', label: 'Profile', icon: User },
]

export default function NotFound() {
  const location = useLocation()

  return (
    <div className="min-h-[60vh] flex items-center justify-center px-4">
      <Card className="w-full max-w-2xl p-12 text-center">
        <div className="w-20 h-20 rounded-2xl bg-[#F0E5D8] flex items-center justify-center mx-auto mb-6">
          <Search className="w-10 h-10 text-[#542B35]" />
        </div>

        <h1 className="font-display text-4xl font-bold text-[#542B35] mb-2">404</h1>
        <h2 className="font-display text-xl text-[#5B5052] mb-6">Page Not Found</h2>

        <p className="text-[#5B5052] mb-8">
          The page you&apos;re looking for doesn&apos;t exist or has been moved.
          <br />
          <code className="inline-block mt-2 px-3 py-1 bg-[#F0E5D8] text-[#542B35] rounded-xl text-sm font-medium">
            {location.pathname}
          </code>
        </p>

        <div className="flex flex-col sm:flex-row gap-3 justify-center mb-8">
          <Button onClick={() => window.history.back()} variant="secondary" leftIcon={<RotateCcw className="w-4 h-4" />}>
            Go Back
          </Button>
          <Button onClick={() => window.location.href = '/'} leftIcon={<Home className="w-4 h-4" />}>
            Go Home
          </Button>
        </div>

        <div className="border-t border-neutral-200 dark:border-neutral-700 pt-8">
          <h3 className="text-sm font-semibold text-neutral-500 dark:text-neutral-400 uppercase tracking-wider mb-4">Quick Navigation</h3>
          <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-2">
            {QUICK_LINKS.map(link => (
              <Link
                key={link.path}
                to={link.path}
                className="flex items-center justify-center gap-2 p-3 text-sm border border-[#E4D9CB] rounded-xl bg-[#FAF7F2] text-[#221A1D] hover:bg-[#F0E5D8] hover:border-[#C87555] transition-colors"
              >
                <link.icon className="w-4 h-4" />
                {link.label}
              </Link>
            ))}
          </div>
        </div>
      </Card>
    </div>
  )
}