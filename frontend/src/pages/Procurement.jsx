import { useState } from 'react'
import {
  ShoppingCart,
  RefreshCw,
  CheckCircle,
  XCircle,
  Plus,
  Building2,
  Scale,
} from 'lucide-react'
import {
  useProcurementRecommendations,
  usePurchaseOrders,
  useSuppliers,
} from '../hooks'
import { procurementService } from '../services'
import { Button, Badge, EmptyState, PageSkeleton, Modal, Input } from '../components/common'
import toast from 'react-hot-toast'

export default function Procurement() {
  const [activeTab, setActiveTab] = useState('recommendations')
  const [comparison, setComparison] = useState(null)
  const [showSupplierModal, setShowSupplierModal] = useState(false)
  const [supplierForm, setSupplierForm] = useState({
    name: '',
    contact_name: '',
    contact_email: '',
    contact_phone: '',
    lead_time_days: '7',
  })

  const {
    recommendations = [],
    totalEstimatedCost,
    loading: recLoading,
    refresh: refreshRec,
  } = useProcurementRecommendations()

  const {
    orders = [],
    loading: orderLoading,
    refresh: refreshOrders,
    create: createOrder,
    approve: approveOrder,
    cancel: cancelOrder,
  } = usePurchaseOrders({ page_size: 25 })

  const {
    suppliers = [],
    loading: supplierLoading,
    refresh: refreshSuppliers,
    create: createSupplier,
  } = useSuppliers({ page_size: 25 })

  const handleCompare = async (rec) => {
    try {
      const cmp = await procurementService.getComparison(rec.hospital_id, rec.medicine_id)
      setComparison(cmp)
    } catch (err) {
      toast.error(err.response?.data?.detail || 'No Scenario A vs B comparison available for this item')
    }
  }

  const handleCreatePOFromRec = async (rec) => {
    try {
      await createOrder({
        hospital_id: rec.hospital_id,
        medicine_id: rec.medicine_id,
        supplier_id: rec.supplier_id || undefined,
        suggested_quantity: rec.suggested_quantity,
        unit_cost: rec.unit_cost || 10,
        priority: rec.urgency === 'EMERGENCY' || rec.urgency === 'URGENT' ? 'CRITICAL' : 'HIGH',
        expected_delivery_date: rec.expected_delivery_date,
        notes: rec.rationale,
      })
      toast.success(`Purchase order drafted for ${rec.medicine_name}`)
      setActiveTab('orders')
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Failed to draft purchase order')
    }
  }

  const handleCreateSupplier = async (e) => {
    e.preventDefault()
    try {
      await createSupplier({
        ...supplierForm,
        lead_time_days: parseInt(supplierForm.lead_time_days, 10) || 7,
      })
      toast.success('Supplier registered')
      setShowSupplierModal(false)
      setSupplierForm({ name: '', contact_name: '', contact_email: '', contact_phone: '', lead_time_days: '7' })
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Failed to create supplier')
    }
  }

  if (recLoading && recommendations.length === 0) return <PageSkeleton />

  return (
    <div className="space-y-6">
      <div className="card p-5 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <div className="font-mono text-[11px] uppercase tracking-widest text-primary-500">
            Purchasing &amp; Supplier Planning
          </div>
          <h1 className="font-display text-2xl font-bold mt-1">Recommended Medicine Purchase</h1>
          <p className="text-sm text-neutral-500 mt-0.5">
            {recommendations.length} suggested purchases · Est. total ${Math.round(totalEstimatedCost || 0).toLocaleString()} (compare buying vs. hospital transfer)
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Button variant="outline" size="sm" onClick={() => { refreshRec(); refreshOrders(); refreshSuppliers() }} leftIcon={<RefreshCw className="w-3.5 h-3.5" />}>
            Sync
          </Button>
          {activeTab === 'suppliers' && (
            <Button size="sm" onClick={() => setShowSupplierModal(true)} leftIcon={<Plus className="w-3.5 h-3.5" />}>
              Add Supplier
            </Button>
          )}
        </div>
      </div>

      {/* Tabs */}
      <div className="flex items-center gap-2 border-b border-neutral-200 dark:border-neutral-800">
        {[
          { id: 'recommendations', label: `AI Recommendations (${recommendations.length})` },
          { id: 'orders', label: `Purchase Orders (${orders.length})` },
          { id: 'suppliers', label: `Suppliers (${suppliers.length})` },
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

      {activeTab === 'recommendations' && (
        <div className="card overflow-hidden">
          {recommendations.length > 0 ? (
            <div className="table-container">
              <table className="table">
                <thead>
                  <tr>
                    <th>Hospital & Medicine</th>
                    <th className="text-right">Stock / ROP</th>
                    <th className="text-right">EOQ / Suggested</th>
                    <th className="text-right">Est. Cost</th>
                    <th>Urgency</th>
                    <th className="text-right">Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {recommendations.map((rec, i) => (
                    <tr key={`${rec.hospital_id}-${rec.medicine_id}-${i}`}>
                      <td>
                        <div className="font-semibold">{rec.medicine_name}</div>
                        <div className="text-xs text-neutral-500">{rec.hospital_name} · {rec.supplier_name || 'Preferred Supplier'}</div>
                      </td>
                      <td className="text-right font-mono tabular-nums text-xs">
                        {rec.available_stock} / <span className="text-neutral-500">{rec.reorder_point}</span>
                      </td>
                      <td className="text-right font-mono tabular-nums font-semibold">
                        {rec.suggested_quantity?.toLocaleString()} <span className="text-xs font-normal text-neutral-500">(EOQ {rec.eoq})</span>
                      </td>
                      <td className="text-right font-mono tabular-nums">${Number(rec.total_estimated_cost || 0).toFixed(2)}</td>
                      <td>
                        <Badge variant={
                          rec.urgency === 'EMERGENCY' || rec.urgency === 'URGENT' ? 'critical' :
                          rec.urgency === 'EXPEDITED' ? 'high' : 'medium'
                        }>
                          {rec.urgency}
                        </Badge>
                      </td>
                      <td className="text-right">
                        <div className="inline-flex gap-1.5">
                          <Button size="sm" variant="outline" onClick={() => handleCompare(rec)} leftIcon={<Scale className="w-3 h-3" />}>
                            A vs B
                          </Button>
                          <Button size="sm" onClick={() => handleCreatePOFromRec(rec)} leftIcon={<ShoppingCart className="w-3 h-3" />}>
                            Draft PO
                          </Button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <div className="p-8">
              <EmptyState iconType="procurement" title="No procurement needed" description="All inventory positions exceed reorder points." />
            </div>
          )}
        </div>
      )}

      {activeTab === 'orders' && (
        <div className="card overflow-hidden">
          {orderLoading ? (
            <div className="p-6 text-sm text-neutral-500">Loading purchase orders...</div>
          ) : orders.length > 0 ? (
            <div className="table-container">
              <table className="table">
                <thead>
                  <tr>
                    <th>Hospital & Medicine</th>
                    <th>Supplier</th>
                    <th className="text-right">Qty</th>
                    <th className="text-right">Total Cost</th>
                    <th>Status</th>
                    <th className="text-right">Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {orders.map((o) => (
                    <tr key={o.id}>
                      <td>
                        <div className="font-semibold">{o.medicine_name}</div>
                        <div className="text-xs text-neutral-500">{o.hospital_name}</div>
                      </td>
                      <td className="text-xs">{o.supplier_name}</td>
                      <td className="text-right font-mono tabular-nums">{o.quantity}</td>
                      <td className="text-right font-mono tabular-nums">${Number(o.total_cost || 0).toFixed(2)}</td>
                      <td>
                        <Badge variant={o.status === 'APPROVED' || o.status === 'RECEIVED' ? 'low' : o.status === 'CANCELLED' ? 'critical' : 'high'}>
                          {o.status}
                        </Badge>
                      </td>
                      <td className="text-right">
                        {o.status === 'PLANNED' && (
                          <div className="inline-flex gap-1.5">
                            <Button
                              size="sm"
                              onClick={() => {
                                if (window.confirm(`Approve purchase order for ${o.quantity} units of ${o.medicine_name}?`)) {
                                  approveOrder(o.id).then(() => toast.success('Purchase order approved')).catch((e) => toast.error(e.response?.data?.detail || 'Failed'))
                                }
                              }}
                              leftIcon={<CheckCircle className="w-3 h-3" />}
                            >
                              Approve
                            </Button>
                            <Button
                              size="sm"
                              variant="outline-danger"
                              onClick={() => {
                                if (window.confirm(`Cancel purchase order for ${o.medicine_name}?`)) {
                                  cancelOrder(o.id).then(() => toast.success('Purchase order cancelled')).catch((e) => toast.error(e.response?.data?.detail || 'Failed'))
                                }
                              }}
                              leftIcon={<XCircle className="w-3 h-3" />}
                            >
                              Cancel
                            </Button>
                          </div>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <div className="p-8">
              <EmptyState iconType="procurement" title="No purchase orders" description="Draft a PO from the AI Recommendations tab." />
            </div>
          )}
        </div>
      )}

      {activeTab === 'suppliers' && (
        <div className="card overflow-hidden">
          {supplierLoading ? (
            <div className="p-6 text-sm text-neutral-500">Loading suppliers...</div>
          ) : suppliers.length > 0 ? (
            <div className="table-container">
              <table className="table">
                <thead>
                  <tr>
                    <th>Supplier</th>
                    <th>Contact</th>
                    <th className="text-right">Lead Time</th>
                    <th>Payment Terms</th>
                    <th>Status</th>
                  </tr>
                </thead>
                <tbody>
                  {suppliers.map((s) => (
                    <tr key={s.id}>
                      <td>
                        <div className="font-semibold flex items-center gap-2">
                          <Building2 className="w-4 h-4 text-primary-500" />
                          {s.name}
                          {s.is_preferred && <Badge variant="low">PREFERRED</Badge>}
                        </div>
                      </td>
                      <td className="text-xs">
                        <div>{s.contact_name || '—'}</div>
                        <div className="text-neutral-500">{s.contact_email || s.contact_phone || ''}</div>
                      </td>
                      <td className="text-right font-mono">{s.lead_time_days} days</td>
                      <td className="text-xs">{s.payment_terms || 'Net 30'}</td>
                      <td><Badge variant={s.is_active ? 'low' : 'neutral'}>{s.is_active ? 'ACTIVE' : 'INACTIVE'}</Badge></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <div className="p-8">
              <EmptyState iconType="data" title="No suppliers found" description="Add a verified pharmaceutical supplier." />
            </div>
          )}
        </div>
      )}

      {/* Scenario A vs B Modal */}
      <Modal isOpen={!!comparison} onClose={() => setComparison(null)} title="Scenario A (Full Purchase) vs Scenario B (Redistribute + Purchase)" size="lg">
        {comparison && (
          <div className="space-y-4">
            <div className="font-semibold text-base">{comparison.medicine_name} · Shortage: {comparison.original_shortage} units</div>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div className="p-4 rounded border border-neutral-200 dark:border-neutral-800">
                <div className="font-mono text-xs uppercase text-neutral-500">Scenario A: Full Purchase</div>
                <div className="font-display text-2xl font-bold mt-1">${Number(comparison.scenario_a_cost).toFixed(2)}</div>
                <div className="text-xs text-neutral-500 mt-1">Buy {comparison.scenario_a_purchase_qty} units from {comparison.scenario_a_supplier || 'Supplier'}</div>
              </div>
              <div className="p-4 rounded border border-primary-500/50 bg-primary-50/40 dark:bg-primary-900/20">
                <div className="font-mono text-xs uppercase text-primary-600 dark:text-success-400">Scenario B: Redistribute First</div>
                <div className="font-display text-2xl font-bold mt-1">${Number(comparison.total_scenario_b_cost).toFixed(2)}</div>
                <div className="text-xs text-neutral-500 mt-1">
                  Transfer {comparison.transferable_stock} units + Buy {comparison.scenario_b_purchase_qty} units
                </div>
              </div>
            </div>
            <div className="p-3 rounded bg-neutral-100 dark:bg-neutral-800 text-xs leading-relaxed">
              <strong>Recommended Strategy: {comparison.recommended_strategy}</strong> — {comparison.reason}
            </div>
          </div>
        )}
      </Modal>

      {/* Add Supplier Modal */}
      <Modal isOpen={showSupplierModal} onClose={() => setShowSupplierModal(false)} title="Register Pharmaceutical Supplier">
        <form onSubmit={handleCreateSupplier} className="space-y-4">
          <Input label="Supplier Name" required value={supplierForm.name} onChange={(e) => setSupplierForm({ ...supplierForm, name: e.target.value })} />
          <div className="grid grid-cols-2 gap-3">
            <Input label="Contact Person" value={supplierForm.contact_name} onChange={(e) => setSupplierForm({ ...supplierForm, contact_name: e.target.value })} />
            <Input label="Lead Time (Days)" type="number" min="1" required value={supplierForm.lead_time_days} onChange={(e) => setSupplierForm({ ...supplierForm, lead_time_days: e.target.value })} />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <Input label="Email" type="email" value={supplierForm.contact_email} onChange={(e) => setSupplierForm({ ...supplierForm, contact_email: e.target.value })} />
            <Input label="Phone" value={supplierForm.contact_phone} onChange={(e) => setSupplierForm({ ...supplierForm, contact_phone: e.target.value })} />
          </div>
          <div className="flex justify-end gap-2 pt-3 border-t border-neutral-200 dark:border-neutral-800">
            <Button type="button" variant="outline" onClick={() => setShowSupplierModal(false)}>Cancel</Button>
            <Button type="submit">Register Supplier</Button>
          </div>
        </form>
      </Modal>
    </div>
  )
}
