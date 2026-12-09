import { useState, useMemo } from 'react'
import { Download, RefreshCw } from 'lucide-react'
import {
  useDashboardAnalytics,
  useNetworkOverview,
  useConsumptionAnalytics,
  useInventoryAnalytics,
  useFinancialAnalytics,
  useExportData,
} from '../hooks'
import { Button, EmptyState, PageSkeleton } from '../components/common'
import { AreaChart, BarChart, PieChart } from '../components/charts'
import toast from 'react-hot-toast'

export default function Analytics() {
  const [activeTab, setActiveTab] = useState('consumption')
  const [days, setDays] = useState(30)

  const { analytics: dashboard, loading: dashLoading, refresh: refreshDash } = useDashboardAnalytics({ days })
  const { overview, loading: netLoading, refresh: refreshOverview } = useNetworkOverview()
  const { analytics: consumption, loading: consLoading, refresh: refreshCons } = useConsumptionAnalytics({ days })
  const { analytics: inventory, loading: invLoading, refresh: refreshInv } = useInventoryAnalytics()
  const { analytics: financial, loading: finLoading, refresh: refreshFin } = useFinancialAnalytics()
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

  const refreshAll = () => {
    refreshDash({ days })
    refreshCons({ days })
    refreshOverview()
    refreshInv()
    refreshFin()
  }

  const hospitalChartRows = useMemo(
    () =>
      (overview?.hospitals || [])
        .filter((h) => (h.total_units || 0) > 0 || (h.total_batches || 0) > 0)
        .slice(0, 10)
        .map((h) => ({
          name: h.name.replace(/ Hospital| Medical Center/g, ''),
          fullName: h.name,
          units: h.total_units || 0,
          value: Math.round(h.total_value || 0),
          expiring: h.expiring_30_days || 0,
          batches: h.total_batches || 0,
        })),
    [overview]
  )

  const categoryPieData = useMemo(
    () =>
      (inventory?.by_category || []).slice(0, 6).map((c) => ({
        name: c.category,
        value: c.units || 0,
      })),
    [inventory]
  )

  const financialChartData = useMemo(
    () => [
      { name: 'Total Stock Value', amount: Math.round(financial?.total_inventory_value ?? 0) },
      { name: 'Expiry Risk (30d)', amount: Math.round(financial?.expiring_at_risk_value ?? 0) },
      { name: 'Procurement Spend', amount: Math.round(financial?.procurement_committed_value ?? 0) },
    ],
    [financial]
  )

  const financialPieData = useMemo(() => {
    const totalVal = Math.max(0, financial?.total_inventory_value ?? 0)
    const atRisk = Math.min(totalVal, Math.max(0, financial?.expiring_at_risk_value ?? 0))
    const safeVal = Math.max(0, totalVal - atRisk)
    return [
      { name: 'Healthy Inventory Value', value: Math.round(safeVal), color: '#542B35' },
      { name: 'At-Risk Expiring Value (30d)', value: Math.round(atRisk), color: '#D6A34D' },
      { name: 'Procurement Committed', value: Math.round(financial?.procurement_committed_value ?? 0), color: '#C87555' },
    ].filter((d) => d.value > 0)
  }, [financial])

  if (loading && !dashboard) return <PageSkeleton />

  return (
    <div className="space-y-6">
      <div className="card p-5 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <div className="font-mono text-[11px] uppercase tracking-widest text-primary-500">
            Executive Supply Intelligence
          </div>
          <h1 className="font-display text-2xl font-bold mt-1">Analytics &amp; Graphical Reports</h1>
          <p className="text-sm text-neutral-500 mt-0.5">
            Live visual analytics across medicine usage, expiry horizons, hospital stock distribution, and financial exposure.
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
            Usage CSV
          </Button>
          <Button variant="outline" size="sm" onClick={() => handleExport('stockout')} leftIcon={<Download className="w-3.5 h-3.5" />}>
            Stockout CSV
          </Button>
          <Button variant="outline" size="sm" onClick={() => handleExport('expiry')} leftIcon={<Download className="w-3.5 h-3.5" />}>
            Expiry CSV
          </Button>
          <Button variant="outline" size="sm" onClick={() => handleExport('transfers')} leftIcon={<Download className="w-3.5 h-3.5" />}>
            Transfers CSV
          </Button>
          <Button variant="outline" size="sm" onClick={() => handleExport('procurement')} leftIcon={<Download className="w-3.5 h-3.5" />}>
            Purchases CSV
          </Button>
          <Button variant="outline" size="sm" onClick={refreshAll} leftIcon={<RefreshCw className="w-3.5 h-3.5" />}>
            Sync
          </Button>
        </div>
      </div>

      {/* Financial Summary Strip */}
      <div className="grid grid-cols-2 lg:grid-cols-4 border border-[#E4D9CB] rounded-2xl overflow-hidden bg-white divide-y lg:divide-y-0 lg:divide-x divide-[#E4D9CB]">
        <div className="p-4">
          <div className="font-mono text-[11px] uppercase text-neutral-500">Inventory Valuation</div>
          <div className="font-display text-2xl font-bold tabular-nums mt-1 text-[#542B35]">
            ${Math.round(financial?.total_inventory_value ?? 0).toLocaleString()}
          </div>
        </div>
        <div className="p-4">
          <div className="font-mono text-[11px] uppercase text-[#946A25]">Expiry Exposure (30d)</div>
          <div className="font-display text-2xl font-bold tabular-nums mt-1 text-[#B88735]">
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
          <div className="font-mono text-[11px] uppercase text-neutral-500">Units Used ({days}d)</div>
          <div className="font-display text-2xl font-bold tabular-nums mt-1">
            {(consumption?.total_consumed ?? 0).toLocaleString()}
          </div>
        </div>
      </div>

      {/* Tabs */}
      <div className="flex flex-wrap items-center gap-2 border-b border-[#E4D9CB]">
        {[
          { id: 'consumption', label: 'Usage & Demand Graphs' },
          { id: 'inventory', label: 'Inventory & Expiry Graphs' },
          { id: 'hospitals', label: 'Hospital Comparison Graphs' },
          { id: 'financial', label: 'Financial Exposure Graphs' },
        ].map((t) => (
          <button
            key={t.id}
            type="button"
            onClick={() => setActiveTab(t.id)}
            className={`px-4 py-2.5 text-sm font-medium border-b-2 transition-colors ${
              activeTab === t.id
                ? 'border-[#542B35] text-[#542B35] font-semibold'
                : 'border-transparent text-neutral-500 hover:text-neutral-900'
            }`}
          >
            {t.label}
          </button>
        ))}
      </div>

      {/* TAB 1: CONSUMPTION TRENDS & DEPARTMENT / MEDICINE GRAPHS */}
      {activeTab === 'consumption' && (
        <div className="space-y-6">
          <div className="grid grid-cols-1 xl:grid-cols-12 gap-6">
            <div className="xl:col-span-7 card p-5 min-w-0">
              <h2 className="font-display text-lg font-bold mb-1">Daily Medicine Consumption ({days}d)</h2>
              <p className="text-xs text-neutral-500 mb-4">Total units dispensed across network wards per day</p>
              {(consumption?.trend || []).length > 0 ? (
                <AreaChart
                  data={consumption.trend}
                  xKey="date"
                  series={[{ key: 'quantity', name: 'Units Dispensed', color: '#C87555' }]}
                  height={300}
                />
              ) : (
                <EmptyState iconType="forecast" title="No daily usage records" description="Record dispensing in Medicine Inventory to generate this graph." />
              )}
            </div>
            <div className="xl:col-span-5 card p-5 min-w-0">
              <h2 className="font-display text-lg font-bold mb-1">Usage by Hospital Department</h2>
              <p className="text-xs text-neutral-500 mb-4">Dispensing volume split across wards</p>
              {(consumption?.by_department || []).length > 0 ? (
                <BarChart
                  data={(consumption.by_department || []).slice(0, 7)}
                  xKey="department"
                  series={[{ key: 'quantity', name: 'Units Used', color: '#542B35' }]}
                  height={300}
                />
              ) : (
                <EmptyState iconType="data" title="No department breakdown" />
              )}
            </div>
          </div>

          <div className="card p-5 min-w-0">
            <h2 className="font-display text-lg font-bold mb-1">Top Consumed Medicines ({days}d)</h2>
            <p className="text-xs text-neutral-500 mb-4">Highest-volume medicines dispensed across the network</p>
            {(consumption?.top_medicines || []).length > 0 ? (
              <BarChart
                data={(consumption.top_medicines || []).slice(0, 8)}
                xKey="name"
                layout="horizontal"
                series={[{ key: 'quantity', name: 'Units Consumed', color: '#C87555' }]}
                height={320}
              />
            ) : (
              <EmptyState iconType="data" title="No medicine usage data" />
            )}
          </div>
        </div>
      )}

      {/* TAB 2: INVENTORY & EXPIRY BUCKETS */}
      {activeTab === 'inventory' && (
        <div className="space-y-6">
          <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
            <div className="card p-5 min-w-0">
              <h2 className="font-display text-lg font-bold mb-1">Batch Expiry Horizon Distribution</h2>
              <p className="text-xs text-neutral-500 mb-4">Active inventory batches grouped by remaining shelf-life</p>
              {(inventory?.expiry_distribution || []).length > 0 ? (
                <BarChart
                  data={inventory.expiry_distribution}
                  xKey="bucket"
                  series={[{ key: 'count', name: 'Batches', color: '#D6A34D' }]}
                  height={300}
                />
              ) : (
                <EmptyState iconType="expiry" title="No expiry batch data" />
              )}
            </div>
            <div className="card p-5 min-w-0">
              <h2 className="font-display text-lg font-bold mb-1">Stock Value by Therapeutic Category</h2>
              <p className="text-xs text-neutral-500 mb-4">Current inventory valuation ($) per medicine class</p>
              {(inventory?.by_category || []).length > 0 ? (
                <BarChart
                  data={(inventory.by_category || []).slice(0, 8)}
                  xKey="category"
                  series={[{ key: 'value', name: 'Value ($)', color: '#542B35' }]}
                  height={300}
                />
              ) : (
                <EmptyState iconType="data" title="No category valuation data" />
              )}
            </div>
          </div>

          {categoryPieData.length > 0 && (
            <PieChart
              title="Unit Distribution by Medicine Category"
              subtitle="Share of total physical stock units on hand across top categories"
              data={categoryPieData}
              height={340}
            />
          )}
        </div>
      )}

      {/* TAB 3: HOSPITAL COMPARISON GRAPHS + TABLE */}
      {activeTab === 'hospitals' && (
        <div className="space-y-6">
          <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
            <div className="card p-5 min-w-0">
              <h2 className="font-display text-lg font-bold mb-1">Total Stock Units by Hospital</h2>
              <p className="text-xs text-neutral-500 mb-4">Physical units currently held at each active hospital</p>
              {hospitalChartRows.length > 0 ? (
                <BarChart
                  data={hospitalChartRows}
                  xKey="name"
                  layout="horizontal"
                  series={[{ key: 'units', name: 'Total Units', color: '#C87555' }]}
                  height={340}
                />
              ) : (
                <EmptyState iconType="data" title="No hospital stock data" />
              )}
            </div>
            <div className="card p-5 min-w-0">
              <h2 className="font-display text-lg font-bold mb-1">Hospital Valuation ($) &amp; Expiring Batches</h2>
              <p className="text-xs text-neutral-500 mb-4">Inventory capital alongside 30-day expiry batch count</p>
              {hospitalChartRows.length > 0 ? (
                <BarChart
                  data={hospitalChartRows}
                  xKey="name"
                  series={[
                    { key: 'value', name: 'Valuation ($)', color: '#542B35', yAxisId: 'left' },
                    { key: 'expiring', name: 'Expiring <=30d', color: '#D6A34D', yAxisId: 'right' },
                  ]}
                  height={340}
                />
              ) : (
                <EmptyState iconType="data" title="No hospital valuation data" />
              )}
            </div>
          </div>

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
                      <td className="text-right font-mono text-[#946A25]">{h.expiring_30_days}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      {/* TAB 4: FINANCIAL EXPOSURE GRAPHS */}
      {activeTab === 'financial' && (
        <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
          <div className="card p-5 min-w-0">
            <h2 className="font-display text-lg font-bold mb-1">Financial Risk &amp; Procurement Comparison</h2>
            <p className="text-xs text-neutral-500 mb-4">Total stock capital vs. 30-day expiry exposure vs. committed orders</p>
            <BarChart
              data={financialChartData}
              xKey="name"
              series={[{ key: 'amount', name: 'Amount ($)', color: '#542B35' }]}
              height={320}
            />
          </div>
          <PieChart
            title="Capital Risk Composition"
            subtitle={`Across ${financial?.active_purchase_orders ?? 0} planned/active purchase orders`}
            data={financialPieData}
            height={360}
          />
        </div>
      )}
    </div>
  )
}
