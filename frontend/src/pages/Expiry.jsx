import { useState, useEffect } from 'react'
import { Clock, AlertTriangle, RefreshCw, BellRing } from 'lucide-react'
import { useExpiringBatches, useExpiryStats } from '../hooks'
import { hospitalService, expiryService } from '../services'
import { Button, Select, Badge, DataTable, EmptyState, PageSkeleton } from '../components/common'
import toast from 'react-hot-toast'

export default function Expiry() {
  const [withinDays, setWithinDays] = useState(90)
  const [hospitalId, setHospitalId] = useState('')
  const [hospitals, setHospitals] = useState([])
  const [generatingAlerts, setGeneratingAlerts] = useState(false)

  const {
    batches = [],
    pagination,
    loading,
    refresh,
    setPage,
    setPageSize,
  } = useExpiringBatches({ within_days: 90, page_size: 20 })

  const { stats, refresh: refreshStats } = useExpiryStats()

  useEffect(() => {
    hospitalService
      .list({ size: 100 })
      .then((res) => setHospitals(Array.isArray(res) ? res : res?.data || []))
      .catch(() => {})
  }, [])

  const applyFilters = (nextDays = withinDays, nextHosp = hospitalId) => {
    refresh({
      within_days: nextDays,
      hospital_id: nextHosp || undefined,
    })
  }

  const handleGenerateAlerts = async () => {
    setGeneratingAlerts(true)
    try {
      const res = await expiryService.generateAlerts({
        hospital_id: hospitalId || undefined,
        days_threshold: Number(withinDays),
      })
      toast.success(`Generated ${res?.alerts_created ?? 0} expiry alerts`)
      refreshStats()
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Failed to generate expiry alerts (Admin role required)')
    } finally {
      setGeneratingAlerts(false)
    }
  }

  const columns = [
    {
      key: 'batch_number',
      header: 'Batch',
      render: (v) => <span className="font-mono text-xs font-semibold">{v}</span>,
    },
    {
      key: 'medicine_name',
      header: 'Medicine',
      render: (v) => <span className="font-medium">{v}</span>,
    },
    {
      key: 'hospital_name',
      header: 'Facility',
      render: (v) => <span className="text-xs text-neutral-500">{v}</span>,
    },
    {
      key: 'available_quantity',
      header: 'Available',
      align: 'right',
      render: (v) => <span className="font-mono tabular-nums">{(v ?? 0).toLocaleString()}</span>,
    },
    {
      key: 'expiry_date',
      header: 'Expiry Date',
      render: (v) => <span className="font-mono text-xs">{v}</span>,
    },
    {
      key: 'days_to_expiry',
      header: 'Days Left',
      align: 'right',
      render: (v) => (
        <span className={`font-mono font-bold tabular-nums ${v < 0 ? 'text-danger-500' : v <= 30 ? 'text-warning-500' : 'text-neutral-700 dark:text-neutral-200'}`}>
          {v < 0 ? `Expired (${Math.abs(v)}d)` : `${v}d`}
        </span>
      ),
    },
    {
      key: 'risk_level',
      header: 'Risk',
      render: (v) => (
        <Badge variant={v === 'CRITICAL' ? 'critical' : v === 'HIGH' ? 'high' : v === 'MEDIUM' ? 'medium' : 'low'}>
          {v}
        </Badge>
      ),
    },
    {
      key: 'expiry_value',
      header: 'Value at Risk',
      align: 'right',
      render: (v) => <span className="font-mono text-xs">${Number(v || 0).toFixed(2)}</span>,
    },
  ]

  if (loading && batches.length === 0) return <PageSkeleton />

  return (
    <div className="space-y-6">
      <div className="card p-5 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <div className="font-mono text-[11px] uppercase tracking-widest text-warning-500">
            FEFO Shelf-Life Telemetry
          </div>
          <h1 className="font-display text-2xl font-bold mt-1">Medicine Expiry Intelligence</h1>
          <p className="text-sm text-neutral-500 mt-0.5">
            Identify expiring stock early and prioritize First-Expired-First-Out redistribution
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Button variant="outline" size="sm" onClick={() => { applyFilters(); refreshStats() }} leftIcon={<RefreshCw className="w-3.5 h-3.5" />}>
            Sync
          </Button>
          <Button size="sm" onClick={handleGenerateAlerts} disabled={generatingAlerts} leftIcon={<BellRing className="w-3.5 h-3.5" />}>
            {generatingAlerts ? 'Scanning...' : 'Generate Alerts'}
          </Button>
        </div>
      </div>

      {/* Horizon Summary Strip */}
      <div className="grid grid-cols-2 lg:grid-cols-4 border border-neutral-200 dark:border-neutral-800 rounded-lg overflow-hidden bg-neutral-0 dark:bg-neutral-900 divide-y lg:divide-y-0 lg:divide-x divide-neutral-200 dark:divide-neutral-800">
        <div className="p-4">
          <div className="font-mono text-[11px] uppercase text-danger-500">Expired Batches</div>
          <div className="font-display text-2xl font-bold tabular-nums mt-1 text-danger-500">{stats?.expired_batches ?? 0}</div>
          <div className="font-mono text-xs text-neutral-500 mt-0.5">${Math.round(stats?.expired_value ?? 0).toLocaleString()}</div>
        </div>
        <div className="p-4">
          <div className="font-mono text-[11px] uppercase text-warning-500">Expiring &le; 30d</div>
          <div className="font-display text-2xl font-bold tabular-nums mt-1 text-warning-500">{stats?.expiring_30_days ?? 0}</div>
        </div>
        <div className="p-4">
          <div className="font-mono text-[11px] uppercase text-neutral-500">Expiring &le; 60d</div>
          <div className="font-display text-2xl font-bold tabular-nums mt-1">{stats?.expiring_60_days ?? 0}</div>
        </div>
        <div className="p-4">
          <div className="font-mono text-[11px] uppercase text-neutral-500">Expiring &le; 90d</div>
          <div className="font-display text-2xl font-bold tabular-nums mt-1">{stats?.expiring_90_days ?? 0}</div>
        </div>
      </div>

      {/* Filter Bar */}
      <div className="card p-4 grid grid-cols-1 sm:grid-cols-2 gap-3">
        <Select
          label="Alert Window"
          value={String(withinDays)}
          onChange={(e) => {
            const d = Number(e.target.value)
            setWithinDays(d)
            applyFilters(d, hospitalId)
          }}
          options={[
            { value: '7', label: 'Critical (Within 7 days)' },
            { value: '30', label: 'High (Within 30 days)' },
            { value: '60', label: 'Medium (Within 60 days)' },
            { value: '90', label: 'Standard (Within 90 days)' },
            { value: '180', label: 'Extended (Within 180 days)' },
          ]}
        />
        <Select
          label="Filter by Facility"
          value={hospitalId}
          onChange={(e) => {
            const h = e.target.value
            setHospitalId(h)
            applyFilters(withinDays, h)
          }}
          options={[
            { value: '', label: 'All Hospitals' },
            ...hospitals.map((h) => ({ value: h.id, label: h.name })),
          ]}
        />
      </div>

      <div className="card overflow-hidden">
        {batches.length > 0 ? (
          <DataTable
            columns={columns}
            data={batches}
            loading={loading}
            pagination={pagination}
            onPageChange={setPage}
            onPageSizeChange={setPageSize}
          />
        ) : (
          <div className="p-8">
            <EmptyState
              iconType="expiry"
              title="No expiring batches in this window"
              description="Adjust the alert window or hospital filter to inspect other batches."
            />
          </div>
        )}
      </div>
    </div>
  )
}
