import { useState } from 'react'
import { Link } from 'react-router-dom'
import {
  ArrowRightLeft,
  ArrowRight,
  RefreshCw,
  CheckCircle,
  ShieldCheck,
  Truck,
  Sparkles,
} from 'lucide-react'
import { useTransferRecommendations, useTransferProposals } from '../hooks'
import { Button, Badge, EmptyState, PageSkeleton, Modal } from '../components/common'
import toast from 'react-hot-toast'

export default function Redistribution() {
  const [riskThreshold, setRiskThreshold] = useState(40)
  const [creatingIdx, setCreatingIdx] = useState(null)
  const [confirmProposal, setConfirmProposal] = useState(null)
  const [confirmApproveId, setConfirmApproveId] = useState(null)

  const {
    recommendations = [],
    loading: recLoading,
    refresh: refreshRec,
  } = useTransferRecommendations({ risk_threshold: riskThreshold })

  const {
    proposals = [],
    loading: propLoading,
    refresh: refreshProp,
    create,
    approve,
  } = useTransferProposals({ page_size: 10 })

  const handleCreateProposal = async (rec, idx) => {
    setCreatingIdx(idx)
    try {
      const items = (rec.batches || []).map((b) => ({
        medicine_id: rec.medicine_id,
        batch_id: b.batch_id,
        proposed_quantity: b.quantity,
      }))
      await create({
        from_hospital_id: rec.donor.hospital_id,
        to_hospital_id: rec.recipient.hospital_id,
        priority: rec.priority || 'HIGH',
        notes: rec.rationale,
        items,
      })
      toast.success('Transfer request created and queued for approval')
      setConfirmProposal(null)
      refreshProp()
      refreshRec()
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Failed to create transfer request')
    } finally {
      setCreatingIdx(null)
    }
  }

  const handleApprove = async (id) => {
    try {
      await approve(id, 'Approved via Redistribution Center')
      toast.success('Transfer request approved — stock reserved')
      setConfirmApproveId(null)
      refreshProp()
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Approval requires authorized Hospital or Network Admin role')
    }
  }

  if (recLoading && recommendations.length === 0) return <PageSkeleton />

  return (
    <div className="space-y-6">
      <div className="card p-5 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <div className="font-mono text-[11px] uppercase tracking-widest text-primary-500">
            Hospital-to-Hospital Sharing
          </div>
          <h1 className="font-display text-2xl font-bold mt-1">Transfer Medicine to Another Hospital</h1>
          <p className="text-sm text-neutral-500 mt-0.5">
            Matches hospitals with excess medicine to facilities running low — always keeping a safe 7-day emergency buffer.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <select
            value={riskThreshold}
            onChange={(e) => {
              const val = Number(e.target.value)
              setRiskThreshold(val)
              refreshRec({ risk_threshold: val })
            }}
            className="input w-44 text-xs"
          >
            <option value={20}>Threshold: Risk &ge; 20</option>
            <option value={40}>Threshold: Risk &ge; 40</option>
            <option value={60}>Threshold: Risk &ge; 60</option>
            <option value={80}>Threshold: Critical &ge; 80</option>
          </select>
          <Button variant="outline" size="sm" onClick={() => { refreshRec(); refreshProp() }} leftIcon={<RefreshCw className="w-3.5 h-3.5" />}>
            Re-match
          </Button>
          <Link to="/transfers" className="btn-primary btn-sm">
            <Truck className="w-3.5 h-3.5" /> Transfer Ledger
          </Link>
        </div>
      </div>

      {/* Split Workspace */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-6">
        {/* Left: AI Recommendations */}
        <div className="xl:col-span-7 space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="font-display text-lg font-bold flex items-center gap-2">
              <Sparkles className="w-4 h-4 text-primary-500 dark:text-success-400" />
              AI Transfer Recommendations ({recommendations.length})
            </h2>
          </div>

          {recommendations.length > 0 ? (
            <div className="space-y-4">
              {recommendations.map((rec, idx) => (
                <div key={`${rec.medicine_id}-${rec.donor?.hospital_id}-${rec.recipient?.hospital_id}-${idx}`} className="card p-5 space-y-4">
                  <div className="flex items-start justify-between gap-3">
                    <div>
                      <div className="flex items-center gap-2">
                        <Badge variant={rec.priority === 'CRITICAL' || rec.priority === 'EMERGENCY' ? 'critical' : 'high'}>
                          {rec.priority}
                        </Badge>
                        {rec.validation?.is_valid && (
                          <Badge variant="low"><ShieldCheck className="w-3 h-3" /> VALIDATED</Badge>
                        )}
                      </div>
                      <h3 className="font-display text-lg font-bold mt-2">{rec.medicine_name}</h3>
                    </div>
                    <div className="text-right">
                      <div className="font-display text-2xl font-bold tabular-nums text-primary-600 dark:text-success-400">
                        {rec.proposed_transfer_qty} units
                      </div>
                      <div className="font-mono text-xs text-neutral-500">
                        ~{Number(rec.transport_hours || 0).toFixed(1)}h · ${Number(rec.estimated_cost || 0).toFixed(0)}
                      </div>
                    </div>
                  </div>

                  {/* Donor -> Recipient Corridor */}
                  <div className="grid grid-cols-1 sm:grid-cols-11 items-center gap-2 p-3 rounded-md bg-neutral-50 dark:bg-neutral-950/60 border border-neutral-200 dark:border-neutral-800">
                    <div className="sm:col-span-5">
                      <div className="font-mono text-[10px] uppercase text-[#542B35]">STOCK THIS HOSPITAL CAN SAFELY SHARE</div>
                      <div className="text-sm font-semibold truncate">{rec.donor?.hospital_name}</div>
                      <div className="font-mono text-xs text-neutral-500">
                        Can Share: {rec.donor?.transferable_stock ?? 0} units · Safe Left: {rec.validation?.donor_remaining_stock}
                      </div>
                    </div>
                    <div className="sm:col-span-1 flex justify-center">
                      <ArrowRight className="w-4 h-4 text-neutral-400" />
                    </div>
                    <div className="sm:col-span-5">
                      <div className="font-mono text-[10px] uppercase text-[#A93838]">HOSPITAL IN NEED</div>
                      <div className="text-sm font-semibold truncate">{rec.recipient?.hospital_name}</div>
                      <div className="font-mono text-xs text-neutral-500">
                        Shortage Risk: {rec.recipient?.risk_score}/100 · Supply After: {Number(rec.validation?.recipient_days_of_supply_after || 0).toFixed(1)}d
                      </div>
                    </div>
                  </div>

                  {rec.rationale && (
                    <p className="text-xs text-neutral-600 dark:text-neutral-300 leading-relaxed">
                      {rec.rationale}
                    </p>
                  )}

                  <div className="flex items-center justify-between pt-2 border-t border-neutral-200/70">
                    <div className="font-mono text-[11px] text-neutral-500">
                      Batches (Expiring First): {(rec.batches || []).map((b) => `${b.batch_number} (${b.quantity})`).join(', ')}
                    </div>
                    <Button
                      size="sm"
                      onClick={() => setConfirmProposal({ rec, idx })}
                      disabled={creatingIdx === idx || !rec.validation?.is_valid}
                      leftIcon={<ArrowRightLeft className="w-3.5 h-3.5" />}
                    >
                      {creatingIdx === idx ? 'Creating...' : 'Request Transfer'}
                    </Button>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <div className="card p-8">
              <EmptyState
                iconType="transfers"
                title="No redistribution matches needed"
                description="All hospitals meet their safety stock thresholds for the selected risk filter."
              />
            </div>
          )}
        </div>

        {/* Right: Recent Proposals Queue */}
        <div className="xl:col-span-5 space-y-4">
          <h2 className="font-display text-lg font-bold">Recent Transfer Proposals</h2>
          <div className="card divide-y divide-neutral-200/70 dark:divide-neutral-800">
            {propLoading ? (
              <div className="p-6 text-sm text-neutral-500">Loading proposals...</div>
            ) : proposals.length > 0 ? (
              proposals.map((t) => (
                <div key={t.id} className="p-4 space-y-2">
                  <div className="flex items-center justify-between gap-2">
                    <Badge variant={
                      t.status === 'RECEIVED' ? 'low' :
                      t.status === 'PENDING_APPROVAL' ? 'high' :
                      t.status === 'REJECTED' || t.status === 'CANCELLED' ? 'critical' : 'medium'
                    }>
                      {t.status}
                    </Badge>
                    <span className="font-mono text-xs text-neutral-500">{t.total_quantity} units</span>
                  </div>
                  <div className="text-sm font-medium">
                    {t.from_hospital_name} <ArrowRight className="w-3 h-3 inline mx-1" /> {t.to_hospital_name}
                  </div>
                  <div className="flex items-center justify-between text-xs text-neutral-500">
                    <span className="font-mono">{t.priority}</span>
                    {t.status === 'PENDING_APPROVAL' && (
                      <Button size="sm" variant="outline" onClick={() => setConfirmApproveId(t.id)} leftIcon={<CheckCircle className="w-3 h-3" />}>
                        Approve
                      </Button>
                    )}
                  </div>
                </div>
              ))
            ) : (
              <div className="p-8">
                <EmptyState iconType="transfers" title="No transfer requests yet" description="Request a transfer from the recommended matches on the left." />
              </div>
            )}
          </div>
        </div>
      </div>

      <Modal
        isOpen={!!confirmProposal}
        onClose={() => setConfirmProposal(null)}
        title="Confirm Transfer Request"
      >
        {confirmProposal && (
          <div className="space-y-4">
            <p className="text-sm text-neutral-600">
              Create a request to transfer <strong>{confirmProposal.rec.proposed_transfer_qty} units</strong> of{' '}
              <strong>{confirmProposal.rec.medicine_name}</strong> from{' '}
              <strong>{confirmProposal.rec.donor?.hospital_name}</strong> to{' '}
              <strong>{confirmProposal.rec.recipient?.hospital_name}</strong>?
            </p>
            <div className="flex justify-end gap-2">
              <Button variant="outline" onClick={() => setConfirmProposal(null)}>Cancel</Button>
              <Button
                disabled={creatingIdx !== null}
                onClick={() => handleCreateProposal(confirmProposal.rec, confirmProposal.idx)}
              >
                Confirm Request
              </Button>
            </div>
          </div>
        )}
      </Modal>

      <Modal
        isOpen={!!confirmApproveId}
        onClose={() => setConfirmApproveId(null)}
        title="Confirm Transfer Approval"
      >
        <div className="space-y-4">
          <p className="text-sm text-neutral-600">
            Approving this transfer will reserve the stock at the sending hospital so it cannot be used elsewhere. Proceed?
          </p>
          <div className="flex justify-end gap-2">
            <Button variant="outline" onClick={() => setConfirmApproveId(null)}>Cancel</Button>
            <Button onClick={() => handleApprove(confirmApproveId)}>Approve &amp; Reserve Stock</Button>
          </div>
        </div>
      </Modal>
    </div>
  )
}
