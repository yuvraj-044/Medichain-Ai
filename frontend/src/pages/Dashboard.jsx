import { Link } from 'react-router-dom'
import { useAuth } from '../contexts/AuthContext'
import {
  useDashboardAnalytics,
  useNetworkRiskSummary,
  useExpiryStats,
  useProcurementStats,
} from '../hooks'
import {
  Building2,
  Pill,
  AlertTriangle,
  Clock,
  TrendingUp,
  Package,
  Activity,
  ShoppingCart,
  ArrowRightLeft,
  RefreshCw,
  ArrowUpRight,
  Zap,
  Map,
  Bot,
  ShieldAlert,
} from 'lucide-react'
import { clsx } from 'clsx'
import { Badge, Button, EmptyState, PageSkeleton } from '../components/common'
import { AreaChart } from '../components/charts'

export default function Dashboard() {
  const { user } = useAuth()

  const {
    analytics,
    loading: analyticsLoading,
    error: analyticsError,
    refresh: refreshAnalytics,
  } = useDashboardAnalytics()
  const { summary: riskSummary, loading: riskLoading, refresh: refreshRisk } = useNetworkRiskSummary()
  const { stats: expiryStats, loading: expiryLoading, refresh: refreshExpiry } = useExpiryStats()
  const { stats: procurementStats, loading: procurementLoading, refresh: refreshProcurement } =
    useProcurementStats()

  const loading = analyticsLoading || riskLoading || expiryLoading || procurementLoading

  const handleRefreshAll = () => {
    refreshAnalytics()
    refreshRisk()
    refreshExpiry()
    refreshProcurement()
  }

  if (loading) {
    return <PageSkeleton />
  }

  if (analyticsError && !analytics) {
    return (
      <div className="card p-8">
        <EmptyState
          iconType="data"
          title="Telemetry Feed Interrupted"
          description="Could not reach the analytics backend. Verify the FastAPI server is running on port 8000."
          action={{ children: 'Reconnect Feed', onClick: handleRefreshAll }}
        />
      </div>
    )
  }

  const networkOverview = analytics?.network_overview || {}
  const consumptionData = analytics?.consumption || {}
  const inventoryData = analytics?.inventory || {}
  const recentActivity = analytics?.recent_activity || []

  const criticalCount = riskSummary?.critical_count ?? 0
  const highCount = riskSummary?.high_count ?? 0
  const topRisks = riskSummary?.top_risks || riskSummary?.assessments || []
  const trendData = consumptionData.trend || []

  const totalInventoryVal = inventoryData.total_value ?? 0
  const expiring30 = expiryStats?.expiring_30_days ?? inventoryData.expiring_30_days ?? 0
  const expiredCount = expiryStats?.expired_batches ?? 0

  return (
    <div className="space-y-6">
      {/* Command Header Strip */}
      <div className="card p-5 sm:p-6 flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4">
        <div>
          <div className="flex items-center gap-2 font-mono text-[11px] uppercase tracking-widest text-primary-500 dark:text-success-400">
            <Activity className="w-3.5 h-3.5" />
            <span>Live Supply Chain Telemetry</span>
          </div>
          <h1 className="font-display text-2xl sm:text-3xl font-bold mt-1">
            Command Center
          </h1>
          <p className="text-sm text-neutral-600 dark:text-neutral-400 mt-1">
            Operator <span className="font-semibold text-neutral-900 dark:text-neutral-100">{user?.full_name || 'Admin'}</span> · Monitoring{' '}
            <span className="font-mono font-semibold">{networkOverview.total_hospitals || 0}</span> facilities &{' '}
            <span className="font-mono font-semibold">{(inventoryData.total_units || 0).toLocaleString()}</span> active units
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <Link to="/redistribution" className="btn-primary btn-sm">
            <ArrowRightLeft className="w-3.5 h-3.5" />
            Smart Redistribution
          </Link>
          <Link to="/simulator" className="btn-outline btn-sm">
            <Zap className="w-3.5 h-3.5 text-danger-500" />
            Crisis Simulator
          </Link>
          <Button
            variant="outline"
            size="sm"
            onClick={handleRefreshAll}
            leftIcon={<RefreshCw className="w-3.5 h-3.5" />}
          >
            Sync
          </Button>
        </div>
      </div>

      {/* Architectural 4-Cell Ledger Strip */}
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 border border-neutral-200 dark:border-neutral-800 rounded-lg overflow-hidden bg-neutral-0 dark:bg-neutral-900 divide-y sm:divide-y-0 sm:divide-x divide-neutral-200 dark:divide-neutral-800">
        <div className="p-5 flex flex-col justify-between">
          <div className="flex items-center justify-between">
            <span className="font-mono text-[11px] uppercase tracking-wider text-neutral-500">
              Network Facilities
            </span>
            <Building2 className="w-4 h-4 text-primary-500 dark:text-success-400" />
          </div>
          <div className="mt-3 flex items-baseline justify-between">
            <span className="font-display text-3xl font-bold tabular-nums">
              {networkOverview.total_hospitals || 0}
            </span>
            <span className="font-mono text-xs text-neutral-500">
              {networkOverview.active_transfers || 0} active transfers
            </span>
          </div>
          <div className="mt-3 pt-2.5 border-t border-neutral-200/70 dark:border-neutral-800 flex items-center justify-between text-xs text-neutral-500">
            <span>{networkOverview.total_medicines || 0} cataloged medicines</span>
            <Link to="/hospitals" className="text-primary-500 dark:text-success-400 hover:underline inline-flex items-center gap-0.5">
              Inspect <ArrowUpRight className="w-3 h-3" />
            </Link>
          </div>
        </div>

        <div className="p-5 flex flex-col justify-between">
          <div className="flex items-center justify-between">
            <span className="font-mono text-[11px] uppercase tracking-wider text-neutral-500">
              Inventory Valuation
            </span>
            <Package className="w-4 h-4 text-info-500 dark:text-info-400" />
          </div>
          <div className="mt-3 flex items-baseline justify-between">
            <span className="font-display text-3xl font-bold tabular-nums">
              ${Math.round(totalInventoryVal).toLocaleString()}
            </span>
            <span className="font-mono text-xs text-neutral-500">
              {inventoryData.total_batches || 0} batches
            </span>
          </div>
          <div className="mt-3 pt-2.5 border-t border-neutral-200/70 dark:border-neutral-800 flex items-center justify-between text-xs text-neutral-500">
            <span>{(inventoryData.total_available || 0).toLocaleString()} available units</span>
            <Link to="/inventory" className="text-primary-500 dark:text-success-400 hover:underline inline-flex items-center gap-0.5">
              Ledger <ArrowUpRight className="w-3 h-3" />
            </Link>
          </div>
        </div>

        <div className="p-5 flex flex-col justify-between">
          <div className="flex items-center justify-between">
            <span className="font-mono text-[11px] uppercase tracking-wider text-neutral-500">
              Stockout Risk
            </span>
            <ShieldAlert className="w-4 h-4 text-danger-500" />
          </div>
          <div className="mt-3 flex items-baseline justify-between">
            <span className="font-display text-3xl font-bold tabular-nums text-danger-500">
              {criticalCount}
            </span>
            <Badge variant={criticalCount > 0 ? 'critical' : 'low'}>
              {highCount} HIGH
            </Badge>
          </div>
          <div className="mt-3 pt-2.5 border-t border-neutral-200/70 dark:border-neutral-800 flex items-center justify-between text-xs text-neutral-500">
            <span>Critical alerts (&lt;7d supply)</span>
            <Link to="/forecasting" className="text-danger-500 hover:underline inline-flex items-center gap-0.5">
              Triage <ArrowUpRight className="w-3 h-3" />
            </Link>
          </div>
        </div>

        <div className="p-5 flex flex-col justify-between">
          <div className="flex items-center justify-between">
            <span className="font-mono text-[11px] uppercase tracking-wider text-neutral-500">
              Expiry Horizon (30d)
            </span>
            <Clock className="w-4 h-4 text-warning-500" />
          </div>
          <div className="mt-3 flex items-baseline justify-between">
            <span className="font-display text-3xl font-bold tabular-nums text-warning-500">
              {expiring30}
            </span>
            <span className="font-mono text-xs text-neutral-500">
              {expiredCount} expired
            </span>
          </div>
          <div className="mt-3 pt-2.5 border-t border-neutral-200/70 dark:border-neutral-800 flex items-center justify-between text-xs text-neutral-500">
            <span>Est. risk ${Math.round(inventoryData.expiring_value || 0).toLocaleString()}</span>
            <Link to="/expiry" className="text-warning-600 dark:text-warning-400 hover:underline inline-flex items-center gap-0.5">
              FEFO <ArrowUpRight className="w-3 h-3" />
            </Link>
          </div>
        </div>
      </div>

      {/* Main Telemetry Grid */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-6">
        {/* Left 7 Cols: Consumption Waveform & Recent Movements */}
        <div className="xl:col-span-7 space-y-6">
          <div className="card p-5">
            <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2 mb-4">
              <div>
                <div className="font-mono text-[11px] uppercase tracking-wider text-neutral-500">
                  Network Dispensing Velocity
                </div>
                <h2 className="font-display text-lg font-bold">
                  30-Day Consumption Waveform
                </h2>
              </div>
              <div className="flex items-center gap-3 font-mono text-xs">
                <span className="px-2.5 py-1 rounded bg-neutral-100 dark:bg-neutral-800">
                  Total: <strong>{(consumptionData.total_consumption || 0).toLocaleString()}</strong> units
                </span>
                <span className="px-2.5 py-1 rounded bg-neutral-100 dark:bg-neutral-800">
                  Avg: <strong>{consumptionData.avg_daily || 0}</strong>/day
                </span>
              </div>
            </div>

            {trendData.length > 0 ? (
              <AreaChart
                data={trendData}
                xKey="date"
                series={[
                  {
                    key: 'consumption',
                    name: 'Daily Units Dispensed',
                    color: '#0a5c4a',
                  },
                ]}
                height={280}
                showLegend={false}
              />
            ) : (
              <EmptyState
                iconType="forecast"
                title="No consumption history"
                description="Record daily dispensing in Inventory to see network velocity."
              />
            )}
          </div>

          {/* Live Stock Ledger Movements */}
          <div className="card overflow-hidden">
            <div className="px-5 py-4 border-b border-neutral-200 dark:border-neutral-800 flex items-center justify-between">
              <div>
                <div className="font-mono text-[11px] uppercase tracking-wider text-neutral-500">
                  Audit Trail
                </div>
                <h2 className="font-display text-lg font-bold">Recent Stock Movements</h2>
              </div>
              <Link to="/inventory" className="btn-outline btn-sm">
                Full Ledger
              </Link>
            </div>

            {recentActivity.length > 0 ? (
              <div className="divide-y divide-neutral-200/70 dark:divide-neutral-800">
                {recentActivity.slice(0, 6).map((act) => (
                  <div key={act.id} className="px-5 py-3 flex items-center justify-between gap-4">
                    <div className="min-w-0">
                      <p className="text-sm font-medium text-neutral-900 dark:text-neutral-100 truncate">
                        {act.message}
                      </p>
                      <p className="font-mono text-[11px] text-neutral-500 mt-0.5">
                        {act.time ? new Date(act.time).toLocaleString() : 'Recent'}
                      </p>
                    </div>
                    <Badge variant={act.type === 'transfer' ? 'medium' : 'low'}>
                      {act.type}
                    </Badge>
                  </div>
                ))}
              </div>
            ) : (
              <div className="p-6">
                <EmptyState
                  iconType="data"
                  title="No stock movements recorded yet"
                  description="Adjustments, transfers, and consumption appear here."
                />
              </div>
            )}
          </div>
        </div>

        {/* Right 5 Cols: Critical Stockout Triage & Quick Intelligence */}
        <div className="xl:col-span-5 space-y-6">
          <div className="card overflow-hidden">
            <div className="px-5 py-4 border-b border-neutral-200 dark:border-neutral-800 flex items-center justify-between">
              <div>
                <div className="font-mono text-[11px] uppercase tracking-wider text-danger-500">
                  Priority Triage
                </div>
                <h2 className="font-display text-lg font-bold">Stockout Risk Queue</h2>
              </div>
              <Link to="/redistribution" className="btn-outline btn-sm">
                Resolve
              </Link>
            </div>

            {topRisks.length > 0 ? (
              <div className="divide-y divide-neutral-200/70 dark:divide-neutral-800">
                {topRisks.slice(0, 6).map((risk, i) => {
                  const dos = Number(risk.days_of_supply ?? 0)
                  const score = Number(risk.risk_score ?? 0)
                  const pct = Math.min(100, Math.max(4, (dos / 30) * 100))
                  return (
                    <div key={`${risk.hospital_id}-${risk.medicine_id}-${i}`} className="px-5 py-3.5">
                      <div className="flex items-start justify-between gap-3">
                        <div className="min-w-0">
                          <div className="text-sm font-semibold text-neutral-900 dark:text-neutral-100 truncate">
                            {risk.medicine_name}
                          </div>
                          <div className="text-xs text-neutral-500 dark:text-neutral-400 truncate">
                            {risk.hospital_name}
                          </div>
                        </div>
                        <Badge variant={score >= 80 ? 'critical' : score >= 60 ? 'high' : 'medium'}>
                          {risk.risk_level || `${score}/100`}
                        </Badge>
                      </div>
                      <div className="mt-2.5 flex items-center gap-3">
                        <div className="flex-1 h-1.5 rounded-full bg-neutral-200 dark:bg-neutral-800 overflow-hidden">
                          <div
                            className={clsx(
                              'h-full rounded-full transition-all',
                              score >= 80
                                ? 'bg-danger-500'
                                : score >= 60
                                ? 'bg-warning-500'
                                : 'bg-primary-500'
                            )}
                            style={{ width: `${pct}%` }}
                          />
                        </div>
                        <span className="font-mono text-[11px] tabular-nums text-neutral-600 dark:text-neutral-300">
                          {dos.toFixed(1)}d supply
                        </span>
                      </div>
                    </div>
                  )
                })}
              </div>
            ) : (
              <div className="p-6">
                <EmptyState
                  iconType="forecast"
                  title="Network Supply Stable"
                  description="No critical or high-risk shortages detected right now."
                />
              </div>
            )}
          </div>

          {/* Procurement & Quick Launch Matrix */}
          <div className="card p-5 space-y-4">
            <div className="flex items-center justify-between">
              <div>
                <div className="font-mono text-[11px] uppercase tracking-wider text-neutral-500">
                  Procurement Pulse
                </div>
                <h2 className="font-display text-lg font-bold">Order Readiness</h2>
              </div>
              <ShoppingCart className="w-4 h-4 text-primary-500 dark:text-success-400" />
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div className="p-3.5 rounded-md bg-neutral-50 dark:bg-neutral-950/60 border border-neutral-200 dark:border-neutral-800">
                <div className="font-mono text-[10px] uppercase tracking-wider text-neutral-500">
                  Recommended Orders
                </div>
                <div className="font-display text-2xl font-bold tabular-nums mt-1">
                  {procurementStats?.total_recommendations ?? 0}
                </div>
              </div>
              <div className="p-3.5 rounded-md bg-neutral-50 dark:bg-neutral-950/60 border border-neutral-200 dark:border-neutral-800">
                <div className="font-mono text-[10px] uppercase tracking-wider text-neutral-500">
                  Est. Procurement
                </div>
                <div className="font-display text-2xl font-bold tabular-nums mt-1">
                  ${Math.round(procurementStats?.total_estimated_cost ?? 0).toLocaleString()}
                </div>
              </div>
            </div>

            <div className="grid grid-cols-2 gap-2 pt-2">
              <Link to="/network-map" className="btn-secondary btn-sm justify-start">
                <Map className="w-3.5 h-3.5 text-primary-500 dark:text-success-400" />
                Live Network Map
              </Link>
              <Link to="/ai-assistant" className="btn-secondary btn-sm justify-start">
                <Bot className="w-3.5 h-3.5 text-info-500" />
                Ask AI Copilot
              </Link>
              <Link to="/procurement" className="btn-secondary btn-sm justify-start">
                <ShoppingCart className="w-3.5 h-3.5 text-warning-500" />
                EOQ Planner
              </Link>
              <Link to="/medicines" className="btn-secondary btn-sm justify-start">
                <Pill className="w-3.5 h-3.5 text-danger-500" />
                WHO ATC Catalog
              </Link>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
