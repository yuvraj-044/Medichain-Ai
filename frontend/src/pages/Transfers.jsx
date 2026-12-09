import { useState } from 'react'
import {
  Truck,
  ArrowRight,
  RefreshCw,
  CheckCircle,
  XCircle,
  Send,
  PackageCheck,
  Ban,
} from 'lucide-react'
import { useTransferProposals } from '../hooks'
import { redistributionService } from '../services'
import { Button, Badge, EmptyState, PageSkeleton, Modal, Input } from '../components/common'
import toast from 'react-hot-toast'

export default function Transfers() {
  const [statusFilter, setStatusFilter] = useState('')
  const [selectedTransfer, setSelectedTransfer] = useState(null)
  const [rejectModal, setRejectModal] = useState(null)
  const [rejectReason, setRejectReason] = useState('Insufficient transport capacity')

  const {
    transfers = [],
    loading,
    refresh,
    approve,
    reject,
    dispatch,
    receive,
    cancel,
    acting,
  } = useTransferProposals({ page_size: 30 })

  const filtered = statusFilter
    ? transfers.filter((t) => t.status === statusFilter)
    : transfers

  const openDetail = async (id) => {
    try {
      const full = await redistributionService.getTransfer(id)
      setSelectedTransfer(full)
    } catch {
      toast.error('Could not load transfer details')
    }
  }

  const handleAction = async (fn, successMsg) => {
    try {
      await fn()
      toast.success(successMsg)
      refresh()
      if (selectedTransfer) {
        const updated = await redistributionService.getTransfer(selectedTransfer.id)
        setSelectedTransfer(updated)
      }
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Action not permitted or invalid transition')
    }
  }

  if (loading && transfers.length === 0) return <PageSkeleton />

  return (
    <div className="space-y-6">
      <div className="card p-5 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <div className="font-mono text-[11px] uppercase tracking-widest text-primary-500 dark:text-success-400">
            Inter-Facility Logistics
          </div>
          <h1 className="font-display text-2xl font-bold mt-1">Transfer Workflow Ledger</h1>
          <p className="text-sm text-neutral-500 mt-0.5">
            Full transactional lifecycle: Pending Approval &rarr; Approved &rarr; Dispatched &rarr; Received
          </p>
        </div>
        <div className="flex items-center gap-2">
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="input w-48 text-xs"
          >
            <option value="">All Statuses</option>
            <option value="PENDING_APPROVAL">Pending Approval</option>
            <option value="APPROVED">Approved</option>
            <option value="DISPATCHED">Dispatched</option>
            <option value="RECEIVED">Received</option>
            <option value="REJECTED">Rejected</option>
            <option value="CANCELLED">Cancelled</option>
          </select>
          <Button variant="outline" size="sm" onClick={() => refresh()} leftIcon={<RefreshCw className="w-3.5 h-3.5" />}>
            Sync
          </Button>
        </div>
      </div>

      <div className="card overflow-hidden">
        {filtered.length > 0 ? (
          <div className="table-container">
            <table className="table">
              <thead>
                <tr>
                  <th>Corridor</th>
                  <th>Priority</th>
                  <th>Status</th>
                  <th className="text-right">Units</th>
                  <th>Requested</th>
                  <th className="text-right">Workflow Actions</th>
                </tr>
              </thead>
              <tbody>
                {filtered.map((t) => (
                  <tr key={t.id} className="cursor-pointer" onClick={() => openDetail(t.id)}>
                    <td>
                      <div className="font-medium flex items-center gap-1.5">
                        <span>{t.from_hospital_name}</span>
                        <ArrowRight className="w-3.5 h-3.5 text-neutral-400" />
                        <span>{t.to_hospital_name}</span>
                      </div>
                      <div className="font-mono text-[11px] text-neutral-500">{t.id.slice(0, 8)}...</div>
                    </td>
                    <td>
                      <Badge variant={t.priority === 'CRITICAL' || t.priority === 'EMERGENCY' ? 'critical' : 'medium'}>
                        {t.priority}
                      </Badge>
                    </td>
                    <td>
                      <Badge variant={
                        t.status === 'RECEIVED' ? 'low' :
                        t.status === 'PENDING_APPROVAL' ? 'high' :
                        t.status === 'REJECTED' || t.status === 'CANCELLED' ? 'critical' : 'primary'
                      }>
                        {t.status}
                      </Badge>
                    </td>
                    <td className="text-right font-mono tabular-nums font-semibold">{t.total_quantity}</td>
                    <td className="font-mono text-xs text-neutral-500">
                      {t.requested_at ? new Date(t.requested_at).toLocaleDateString() : '—'}
                    </td>
                    <td className="text-right" onClick={(e) => e.stopPropagation()}>
                      <div className="inline-flex items-center gap-1.5">
                        {t.status === 'PENDING_APPROVAL' && (
                          <>
                            <Button
                              size="sm"
                              disabled={acting}
                              onClick={() => handleAction(() => approve(t.id), 'Transfer approved')}
                              leftIcon={<CheckCircle className="w-3 h-3" />}
                            >
                              Approve
                            </Button>
                            <Button
                              size="sm"
                              variant="outline-danger"
                              disabled={acting}
                              onClick={() => setRejectModal(t)}
                              leftIcon={<XCircle className="w-3 h-3" />}
                            >
                              Reject
                            </Button>
                          </>
                        )}
                        {t.status === 'APPROVED' && (
                          <Button
                            size="sm"
                            disabled={acting}
                            onClick={() => handleAction(() => dispatch(t.id, {}), 'Transfer dispatched from donor')}
                            leftIcon={<Send className="w-3 h-3" />}
                          >
                            Dispatch
                          </Button>
                        )}
                        {(t.status === 'DISPATCHED' || t.status === 'IN_TRANSIT') && (
                          <Button
                            size="sm"
                            variant="success"
                            disabled={acting}
                            onClick={async () => {
                              const full = await redistributionService.getTransfer(t.id)
                              const items = (full.items || []).map((i) => ({
                                transfer_item_id: i.id,
                                received_quantity: i.quantity,
                              }))
                              await handleAction(() => receive(t.id, { items }), 'Transfer received at destination')
                            }}
                            leftIcon={<PackageCheck className="w-3 h-3" />}
                          >
                            Receive
                          </Button>
                        )}
                        {['PENDING_APPROVAL', 'APPROVED'].includes(t.status) && (
                          <Button
                            size="sm"
                            variant="outline"
                            disabled={acting}
                            onClick={() => handleAction(() => cancel(t.id, 'Cancelled by operator'), 'Transfer cancelled')}
                            leftIcon={<Ban className="w-3 h-3" />}
                          >
                            Cancel
                          </Button>
                        )}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <div className="p-8">
            <EmptyState
              iconType="transfers"
              title="No transfers found"
              description="Propose a transfer from the Redistribution page to initiate stock movement."
            />
          </div>
        )}
      </div>

      {/* Transfer Detail Modal */}
      <Modal
        isOpen={!!selectedTransfer}
        onClose={() => setSelectedTransfer(null)}
        title="Transfer Manifest"
        size="lg"
      >
        {selectedTransfer && (
          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <Badge variant="primary">{selectedTransfer.status}</Badge>
              <span className="font-mono text-xs text-neutral-500">
                ETA: {selectedTransfer.transport_time_hours ? `${selectedTransfer.transport_time_hours}h` : 'N/A'}
              </span>
            </div>
            <div className="p-3 rounded bg-neutral-50 dark:bg-neutral-950/60 border border-neutral-200 dark:border-neutral-800 text-sm">
              <strong>{selectedTransfer.from_hospital_name}</strong> &rarr; <strong>{selectedTransfer.to_hospital_name}</strong>
              {selectedTransfer.notes && <p className="text-xs text-neutral-500 mt-1">{selectedTransfer.notes}</p>}
            </div>
            <div className="table-container">
              <table className="table">
                <thead>
                  <tr>
                    <th>Medicine</th>
                    <th>Batch</th>
                    <th className="text-right">Qty</th>
                    <th className="text-right">Received</th>
                  </tr>
                </thead>
                <tbody>
                  {(selectedTransfer.items || []).map((item) => (
                    <tr key={item.id}>
                      <td>{item.medicine_name}</td>
                      <td className="font-mono text-xs">{item.batch_number}</td>
                      <td className="text-right font-mono">{item.quantity}</td>
                      <td className="text-right font-mono">{item.received_quantity ?? 0}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}
      </Modal>

      {/* Reject Reason Modal */}
      <Modal
        isOpen={!!rejectModal}
        onClose={() => setRejectModal(null)}
        title="Reject Transfer Proposal"
      >
        <div className="space-y-4">
          <Input
            label="Rejection Rationale"
            value={rejectReason}
            onChange={(e) => setRejectReason(e.target.value)}
          />
          <div className="flex justify-end gap-2">
            <Button variant="outline" onClick={() => setRejectModal(null)}>Cancel</Button>
            <Button
              variant="danger"
              onClick={async () => {
                await handleAction(() => reject(rejectModal.id, rejectReason), 'Transfer rejected')
                setRejectModal(null)
              }}
            >
              Confirm Reject
            </Button>
          </div>
        </div>
      </Modal>
    </div>
  )
}
