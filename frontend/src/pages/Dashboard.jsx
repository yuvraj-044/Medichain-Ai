import { useAuth } from '../contexts/AuthContext'
import {
  Building2,
  Pill,
  AlertTriangle,
  Clock,
  TrendingUp,
  TrendingDown,
  Minus,
} from 'lucide-react'
import { clsx } from 'clsx'

const statCards = [
  {
    name: 'Hospitals',
    value: '12',
    change: '+2',
    trend: 'up',
    icon: Building2,
    iconBg: 'bg-primary-100 dark:bg-primary-900/30',
    iconColor: 'text-primary-600 dark:text-primary-400',
  },
  {
    name: 'Medicines Tracked',
    value: '248',
    change: '+12',
    trend: 'up',
    icon: Pill,
    iconBg: 'bg-success-100 dark:bg-success-900/30',
    iconColor: 'text-success-600 dark:text-success-400',
  },
  {
    name: 'Critical Alerts',
    value: '3',
    change: '-1',
    trend: 'down',
    icon: AlertTriangle,
    iconBg: 'bg-danger-100 dark:bg-danger-900/30',
    iconColor: 'text-danger-600 dark:text-danger-400',
  },
  {
    name: 'Expiring Soon',
    value: '47',
    change: '+5',
    trend: 'up',
    icon: Clock,
    iconBg: 'bg-warning-100 dark:bg-warning-900/30',
    iconColor: 'text-warning-600 dark:text-warning-400',
  },
]

const recentActivity = [
  { type: 'transfer', message: 'Transfer #TRF-2024-001 approved', time: '2 hours ago', status: 'completed' },
  { type: 'alert', message: 'Critical stockout risk: Insulin Glargine at City General', time: '4 hours ago', status: 'critical' },
  { type: 'forecast', message: 'Forecast updated for Paracetamol 500mg', time: '6 hours ago', status: 'info' },
  { type: 'expiry', message: 'Batch BATCH-2024-045 expiring in 15 days', time: '8 hours ago', status: 'warning' },
  { type: 'procurement', message: 'PO #PO-2024-012 sent to PharmaCorp', time: '1 day ago', status: 'completed' },
]

