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
  Clock,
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
          title="Unable to load supply chain overview"
          description="Could not reach the backend service. Ensure the FastAPI server is running on port 8000."
          action={{ children: 'Retry Connection', onClick: handleRefreshAll }}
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
    <div className="space-y-7">
      {/* Editorial Overview Header */}
      <div className="card p-6 sm:p-7 flex flex-col lg:flex-row lg:items-center lg:justify-between gap-5">
        <div>
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-xl bg-[#F0E5D8] text-xs font-semibold uppercase tracking-wider text-[#542B35]">
            <Activity className="w-3.5 h-3.5 text-[#C87555]" />
            <span>Network Supply Overview</span>
          </div>
          <h1 className="font-display text-2xl sm:text-3xl font-bold text-[#221A1D] mt-2.5">
            Hospital Supply Command
          </h1>
          <p className="text-sm text-[#5B5052] mt-1.5">
            Signed in as <span className="font-semibold text-[#221A1D]">{user?.full_name || 'Operator'}</span> · Tracking{' '}
            <span className="font-semibold text-[#542B35] tabular-nums">{networkOverview.total_hospitals || 0}</span> facilities and{' '}
            <span className="font-semibold text-[#542B35] tabular-nums">{(inventoryData.total_units || 0).toLocaleString()}</span> active units
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <Link to="/redistribution" className="btn-primary btn-sm">
            <ArrowRightLeft className="w-4 h-4" />
            Redistribution Network
          </Link>
          <Link to="/simulator" className="btn-secondary btn-sm">
            <Zap className="w-4 h-4 text-[#542B35]" />
            Scenario Simulator
          </Link>
          <Button
            variant="outline"
            size="sm"
            onClick={handleRefreshAll}
            leftIcon={<RefreshCw className="w-3.5 h-3.5" />}
          >
            Refresh
          </Button>
        </div>
      </div>

      {/* 4-Metric Editorial Ledger Strip (Clickable Navigation Cards) */}
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 border border-[#E4D9CB] rounded-2xl overflow-hidden bg-white shadow-sm divide-y sm:divide-y-0 sm:divide-x divide-[#E4D9CB]">
        <Link to="/hospitals" className="p-6 flex flex-col justify-between hover:bg-[#FAF7F2]/70 transition-colors">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-wider text-[#766A68]">
              Hospitals
            </span>
            <span className="w-8 h-8 rounded-xl bg-[#F0E5D8] text-[#542B35] flex items-center justify-center">
              <Building2 className="w-4 h-4" />
            </span>
          </div>
          <div className="mt-4 flex items-baseline justify-between">
            <span className="font-display text-3xl font-bold text-[#221A1D] tabular-nums">
              {networkOverview.total_hospitals || 0}
            </span>
            <span className="text-xs font-medium text-[#5B5052]">
              {networkOverview.pending_transfers || 0} waiting approval · {networkOverview.completed_transfers || 0} delivered
            </span>
          </div>
          <div className="mt-4 pt-3 border-t border-[#EFE7DC] flex items-center justify-between text-xs text-[#5B5052]">
            <span>{networkOverview.total_medicines || 0} cataloged medicines</span>
            <span className="font-semibold text-[#C87555] inline-flex items-center gap-0.5">
              View <ArrowUpRight className="w-3.5 h-3.5" />
            </span>
          </div>
        </Link>

        <Link to="/inventory" className="p-6 flex flex-col justify-between hover:bg-[#FAF7F2]/70 transition-colors">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-wider text-[#766A68]">
              Medicine Inventory
            </span>
            <span className="w-8 h-8 rounded-xl bg-[#F0E5D8] text-[#542B35] flex items-center justify-center">
              <Package className="w-4 h-4" />
            </span>
          </div>
          <div className="mt-4 flex items-baseline justify-between">
            <span className="font-display text-3xl font-bold text-[#221A1D] tabular-nums">
              ${Math.round(totalInventoryVal).toLocaleString()}
            </span>
            <span className="text-xs font-medium text-[#5B5052]">
              {inventoryData.total_batches || 0} batches
            </span>
          </div>
          <div className="mt-4 pt-3 border-t border-[#EFE7DC] flex items-center justify-between text-xs text-[#5B5052]">
            <span>{(inventoryData.total_available || 0).toLocaleString()} usable units</span>
            <span className="font-semibold text-[#C87555] inline-flex items-center gap-0.5">
              Open Stock <ArrowUpRight className="w-3.5 h-3.5" />
            </span>
          </div>
        </Link>

        <Link to="/forecasting" className="p-6 flex flex-col justify-between hover:bg-[#FBF2F2]/40 transition-colors">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-wider text-[#766A68]">
              Medicines Running Out
            </span>
            <span className="w-8 h-8 rounded-xl bg-[#FBF2F2] text-[#A93838] border border-[#EAC2C2] flex items-center justify-center">
              <ShieldAlert className="w-4 h-4" />
            </span>
          </div>
          <div className="mt-4 flex items-baseline justify-between">
            <span className="font-display text-3xl font-bold text-[#A93838] tabular-nums">
              {criticalCount}
            </span>
            <Badge variant={criticalCount > 0 ? 'critical' : 'low'}>
              {highCount} high risk
            </Badge>
          </div>
          <div className="mt-4 pt-3 border-t border-[#EFE7DC] flex items-center justify-between text-xs text-[#5B5052]">
            <span>Less than 7 days supply</span>
            <span className="font-semibold text-[#A93838] inline-flex items-center gap-0.5">
              Inspect Risk <ArrowUpRight className="w-3.5 h-3.5" />
            </span>
          </div>
        </Link>

        <Link to="/expiry" className="p-6 flex flex-col justify-between hover:bg-[#FCF8EE]/50 transition-colors">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase tracking-wider text-[#766A68]">
              Expiring Within 30d
            </span>
            <span className="w-8 h-8 rounded-xl bg-[#FCF8EE] text-[#7F5B1B] border border-[#F0DCB1] flex items-center justify-center">
              <Clock className="w-4 h-4" />
            </span>
          </div>
          <div className="mt-4 flex items-baseline justify-between">
            <span className="font-display text-3xl font-bold text-[#B88735] tabular-nums">
              {expiring30}
            </span>
            <span className="text-xs font-medium text-[#7F5B1B]">
              {expiredCount} expired
            </span>
          </div>
          <div className="mt-4 pt-3 border-t border-[#EFE7DC] flex items-center justify-between text-xs text-[#5B5052]">
            <span>At-risk value ${Math.round(inventoryData.expiring_value || 0).toLocaleString()}</span>
            <span className="font-semibold text-[#946A25] inline-flex items-center gap-0.5">
              Expiry Watch <ArrowUpRight className="w-3.5 h-3.5" />
            </span>
          </div>
        </Link>
      </div>

      {/* Quick Action Bar for Transfers & Recommended Purchases */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <Link to="/transfers" className="card p-4 flex items-center justify-between hover:border-[#C87555] transition-colors">
          <div>
            <div className="text-xs font-semibold uppercase tracking-wider text-[#766A68]">Transfers Waiting Approval</div>
            <div className="font-display text-2xl font-bold text-[#542B35] mt-1">{networkOverview.pending_transfers || 0}</div>
          </div>
          <ArrowRightLeft className="w-5 h-5 text-[#C87555]" />
        </Link>
        <Link to="/procurement" className="card p-4 flex items-center justify-between hover:border-[#C87555] transition-colors">
          <div>
            <div className="text-xs font-semibold uppercase tracking-wider text-[#766A68]">Recommended Purchases</div>
            <div className="font-display text-2xl font-bold text-[#542B35] mt-1">{procurementStats?.total_recommendations ?? networkOverview.procurement_recommendations ?? 0}</div>
          </div>
          <ShoppingCart className="w-5 h-5 text-[#C87555]" />
        </Link>
        <Link to="/medicines" className="card p-4 flex items-center justify-between hover:border-[#C87555] transition-colors">
          <div>
            <div className="text-xs font-semibold uppercase tracking-wider text-[#766A68]">Tracked Medicines</div>
            <div className="font-display text-2xl font-bold text-[#542B35] mt-1">{networkOverview.total_medicines || 0}</div>
          </div>
          <Pill className="w-5 h-5 text-[#C87555]" />
        </Link>
      </div>

      {/* Main Content Two-Column Grid */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-6">
        {/* Left 7 Cols */}
        <div className="xl:col-span-7 min-w-0 space-y-6">
          <div className="card p-6">
            <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 mb-5">
              <div>
                <div className="text-xs font-semibold uppercase tracking-wider text-[#C87555]">
                  Dispensing Trend
                </div>
                <h2 className="font-display text-lg font-bold text-[#221A1D] mt-0.5">
                  30-Day Network Consumption
                </h2>
              </div>
              <div className="flex items-center gap-2 text-xs">
                <span className="px-3 py-1.5 rounded-xl bg-[#F0E5D8] text-[#221A1D] font-medium tabular-nums">
                  Total: <strong>{(consumptionData.total_consumption || 0).toLocaleString()}</strong>
                </span>
                <span className="px-3 py-1.5 rounded-xl bg-[#FAF7F2] border border-[#E4D9CB] text-[#542B35] font-medium tabular-nums">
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
                    color: '#C87555',
                  },
                ]}
                height={280}
                showLegend={false}
              />
            ) : (
              <EmptyState
                iconType="forecast"
                title="No consumption history"
                description="Record daily dispensing in Medicine Inventory to track trends."
              />
            )}
          </div>

          <div className="card overflow-hidden">
            <div className="px-6 py-4 border-b border-[#E4D9CB] bg-[#FAF7F2] flex items-center justify-between">
              <div>
                <div className="text-xs font-semibold uppercase tracking-wider text-[#766A68]">
                  Activity Log
                </div>
                <h2 className="font-display text-lg font-bold text-[#221A1D]">
                  Recent Stock Movements
                </h2>
              </div>
              <Link to="/inventory" className="btn-outline btn-sm">
                Full Inventory
              </Link>
            </div>

            {recentActivity.length > 0 ? (
              <div className="divide-y divide-[#EFE7DC]">
                {recentActivity.slice(0, 6).map((act) => (
                  <div key={act.id} className="px-6 py-3.5 flex items-center justify-between gap-4 hover:bg-[#FAF7F2] transition-colors">
                    <div className="min-w-0">
                      <p className="text-sm font-medium text-[#221A1D] truncate">{act.message}</p>
                      <p className="text-xs text-[#766A68] mt-0.5">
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
                  description="Adjustments, transfers, and dispensing appear here."
                />
              </div>
            )}
          </div>
        </div>

        {/* Right 5 Cols */}
        <div className="xl:col-span-5 space-y-6">
          <div className="card overflow-hidden">
            <div className="px-6 py-4 border-b border-[#E4D9CB] bg-[#FAF7F2] flex items-center justify-between">
              <div>
                <div className="text-xs font-semibold uppercase tracking-wider text-[#A93838]">
                  Priority Triage
                </div>
                <h2 className="font-display text-lg font-bold text-[#221A1D]">
                  Stockout Risk Queue
                </h2>
              </div>
              <Link to="/redistribution" className="btn-outline btn-sm">
                Resolve
              </Link>
            </div>

            {topRisks.length > 0 ? (
              <div className="divide-y divide-[#EFE7DC]">
                {topRisks.slice(0, 6).map((risk, i) => {
                  const dos = Number(risk.days_of_supply ?? 0)
                  const score = Number(risk.risk_score ?? 0)
                  const pct = Math.min(100, Math.max(4, (dos / 30) * 100))
                  return (
                    <div key={`${risk.hospital_id}-${risk.medicine_id}-${i}`} className="px-6 py-4">
                      <div className="flex items-start justify-between gap-3">
                        <div className="min-w-0">
                          <div className="text-sm font-semibold text-[#221A1D] truncate">
                            {risk.medicine_name}
                          </div>
                          <div className="text-xs text-[#5B5052] truncate">{risk.hospital_name}</div>
                        </div>
                        <Badge variant={score >= 80 ? 'critical' : score >= 60 ? 'high' : 'medium'}>
                          {risk.risk_level || `${score}/100`}
                        </Badge>
                      </div>
                      <div className="mt-2.5 flex items-center gap-3">
                        <div className="flex-1 h-2 rounded-full bg-[#F0E5D8] overflow-hidden">
                          <div
                            className={clsx(
                              'h-full rounded-full transition-all',
                              score >= 80
                                ? 'bg-[#A93838]'
                                : score >= 60
                                ? 'bg-[#D6A34D]'
                                : 'bg-[#542B35]'
                            )}
                            style={{ width: `${pct}%` }}
                          />
                        </div>
                        <span className="text-xs font-semibold tabular-nums text-[#542B35]">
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

          {/* Warm Sand Secondary Action Panel */}
          <div className="card-sand p-6 space-y-4">
            <div className="flex items-center justify-between">
              <div>
                <div className="text-xs font-semibold uppercase tracking-wider text-[#542B35]">
                  Procurement Overview
                </div>
                <h2 className="font-display text-lg font-bold text-[#221A1D]">Order Readiness</h2>
              </div>
              <ShoppingCart className="w-5 h-5 text-[#C87555]" />
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div className="p-4 rounded-xl bg-white border border-[#E4D4C2]">
                <div className="text-xs font-medium text-[#766A68]">Recommended Orders</div>
                <div className="font-display text-2xl font-bold text-[#221A1D] tabular-nums mt-1">
                  {procurementStats?.total_recommendations ?? 0}
                </div>
              </div>
              <div className="p-4 rounded-xl bg-white border border-[#E4D4C2]">
                <div className="text-xs font-medium text-[#766A68]">Estimated Cost</div>
                <div className="font-display text-2xl font-bold text-[#542B35] tabular-nums mt-1">
                  ${Math.round(procurementStats?.total_estimated_cost ?? 0).toLocaleString()}
                </div>
              </div>
            </div>

            <div className="grid grid-cols-2 gap-2.5 pt-1">
              <Link to="/network-map" className="btn-outline btn-sm justify-start">
                <Map className="w-3.5 h-3.5 text-[#542B35]" />
                Network Map
              </Link>
              <Link to="/ai-assistant" className="btn-outline btn-sm justify-start">
                <Bot className="w-3.5 h-3.5 text-[#C87555]" />
                AI Assistant
              </Link>
              <Link to="/procurement" className="btn-outline btn-sm justify-start">
                <ShoppingCart className="w-3.5 h-3.5 text-[#B88735]" />
                Procurement
              </Link>
              <Link to="/medicines" className="btn-outline btn-sm justify-start">
                <Pill className="w-3.5 h-3.5 text-[#542B35]" />
                Medicine Catalog
              </Link>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
