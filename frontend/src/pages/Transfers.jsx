import { useState } from 'react'
import {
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

const STATUS_HELP = {
  PENDING_APPROVAL: 'Waiting for approval',
  APPROVED: 'Approved — stock has been reserved',
  DISPATCHED: 'In transit — stock has been dispatched',
  IN_TRANSIT: 'In transit — on the way',
  PARTIALLY_RECEIVED: 'Partially delivered at receiving hospital',
  RECEIVED: 'Delivered and confirmed by receiving hospital',
  REJECTED: 'Declined by approver',
  CANCELLED: 'Cancelled',
}

export default function Transfers() {
  const [statusFilter, setStatusFilter] = useState('')
  const [selectedTransfer, setSelectedTransfer] = useState(null)
  const [rejectModal, setRejectModal] = useState(null)
  const [rejectReason, setRejectReason] = useState('Insufficient transport capacity')
  const [confirmAction, setConfirmAction] = useState(null)
  const [receiveModal, setReceiveModal] = useState(null)
  const [receiveRows, setReceiveRows] = useState([])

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

  const openReceiveModal = async (transferId) => {
    try {
      const full = await redistributionService.getTransfer(transferId)
      const pendingItems = (full.items || []).filter(
        (i) => (i.dispatched_quantity ?? 0) > (i.received_quantity ?? 0)
      )
      setReceiveRows(
        pendingItems.map((i) => ({
          item_id: i.id,
          batch_id: i.batch_id,
          medicine_name: i.medicine_name,
          batch_number: i.batch_number,
          remaining: (i.dispatched_quantity ?? 0) - (i.received_quantity ?? 0),
          received_quantity: (i.dispatched_quantity ?? 0) - (i.received_quantity ?? 0),
          damaged_quantity: 0,
          missing_quantity: 0,
        }))
      )
      setReceiveModal(full)
    } catch {
      toast.error('Failed to load shipment items')
    }
  }

  const submitReceive = async (e) => {
    e.preventDefault()
    if (!receiveModal) return
    const received_items = receiveRows.map((r) => ({
      item_id: r.item_id,
      batch_id: r.batch_id,
      received_quantity: Number(r.received_quantity) || 0,
      damaged_quantity: Number(r.damaged_quantity) || 0,
      missing_quantity: Number(r.missing_quantity) || 0,
      condition: Number(r.damaged_quantity) > 0 ? 'PARTIAL_DAMAGED' : 'GOOD',
    }))
    await handleAction(
      () => receive(receiveModal.id, { received_items }),
      'Delivery receipt confirmed and destination stock updated'
    )
    setReceiveModal(null)
  }

  if (loading && transfers.length === 0) return <PageSkeleton />

  return (
    <div className="space-y-6">
      <div className="card p-5 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <div className="font-mono text-[11px] uppercase tracking-widest text-primary-500">
            Hospital-to-Hospital Deliveries
          </div>
          <h1 className="font-display text-2xl font-bold mt-1">Medicine Transfers</h1>
          <p className="text-sm text-neutral-500 mt-0.5">
            Track requests step by step: Waiting for approval &rarr; Reserved &rarr; In transit &rarr; Delivered
          </p>
        </div>
        <div className="flex items-center gap-2">
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="input w-48 text-xs"
          >
            <option value="">All Statuses</option>
            <option value="PENDING_APPROVAL">Waiting for approval</option>
            <option value="APPROVED">Approved (Stock reserved)</option>
            <option value="DISPATCHED">In transit</option>
            <option value="PARTIALLY_RECEIVED">Partially delivered</option>
            <option value="RECEIVED">Delivered</option>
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
                  <th>Hospital Corridor</th>
                  <th>Priority</th>
                  <th>Status</th>
                  <th className="text-right">Units</th>
                  <th>Requested</th>
                  <th className="text-right">Actions</th>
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
                      <div className="text-[11px] text-neutral-500 mt-0.5">
                        {STATUS_HELP[t.status] || t.status}
                      </div>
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
                              onClick={() =>
                                setConfirmAction({
                                  title: 'Approve Transfer Request',
                                  body: `Reserve ${t.total_quantity} units at ${t.from_hospital_name} for delivery to ${t.to_hospital_name}?`,
                                  onConfirm: () => handleAction(() => approve(t.id), 'Transfer approved and stock reserved'),
                                })
                              }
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
                            onClick={() =>
                              setConfirmAction({
                                title: 'Confirm Shipment Dispatch',
                                body: `Dispatch ${t.total_quantity} units from ${t.from_hospital_name} to ${t.to_hospital_name}? Donor inventory will be deducted.`,
                                onConfirm: async () => {
                                  const full = await redistributionService.getTransfer(t.id)
                                  const dispatched_items = (full.items || []).map((i) => ({
                                    item_id: i.id,
                                    batch_id: i.batch_id,
                                    dispatched_quantity: i.proposed_quantity - (i.dispatched_quantity ?? 0),
                                  }))
                                  await handleAction(
                                    () => dispatch(t.id, { dispatched_items }),
                                    'Transfer dispatched from sending hospital'
                                  )
                                },
                              })
                            }
                            leftIcon={<Send className="w-3 h-3" />}
                          >
                            Dispatch
                          </Button>
                        )}
                        {(t.status === 'DISPATCHED' || t.status === 'IN_TRANSIT' || t.status === 'PARTIALLY_RECEIVED') && (
                          <Button
                            size="sm"
                            variant="success"
                            disabled={acting}
                            onClick={() => openReceiveModal(t.id)}
                            leftIcon={<PackageCheck className="w-3 h-3" />}
                          >
                            Confirm Delivery
                          </Button>
                        )}
                        {['PENDING_APPROVAL', 'APPROVED'].includes(t.status) && (
                          <Button
                            size="sm"
                            variant="outline"
                            disabled={acting}
                            onClick={() =>
                              setConfirmAction({
                                title: 'Cancel Transfer',
                                body: `Cancel this transfer request and release any reserved stock?`,
                                onConfirm: () => handleAction(() => cancel(t.id, 'Cancelled by operator'), 'Transfer cancelled'),
                              })
                            }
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
              description="Request a transfer from Transfer Medicine to move surplus stock safely."
            />
          </div>
        )}
      </div>

      {/* Transfer Detail Modal */}
      <Modal
        isOpen={!!selectedTransfer}
        onClose={() => setSelectedTransfer(null)}
        title="Transfer Details"
        size="lg"
      >
        {selectedTransfer && (
          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <div>
                <Badge variant="primary">{selectedTransfer.status}</Badge>
                <span className="text-xs text-neutral-500 ml-2">{STATUS_HELP[selectedTransfer.status]}</span>
              </div>
              <span className="font-mono text-xs text-neutral-500">
                ETA: {selectedTransfer.transport_time_hours ? `${selectedTransfer.transport_time_hours}h` : 'N/A'}
              </span>
            </div>
            <div className="p-3 rounded bg-neutral-50 border border-neutral-200 text-sm">
              <strong>{selectedTransfer.from_hospital_name}</strong> &rarr; <strong>{selectedTransfer.to_hospital_name}</strong>
              {selectedTransfer.notes && <p className="text-xs text-neutral-500 mt-1 whitespace-pre-line">{selectedTransfer.notes}</p>}
            </div>
            <div className="table-container">
              <table className="table">
                <thead>
                  <tr>
                    <th>Medicine</th>
                    <th>Batch</th>
                    <th className="text-right">Requested</th>
                    <th className="text-right">Dispatched</th>
                    <th className="text-right">Received</th>
                  </tr>
                </thead>
                <tbody>
                  {(selectedTransfer.items || []).map((item) => (
                    <tr key={item.id}>
                      <td>{item.medicine_name}</td>
                      <td className="font-mono text-xs">{item.batch_number || 'FEFO Auto'}</td>
                      <td className="text-right font-mono">{item.proposed_quantity}</td>
                      <td className="text-right font-mono">{item.dispatched_quantity ?? 0}</td>
                      <td className="text-right font-mono">{item.received_quantity ?? 0}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}
      </Modal>

      {/* Confirm Delivery (Full or Partial/Damaged) Modal */}
      <Modal
        isOpen={!!receiveModal}
        onClose={() => setReceiveModal(null)}
        title="Confirm Medicine Delivery"
        size="lg"
      >
        {receiveModal && (
          <form onSubmit={submitReceive} className="space-y-4">
            <p className="text-sm text-neutral-600">
              Confirm quantities received in good condition at <strong>{receiveModal.to_hospital_name}</strong>. Record any damaged or missing units separately.
            </p>
            <div className="space-y-3">
              {receiveRows.map((row, idx) => (
                <div key={row.item_id} className="p-3 rounded-lg border border-neutral-200 space-y-3">
                  <div className="flex justify-between text-sm font-medium">
                    <span>{row.medicine_name} ({row.batch_number || 'Batch'})</span>
                    <span className="font-mono text-xs text-neutral-500">In Transit: {row.remaining} units</span>
                  </div>
                  <div className="grid grid-cols-3 gap-3">
                    <Input
                      label="Good Units Received"
                      type="number"
                      min="0"
                      max={row.remaining}
                      value={row.received_quantity}
                      onChange={(e) => {
                        const copy = [...receiveRows]
                        copy[idx].received_quantity = e.target.value
                        setReceiveRows(copy)
                      }}
                    />
                    <Input
                      label="Damaged"
                      type="number"
                      min="0"
                      max={row.remaining}
                      value={row.damaged_quantity}
                      onChange={(e) => {
                        const copy = [...receiveRows]
                        copy[idx].damaged_quantity = e.target.value
                        setReceiveRows(copy)
                      }}
                    />
                    <Input
                      label="Missing"
                      type="number"
                      min="0"
                      max={row.remaining}
                      value={row.missing_quantity}
                      onChange={(e) => {
                        const copy = [...receiveRows]
                        copy[idx].missing_quantity = e.target.value
                        setReceiveRows(copy)
                      }}
                    />
                  </div>
                </div>
              ))}
            </div>
            <div className="flex justify-end gap-2 pt-2">
              <Button type="button" variant="outline" onClick={() => setReceiveModal(null)}>Cancel</Button>
              <Button type="submit" disabled={acting}>Confirm Receipt</Button>
            </div>
          </form>
        )}
      </Modal>

      {/* Generic Confirmation Modal */}
      <Modal
        isOpen={!!confirmAction}
        onClose={() => setConfirmAction(null)}
        title={confirmAction?.title || 'Confirm Action'}
      >
        <div className="space-y-4">
          <p className="text-sm text-neutral-600">{confirmAction?.body}</p>
          <div className="flex justify-end gap-2">
            <Button variant="outline" onClick={() => setConfirmAction(null)}>Cancel</Button>
            <Button
              disabled={acting}
              onClick={async () => {
                const fn = confirmAction.onConfirm
                setConfirmAction(null)
                await fn()
              }}
            >
              Confirm
            </Button>
          </div>
        </div>
      </Modal>

      {/* Reject Reason Modal */}
      <Modal
        isOpen={!!rejectModal}
        onClose={() => setRejectModal(null)}
        title="Reject Transfer Request"
      >
        <div className="space-y-4">
          <Input
            label="Reason for Declining (min 10 characters)"
            value={rejectReason}
            onChange={(e) => setRejectReason(e.target.value)}
          />
          <div className="flex justify-end gap-2">
            <Button variant="outline" onClick={() => setRejectModal(null)}>Cancel</Button>
            <Button
              variant="danger"
              disabled={rejectReason.trim().length < 10}
              onClick={async () => {
                await handleAction(() => reject(rejectModal.id, rejectReason), 'Transfer request rejected')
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