export default function Dashboard() {
  const { user } = useAuth()

  return (
    <div className="space-y-6">
      {/* Page header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-neutral-900 dark:text-white">Dashboard</h1>
          <p className="text-neutral-500 dark:text-neutral-400 mt-1">
            Welcome back, {user?.full_name || 'User'}. Here's an overview of your network.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <span className="px-3 py-1 text-xs font-medium bg-primary-100 dark:bg-primary-900/30 text-primary-700 dark:text-primary-400 rounded-full">
            {user?.role || 'VIEWER'}
          </span>
        </div>
      </div>

      {/* Stat cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {statCards.map((stat) => (
          <div key={stat.name} className="stat-card">
            <div className="flex items-center gap-4">
              <div className={clsx('stat-icon', stat.iconBg, stat.iconColor)}>
                <stat.icon className="w-6 h-6" aria-hidden="true" />
              </div>
              <div className="flex-1 min-w-0">
                <p className="text-sm font-medium text-neutral-500 dark:text-neutral-400 truncate">
                  {stat.name}
                </p>
                <p className="text-3xl font-bold text-neutral-900 dark:text-white mt-1">
                  {stat.value}
                </p>
                <div className="flex items-center gap-1 mt-2">
                  <span
                    className={clsx(
                      'text-xs font-medium',
                      stat.trend === 'up' && 'text-success-600 dark:text-success-400',
                      stat.trend === 'down' && 'text-danger-600 dark:text-danger-400',
                      stat.trend === 'neutral' && 'text-neutral-500 dark:text-neutral-400'
                    )}
                  >
                    {stat.trend === 'up' && <TrendingUp className="w-3 h-3" />}
                    {stat.trend === 'down' && <TrendingDown className="w-3 h-3" />}
                    {stat.trend === 'neutral' && <Minus className="w-3 h-3" />}
                    {stat.change}
                  </span>
                  <span className="text-xs text-neutral-500 dark:text-neutral-400">vs last month</span>
                </div>
              </div>
            </div>
          </div>
        ))}
      </div>

      {/* Quick actions and recent activity */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Quick actions */}
        <div className="lg:col-span-1 space-y-4">
          <h2 className="text-lg font-semibold text-neutral-900 dark:text-white">Quick Actions</h2>
          <div className="space-y-2">
            <button className="w-full btn-secondary justify-start">
              <Building2 className="w-5 h-5" />
              Add Hospital
            </button>
            <button className="w-full btn-secondary justify-start">
              <Pill className="w-5 h-5" />
              Add Medicine
            </button>
            <button className="w-full btn-secondary justify-start">
              <Package className="w-5 h-5" />
              Record Consumption
            </button>
            <button className="w-full btn-secondary justify-start">
              <ArrowRightLeft className="w-5 h-5" />
              Create Transfer
            </button>
            <button className="w-full btn-secondary justify-start">
              <Activity className="w-5 h-5" />
              Run Simulation
            </button>
          </div>
        </div>

        {/* Recent activity */}
        <div className="lg:col-span-2">
          <div className="card">
            <div className="p-5 border-b border-neutral-200 dark:border-neutral-700">
              <h2 className="text-lg font-semibold text-neutral-900 dark:text-white">Recent Activity</h2>
            </div>
            <div className="divide-y divide-neutral-200 dark:divide-neutral-700">
              {recentActivity.map((activity, index) => (
                <div key={index} className="p-5 flex items-center gap-4">
                  <div
                    className={clsx(
                      'w-10 h-10 rounded-full flex items-center justify-center flex-shrink-0',
                      activity.status === 'completed' && 'bg-success-100 dark:bg-success-900/30 text-success-600 dark:text-success-400',
                      activity.status === 'critical' && 'bg-danger-100 dark:bg-danger-900/30 text-danger-600 dark:text-danger-400',
                      activity.status === 'warning' && 'bg-warning-100 dark:bg-warning-900/30 text-warning-600 dark:text-warning-400',
                      activity.status === 'info' && 'bg-info-100 dark:bg-info-900/30 text-info-600 dark:text-info-400'
                    )}
                  >
                    {activity.type === 'transfer' && <ArrowRightLeft className="w-5 h-5" />}
                    {activity.type === 'alert' && <AlertTriangle className="w-5 h-5" />}
                    {activity.type === 'forecast' && <TrendingUp className="w-5 h-5" />}
                    {activity.type === 'expiry' && <Clock className="w-5 h-5" />}
                    {activity.type === 'procurement' && <ShoppingCart className="w-5 h-5" />}
                  </div>
                  <div className="flex-1 min-w-0">
                    <p className="text-sm font-medium text-neutral-900 dark:text-white truncate">
                      {activity.message}
                    </p>
                    <p className="text-xs text-neutral-500 dark:text-neutral-400 mt-0.5">
                      {activity.time}
                    </p>
                  </div>
                  <span
                    className={clsx(
                      'badge',
                      activity.status === 'completed' && 'badge-low',
                      activity.status === 'critical' && 'badge-critical',
                      activity.status === 'warning' && 'badge-high',
                      activity.status === 'info' && 'badge-medium'
                    )}
                  >
                    {activity.status}
                  </span>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>

      {/* Module overview */}
      <div className="card">
        <div className="p-5 border-b border-neutral-200 dark:border-neutral-700">
          <h2 className="text-lg font-semibold text-neutral-900 dark:text-white">Module Overview</h2>
        </div>
        <div className="p-5">
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
            {[
              { name: 'Hospital Management', description: 'Manage healthcare facilities', icon: Building2, href: '/hospitals' },
              { name: 'Medicine Catalog', description: 'Drug database with ATC codes', icon: Pill, href: '/medicines' },
              { name: 'Inventory Tracking', description: 'Batch-level stock monitoring', icon: Package, href: '/inventory' },
              { name: 'Forecasting', description: 'AI-powered stockout predictions', icon: TrendingUp, href: '/forecasting' },
            ].map((module) => (
              <a
                key={module.name}
                href={module.href}
                className="card-hover p-4 flex items-start gap-4 group"
              >
                <div className="w-10 h-10 rounded-lg bg-primary-100 dark:bg-primary-900/30 text-primary-600 dark:text-primary-400 flex items-center justify-center flex-shrink-0 group-hover:bg-primary-500 group-hover:text-white transition-colors">
                  <module.icon className="w-5 h-5" />
                </div>
                <div>
                  <h3 className="font-medium text-neutral-900 dark:text-white group-hover:text-primary-600 dark:group-hover:text-primary-400 transition-colors">
                    {module.name}
                  </h3>
                  <p className="text-sm text-neutral-500 dark:text-neutral-400 mt-1">
                    {module.description}
                  </p>
                </div>
              </a>
            ))}
          </div>
        </div>
      </div>
    </div>
  )
}