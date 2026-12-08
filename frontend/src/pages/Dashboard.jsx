import { useEffect, useState } from 'react'
import { useAuth } from '../contexts/AuthContext'
import { useDashboardAnalytics, useNetworkRiskSummary, useExpiryStats, useProcurementStats } from '../hooks'
import {
  Building2,
  Pill,
  AlertTriangle,
  Clock,
  TrendingUp,
  TrendingDown,
  Minus,
  Package,
  Activity,
  ShoppingCart,
  ArrowRightLeft,
  RefreshCw,
  ArrowLeftRight,
} from 'lucide-react'
import { clsx } from 'clsx'
import { StatCard, StatGrid } from '../components/common'
import { Card } from '../components/common'
import { Badge } from '../components/common'
import { Button } from '../components/common'
import { EmptyState } from '../components/common'
import { PageSkeleton } from '../components/common'
import { LineChart } from '../components/charts'

export default function Dashboard() {
  const { user } = useAuth()

  // Fetch all dashboard data
  const { analytics, loading: analyticsLoading, error: analyticsError, refresh: refreshAnalytics } = useDashboardAnalytics()
  const { summary: riskSummary, loading: riskLoading, refresh: refreshRisk } = useNetworkRiskSummary()
  const { stats: expiryStats, loading: expiryLoading, refresh: refreshExpiry } = useExpiryStats()
  const { stats: procurementStats, loading: procurementLoading, refresh: refreshProcurement } = useProcurementStats()

  const loading = analyticsLoading || riskLoading || expiryLoading || procurementLoading
  const error = analyticsError

  const [recentActivity, setRecentActivity] = useState([])
  const [activityLoading, setActivityLoading] = useState(true)

  // Fetch recent activity
  useEffect(() => {
    const fetchActivity = async () => {
      try {
        // This would come from an activity feed API
        // For now, we'll show empty state if no data
        setRecentActivity([])
      } catch (err) {
        console.error('Failed to fetch activity:', err)
        setRecentActivity([])
      } finally {
        setActivityLoading(false)
      }
    }
    fetchActivity()
  }, [])

  // Handle refresh all
  const handleRefreshAll = () => {
    refreshAnalytics()
    refreshRisk()
    refreshExpiry()
    refreshProcurement()
  }

  if (loading) {
    return (
      <div className="space-y-6">
        <PageSkeleton />
      </div>
    )
  }

  if (error) {
    return (
      <div className="space-y-6">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold text-neutral-900 dark:text-white">Dashboard</h1>
            <p className="text-neutral-500 dark:text-neutral-400 mt-1">
              Welcome back, {user?.full_name || 'User'}.
            </p>
          </div>
          <Button variant="outline" onClick={handleRefreshAll} leftIcon={<RefreshCw className="w-4 h-4" />}>
            Retry
          </Button>
        </div>
        <EmptyState
          iconType="data"
          title="Failed to load dashboard"
          description="Unable to fetch dashboard data. Please try again."
          action={{ children: 'Retry', onClick: handleRefreshAll }}
        />
      </div>
    )
  }

  // Extract data from analytics response
  const networkOverview = analytics?.network_overview || {}
  const consumptionData = analytics?.consumption || {}
  const inventoryData = analytics?.inventory || {}

  // Stat cards with real data
  const statCards = [
    {
      name: 'Hospitals in Network',
      value: networkOverview.total_hospitals || 0,
      change: networkOverview.hospitals_change || 0,
      trend: (networkOverview.hospitals_change || 0) >= 0 ? 'up' : 'down',
      icon: Building2,
      iconColor: 'primary',
    },
    {
      name: 'Medicines Tracked',
      value: networkOverview.total_medicines || 0,
      change: networkOverview.medicines_change || 0,
      trend: (networkOverview.medicines_change || 0) >= 0 ? 'up' : 'down',
      icon: Pill,
      iconColor: 'success',
    },
    {
      name: 'Critical Shortages',
      value: riskSummary?.critical_count || 0,
      change: riskSummary?.critical_change || 0,
      trend: (riskSummary?.critical_change || 0) <= 0 ? 'down' : 'up',
      icon: AlertTriangle,
      iconColor: 'danger',
    },
    {
      name: 'Expiring Soon (30 days)',
      value: expiryStats?.expiring_30_days || 0,
      change: expiryStats?.expiring_change || 0,
      trend: (expiryStats?.expiring_change || 0) <= 0 ? 'down' : 'up',
      icon: Clock,
      iconColor: 'warning',
    },
  ]

  // Quick actions based on user role
  const quickActions = [
    { label: 'Add Hospital', icon: Building2, href: '/hospitals/new', roles: ['ADMIN', 'NETWORK_MANAGER'] },
    { label: 'Add Medicine', icon: Pill, href: '/medicines/new', roles: ['ADMIN', 'PHARMACY_MANAGER'] },
    { label: 'Record Consumption', icon: Package, href: '/inventory/consume', roles: ['ADMIN', 'PHARMACY_MANAGER', 'STAFF'] },
    { label: 'Create Transfer', icon: ArrowLeftRight, href: '/transfers/new', roles: ['ADMIN', 'NETWORK_MANAGER', 'LOGISTICS'] },
    { label: 'Run Simulation', icon: Activity, href: '/simulations/new', roles: ['ADMIN', 'ANALYST'] },
  ]

  const userRole = user?.role || 'VIEWER'
  const allowedActions = quickActions.filter(a => !a.roles || a.roles.includes(userRole))

  // Consumption trend chart data
  const consumptionTrendData = consumptionData.trend || []
  const consumptionSeries = [{
    key: 'consumption',
    name: 'Daily Consumption',
    color: '#0d9488',
    type: 'line',
  }]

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
            {userRole}
          </span>
          <Button variant="outline" size="sm" onClick={handleRefreshAll} leftIcon={<RefreshCw className="w-4 h-4" />}>
            Refresh
          </Button>
        </div>
      </div>

      {/* Stat cards */}
      <StatGrid columns={4}>
        {statCards.map((stat, index) => (
          <StatCard
            key={index}
            title={stat.name}
            value={stat.value.toLocaleString()}
            change={Math.abs(stat.change)}
            changeLabel="vs last period"
            trend={stat.trend}
            icon={<stat.icon className="w-6 h-6" />}
            iconColor={stat.iconColor}
          />
        ))}
      </StatGrid>

      {/* Main content grid */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left column - Quick actions & Alerts */}
        <div className="lg:col-span-1 space-y-6">
          {/* Quick actions */}
          <Card>
            <Card.Header title="Quick Actions" />
            <Card.Content>
              <div className="space-y-2">
                {allowedActions.map((action) => (
                  <a
                    key={action.label}
                    href={action.href}
                    className="w-full btn-secondary justify-start gap-3"
                  >
                    <action.icon className="w-5 h-5" />
                    {action.label}
                  </a>
                ))}
                {allowedActions.length === 0 && (
                  <p className="text-sm text-neutral-500 dark:text-neutral-400 text-center py-4">
                    No quick actions available for your role
                  </p>
                )}
              </div>
            </Card.Content>
          </Card>

          {/* Critical alerts */}
          <Card>
            <Card.Header
              title="Critical Alerts"
              subtitle={riskSummary?.critical_count ? `${riskSummary.critical_count} active` : 'No critical alerts'}
            />
            <Card.Content>
              {riskSummary?.top_risks && riskSummary.top_risks.length > 0 ? (
                <div className="space-y-3">
                  {riskSummary.top_risks.slice(0, 5).map((risk, index) => (
                    <div key={index} className="flex items-start gap-3 p-3 bg-danger-50 dark:bg-danger-900/20 rounded-lg">
                      <AlertTriangle className="w-5 h-5 text-danger-600 dark:text-danger-400 flex-shrink-0 mt-0.5" />
                      <div className="flex-1 min-w-0">
                        <p className="text-sm font-medium text-neutral-900 dark:text-white">
                          {risk.medicine_name} at {risk.hospital_name}
                        </p>
                        <p className="text-xs text-neutral-500 dark:text-neutral-400 mt-0.5">
                          {risk.days_of_supply} days of supply remaining
                        </p>
                      </div>
                      <Badge variant="critical" size="sm">Critical</Badge>
                    </div>
                  ))}
                </div>
              ) : (
                <EmptyState
                  iconType="forecast"
                  title="No critical alerts"
                  description="All medicines have adequate stock levels."
                  size="sm"
                />
              )}
            </Card.Content>
          </Card>
        </div>

        {/* Right column - Charts & Activity */}
        <div className="lg:col-span-2 space-y-6">
          {/* Consumption trend */}
          <Card>
            <Card.Header
              title="Consumption Trend (30 days)"
              subtitle={`${consumptionData.total_consumption || 0} units consumed`}
            />
            <Card.Content>
              {consumptionTrendData.length > 0 ? (
                <LineChart
                  data={consumptionTrendData}
                  xKey="date"
                  series={consumptionSeries}
                  height={300}
                  showLegend={false}
                />
              ) : (
                <EmptyState
                  iconType="forecast"
                  title="No consumption data"
                  description="Start recording consumption to see trends."
                  size="sm"
                />
              )}
            </Card.Content>
          </Card>

          {/* Recent activity */}
          <Card>
            <Card.Header title="Recent Activity" />
            <Card.Content>
              {activityLoading ? (
                <LoadingSkeleton.ListSkeleton items={5} showAvatar lines={2} />
              ) : recentActivity.length > 0 ? (
                <div className="divide-y divide-neutral-200 dark:divide-neutral-700">
                  {recentActivity.map((activity, index) => (
                    <div key={index} className="py-4 flex items-center gap-4">
                      <div
                        className={clsx(
                          'w-10 h-10 rounded-full flex items-center justify-center flex-shrink-0',
                          activity.status === 'completed' && 'bg-success-100 dark:bg-success-900/30 text-success-600 dark:text-success-400',
                          activity.status === 'critical' && 'bg-danger-100 dark:bg-danger-900/30 text-danger-600 dark:text-danger-400',
                          activity.status === 'warning' && 'bg-warning-100 dark:bg-warning-900/30 text-warning-600 dark:text-warning-400',
                          activity.status === 'info' && 'bg-info-100 dark:bg-info-900/30 text-info-600 dark:text-info-400'
                        )}
                      >
                        {activity.type === 'transfer' && <ArrowLeftRight className="w-5 h-5" />}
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
                      <Badge
                        variant={
                          activity.status === 'completed' ? 'low' :
                          activity.status === 'critical' ? 'critical' :
                          activity.status === 'warning' ? 'high' : 'medium'
                        }
                        size="sm"
                      >
                        {activity.status}
                      </Badge>
                    </div>
                  ))}
                </div>
              ) : (
                <EmptyState
                  iconType="data"
                  title="No recent activity"
                  description="Activity will appear here as you use the system."
                  size="sm"
                />
              )}
            </Card.Content>
          </Card>
        </div>
      </div>

      {/* Module overview */}
      <Card>
        <Card.Header title="Module Overview" />
        <Card.Content>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
            {[
              { name: 'Hospital Management', description: 'Manage healthcare facilities', icon: Building2, href: '/hospitals', count: networkOverview.total_hospitals },
              { name: 'Medicine Catalog', description: 'Drug database with ATC codes', icon: Pill, href: '/medicines', count: networkOverview.total_medicines },
              { name: 'Inventory Tracking', description: 'Batch-level stock monitoring', icon: Package, href: '/inventory', count: inventoryData.total_batches },
              { name: 'Forecasting', description: 'AI-powered stockout predictions', icon: TrendingUp, href: '/forecasting', count: riskSummary?.total_assessed },
            ].map((module) => (
              <a
                key={module.name}
                href={module.href}
                className="card-hover p-4 flex items-start gap-4 group"
              >
                <div className="w-10 h-10 rounded-lg bg-primary-100 dark:bg-primary-900/30 text-primary-600 dark:text-primary-400 flex items-center justify-center flex-shrink-0 group-hover:bg-primary-500 group-hover:text-white transition-colors">
                  <module.icon className="w-5 h-5" />
                </div>
                <div className="flex-1 min-w-0">
                  <h3 className="font-medium text-neutral-900 dark:text-white group-hover:text-primary-600 dark:group-hover:text-primary-400 transition-colors">
                    {module.name}
                  </h3>
                  <p className="text-sm text-neutral-500 dark:text-neutral-400 mt-1">
                    {module.description}
                  </p>
                  {module.count !== undefined && (
                    <p className="text-sm font-medium text-primary-600 dark:text-primary-400 mt-1">
                      {module.count.toLocaleString()} items
                    </p>
                  )}
                </div>
              </a>
            ))}
          </div>
        </Card.Content>
      </Card>
    </div>
  )
}