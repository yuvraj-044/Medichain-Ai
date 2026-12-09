import { useState, useEffect } from 'react'
import {
  Package,
  Search,
  RefreshCw,
  Plus,
  Activity,
  SlidersHorizontal,
} from 'lucide-react'
import { useInventoryBatches, useInventorySummary, useRecordConsumption } from '../hooks'
import { hospitalService, medicineService, inventoryService } from '../services'
import {
  Button,
  Input,
  Select,
  Badge,
  DataTable,
  EmptyState,
  PageSkeleton,
  Modal,
} from '../components/common'
import toast from 'react-hot-toast'

export default function Inventory() {
  const [filters, setFilters] = useState({
    hospital_id: '',
    medicine_id: '',
    search: '',
  })
  const [hospitals, setHospitals] = useState([])
  const [medicines, setMedicines] = useState([])
  const [showConsumeModal, setShowConsumeModal] = useState(false)
  const [showBatchModal, setShowBatchModal] = useState(false)
  const [showAdjustModal, setShowAdjustModal] = useState(false)
  const [selectedBatch, setSelectedBatch] = useState(null)

  const [consumeForm, setConsumeForm] = useState({
    hospital_id: '',
    medicine_id: '',
    quantity: '10',
    department: 'Emergency',
    consumption_date: new Date().toISOString().split('T')[0],
  })

  const [batchForm, setBatchForm] = useState({
    hospital_id: '',
    medicine_id: '',
    batch_number: '',
    quantity_on_hand: '100',
    expiry_date: '',
    unit_cost: '5.50',
    storage_location: 'Central Pharmacy',
  })

  const [adjustForm, setAdjustForm] = useState({
    quantity: '10',
    movement_type: 'ADJUSTMENT_IN',
    reason: 'Physical cycle count reconciliation',
  })

  const {
    batches = [],
    pagination,
    loading,
    refresh,
    create,
    adjust,
    setPage,
    setPageSize,
  } = useInventoryBatches({ page_size: 20 })

  const { summary, refresh: refreshSummary } = useInventorySummary()
  const { consume, loading: consuming } = useRecordConsumption()

  useEffect(() => {
    Promise.all([
      hospitalService.list({ size: 100 }),
      medicineService.list({ size: 100 }),
    ])
      .then(([hRes, mRes]) => {
        const hList = Array.isArray(hRes) ? hRes : hRes?.data || []
        const mList = Array.isArray(mRes) ? mRes : mRes?.data || []
        setHospitals(hList)
        setMedicines(mList)
        if (hList[0]) {
          setConsumeForm((f) => ({ ...f, hospital_id: hList[0].id }))
          setBatchForm((f) => ({ ...f, hospital_id: hList[0].id }))
        }
        if (mList[0]) {
          setConsumeForm((f) => ({ ...f, medicine_id: mList[0].id }))
          setBatchForm((f) => ({ ...f, medicine_id: mList[0].id }))
        }
      })
      .catch(() => {})
  }, [])

  const applyFilter = (key, value) => {
    const next = { ...filters, [key]: value }
    setFilters(next)
    refresh(next)
  }

  const handleRecordConsumption = async (e) => {
    e.preventDefault()
    try {
      await consume({
        hospital_id: consumeForm.hospital_id,
        medicine_id: consumeForm.medicine_id,
        quantity: parseInt(consumeForm.quantity, 10),
        department: consumeForm.department,
        consumption_date: consumeForm.consumption_date,
      })
      toast.success('Dispensing consumption recorded (FEFO deducted)')
      setShowConsumeModal(false)
      refresh()
      refreshSummary()
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Failed to record consumption')
    }
  }

  const handleCreateBatch = async (e) => {
    e.preventDefault()
    try {
      await create({
        hospital_id: batchForm.hospital_id,
        medicine_id: batchForm.medicine_id,
        batch_number: batchForm.batch_number,
        quantity_on_hand: parseInt(batchForm.quantity_on_hand, 10),
        quantity_reserved: 0,
        expiry_date: batchForm.expiry_date,
        unit_cost: parseFloat(batchForm.unit_cost),
        storage_location: batchForm.storage_location,
      })
      toast.success('New inventory batch registered')
      setShowBatchModal(false)
      refresh()
      refreshSummary()
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Failed to create batch')
    }
  }

  const handleAdjustStock = async (e) => {
    e.preventDefault()
    if (!selectedBatch) return
    try {
      const qty = parseInt(adjustForm.quantity, 10)
      const signedQty = adjustForm.movement_type === 'ADJUSTMENT_OUT' ? -Math.abs(qty) : Math.abs(qty)
      await adjust({
        hospital_id: selectedBatch.hospital_id,
        medicine_id: selectedBatch.medicine_id,
        batch_id: selectedBatch.id,
        quantity: signedQty,
        movement_type: adjustForm.movement_type,
        reason: adjustForm.reason,
      })
      toast.success('Batch stock adjusted')
      setShowAdjustModal(false)
      refreshSummary()
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Adjustment failed')
    }
  }

  const columns = [
    {
      key: 'batch_number',
      header: 'Batch ID',
      sortable: true,
      render: (v) => <span className="font-mono text-xs font-semibold">{v}</span>,
    },
    {
      key: 'medicine_name',
      header: 'Medicine',
      sortable: true,
      render: (v) => <span className="font-medium">{v}</span>,
    },
    {
      key: 'hospital_name',
      header: 'Facility',
      sortable: true,
      render: (v) => <span className="text-xs text-neutral-600 dark:text-neutral-400">{v}</span>,
    },
    {
      key: 'available_quantity',
      header: 'Available / On-Hand',
      align: 'right',
      render: (v, row) => (
        <span className="font-mono tabular-nums">
          <strong className="text-neutral-900 dark:text-neutral-100">{(v ?? 0).toLocaleString()}</strong>
          <span className="text-neutral-400"> / {(row.quantity_on_hand ?? 0).toLocaleString()}</span>
        </span>
      ),
    },
    {
      key: 'expiry_date',
      header: 'Expiry',
      sortable: true,
      render: (v, row) => {
        const d = row.days_to_expiry
        return (
          <div className="flex items-center gap-2">
            <span className="font-mono text-xs">{v}</span>
            {d < 0 ? (
              <Badge variant="critical">EXPIRED</Badge>
            ) : d <= 30 ? (
              <Badge variant="high">{d}d</Badge>
            ) : (
              <Badge variant="low">{d}d</Badge>
            )}
          </div>
        )
      },
    },
    {
      key: 'unit_cost',
      header: 'Unit Cost',
      align: 'right',
      render: (v) => <span className="font-mono text-xs">${Number(v || 0).toFixed(2)}</span>,
    },
    {
      key: 'actions',
      header: '',
      align: 'right',
      render: (_, row) => (
        <Button
          variant="outline"
          size="sm"
          onClick={(e) => {
            e.stopPropagation()
            setSelectedBatch(row)
            setShowAdjustModal(true)
          }}
          leftIcon={<SlidersHorizontal className="w-3 h-3" />}
        >
          Adjust
        </Button>
      ),
    },
  ]

  if (loading && batches.length === 0) {
    return <PageSkeleton />
  }

  return (
    <div className="space-y-6">
      <div className="card p-5 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <div className="font-mono text-[11px] uppercase tracking-widest text-primary-500 dark:text-success-400">
            FEFO Batch Ledger
          </div>
          <h1 className="font-display text-2xl font-bold mt-1">Batch Inventory</h1>
          <p className="text-sm text-neutral-500 mt-0.5">
            {(summary?.total_batches ?? 0).toLocaleString()} batches · {(summary?.total_available ?? 0).toLocaleString()} available units · ${Math.round(summary?.total_value ?? 0).toLocaleString()} valuation
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <Button variant="outline" size="sm" onClick={() => { refresh(); refreshSummary() }} leftIcon={<RefreshCw className="w-3.5 h-3.5" />}>
            Sync
          </Button>
          <Button variant="secondary" size="sm" onClick={() => setShowConsumeModal(true)} leftIcon={<Activity className="w-3.5 h-3.5" />}>
            Record Dispensing
          </Button>
          <Button size="sm" onClick={() => setShowBatchModal(true)} leftIcon={<Plus className="w-3.5 h-3.5" />}>
            Receive Batch
          </Button>
        </div>
      </div>

      {/* Filters */}
      <div className="card p-4 grid grid-cols-1 md:grid-cols-3 gap-3">
        <Input
          placeholder="Search batch number, medicine, hospital..."
          value={filters.search}
          onChange={(e) => applyFilter('search', e.target.value)}
          leftIcon={<Search className="w-4 h-4" />}
        />
        <Select
          value={filters.hospital_id}
          onChange={(e) => applyFilter('hospital_id', e.target.value)}
          options={[
            { value: '', label: 'All Hospitals' },
            ...hospitals.map((h) => ({ value: h.id, label: h.name })),
          ]}
        />
        <Select
          value={filters.medicine_id}
          onChange={(e) => applyFilter('medicine_id', e.target.value)}
          options={[
            { value: '', label: 'All Medicines' },
            ...medicines.map((m) => ({ value: m.id, label: `${m.generic_name} ${m.strength}` })),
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
            <EmptyState iconType="data" title="No batches found" description="Try clearing filters or receive a new batch." />
          </div>
        )}
      </div>

      {/* Record Consumption Modal */}
      <Modal isOpen={showConsumeModal} onClose={() => setShowConsumeModal(false)} title="Record Daily Consumption (FEFO)">
        <form onSubmit={handleRecordConsumption} className="space-y-4">
          <Select
            label="Hospital"
            value={consumeForm.hospital_id}
            onChange={(e) => setConsumeForm({ ...consumeForm, hospital_id: e.target.value })}
            options={hospitals.map((h) => ({ value: h.id, label: h.name }))}
          />
          <Select
            label="Medicine"
            value={consumeForm.medicine_id}
            onChange={(e) => setConsumeForm({ ...consumeForm, medicine_id: e.target.value })}
            options={medicines.map((m) => ({ value: m.id, label: `${m.generic_name} ${m.strength}` }))}
          />
          <div className="grid grid-cols-2 gap-3">
            <Input
              label="Quantity Dispensed"
              type="number"
              min="1"
              required
              value={consumeForm.quantity}
              onChange={(e) => setConsumeForm({ ...consumeForm, quantity: e.target.value })}
            />
            <Input
              label="Department / Ward"
              required
              value={consumeForm.department}
              onChange={(e) => setConsumeForm({ ...consumeForm, department: e.target.value })}
            />
          </div>
          <Input
            label="Consumption Date"
            type="date"
            required
            value={consumeForm.consumption_date}
            onChange={(e) => setConsumeForm({ ...consumeForm, consumption_date: e.target.value })}
          />
          <div className="flex justify-end gap-2 pt-3 border-t border-neutral-200 dark:border-neutral-800">
            <Button type="button" variant="outline" onClick={() => setShowConsumeModal(false)}>Cancel</Button>
            <Button type="submit" disabled={consuming}>{consuming ? 'Recording...' : 'Record Consumption'}</Button>
          </div>
        </form>
      </Modal>

      {/* Receive New Batch Modal */}
      <Modal isOpen={showBatchModal} onClose={() => setShowBatchModal(false)} title="Receive New Inventory Batch">
        <form onSubmit={handleCreateBatch} className="space-y-4">
          <Select
            label="Hospital"
            value={batchForm.hospital_id}
            onChange={(e) => setBatchForm({ ...batchForm, hospital_id: e.target.value })}
            options={hospitals.map((h) => ({ value: h.id, label: h.name }))}
          />
          <Select
            label="Medicine"
            value={batchForm.medicine_id}
            onChange={(e) => setBatchForm({ ...batchForm, medicine_id: e.target.value })}
            options={medicines.map((m) => ({ value: m.id, label: `${m.generic_name} ${m.strength}` }))}
          />
          <div className="grid grid-cols-2 gap-3">
            <Input
              label="Batch Number"
              required
              value={batchForm.batch_number}
              onChange={(e) => setBatchForm({ ...batchForm, batch_number: e.target.value })}
              placeholder="BATCH-2026-999"
            />
            <Input
              label="Quantity On Hand"
              type="number"
              min="1"
              required
              value={batchForm.quantity_on_hand}
              onChange={(e) => setBatchForm({ ...batchForm, quantity_on_hand: e.target.value })}
            />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <Input
              label="Expiry Date"
              type="date"
              required
              value={batchForm.expiry_date}
              onChange={(e) => setBatchForm({ ...batchForm, expiry_date: e.target.value })}
            />
            <Input
              label="Unit Cost ($)"
              type="number"
              step="0.01"
              value={batchForm.unit_cost}
              onChange={(e) => setBatchForm({ ...batchForm, unit_cost: e.target.value })}
            />
          </div>
          <div className="flex justify-end gap-2 pt-3 border-t border-neutral-200 dark:border-neutral-800">
            <Button type="button" variant="outline" onClick={() => setShowBatchModal(false)}>Cancel</Button>
            <Button type="submit">Register Batch</Button>
          </div>
        </form>
      </Modal>

      {/* Adjust Stock Modal */}
      <Modal isOpen={showAdjustModal} onClose={() => setShowAdjustModal(false)} title={`Adjust Batch ${selectedBatch?.batch_number || ''}`}>
        <form onSubmit={handleAdjustStock} className="space-y-4">
          <div className="text-xs font-mono text-neutral-500">
            {selectedBatch?.medicine_name} · Current on-hand: {selectedBatch?.quantity_on_hand}
          </div>
          <Select
            label="Adjustment Direction"
            value={adjustForm.movement_type}
            onChange={(e) => setAdjustForm({ ...adjustForm, movement_type: e.target.value })}
            options={[
              { value: 'ADJUSTMENT_IN', label: 'Add Stock (Audit Surplus)' },
              { value: 'ADJUSTMENT_OUT', label: 'Deduct Stock (Damage / Shrinkage)' },
            ]}
          />
          <Input
            label="Quantity"
            type="number"
            min="1"
            required
            value={adjustForm.quantity}
            onChange={(e) => setAdjustForm({ ...adjustForm, quantity: e.target.value })}
          />
          <Input
            label="Audit Reason"
            required
            value={adjustForm.reason}
            onChange={(e) => setAdjustForm({ ...adjustForm, reason: e.target.value })}
          />
          <div className="flex justify-end gap-2 pt-3 border-t border-neutral-200 dark:border-neutral-800">
            <Button type="button" variant="outline" onClick={() => setShowAdjustModal(false)}>Cancel</Button>
            <Button type="submit">Commit Adjustment</Button>
          </div>
        </form>
      </Modal>
    </div>
  )
}
