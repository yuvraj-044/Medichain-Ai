import { useState, useMemo } from 'react'
import { Controller, useFormContext } from 'react-hook-form'
import { clsx } from 'clsx'
import { ChevronDown, ChevronUp, Search, Package, AlertTriangle, Clock } from 'lucide-react'
import { createPortal } from 'react-dom'
import { Button } from '../common/Button'
import { Badge } from '../common/Badge'
import { Input } from '../common/Input'
import { DataTable } from '../common/DataTable'

export function BatchSelector({
  name,
  label,
  placeholder = 'Select batches...',
  batches = [], // Array of batch objects
  medicineId,
  hospitalId,
  multiple = true,
  showExpired = false,
  showExpiringSoon = true,
  expiringSoonDays = 30,
  required = false,
  disabled = false,
  error,
  hint,
  className = '',
  defaultValue,
  validate,
  onChange,
  renderBatch,
  // Batch object fields: id, batch_number, medicine_id, hospital_id, quantity, expiry_date, manufacturing_date, supplier_id, unit_cost
}) {
  const { control, formState: { errors }, watch } = useFormContext()
  const fieldError = error || errors[name]?.message

  const [isOpen, setIsOpen] = useState(false)
  const [searchTerm, setSearchTerm] = useState('')
  const [sortConfig, setSortConfig] = useState({ key: 'expiry_date', direction: 'asc' })

  // Get current value from form
  const value = watch(name) || (multiple ? [] : null)
  const selectedIds = multiple ? value : value ? [value] : []

  // Filter and sort batches
  const filteredBatches = useMemo(() => {
    let result = [...batches]

    // Filter by medicine/hospital if provided
    if (medicineId) {
      result = result.filter(b => b.medicine_id === medicineId)
    }
    if (hospitalId) {
      result = result.filter(b => b.hospital_id === hospitalId)
    }

    // Filter expired
    if (!showExpired) {
      const today = new Date()
      today.setHours(0, 0, 0, 0)
      result = result.filter(b => new Date(b.expiry_date) >= today)
    }

    // Search
    if (searchTerm) {
      const term = searchTerm.toLowerCase()
      result = result.filter(b =>
        b.batch_number?.toLowerCase().includes(term) ||
        b.supplier_name?.toLowerCase().includes(term)
      )
    }

    // Sort
    result.sort((a, b) => {
      let aVal = a[sortConfig.key]
      let bVal = b[sortConfig.key]
      if (sortConfig.key === 'expiry_date' || sortConfig.key === 'manufacturing_date') {
        aVal = new Date(aVal).getTime()
        bVal = new Date(bVal).getTime()
      }
      if (aVal === bVal) return 0
      return sortConfig.direction === 'asc' ? (aVal > bVal ? 1 : -1) : (aVal < bVal ? 1 : -1)
    })

    return result
  }, [batches, medicineId, hospitalId, showExpired, searchTerm, sortConfig])

  // Column definitions for the batch table
  const columns = [
    { key: 'batch_number', header: 'Batch Number', sortable: true },
    { key: 'quantity', header: 'Qty', sortable: true, align: 'right', render: (v) => v.toLocaleString() },
    { key: 'expiry_date', header: 'Expiry', sortable: true, render: (v) => new Date(v).toLocaleDateString() },
    { key: 'manufacturing_date', header: 'Mfg Date', sortable: true, render: (v) => new Date(v).toLocaleDateString() },
    { key: 'supplier_name', header: 'Supplier', sortable: true },
    { key: 'unit_cost', header: 'Unit Cost', sortable: true, align: 'right', render: (v) => v ? `$${v.toFixed(2)}` : '—' },
    { key: 'status', header: 'Status', sortable: false, render: (_, row) => {
      const today = new Date()
      today.setHours(0, 0, 0, 0)
      const expiry = new Date(row.expiry_date)
      const daysUntilExpiry = Math.ceil((expiry - today) / (1000 * 60 * 60 * 24))

      if (daysUntilExpiry < 0) {
        return <Badge variant="danger" dot>Expired</Badge>
      } else if (daysUntilExpiry <= expiringSoonDays) {
        return <Badge variant="warning" dot>Expires in {daysUntilExpiry}d</Badge>
      } else {
        return <Badge variant="success" dot>Valid</Badge>
      }
    }},
  ]

  const handleToggle = (batchId) => {
    if (multiple) {
      const newValue = selectedIds.includes(batchId)
        ? selectedIds.filter(id => id !== batchId)
        : [...selectedIds, batchId]
      control.control._fields[name]?.onChange(newValue)
      onChange?.(newValue)
    } else {
      control.control._fields[name]?.onChange(batchId)
      onChange?.(batchId)
      setIsOpen(false)
    }
  }

  const handleSelectAll = () => {
    const allIds = filteredBatches.map(b => b.id)
    const newValue = selectedIds.length === allIds.length ? [] : allIds
    control.control._fields[name]?.onChange(newValue)
    onChange?.(newValue)
  }

  const clearSelection = () => {
    control.control._fields[name]?.onChange(multiple ? [] : null)
    onChange?.(multiple ? [] : null)
  }

  const selectedBatches = batches.filter(b => selectedIds.includes(b.id))
  const totalSelectedQty = selectedBatches.reduce((sum, b) => sum + (b.quantity || 0), 0)

  const formatDate = (dateStr) => {
    if (!dateStr) return '—'
    return new Date(dateStr).toLocaleDateString()
  }

  const getDaysUntilExpiry = (dateStr) => {
    if (!dateStr) return null
    const today = new Date()
    today.setHours(0, 0, 0, 0)
    const expiry = new Date(dateStr)
    return Math.ceil((expiry - today) / (1000 * 60 * 60 * 24))
  }

  return (
    <Controller
      name={name}
      control={control}
      defaultValue={defaultValue ?? (multiple ? [] : null)}
      rules={validate ? { validate } : undefined}
      render={({ field }) => (
        <div className={clsx('w-full', className)}>
          {label && (
            <label className="block text-sm font-medium text-neutral-700 dark:text-neutral-300 mb-1.5">
              {label}
              {required && <span className="text-danger-500 ml-1" aria-hidden="true">*</span>}
            </label>
          )}

          {/* Trigger button */}
          <button
            type="button"
            onClick={() => !disabled && setIsOpen(!isOpen)}
            className={clsx(
              'w-full flex items-center justify-between px-4 py-2.5 rounded-lg border transition-colors',
              'bg-white dark:bg-neutral-800',
              'text-left',
              'focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-transparent',
              disabled && 'bg-neutral-100 dark:bg-neutral-800 cursor-not-allowed',
              fieldError
                ? 'border-danger-500'
                : 'border-neutral-300 dark:border-neutral-600 hover:border-neutral-400 dark:hover:border-neutral-500'
            )}
            disabled={disabled}
            aria-haspopup="dialog"
            aria-expanded={isOpen}
          >
            <div className="flex-1 flex flex-wrap items-center gap-2 min-h-[2.5rem]">
              {selectedIds.length > 0 ? (
                <>
                  {selectedBatches.slice(0, 3).map((batch, i) => (
                    <span
                      key={i}
                      className="inline-flex items-center gap-1 px-2 py-1 bg-primary-100 dark:bg-primary-900/30 text-primary-700 dark:text-primary-400 text-xs rounded-full"
                    >
                      <Package className="w-3 h-3" />
                      {batch.batch_number}
                      {multiple && selectedIds.length > 3 && i === 2 && (
                        <span className="ml-1">+{selectedIds.length - 3}</span>
                      )}
                    </span>
                  ))}
                  {multiple && selectedIds.length > 3 && (
                    <span className="text-sm text-neutral-500 dark:text-neutral-400">
                      {selectedIds.length} batches selected
                    </span>
                  )}
                </>
              ) : (
                <span className="text-neutral-400 dark:text-neutral-500">{placeholder}</span>
              )}
            </div>
            <div className="flex items-center gap-2 ml-2">
              {selectedIds.length > 0 && !disabled && (
                <Button variant="ghost" size="xs" onClick={e => { e.stopPropagation(); clearSelection() }}>
                  <ChevronUp className="w-3.5 h-3.5 mr-1" />
                  Clear
                </Button>
              )}
              {isOpen ? <ChevronUp className="w-5 h-5 text-neutral-400" /> : <ChevronDown className="w-5 h-5 text-neutral-400" />}
            </div>
          </button>

          {fieldError && (
            <p className="mt-1.5 text-sm text-danger-600 dark:text-danger-400" role="alert">
              {fieldError}
            </p>
          )}
          {hint && !fieldError && (
            <p className="mt-1.5 text-sm text-neutral-500 dark:text-neutral-400">
              {hint}
            </p>
          )}

          {/* Dropdown */}
          {isOpen && createPortal(
            <div
              className="fixed z-50 mt-1 bg-white dark:bg-neutral-900 border border-neutral-300 dark:border-neutral-600 rounded-xl shadow-xl w-full max-w-3xl max-h-[600px] flex flex-col"
              style={{
                width: '100%',
                maxWidth: '720px',
              }}
              role="dialog"
              aria-label="Batch selector"
            >
              {/* Header */}
              <div className="p-4 border-b border-neutral-200 dark:border-neutral-700 flex flex-col gap-3">
                <div className="flex items-center justify-between">
                  <h3 className="text-lg font-semibold text-neutral-900 dark:text-white">Select Batches</h3>
                  <Button variant="ghost" size="sm" onClick={() => setIsOpen(false)}>
                    <ChevronUp className="w-4 h-4" />
                  </Button>
                </div>

                {/* Search */}
                <Input
                  placeholder="Search by batch number or supplier..."
                  value={searchTerm}
                  onChange={e => setSearchTerm(e.target.value)}
                  leftIcon={<Search className="w-4 h-4" />}
                />

                {/* Summary */}
                {selectedIds.length > 0 && (
                  <div className="flex items-center gap-4 text-sm text-neutral-600 dark:text-neutral-400">
                    <span>{selectedIds.length} batch{selectedIds.length !== 1 ? 'es' : ''} selected</span>
                    <span>Total quantity: <strong className="text-neutral-900 dark:text-white">{totalSelectedQty.toLocaleString()}</strong></span>
                    <Button variant="ghost" size="xs" onClick={clearSelection}>
                      Clear all
                    </Button>
                  </div>
                )}
              </div>

              {/* Batch Table */}
              <div className="flex-1 overflow-hidden">
                <DataTable
                  columns={columns}
                  data={filteredBatches}
                  keyField="id"
                  selectionMode={multiple ? 'multiple' : 'single'}
                  selectedRows={selectedIds}
                  onSelectionChange={handleToggle}
                  pagination={false}
                  showHeader={true}
                  striped={true}
                  hoverable={true}
                  emptyMessage="No batches available"
                  className="border-0 rounded-none"
                />
              </div>

              {/* Footer */}
              <div className="p-4 border-t border-neutral-200 dark:border-neutral-700 flex justify-end gap-2">
                <Button variant="secondary" onClick={() => setIsOpen(false)}>
                  Cancel
                </Button>
                <Button variant="primary" onClick={() => setIsOpen(false)} disabled={required && selectedIds.length === 0}>
                  Done
                </Button>
              </div>
            </div>,
            document.body
          )}
        </div>
      )}
    />
  )
}

