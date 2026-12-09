import { useState, useEffect } from 'react'
import { RefreshCw, BellRing, AlertTriangle } from 'lucide-react'
import { useExpiringBatches, useExpiryStats } from '../hooks'
import { hospitalService, expiryService } from '../services'
import { Button, Select, Badge, DataTable, EmptyState, PageSkeleton, Modal } from '../components/common'
import toast from 'react-hot-toast'

export default function Expiry() {
  const [withinDays, setWithinDays] = useState(30)
  const [showExpiredOnly, setShowExpiredOnly] = useState(false)
  const [expiredBatches, setExpiredBatches] = useState([])
  const [hospitalId, setHospitalId] = useState('')
  const [hospitals, setHospitals] = useState([])
  const [generatingAlerts, setGeneratingAlerts] = useState(false)
  const [selectedBatch, setSelectedBatch] = useState(null)

  const {
    batches = [],
    pagination,
    loading,
    refresh,
    setPage,
    setPageSize,
  } = useExpiringBatches({ within_days: 30, page_size: 20 })

  const { stats, refresh: refreshStats } = useExpiryStats()

  useEffect(() => {
    hospitalService
      .list({ size: 100 })
      .then((res) => setHospitals(Array.isArray(res) ? res : res?.data || []))
      .catch(() => {})
  }, [])

  const loadExpired = async (nextHosp = hospitalId) => {
    try {
      const res = await expiryService.getExpiredBatches({
        hospital_id: nextHosp || undefined,
        page_size: 50,
      })
      setExpiredBatches(Array.isArray(res) ? res : res?.data || [])
    } catch {
      setExpiredBatches([])
    }
  }

  const applyFilters = (nextDays = withinDays, nextHosp = hospitalId, expiredMode = showExpiredOnly) => {
    if (expiredMode) {
      loadExpired(nextHosp)
    } else {
      refresh({
        within_days: nextDays,
        hospital_id: nextHosp || undefined,
      })
    }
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

  const displayedBatches = showExpiredOnly ? expiredBatches : batches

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
      header: 'Hospital',
      render: (v) => <span className="text-xs text-neutral-500">{v}</span>,
    },
    {
      key: 'available_quantity',
      header: 'Usable Qty',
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
        <span className={`font-mono font-bold tabular-nums ${v < 0 ? 'text-[#A93838]' : v <= 30 ? 'text-[#946A25]' : 'text-neutral-700'}`}>
          {v < 0 ? `Expired (${Math.abs(v)}d ago)` : `${v}d`}
        </span>
      ),
    },
    {
      key: 'risk_level',
      header: 'Urgency',
      render: (v) => (
        <Badge variant={v === 'CRITICAL' ? 'critical' : v === 'HIGH' ? 'high' : v === 'MEDIUM' ? 'medium' : 'low'}>
          {v}
        </Badge>
      ),
    },
    {
      key: 'expiry_value',
      header: 'Potential Wastage',
      align: 'right',
      render: (v) => <span className="font-mono text-xs">${Number(v || 0).toFixed(2)}</span>,
    },
  ]

  if (loading && batches.length === 0) return <PageSkeleton />

  return (
    <div className="space-y-6">
      <div className="card p-5 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <div className="font-mono text-[11px] uppercase tracking-widest text-[#946A25]">
            Prevent Medicine Waste
          </div>
          <h1 className="font-display text-2xl font-bold mt-1">Expiry Watchlist</h1>
          <p className="text-sm text-neutral-500 mt-0.5">
            Spot medicines nearing expiry early so wards dispense oldest usable stock first or transfer surplus safely.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Button variant="outline" size="sm" onClick={() => { applyFilters(); refreshStats() }} leftIcon={<RefreshCw className="w-3.5 h-3.5" />}>
            Sync
          </Button>
          <Button size="sm" onClick={handleGenerateAlerts} disabled={generatingAlerts} leftIcon={<BellRing className="w-3.5 h-3.5" />}>
            {generatingAlerts ? 'Scanning...' : 'Scan & Create Alerts'}
          </Button>
        </div>
      </div>

      {/* Horizon Summary Strip (Clickable Quick Filters) */}
      <div className="grid grid-cols-2 lg:grid-cols-4 border border-[#E4D9CB] rounded-2xl overflow-hidden bg-white divide-y lg:divide-y-0 lg:divide-x divide-[#E4D9CB]">
        <button
          type="button"
          onClick={() => { setShowExpiredOnly(true); applyFilters(withinDays, hospitalId, true) }}
          className={`p-4 text-left hover:bg-[#FBF2F2]/60 transition-colors ${showExpiredOnly ? 'bg-[#FBF2F2]' : ''}`}
        >
          <div className="font-mono text-[11px] uppercase text-[#A93838]">Expired (Do Not Transfer)</div>
          <div className="font-display text-2xl font-bold tabular-nums mt-1 text-[#A93838]">{stats?.expired_batches ?? 0}</div>
          <div className="font-mono text-xs text-neutral-500 mt-0.5">${Math.round(stats?.expired_value ?? 0).toLocaleString()}</div>
        </button>
        <button
          type="button"
          onClick={() => { setShowExpiredOnly(false); setWithinDays(30); applyFilters(30, hospitalId, false) }}
          className={`p-4 text-left hover:bg-[#FCF8EE]/60 transition-colors ${!showExpiredOnly && withinDays === 30 ? 'bg-[#FCF8EE]' : ''}`}
        >
          <div className="font-mono text-[11px] uppercase text-[#946A25]">Expiring Within 30d</div>
          <div className="font-display text-2xl font-bold tabular-nums mt-1 text-[#B88735]">{stats?.expiring_30_days ?? 0}</div>
        </button>
        <button
          type="button"
          onClick={() => { setShowExpiredOnly(false); setWithinDays(60); applyFilters(60, hospitalId, false) }}
          className={`p-4 text-left hover:bg-[#FAF7F2] transition-colors ${!showExpiredOnly && withinDays === 60 ? 'bg-[#FAF7F2]' : ''}`}
        >
          <div className="font-mono text-[11px] uppercase text-neutral-500">Expiring Within 60d</div>
          <div className="font-display text-2xl font-bold tabular-nums mt-1">{stats?.expiring_60_days ?? 0}</div>
        </button>
        <button
          type="button"
          onClick={() => { setShowExpiredOnly(false); setWithinDays(90); applyFilters(90, hospitalId, false) }}
          className={`p-4 text-left hover:bg-[#FAF7F2] transition-colors ${!showExpiredOnly && withinDays === 90 ? 'bg-[#FAF7F2]' : ''}`}
        >
          <div className="font-mono text-[11px] uppercase text-neutral-500">Expiring Within 90d</div>
          <div className="font-display text-2xl font-bold tabular-nums mt-1">{stats?.expiring_90_days ?? 0}</div>
        </button>
      </div>

      {/* Filter Bar */}
      <div className="card p-4 grid grid-cols-1 sm:grid-cols-2 gap-3">
        <Select
          label="Expiry Window"
          value={showExpiredOnly ? 'expired' : String(withinDays)}
          onChange={(e) => {
            if (e.target.value === 'expired') {
              setShowExpiredOnly(true)
              applyFilters(withinDays, hospitalId, true)
            } else {
              const d = Number(e.target.value)
              setShowExpiredOnly(false)
              setWithinDays(d)
              applyFilters(d, hospitalId, false)
            }
          }}
          options={[
            { value: 'expired', label: 'Already Expired (Quarantine / Disposal)' },
            { value: '7', label: 'Urgent (Within 7 days)' },
            { value: '30', label: 'High Priority (Within 30 days)' },
            { value: '60', label: 'Medium Priority (Within 60 days)' },
            { value: '90', label: 'Standard Watch (Within 90 days)' },
            { value: '180', label: 'Extended Watch (Within 180 days)' },
          ]}
        />
        <Select
          label="Filter by Hospital"
          value={hospitalId}
          onChange={(e) => {
            const h = e.target.value
            setHospitalId(h)
            applyFilters(withinDays, h, showExpiredOnly)
          }}
          options={[
            { value: '', label: 'All Authorized Hospitals' },
            ...hospitals.map((h) => ({ value: h.id, label: h.name })),
          ]}
        />
      </div>

      <div className="card overflow-hidden">
        {displayedBatches.length > 0 ? (
          <DataTable
            columns={columns}
            data={displayedBatches}
            loading={loading}
            pagination={showExpiredOnly ? undefined : pagination}
            onPageChange={setPage}
            onPageSizeChange={setPageSize}
            onRowClick={(row) => setSelectedBatch(row)}
          />
        ) : (
          <div className="p-8">
            <EmptyState
              iconType="expiry"
              title="No batches in this expiry window"
              description="Try choosing a wider expiry window or clearing the hospital filter."
            />
          </div>
        )}
      </div>

      {/* Batch Detail Modal */}
      <Modal
        isOpen={!!selectedBatch}
        onClose={() => setSelectedBatch(null)}
        title={`Batch Details: ${selectedBatch?.batch_number || ''}`}
      >
        {selectedBatch && (
          <div className="space-y-4 text-sm">
            <div className="grid grid-cols-2 gap-3 p-3 rounded-xl bg-[#FAF7F2] border border-[#E4D9CB]">
              <div>
                <div className="text-xs text-neutral-500">Medicine</div>
                <div className="font-semibold">{selectedBatch.medicine_name}</div>
              </div>
              <div>
                <div className="text-xs text-neutral-500">Hospital</div>
                <div className="font-semibold">{selectedBatch.hospital_name}</div>
              </div>
              <div>
                <div className="text-xs text-neutral-500">Usable Quantity</div>
                <div className="font-mono font-bold">{selectedBatch.available_quantity}</div>
              </div>
              <div>
                <div className="text-xs text-neutral-500">Expiry Date</div>
                <div className="font-mono">{selectedBatch.expiry_date}</div>
              </div>
            </div>
            {(selectedBatch.days_to_expiry ?? 0) < 0 || selectedBatch.is_quarantined || selectedBatch.is_recalled ? (
              <div className="p-3 rounded-xl bg-[#FBF2F2] border border-[#EAC2C2] text-[#A93838] flex items-start gap-2">
                <AlertTriangle className="w-4 h-4 mt-0.5 flex-shrink-0" />
                <div>
                  <strong>Ineligible for Transfer:</strong> Expired, quarantined, or recalled batches are strictly blocked from hospital redistribution and must be quarantined for safe disposal.
                </div>
              </div>
            ) : (
              <div className="p-3 rounded-xl bg-[#FCF8EE] border border-[#F0DCB1] text-[#7F5B1B]">
                <strong>Recommended Action (Use Earliest Expiry First):</strong> Prioritize dispensing this batch in current wards or offer excess stock via <em>Transfer Medicine</em> before {selectedBatch.expiry_date}.
              </div>
            )}
          </div>
        )}
      </Modal>
    </div>
  )
}
