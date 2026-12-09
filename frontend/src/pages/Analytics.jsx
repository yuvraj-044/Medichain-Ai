import { useState } from 'react'
import { Download, RefreshCw } from 'lucide-react'
import {
  useDashboardAnalytics,
  useNetworkOverview,
  useConsumptionAnalytics,
  useInventoryAnalytics,
  useFinancialAnalytics,
  useExportData,
} from '../hooks'
import { Button, PageSkeleton } from '../components/common'
import { AreaChart, BarChart } from '../components/charts'
import toast from 'react-hot-toast'

export default function Analytics() {
  const [activeTab, setActiveTab] = useState('consumption')
  const [days, setDays] = useState(30)

  const { analytics: dashboard, loading: dashLoading, refresh: refreshDash } = useDashboardAnalytics({ days })
  const { overview, loading: netLoading } = useNetworkOverview()
  const { analytics: consumption, loading: consLoading, refresh: refreshCons } = useConsumptionAnalytics({ days })
  const { analytics: inventory, loading: invLoading } = useInventoryAnalytics()
  const { analytics: financial, loading: finLoading } = useFinancialAnalytics()
  const { exportData } = useExportData()

  const loading = dashLoading || netLoading || consLoading || invLoading || finLoading

  const handleExport = async (type) => {
    try {
      await exportData({ report_type: type, days })
      toast.success(`Exported ${type} CSV`)
    } catch {
      toast.error('CSV export failed')
    }
  }

  if (loading && !dashboard) return <PageSkeleton />

  return (
    <div className="space-y-6">
      <div className="card p-5 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <div className="font-mono text-[11px] uppercase tracking-widest text-primary-500 dark:text-success-400">
            Executive Supply Intelligence
          </div>
          <h1 className="font-display text-2xl font-bold mt-1">Analytics & Reporting</h1>
          <p className="text-sm text-neutral-500 mt-0.5">
            Live database aggregations across consumption, inventory valuation, and financial exposure
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <select
            value={days}
            onChange={(e) => {
              const d = Number(e.target.value)
              setDays(d)
              refreshDash({ days: d })
              refreshCons({ days: d })
            }}
            className="input w-36 text-xs"
          >
            <option value={7}>Last 7 days</option>
            <option value={30}>Last 30 days</option>
            <option value={90}>Last 90 days</option>
          </select>
          <Button variant="outline" size="sm" onClick={() => handleExport('inventory')} leftIcon={<Download className="w-3.5 h-3.5" />}>
            Inventory CSV
          </Button>
          <Button variant="outline" size="sm" onClick={() => handleExport('consumption')} leftIcon={<Download className="w-3.5 h-3.5" />}>
            Consumption CSV
          </Button>
          <Button variant="outline" size="sm" onClick={() => refreshDash({ days })} leftIcon={<RefreshCw className="w-3.5 h-3.5" />}>
            Sync
          </Button>
        </div>
      </div>

      {/* Financial Summary Strip */}
      <div className="grid grid-cols-2 lg:grid-cols-4 border border-neutral-200 dark:border-neutral-800 rounded-lg overflow-hidden bg-neutral-0 dark:bg-neutral-900 divide-y lg:divide-y-0 lg:divide-x divide-neutral-200 dark:divide-neutral-800">
        <div className="p-4">
          <div className="font-mono text-[11px] uppercase text-neutral-500">Inventory Valuation</div>
          <div className="font-display text-2xl font-bold tabular-nums mt-1">
            ${Math.round(financial?.total_inventory_value ?? 0).toLocaleString()}
          </div>
        </div>
        <div className="p-4">
          <div className="font-mono text-[11px] uppercase text-warning-500">Expiry Exposure (30d)</div>
          <div className="font-display text-2xl font-bold tabular-nums mt-1 text-warning-500">
            ${Math.round(financial?.expiring_at_risk_value ?? 0).toLocaleString()}
          </div>
        </div>
        <div className="p-4">
          <div className="font-mono text-[11px] uppercase text-neutral-500">Total Network Beds</div>
          <div className="font-display text-2xl font-bold tabular-nums mt-1">
            {(overview?.total_beds ?? 0).toLocaleString()}
          </div>
        </div>
        <div className="p-4">
          <div className="font-mono text-[11px] uppercase text-neutral-500">Units Consumed ({days}d)</div>
          <div className="font-display text-2xl font-bold tabular-nums mt-1">
            {(consumption?.total_consumed ?? 0).toLocaleString()}
          </div>
        </div>
      </div>

      {/* Tabs */}
      <div className="flex items-center gap-2 border-b border-neutral-200 dark:border-neutral-800">
        {[
          { id: 'consumption', label: 'Consumption Trends' },
          { id: 'inventory', label: 'Inventory & Expiry Buckets' },
          { id: 'hospitals', label: 'Hospital Comparison' },
        ].map((t) => (
          <button
            key={t.id}
            onClick={() => setActiveTab(t.id)}
            className={`px-4 py-2.5 text-sm font-medium border-b-2 transition-colors ${
              activeTab === t.id
                ? 'border-primary-500 text-primary-600 dark:border-success-400 dark:text-success-400'
                : 'border-transparent text-neutral-500 hover:text-neutral-900 dark:hover:text-neutral-100'
            }`}
          >
            {t.label}
          </button>
        ))}
      </div>

      {activeTab === 'consumption' && (
        <div className="grid grid-cols-1 xl:grid-cols-12 gap-6">
          <div className="xl:col-span-8 card p-5">
            <h2 className="font-display text-lg font-bold mb-4">Daily Consumption ({days}d)</h2>
            <AreaChart
              data={consumption?.trend || []}
              xKey="date"
              series={[{ key: 'quantity', name: 'Units Consumed', color: '#0a5c4a' }]}
              height={300}
            />
          </div>
          <div className="xl:col-span-4 card p-5">
            <h2 className="font-display text-lg font-bold mb-4">Top Consumed Medicines</h2>
            <div className="space-y-3">
              {(consumption?.top_medicines || []).slice(0, 8).map((m) => (
                <div key={m.name} className="flex items-center justify-between text-xs border-b border-neutral-200/60 dark:border-neutral-800 pb-2">
                  <span className="font-medium truncate pr-2">{m.name}</span>
                  <span className="font-mono font-semibold tabular-nums">{m.quantity.toLocaleString()}</span>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {activeTab === 'inventory' && (
        <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
          <div className="card p-5">
            <h2 className="font-display text-lg font-bold mb-4">Batch Expiry Horizon Distribution</h2>
            <BarChart
              data={inventory?.expiry_distribution || []}
              xKey="bucket"
              series={[{ key: 'count', name: 'Batches', color: '#c97a10' }]}
              height={280}
            />
          </div>
          <div className="card p-5">
            <h2 className="font-display text-lg font-bold mb-4">Stock Value by Therapeutic Category</h2>
            <BarChart
              data={(inventory?.by_category || []).slice(0, 8)}
              xKey="category"
              series={[{ key: 'value', name: 'Value ($)', color: '#1d4e89' }]}
              height={280}
            />
          </div>
        </div>
      )}

      {activeTab === 'hospitals' && (
        <div className="card overflow-hidden">
          <div className="table-container">
            <table className="table">
              <thead>
                <tr>
                  <th>Hospital</th>
                  <th>Type</th>
                  <th className="text-right">Beds</th>
                  <th className="text-right">Batches</th>
                  <th className="text-right">Total Units</th>
                  <th className="text-right">Valuation</th>
                  <th className="text-right">Expiring 30d</th>
                </tr>
              </thead>
              <tbody>
                {(overview?.hospitals || []).map((h) => (
                  <tr key={h.hospital_id}>
                    <td className="font-medium">{h.name}</td>
                    <td className="font-mono text-xs">{h.hospital_type}</td>
                    <td className="text-right font-mono">{h.bed_capacity}</td>
                    <td className="text-right font-mono">{h.total_batches}</td>
                    <td className="text-right font-mono">{h.total_units?.toLocaleString()}</td>
                    <td className="text-right font-mono">${Math.round(h.total_value || 0).toLocaleString()}</td>
                    <td className="text-right font-mono text-warning-500">{h.expiring_30_days}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  )
}