// Standalone version
export function StandaloneBatchSelector({
  value,
  onChange,
  batches = [],
  ...props
}) {
  const [isOpen, setIsOpen] = useState(false)
  // ... similar implementation with local state
  return <div className="w-full" />
}

// Helper component for displaying selected batches as a summary
export function BatchSelectionSummary({ batches = [], selectedIds = [], className = '' }) {
  const selected = batches.filter(b => selectedIds.includes(b.id))

  if (selected.length === 0) return null

  const totalQty = selected.reduce((sum, b) => sum + (b.quantity || 0), 0)
  const expiringSoon = selected.filter(b => {
    const days = getDaysUntilExpiry(b.expiry_date)
    return days !== null && days <= 30 && days >= 0
  }).length
  const expired = selected.filter(b => {
    const days = getDaysUntilExpiry(b.expiry_date)
    return days !== null && days < 0
  }).length

  return (
    <div className={clsx('bg-white dark:bg-neutral-900 border border-neutral-200 dark:border-neutral-700 rounded-lg p-4', className)}>
      <div className="flex items-center justify-between mb-3">
        <h4 className="font-medium text-neutral-900 dark:text-white">
          {selected.length} batch{selected.length !== 1 ? 'es' : ''} selected
        </h4>
        <span className="text-sm text-neutral-500 dark:text-neutral-400">
          Total: {totalQty.toLocaleString()} units
        </span>
      </div>

      {(expiringSoon > 0 || expired > 0) && (
        <div className="flex gap-2 text-sm">
          {expired > 0 && <Badge variant="danger" dot>{expired} expired</Badge>}
          {expiringSoon > 0 && <Badge variant="warning" dot>{expiringSoon} expiring soon</Badge>}
        </div>
      )}

      <div className="mt-3 max-h-40 overflow-y-auto space-y-1">
        {selected.map(batch => (
          <div key={batch.id} className="flex items-center justify-between text-sm">
            <span className="font-mono text-neutral-700 dark:text-neutral-300">{batch.batch_number}</span>
            <span className="text-neutral-500 dark:text-neutral-400">
              Qty: {batch.quantity.toLocaleString()} • Exp: {formatDate(batch.expiry_date)}
            </span>
          </div>
        ))}
      </div>
    </div>
  )
}

function getDaysUntilExpiry(dateStr) {
  if (!dateStr) return null
  const today = new Date()
  today.setHours(0, 0, 0, 0)
  const expiry = new Date(dateStr)
  return Math.ceil((expiry - today) / (1000 * 60 * 60 * 24))
}

function formatDate(dateStr) {
  if (!dateStr) return '—'
  return new Date(dateStr).toLocaleDateString()
}