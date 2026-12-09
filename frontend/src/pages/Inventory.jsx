import { useState, useEffect, useRef } from 'react'
import {
  Search,
  RefreshCw,
  Plus,
  Activity,
  SlidersHorizontal,
  Download,
  Upload,
  History,
  AlertTriangle,
} from 'lucide-react'
import { useAuth } from '../contexts/AuthContext'
import {
  useInventoryBatches,
  useInventorySummary,
  useRecordConsumption,
  useStockMovements,
} from '../hooks'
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

const WRITE_ROLES = ['SUPER_ADMIN', 'NETWORK_ADMIN', 'HOSPITAL_MANAGER', 'PHARMACY_STAFF']

export default function Inventory() {
  const { user } = useAuth()
  const canWrite = WRITE_ROLES.includes(user?.role)

  const [activeTab, setActiveTab] = useState('batches')
  const [filters, setFilters] = useState({
    hospital_id: '',
    medicine_id: '',
    search: '',
  })
  const [hospitals, setHospitals] = useState([])
  const [medicines, setMedicines] = useState([])
  const [lowStockItems, setLowStockItems] = useState([])
  const [showConsumeModal, setShowConsumeModal] = useState(false)
  const [showBatchModal, setShowBatchModal] = useState(false)
  const [showAdjustModal, setShowAdjustModal] = useState(false)
  const [showImportModal, setShowImportModal] = useState(false)
  const [selectedBatch, setSelectedBatch] = useState(null)
  const [importResult, setImportResult] = useState(null)
  const [importing, setImporting] = useState(false)
  const fileInputRef = useRef(null)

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

  const {
    movements = [],
    loading: movementsLoading,
    refresh: refreshMovements,
  } = useStockMovements({ page_size: 30 })

  const { summary, refresh: refreshSummary } = useInventorySummary()
  const { consume, loading: consuming } = useRecordConsumption()

  const fetchLowStock = async (hospId = filters.hospital_id) => {
    try {
      const res = await inventoryService.getNetworkInventory({
        hospital_id: hospId || undefined,
        low_stock: true,
        size: 50,
      })
      const rows = Array.isArray(res) ? res : res?.data || []
      setLowStockItems(rows)
    } catch {
      setLowStockItems([])
    }
  }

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
        const defaultHosp = user?.hospital_id || hList[0]?.id || ''
        if (defaultHosp) {
          setConsumeForm((f) => ({ ...f, hospital_id: defaultHosp }))
          setBatchForm((f) => ({ ...f, hospital_id: defaultHosp }))
        }
        if (mList[0]) {
          setConsumeForm((f) => ({ ...f, medicine_id: mList[0].id }))
          setBatchForm((f) => ({ ...f, medicine_id: mList[0].id }))
        }
      })
      .catch(() => {})
    fetchLowStock()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [user?.hospital_id])

  const applyFilter = (key, value) => {
    const next = { ...filters, [key]: value }
    setFilters(next)
    refresh(next)
    if (key === 'hospital_id') {
      refreshMovements({ hospital_id: value || undefined })
      fetchLowStock(value)
    }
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
      toast.success('Dispensing recorded and earliest-expiry stock updated')
      setShowConsumeModal(false)
      refresh()
      refreshSummary()
      refreshMovements()
      fetchLowStock()
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Failed to record medicine usage')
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
      toast.success('New medicine batch added to inventory')
      setShowBatchModal(false)
      setBatchForm((f) => ({ ...f, batch_number: '' }))
      refresh()
      refreshSummary()
      refreshMovements()
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Failed to add batch')
    }
  }

  const handleAdjustStock = async (e) => {
    e.preventDefault()
    if (!selectedBatch) return
    try {
      const qty = parseInt(adjustForm.quantity, 10)
      await adjust({
        hospital_id: selectedBatch.hospital_id,
        medicine_id: selectedBatch.medicine_id,
        batch_id: selectedBatch.id,
        quantity: qty,
        movement_type: adjustForm.movement_type,
        reason: adjustForm.reason,
      })
      toast.success('Batch stock level updated')
      setShowAdjustModal(false)
      refreshSummary()
      refreshMovements()
      fetchLowStock()
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Stock adjustment failed')
    }
  }

  const handleExportCsv = async () => {
    try {
      const blob = await inventoryService.exportCsv({
        hospital_id: filters.hospital_id || undefined,
      })
      const url = window.URL.createObjectURL(new Blob([blob]))
      const link = document.createElement('a')
      link.href = url
      link.setAttribute('download', `medichain_inventory_${new Date().toISOString().slice(0, 10)}.csv`)
      document.body.appendChild(link)
      link.click()
      link.remove()
      toast.success('Inventory exported to CSV')
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Export failed')
    }
  }

  const handleImportCsv = async (e) => {
    e.preventDefault()
    const file = fileInputRef.current?.files?.[0]
    if (!file) {
      toast.error('Please choose a CSV file first')
      return
    }
    setImporting(true)
    try {
      const res = await inventoryService.importCsv(file)
      setImportResult(res)
      toast.success(`Imported ${res.imported} batches (${res.failed} skipped)`)
      refresh()
      refreshSummary()
      refreshMovements()
    } catch (err) {
      toast.error(err.response?.data?.detail || 'CSV import failed')
    } finally {
      setImporting(false)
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
      header: 'Hospital',
      sortable: true,
      render: (v) => <span className="text-xs text-neutral-600">{v}</span>,
    },
    {
      key: 'available_quantity',
      header: 'Available / Total (Reserved)',
      align: 'right',
      render: (v, row) => (
        <span className="font-mono tabular-nums text-xs">
          <strong className="text-neutral-900 text-sm">{(v ?? 0).toLocaleString()}</strong>
          <span className="text-neutral-500"> / {(row.quantity_on_hand ?? 0).toLocaleString()}</span>
          {(row.quantity_reserved ?? 0) > 0 && (
            <span className="text-[#946A25] ml-1">({row.quantity_reserved} res)</span>
          )}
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
    ...(canWrite
      ? [{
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
        }]
      : []),
  ]

  if (loading && batches.length === 0) {
    return <PageSkeleton />
  }

  return (
    <div className="space-y-6">
      <div className="card p-5 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <div className="font-mono text-[11px] uppercase tracking-widest text-primary-500">
            Hospital Stock &amp; Batches
          </div>
          <h1 className="font-display text-2xl font-bold mt-1">Medicine Inventory</h1>
          <p className="text-sm text-neutral-500 mt-0.5">
            {(summary?.total_batches ?? 0).toLocaleString()} batches · {(summary?.total_available ?? 0).toLocaleString()} usable units · ${Math.round(summary?.total_value ?? 0).toLocaleString()} valuation
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <Button variant="outline" size="sm" onClick={() => { refresh(); refreshSummary(); refreshMovements(); fetchLowStock() }} leftIcon={<RefreshCw className="w-3.5 h-3.5" />}>
            Sync
          </Button>
          <Button variant="outline" size="sm" onClick={handleExportCsv} leftIcon={<Download className="w-3.5 h-3.5" />}>
            Export CSV
          </Button>
          {canWrite && (
            <>
              <Button variant="outline" size="sm" onClick={() => { setImportResult(null); setShowImportModal(true) }} leftIcon={<Upload className="w-3.5 h-3.5" />}>
                Import CSV
              </Button>
              <Button variant="secondary" size="sm" onClick={() => setShowConsumeModal(true)} leftIcon={<Activity className="w-3.5 h-3.5" />}>
                Record Usage
              </Button>
              <Button size="sm" onClick={() => setShowBatchModal(true)} leftIcon={<Plus className="w-3.5 h-3.5" />}>
                Add Batch
              </Button>
            </>
          )}
        </div>
      </div>

      {/* Sub-navigation Tabs */}
      <div className="flex items-center gap-2 border-b border-neutral-200">
        {[
          { id: 'batches', label: `Current Stock Batches (${batches.length})` },
          { id: 'movements', label: `Stock Movement History (${movements.length})`, icon: History },
          { id: 'low_stock', label: `Low Stock Watch (${lowStockItems.length})`, icon: AlertTriangle },
        ].map((tab) => (
          <button
            key={tab.id}
            type="button"
            onClick={() => setActiveTab(tab.id)}
            className={`px-4 py-2.5 text-sm font-medium border-b-2 transition-colors ${
              activeTab === tab.id
                ? 'border-[#542B35] text-[#542B35] font-semibold'
                : 'border-transparent text-neutral-500 hover:text-neutral-900'
            }`}
          >
            {tab.label}
          </button>
        ))}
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
            { value: '', label: 'All Authorized Hospitals' },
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

      {activeTab === 'batches' && (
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
              <EmptyState iconType="data" title="No batches found" description="Try clearing filters or add a new medicine batch." />
            </div>
          )}
        </div>
      )}

      {activeTab === 'movements' && (
        <div className="card overflow-hidden">
          {movementsLoading && movements.length === 0 ? (
            <div className="p-6 text-sm text-neutral-500">Loading movement ledger...</div>
          ) : movements.length > 0 ? (
            <div className="table-container">
              <table className="table">
                <thead>
                  <tr>
                    <th>When</th>
                    <th>Medicine &amp; Batch</th>
                    <th>Hospital</th>
                    <th>Type</th>
                    <th className="text-right">Qty</th>
                    <th>Reason / Notes</th>
                  </tr>
                </thead>
                <tbody>
                  {movements.map((m) => (
                    <tr key={m.id}>
                      <td className="font-mono text-xs text-neutral-500">
                        {m.created_at ? new Date(m.created_at).toLocaleString() : '—'}
                      </td>
                      <td>
                        <div className="font-medium">{m.medicine_name}</div>
                        <div className="font-mono text-[11px] text-neutral-500">{m.batch_number}</div>
                      </td>
                      <td className="text-xs">{m.hospital_name}</td>
                      <td><Badge variant="primary">{m.movement_type}</Badge></td>
                      <td className="text-right font-mono font-semibold">{m.quantity}</td>
                      <td className="text-xs text-neutral-600">{m.reason || m.notes || '—'}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <div className="p-8">
              <EmptyState iconType="data" title="No stock movements recorded yet" description="Adding a batch, recording usage, or adjusting stock creates an audit entry here." />
            </div>
          )}
        </div>
      )}

      {activeTab === 'low_stock' && (
        <div className="card overflow-hidden">
          {lowStockItems.length > 0 ? (
            <div className="table-container">
              <table className="table">
                <thead>
                  <tr>
                    <th>Hospital</th>
                    <th>Medicine</th>
                    <th className="text-right">Usable Stock</th>
                    <th className="text-right">Reserved</th>
                    <th className="text-right">Total On Hand</th>
                  </tr>
                </thead>
                <tbody>
                  {lowStockItems.map((row, idx) => (
                    <tr key={`${row.hospital_id}-${row.medicine_id}-${idx}`}>
                      <td className="font-medium">{row.hospital_name}</td>
                      <td>{row.medicine_name}</td>
                      <td className="text-right font-mono font-bold text-[#A93838]">{row.available_quantity}</td>
                      <td className="text-right font-mono text-neutral-500">{row.reserved_quantity}</td>
                      <td className="text-right font-mono">{row.total_quantity}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <div className="p-8">
              <EmptyState iconType="data" title="No low-stock medicines" description="All visible items meet current thresholds." />
            </div>
          )}
        </div>
      )}

      {/* Record Consumption Modal */}
      <Modal isOpen={showConsumeModal} onClose={() => setShowConsumeModal(false)} title="Record Medicine Dispensing (Uses Earliest Expiry First)">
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
            label="Date"
            type="date"
            required
            value={consumeForm.consumption_date}
            onChange={(e) => setConsumeForm({ ...consumeForm, consumption_date: e.target.value })}
          />
          <div className="flex justify-end gap-2 pt-3 border-t border-neutral-200">
            <Button type="button" variant="outline" onClick={() => setShowConsumeModal(false)}>Cancel</Button>
            <Button type="submit" disabled={consuming}>{consuming ? 'Saving...' : 'Save Usage'}</Button>
          </div>
        </form>
      </Modal>

      {/* Add New Batch Modal */}
      <Modal isOpen={showBatchModal} onClose={() => setShowBatchModal(false)} title="Add New Medicine Batch">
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
              label="Quantity"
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
          <div className="flex justify-end gap-2 pt-3 border-t border-neutral-200">
            <Button type="button" variant="outline" onClick={() => setShowBatchModal(false)}>Cancel</Button>
            <Button type="submit">Add Batch</Button>
          </div>
        </form>
      </Modal>

      {/* Adjust Stock Modal */}
      <Modal isOpen={showAdjustModal} onClose={() => setShowAdjustModal(false)} title={`Adjust Batch ${selectedBatch?.batch_number || ''}`}>
        <form onSubmit={handleAdjustStock} className="space-y-4">
          <div className="text-xs font-mono text-neutral-500">
            {selectedBatch?.medicine_name} · Current usable: {selectedBatch?.available_quantity} / {selectedBatch?.quantity_on_hand} on hand
          </div>
          <Select
            label="Adjustment Type"
            value={adjustForm.movement_type}
            onChange={(e) => setAdjustForm({ ...adjustForm, movement_type: e.target.value })}
            options={[
              { value: 'ADJUSTMENT_IN', label: 'Add Stock (Count Surplus / Return)' },
              { value: 'ADJUSTMENT_OUT', label: 'Remove Stock (Damage / Correction)' },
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
            label="Reason"
            required
            value={adjustForm.reason}
            onChange={(e) => setAdjustForm({ ...adjustForm, reason: e.target.value })}
          />
          <div className="flex justify-end gap-2 pt-3 border-t border-neutral-200">
            <Button type="button" variant="outline" onClick={() => setShowAdjustModal(false)}>Cancel</Button>
            <Button type="submit">Save Adjustment</Button>
          </div>
        </form>
      </Modal>

      {/* CSV Import Modal */}
      <Modal isOpen={showImportModal} onClose={() => setShowImportModal(false)} title="Import Medicine Batches from CSV">
        <form onSubmit={handleImportCsv} className="space-y-4">
          <p className="text-xs text-neutral-600 leading-relaxed">
            Upload a UTF-8 CSV with columns:{' '}
            <code className="bg-[#F0E5D8] px-1.5 py-0.5 rounded">
              hospital_name,medicine_generic_name,batch_number,quantity,expiry_date,unit_cost
            </code>
          </p>
          <input
            ref={fileInputRef}
            type="file"
            accept=".csv,text/csv"
            className="block w-full text-sm text-neutral-600 file:mr-4 file:py-2 file:px-4 file:rounded-xl file:border-0 file:text-xs file:font-semibold file:bg-[#542B35] file:text-white"
          />
          {importResult && (
            <div className="p-3 rounded-lg bg-[#FAF7F2] border border-[#E4D9CB] text-xs space-y-1">
              <div><strong>Imported:</strong> {importResult.imported} rows</div>
              <div><strong>Skipped:</strong> {importResult.failed} rows</div>
              {importResult.errors?.slice(0, 3).map((e, i) => (
                <div key={i} className="text-[#A93838]">Row {e.row}: {e.error}</div>
              ))}
            </div>
          )}
          <div className="flex justify-end gap-2 pt-2">
            <Button type="button" variant="outline" onClick={() => setShowImportModal(false)}>Close</Button>
            <Button type="submit" disabled={importing}>{importing ? 'Importing...' : 'Upload & Import'}</Button>
          </div>
        </form>
      </Modal>
    </div>
  )
}
