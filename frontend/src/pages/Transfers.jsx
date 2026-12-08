import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  Truck,
  Search,
  Filter,
  RefreshCw,
  Plus,
  Eye,
  ArrowRight,
  CheckCircle,
  XCircle,
  Clock,
  Package,
  AlertTriangle,
  MapPin,
  Download,
} from 'lucide-react'
import { clsx } from 'clsx'
import { useTransferProposals, useActiveTransfers, useTransferHistory, useTransferRecommendations } from '../hooks'
import { hospitalService, medicineService } from '../services'
import {
  Card,
  Button,
  Input,
  Select,
  Badge,
  DataTable,
  EmptyState,
  PageSkeleton,
  TableSkeleton,
  StatCard,
  StatGrid,
  Modal,
  ConfirmDialog,
} from '../components/common'
import { DateRangePicker } from '../components/forms'
import { BatchSelector } from '../components/forms'

export default function Transfers() {
  const navigate = useNavigate()
  const [activeTab, setActiveTab] = useState('proposals')

  const [filters, setFilters] = useState({
    hospital_id: '',
    medicine_id: '',
    status: '',
    date_range: { start: null, end: null },
    page: 1,
    page_size: 20,
  })

  const [hospitals, setHospitals] = useState([])
  const [medicines, setMedicines] = useState([])
  const [loadingOptions, setLoadingOptions] = useState(true)
  const [selectedTransfer, setSelectedTransfer] = useState(null)
  const [showCreateModal, setShowCreateModal] = useState(false)
  const [createStep, setCreateStep] = useState(1) // 1: select type, 2: fill details, 3: select batches
  const [createForm, setCreateForm] = useState({
    type: 'proposal', // 'proposal' | 'direct'
    recommendation_id: '',
    donor_hospital_id: '',
    recipient_hospital_id: '',
    medicine_id: '',
    quantity: '',
    notes: '',
    batch_ids: [],
    priority: 'normal',
  })

  const {
    proposals = [],
    pagination: propPagination,
    loading: propLoading,
    refresh: refreshProp,
    createProposal,
    approveProposal,
    rejectProposal,
    setPage: setPropPage,
    setPageSize: setPropPageSize,
  } = useTransferProposals(filters)

  const {
    transfers = [],
    pagination: transPagination,
    loading: transLoading,
    refresh: refreshTrans,
    executeTransfer,
    completeTransfer,
    cancelTransfer,
    setPage: setTransPage,
    setPageSize: setTransPageSize,
  } = useActiveTransfers(filters)

  const {
    history = [],
    pagination: histPagination,
    loading: histLoading,
    refresh: refreshHist,
    setPage: setHistPage,
    setPageSize: setHistPageSize,
  } = useTransferHistory(filters)

  const {
    recommendations = [],
    loading: recLoading,
  } = useTransferRecommendations({ status: 'PENDING', page_size: 100 })

  useEffect(() => {
    const fetchOptions = async () => {
      setLoadingOptions(true)
      try {
        const [hospitalsRes, medicinesRes] = await Promise.all([
          hospitalService.list({ page_size: 1000 }),
          medicineService.list({ page_size: 1000 }),
        ])
        setHospitals(hospitalsRes.data || hospitalsRes)
        setMedicines(medicinesRes.data || medicinesRes)
      } catch (err) {
        console.error('Failed to fetch options:', err)
      } finally {
        setLoadingOptions(false)
      }
    }
    fetchOptions()
  }, [])

  const handleFilterChange = (key, value) => {
    setFilters(prev => ({ ...prev, [key]: value, page: 1 }))
  }

  const handleCreateTransfer = async () => {
    try {
      if (createForm.type === 'proposal' && createForm.recommendation_id) {
        await createProposal({
          recommendation_id: createForm.recommendation_id,
          notes: createForm.notes,
        })
      } else {
        // Direct transfer - this would call a different API
        console.log('Direct transfer creation:', createForm)
      }
      setShowCreateModal(false)
      resetCreateForm()
    } catch (err) {
      console.error('Failed to create transfer:', err)
    }
  }

  const resetCreateForm = () => {
    setCreateForm({
      type: 'proposal',
      recommendation_id: '',
      donor_hospital_id: '',
      recipient_hospital_id: '',
      medicine_id: '',
      quantity: '',
      notes: '',
      batch_ids: [],
      priority: 'normal',
    })
    setCreateStep(1)
  }

  const propColumns = [
    { key: 'id', header: 'Proposal ID', sortable: true, render: (v) => `#${v.toString().slice(-6)}` },
    { key: 'medicine_name', header: 'Medicine', sortable: true },
    { key: 'donor_hospital_name', header: 'From', sortable: true },
    { key: 'recipient_hospital_name', header: 'To', sortable: true },
    { key: 'quantity', header: 'Qty', sortable: true, align: 'right', render: (v) => v.toLocaleString() },
    { key: 'status', header: 'Status', sortable: true, render: (v) => {
      const variants = {
        'PENDING': 'warning',
        'APPROVED': 'success',
        'REJECTED': 'danger',
        'EXECUTING': 'info',
        'COMPLETED': 'low',
      }
      return <Badge variant={variants[v] || 'neutral'} dot>{v}</Badge>
    }},
    { key: 'created_at', header: 'Created', sortable: true, render: (v) => new Date(v).toLocaleDateString() },
  ]

  const transColumns = [
    { key: 'id', header: 'Transfer ID', sortable: true, render: (v) => `#${v.toString().slice(-6)}` },
    { key: 'medicine_name', header: 'Medicine', sortable: true },
    { key: 'donor_hospital_name', header: 'From', sortable: true },
    { key: 'recipient_hospital_name', header: 'To', sortable: true },
    { key: 'quantity', header: 'Qty', sortable: true, align: 'right', render: (v) => v.toLocaleString() },
    { key: 'status', header: 'Status', sortable: true, render: (v) => {
      const variants = {
        'APPROVED': 'warning',
        'IN_TRANSIT': 'info',
        'DELIVERED': 'success',
        'COMPLETED': 'low',
        'CANCELLED': 'danger',
      }
      return <Badge variant={variants[v] || 'neutral'} dot>{v}</Badge>
    }},
    { key: 'shipped_at', header: 'Shipped', sortable: true, render: (v) => v ? new Date(v).toLocaleDateString() : '—' },
    { key: 'delivered_at', header: 'Delivered', sortable: true, render: (v) => v ? new Date(v).toLocaleDateString() : '—' },
  ]

  const histColumns = [
    { key: 'id', header: 'Transfer ID', sortable: true, render: (v) => `#${v.toString().slice(-6)}` },
    { key: 'medicine_name', header: 'Medicine', sortable: true },
    { key: 'donor_hospital_name', header: 'From', sortable: true },
    { key: 'recipient_hospital_name', header: 'To', sortable: true },
    { key: 'quantity', header: 'Qty', sortable: true, align: 'right', render: (v) => v.toLocaleString() },
    { key: 'status', header: 'Status', sortable: true, render: (v) => (
      <Badge variant={v === 'COMPLETED' ? 'success' : 'danger'} dot>{v}</Badge>
    )},
    { key: 'completed_at', header: 'Completed', sortable: true, render: (v) => new Date(v).toLocaleDateString() },
  ]

  const getTabData = () => {
    switch (activeTab) {
      case 'proposals':
        return { data: proposals, loading: propLoading, pagination: propPagination, columns: propColumns, setPage: setPropPage, setPageSize: setPropPageSize, refresh: refreshProp }
      case 'active':
        return { data: transfers, loading: transLoading, pagination: transPagination, columns: transColumns, setPage: setTransPage, setPageSize: setTransPageSize, refresh: refreshTrans }
      case 'history':
        return { data: history, loading: histLoading, pagination: histPagination, columns: histColumns, setPage: setHistPage, setPageSize: setHistPageSize, refresh: refreshHist }
      default:
        return { data: [], loading: false, pagination: { total: 0 }, columns: [], setPage: () => {}, setPageSize: () => {}, refresh: () => {} }
    }
  }

  const { data, loading, pagination, columns, setPage, setPageSize, refresh } = getTabData()

  if (loadingOptions) {
    return <PageSkeleton />
  }

  const tabs = [
    { id: 'proposals', label: 'Proposals', icon: Clock, count: propPagination?.total },
    { id: 'active', label: 'Active Transfers', icon: Truck, count: transPagination?.total },
    { id: 'history', label: 'History', icon: Download, count: histPagination?.total },
  ]

  return (
    <div className="space-y-6">
      {/* Page header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-neutral-900 dark:text-white">Transfer Management</h1>
          <p className="text-neutral-500 dark:text-neutral-400 mt-1">
            Manage transfer proposals and track active shipments
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Button variant="outline" onClick={refresh} leftIcon={<RefreshCw className="w-4 h-4" />} disabled={loading}>
            Refresh
          </Button>
          <Button onClick={() => setShowCreateModal(true)} leftIcon={<Plus className="w-4 h-4" />}>
            New Transfer
          </Button>
        </div>
      </div>

      {/* Summary stats */}
      <StatGrid columns={4}>
        <StatCard
          title="Pending Proposals"
          value={proposals.filter(p => p.status === 'PENDING').length}
          icon={Clock}
          iconColor="warning"
        />
        <StatCard
          title="In Transit"
          value={transfers.filter(t => t.status === 'IN_TRANSIT').length}
          icon={Truck}
          iconColor="info"
        />
        <StatCard
          title="Completed This Month"
          value={history.filter(h => {
            const date = new Date(h.completed_at)
            const now = new Date()
            return date.getMonth() === now.getMonth() && date.getFullYear() === now.getFullYear()
          }).length}
          icon={CheckCircle}
          iconColor="success"
        />
        <StatCard
          title="Total Transferred"
          value={history.reduce((sum, h) => sum + (h.quantity || 0), 0).toLocaleString()}
          icon={Package}
          iconColor="primary"
        />
      </StatGrid>

      {/* Tab navigation */}
      <Card>
        <div className="border-b border-neutral-200 dark:border-neutral-700">
          <nav className="flex gap-1 p-1" aria-label="Transfer tabs">
            {tabs.map(tab => (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id)}
                className={clsx(
                  'flex items-center gap-2 px-4 py-2 rounded-md text-sm font-medium transition-colors',
                  activeTab === tab.id
                    ? 'bg-primary-500 text-white'
                    : 'text-neutral-600 dark:text-neutral-400 hover:text-neutral-900 dark:hover:text-white hover:bg-neutral-100 dark:hover:bg-neutral-800'
                )}
              >
                <tab.icon className="w-4 h-4" />
                {tab.label}
                {tab.count !== undefined && (
                  <span className={clsx(
                    'px-2 py-0.5 text-xs font-medium rounded-full',
                    activeTab === tab.id ? 'bg-white/20 text-white' : 'bg-neutral-100 dark:bg-neutral-800 text-neutral-600 dark:text-neutral-400'
                  )}>
                    {tab.count}
                  </span>
                )}
              </button>
            ))}
          </nav>
        </div>

        <Card.Content className="pt-0">
          {loading ? (
            <TableSkeleton columns={columns.length} rows={5} />
          ) : data.length === 0 ? (
            <EmptyState
              iconType={activeTab === 'proposals' ? 'data' : activeTab === 'active' ? 'network' : 'search'}
              title={
                activeTab === 'proposals' ? 'No transfer proposals' :
                activeTab === 'active' ? 'No active transfers' : 'No transfer history'
              }
              description={
                activeTab === 'proposals' ? 'Create proposals from recommendations or manually.' :
                activeTab === 'active' ? 'Approved transfers will appear here when shipped.' : 'Completed transfers will appear here.'
              }
              size="lg"
            />
          ) : (
            <DataTable
              columns={columns}
              data={data}
              keyField="id"
              pagination={true}
              pageSize={filters.page_size}
              onPageChange={setPage}
              onPageSizeChange={setPageSize}
              sortable={true}
              searchable={false}
              striped={true}
              hoverable={true}
              emptyMessage="No items match your criteria"
              rowActions={activeTab === 'proposals' ? data.map(row => row.status === 'PENDING' ? [
                { label: 'Approve', icon: CheckCircle, onClick: (row) => approveProposal(row.id), variant: 'success' },
                { label: 'Reject', icon: XCircle, onClick: (row) => rejectProposal(row.id), variant: 'danger' },
                { label: 'View', icon: Eye, onClick: (row) => setSelectedTransfer(row), variant: 'outline' },
              ] : row.status === 'APPROVED' ? [
                { label: 'Execute', icon: ArrowRight, onClick: (row) => executeTransfer(row.id), variant: 'primary' },
                { label: 'View', icon: Eye, onClick: (row) => setSelectedTransfer(row), variant: 'outline' },
              ] : [
                { label: 'View', icon: Eye, onClick: (row) => setSelectedTransfer(row), variant: 'outline' },
              ]) : activeTab === 'active' ? data.map(row => {
                const actions = []
                if (row.status === 'APPROVED') {
                  actions.push({ label: 'Execute', icon: ArrowRight, onClick: (row) => executeTransfer(row.id), variant: 'primary' })
                }
                if (row.status === 'IN_TRANSIT') {
                  actions.push({ label: 'Mark Delivered', icon: CheckCircle, onClick: (row) => completeTransfer(row.id), variant: 'success' })
                }
                if (['APPROVED', 'IN_TRANSIT'].includes(row.status)) {
                  actions.push({ label: 'Cancel', icon: XCircle, onClick: (row) => cancelTransfer(row.id), variant: 'danger' })
                }
                actions.push({ label: 'View', icon: Eye, onClick: (row) => setSelectedTransfer(row), variant: 'outline' })
                return actions
              }) : [
                { label: 'View', icon: Eye, onClick: (row) => setSelectedTransfer(row), variant: 'outline' },
              ]}
            />
          )}
        </Card.Content>
      </Card>

      {/* Create Transfer Modal */}
      <Modal
        isOpen={showCreateModal}
        onClose={() => { setShowCreateModal(false); resetCreateForm(); }}
        title="Create New Transfer"
        subtitle="Choose transfer type and configure details"
        size="lg"
        footer={
          <>
            <Button variant="secondary" onClick={() => { setShowCreateModal(false); resetCreateForm(); }}>Cancel</Button>
            {createStep === 1 && (
              <Button variant="primary" onClick={() => setCreateStep(2)}>Continue</Button>
            )}
            {createStep === 2 && (
              <>
                <Button variant="secondary" onClick={() => setCreateStep(1)}>Back</Button>
                <Button variant="primary" onClick={() => {
                  if (createForm.type === 'proposal') setCreateStep(3)
                  else handleCreateTransfer()
                }}>Continue</Button>
              </>
            )}
            {createStep === 3 && (
              <>
                <Button variant="secondary" onClick={() => setCreateStep(2)}>Back</Button>
                <Button variant="primary" onClick={handleCreateTransfer}>Create Transfer</Button>
              </>
            )}
          </>
        }
      >
        {createStep === 1 && (
          <div className="space-y-4">
            <h4 className="font-medium text-neutral-900 dark:text-white">Transfer Type</h4>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <button
                onClick={() => setCreateForm(prev => ({ ...prev, type: 'proposal' }))}
                className={clsx(
                  'p-4 rounded-lg border-2 text-left transition-colors',
                  createForm.type === 'proposal'
                    ? 'border-primary-500 bg-primary-50 dark:bg-primary-900/20'
                    : 'border-neutral-200 dark:border-neutral-700 hover:border-neutral-300 dark:hover:border-neutral-600'
                )}
              >
                <div className="flex items-center gap-3 mb-2">
                  <div className="w-8 h-8 rounded-lg bg-primary-100 dark:bg-primary-900/30 text-primary-600 dark:text-primary-400 flex items-center justify-center">
                    <Truck className="w-5 h-5" />
                  </div>
                  <span className="font-semibold text-neutral-900 dark:text-white">From Recommendation</span>
                </div>
                <p className="text-sm text-neutral-500 dark:text-neutral-400">
                  Create a transfer proposal based on an AI redistribution recommendation.
                </p>
              </button>
              <button
                onClick={() => setCreateForm(prev => ({ ...prev, type: 'direct' }))}
                className={clsx(
                  'p-4 rounded-lg border-2 text-left transition-colors',
                  createForm.type === 'direct'
                    ? 'border-primary-500 bg-primary-50 dark:bg-primary-900/20'
                    : 'border-neutral-200 dark:border-neutral-700 hover:border-neutral-300 dark:hover:border-neutral-600'
                )}
              >
                <div className="flex items-center gap-3 mb-2">
                  <div className="w-8 h-8 rounded-lg bg-success-100 dark:bg-success-900/30 text-success-600 dark:text-success-400 flex items-center justify-center">
                    <Plus className="w-5 h-5" />
                  </div>
                  <span className="font-semibold text-neutral-900 dark:text-white">Direct Transfer</span>
                </div>
                <p className="text-sm text-neutral-500 dark:text-neutral-400">
                  Create a transfer manually by selecting hospitals, medicine, and batches.
                </p>
              </button>
            </div>
          </div>
        )}

        {createStep === 2 && createForm.type === 'proposal' && (
          <div className="space-y-4">
            <h4 className="font-medium text-neutral-900 dark:text-white">Select Recommendation</h4>
            <Select
              label="Recommendation"
              name="recommendation_id"
              value={createForm.recommendation_id}
              onChange={(e) => setCreateForm(prev => ({ ...prev, recommendation_id: e.target.value }))}
              options={recommendations.map(r => ({
                value: r.id,
                label: `${r.medicine_name}: ${r.donor_hospital_name} → ${r.recipient_hospital_name} (${r.quantity?.toLocaleString()} units)`
              }))}
              placeholder="Choose a recommendation"
            />
            <Input
              label="Notes (Optional)"
              name="notes"
              value={createForm.notes}
              onChange={(e) => setCreateForm(prev => ({ ...prev, notes: e.target.value }))}
              placeholder="Additional notes for the proposal"
              multiline
              rows={3}
            />
          </div>
        )}

        {createStep === 2 && createForm.type === 'direct' && (
          <div className="space-y-4">
            <h4 className="font-medium text-neutral-900 dark:text-white">Transfer Details</h4>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <Select
                label="From Hospital"
                name="donor_hospital_id"
                value={createForm.donor_hospital_id}
                onChange={(e) => setCreateForm(prev => ({ ...prev, donor_hospital_id: e.target.value }))}
                options={hospitals.map(h => ({ value: h.id, label: h.name }))}
                placeholder="Select donor hospital"
              />
              <Select
                label="To Hospital"
                name="recipient_hospital_id"
                value={createForm.recipient_hospital_id}
                onChange={(e) => setCreateForm(prev => ({ ...prev, recipient_hospital_id: e.target.value }))}
                options={hospitals.map(h => ({ value: h.id, label: h.name }))}
                placeholder="Select recipient hospital"
              />
            </div>
            <Select
              label="Medicine"
              name="medicine_id"
              value={createForm.medicine_id}
              onChange={(e) => setCreateForm(prev => ({ ...prev, medicine_id: e.target.value }))}
              options={medicines.map(m => ({ value: m.id, label: m.name }))}
              placeholder="Select medicine"
            />
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <Input
                label="Quantity"
                type="number"
                name="quantity"
                value={createForm.quantity}
                onChange={(e) => setCreateForm(prev => ({ ...prev, quantity: e.target.value }))}
                min={1}
                placeholder="Enter quantity"
              />
              <Select
                label="Priority"
                name="priority"
                value={createForm.priority}
                onChange={(e) => setCreateForm(prev => ({ ...prev, priority: e.target.value }))}
                options={[
                  { value: 'low', label: 'Low' },
                  { value: 'normal', label: 'Normal' },
                  { value: 'high', label: 'High' },
                  { value: 'urgent', label: 'Urgent' },
                ]}
              />
            </div>
            <Input
              label="Notes (Optional)"
              name="notes"
              value={createForm.notes}
              onChange={(e) => setCreateForm(prev => ({ ...prev, notes: e.target.value }))}
              placeholder="Additional notes"
              multiline
              rows={3}
            />
          </div>
        )}

        {createStep === 3 && (
          <div className="space-y-4">
            <h4 className="font-medium text-neutral-900 dark:text-white">Select Batches (FEFO)</h4>
            <p className="text-sm text-neutral-500 dark:text-neutral-400">
              Select batches from the donor hospital. Batches are sorted by expiry date (First Expired, First Out).
            </p>
            {createForm.recommendation_id && (
              <BatchSelector
                hospitalId={recommendations.find(r => r.id === createForm.recommendation_id)?.donor_hospital_id}
                medicineId={recommendations.find(r => r.id === createForm.recommendation_id)?.medicine_id}
                requiredQuantity={parseInt(recommendations.find(r => r.id === createForm.recommendation_id)?.quantity || 0)}
                selectedBatches={createForm.batch_ids}
                onSelectionChange={(batches) => setCreateForm(prev => ({ ...prev, batch_ids: batches }))}
              />
            )}
            {createForm.type === 'direct' && createForm.donor_hospital_id && createForm.medicine_id && (
              <BatchSelector
                hospitalId={createForm.donor_hospital_id}
                medicineId={createForm.medicine_id}
                requiredQuantity={parseInt(createForm.quantity || 0)}
                selectedBatches={createForm.batch_ids}
                onSelectionChange={(batches) => setCreateForm(prev => ({ ...prev, batch_ids: batches }))}
              />
            )}
            {!createForm.recommendation_id && (!createForm.donor_hospital_id || !createForm.medicine_id) && (
              <div className="text-center py-8 text-neutral-500 dark:text-neutral-400">
                Complete the transfer details in the previous step to select batches.
              </div>
            )}
          </div>
        )}

      </Modal>

      {/* Transfer Detail Modal */}
      {selectedTransfer && (
        <Modal
          isOpen={true}
          onClose={() => setSelectedTransfer(null)}
          title={activeTab === 'proposals' ? 'Proposal Details' : 'Transfer Details'}
          subtitle={`${selectedTransfer.medicine_name} - ${selectedTransfer.donor_hospital_name} → ${selectedTransfer.recipient_hospital_name}`}
          size="lg"
          footer={
            <>
              <Button variant="secondary" onClick={() => setSelectedTransfer(null)}>Close</Button>
              {activeTab === 'proposals' && selectedTransfer.status === 'PENDING' && (
                <>
                  <Button variant="danger" onClick={() => rejectProposal(selectedTransfer.id)}>Reject</Button>
                  <Button variant="success" onClick={() => approveProposal(selectedTransfer.id)}>Approve</Button>
                </>
              )}
              {activeTab === 'proposals' && selectedTransfer.status === 'APPROVED' && (
                <Button variant="primary" onClick={() => executeTransfer(selectedTransfer.id)}>Execute Transfer</Button>
              )}
              {activeTab === 'active' && selectedTransfer.status === 'APPROVED' && (
                <Button variant="primary" onClick={() => executeTransfer(selectedTransfer.id)}>Execute Transfer</Button>
              )}
              {activeTab === 'active' && selectedTransfer.status === 'IN_TRANSIT' && (
                <>
                  <Button variant="success" onClick={() => completeTransfer(selectedTransfer.id)}>Mark Delivered</Button>
                  <Button variant="danger" onClick={() => cancelTransfer(selectedTransfer.id)}>Cancel</Button>
                </>
              )}
            </>
          }
        >
          <div className="space-y-6">
            <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
              <Card className="p-4">
                <p className="text-sm text-neutral-500 dark:text-neutral-400">Medicine</p>
                <p className="font-semibold text-neutral-900 dark:text-white">{selectedTransfer.medicine_name}</p>
              </Card>
              <Card className="p-4">
                <p className="text-sm text-neutral-500 dark:text-neutral-400">Quantity</p>
                <p className="font-semibold text-neutral-900 dark:text-white">{selectedTransfer.quantity?.toLocaleString()} units</p>
              </Card>
              <Card className="p-4">
                <p className="text-sm text-neutral-500 dark:text-neutral-400">Status</p>
                <p className="font-semibold text-neutral-900 dark:text-white">
                  <Badge variant={
                    activeTab === 'proposals' ? (
                      selectedTransfer.status === 'PENDING' ? 'warning' :
                      selectedTransfer.status === 'APPROVED' ? 'success' :
                      selectedTransfer.status === 'REJECTED' ? 'danger' : 'info'
                    ) : (
                      selectedTransfer.status === 'IN_TRANSIT' ? 'info' :
                      selectedTransfer.status === 'DELIVERED' ? 'success' :
                      selectedTransfer.status === 'COMPLETED' ? 'low' : 'danger'
                    )
                  } size="sm">
                    {selectedTransfer.status}
                  </Badge>
                </p>
              </Card>
              <Card className="p-4">
                <p className="text-sm text-neutral-500 dark:text-neutral-400">Priority</p>
                <p className="font-semibold text-neutral-900 dark:text-white capitalize">{selectedTransfer.priority || 'normal'}</p>
              </Card>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <Card className="p-4">
                <h4 className="font-medium text-neutral-900 dark:text-white mb-3 flex items-center gap-2">
                  <MapPin className="w-4 h-4 text-danger-500" />
                  Donor Hospital
                </h4>
                <p className="text-neutral-700 dark:text-neutral-300">{selectedTransfer.donor_hospital_name}</p>
              </Card>
              <Card className="p-4">
                <h4 className="font-medium text-neutral-900 dark:text-white mb-3 flex items-center gap-2">
                  <MapPin className="w-4 h-4 text-success-500" />
                  Recipient Hospital
                </h4>
                <p className="text-neutral-700 dark:text-neutral-300">{selectedTransfer.recipient_hospital_name}</p>
              </Card>
            </div>

            {selectedTransfer.notes && (
              <Card className="p-4">
                <h4 className="font-medium text-neutral-900 dark:text-white mb-2">Notes</h4>
                <p className="text-sm text-neutral-700 dark:text-neutral-300">{selectedTransfer.notes}</p>
              </Card>
            )}

            {selectedTransfer.batches && selectedTransfer.batches.length > 0 && (
              <Card className="p-4">
                <h4 className="font-medium text-neutral-900 dark:text-white mb-3">Selected Batches</h4>
                <div className="overflow-x-auto">
                  <table className="w-full text-sm">
                    <thead>
                      <tr className="border-b border-neutral-200 dark:border-neutral-700">
                        <th className="px-4 py-2 text-left text-xs font-medium text-neutral-500 dark:text-neutral-400 uppercase">Batch Number</th>
                        <th className="px-4 py-2 text-right text-xs font-medium text-neutral-500 dark:text-neutral-400 uppercase">Quantity</th>
                        <th className="px-4 py-2 text-left text-xs font-medium text-neutral-500 dark:text-neutral-400 uppercase">Expiry Date</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-neutral-200 dark:divide-neutral-700">
                      {selectedTransfer.batches.map((batch, i) => (
                        <tr key={i} className="hover:bg-neutral-50 dark:hover:bg-neutral-800/50">
                          <td className="px-4 py-2 text-neutral-700 dark:text-neutral-300">{batch.batch_number}</td>
                          <td className="px-4 py-2 text-right text-neutral-700 dark:text-neutral-300">{batch.quantity?.toLocaleString()}</td>
                          <td className="px-4 py-2 text-neutral-700 dark:text-neutral-300">{batch.expiry_date ? new Date(batch.expiry_date).toLocaleDateString() : '—'}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </Card>
            )}

            {selectedTransfer.timeline && selectedTransfer.timeline.length > 0 && (
              <Card className="p-4">
                <h4 className="font-medium text-neutral-900 dark:text-white mb-3">Timeline</h4>
                <div className="space-y-3">
                  {selectedTransfer.timeline.map((event, i) => (
                    <div key={i} className="flex items-start gap-3">
                      <div className="w-8 h-8 rounded-full bg-primary-100 dark:bg-primary-900/30 text-primary-600 dark:text-primary-400 flex items-center justify-center flex-shrink-0 text-xs font-medium">
                        {i + 1}
                      </div>
                      <div>
                        <p className="text-sm font-medium text-neutral-900 dark:text-white">{event.action}</p>
                        <p className="text-xs text-neutral-500 dark:text-neutral-400">{new Date(event.timestamp).toLocaleString()}</p>
                        {event.user && <p className="text-xs text-neutral-500 dark:text-neutral-400">By: {event.user}</p>}
                      </div>
                    </div>
                  ))}
                </div>
              </Card>
            )}
          </div>
        </Modal>
      )}
    </div>
  )
}