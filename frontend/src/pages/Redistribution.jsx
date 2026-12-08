import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  ArrowRightLeft,
  Search,
  Filter,
  RefreshCw,
  Plus,
  Eye,
  Truck,
  ArrowRight,
  AlertTriangle,
  CheckCircle,
  XCircle,
  Clock,
  Download,
} from 'lucide-react'
import { clsx } from 'clsx'
import { useTransferRecommendations, useTransferProposals, useActiveTransfers, useTransferHistory } from '../hooks'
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

export default function Redistribution() {
  const navigate = useNavigate()
  const [activeTab, setActiveTab] = useState('recommendations')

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
  const [selectedProposal, setSelectedProposal] = useState(null)
  const [showProposalModal, setShowProposalModal] = useState(false)
  const [showExecuteModal, setShowExecuteModal] = useState(false)

  const {
    recommendations = [],
    pagination: recPagination,
    loading: recLoading,
    refresh: refreshRec,
    setPage: setRecPage,
    setPageSize: setRecPageSize,
  } = useTransferRecommendations(filters)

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

  const handleCreateProposal = async (rec) => {
    try {
      await createProposal({
        recommendation_id: rec.id,
        notes: `Auto-generated from recommendation ${rec.id}`,
      })
      setShowProposalModal(false)
    } catch (err) {
      console.error('Failed to create proposal:', err)
    }
  }

  const handleApproveProposal = async (proposal) => {
    try {
      await approveProposal(proposal.id)
    } catch (err) {
      console.error('Failed to approve proposal:', err)
    }
  }

  const handleRejectProposal = async (proposal) => {
    try {
      await rejectProposal(proposal.id)
    } catch (err) {
      console.error('Failed to reject proposal:', err)
    }
  }

  const handleExecuteTransfer = async (transfer) => {
    try {
      await executeTransfer(transfer.id)
    } catch (err) {
      console.error('Failed to execute transfer:', err)
    }
  }

  const handleCompleteTransfer = async (transfer) => {
    try {
      await completeTransfer(transfer.id)
    } catch (err) {
      console.error('Failed to complete transfer:', err)
    }
  }

  const recColumns = [
    { key: 'medicine_name', header: 'Medicine', sortable: true },
    { key: 'donor_hospital_name', header: 'Donor Hospital', sortable: true },
    { key: 'recipient_hospital_name', header: 'Recipient Hospital', sortable: true },
    { key: 'quantity', header: 'Qty', sortable: true, align: 'right', render: (v) => v.toLocaleString() },
    { key: 'donor_days_supply', header: 'Donor Supply', sortable: true, render: (v) => `${v}d` },
    { key: 'recipient_days_supply', header: 'Recipient Supply', sortable: true, render: (v) => `${v}d` },
    { key: 'priority_score', header: 'Priority', sortable: true, align: 'center', render: (v) => (
      <Badge variant={v >= 80 ? 'high' : v >= 50 ? 'medium' : 'low'}>Score: {v}</Badge>
    )},
    { key: 'status', header: 'Status', sortable: true, render: (v) => (
      <Badge variant={v?.toLowerCase()}>{v}</Badge>
    )},
  ]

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
        'IN_TRANSIT': 'info',
        'DELIVERED': 'success',
        'COMPLETED': 'low',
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
      case 'recommendations':
        return { data: recommendations, loading: recLoading, pagination: recPagination, columns: recColumns, setPage: setRecPage, setPageSize: setRecPageSize, refresh: refreshRec }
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
    { id: 'recommendations', label: 'Recommendations', icon: ArrowRightLeft, count: recPagination?.total },
    { id: 'proposals', label: 'Proposals', icon: Clock, count: propPagination?.total },
    { id: 'active', label: 'Active Transfers', icon: Truck, count: transPagination?.total },
    { id: 'history', label: 'History', icon: Download, count: histPagination?.total },
  ]

  return (
    <div className="space-y-6">
      {/* Page header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-neutral-900 dark:text-white">Smart Resource Redistribution</h1>
          <p className="text-neutral-500 dark:text-neutral-400 mt-1">
            Optimize inventory across the hospital network
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Button variant="outline" onClick={refresh} leftIcon={<RefreshCw className="w-4 h-4" />} disabled={loading}>
            Refresh
          </Button>
        </div>
      </div>

      {/* Tab navigation */}
      <Card>
        <div className="border-b border-neutral-200 dark:border-neutral-700">
          <nav className="flex gap-1 p-1" aria-label="Redistribution tabs">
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
          {activeTab === 'recommendations' && (
            <div className="mb-4">
              <Card className="p-4 bg-info-50 dark:bg-info-900/20 border-info-200 dark:border-info-800">
                <div className="flex items-center gap-3">
                  <AlertTriangle className="w-5 h-5 text-info-500" />
                  <div>
                    <p className="font-medium text-info-900 dark:text-info-100">AI Recommendations</p>
                    <p className="text-sm text-info-700 dark:text-info-300">
                      These are AI-generated suggestions based on surplus detection and shortage prediction.
                      Create proposals to initiate the transfer workflow.
                    </p>
                  </div>
                </div>
              </Card>
            </div>
          )}

          {loading ? (
            <TableSkeleton columns={columns.length} rows={5} />
          ) : data.length === 0 ? (
            <EmptyState
              iconType={activeTab === 'recommendations' ? 'forecast' : activeTab === 'proposals' ? 'data' : 'network'}
              title={
                activeTab === 'recommendations' ? 'No redistribution recommendations' :
                activeTab === 'proposals' ? 'No transfer proposals' :
                activeTab === 'active' ? 'No active transfers' : 'No transfer history'
              }
              description={
                activeTab === 'recommendations' ? 'Run redistribution analysis to generate recommendations.' :
                activeTab === 'proposals' ? 'Create proposals from recommendations to start transfers.' :
                activeTab === 'active' ? 'Approved proposals will appear here when in transit.' : 'Completed transfers will appear here.'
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
              rowActions={activeTab === 'recommendations' ? [
                { label: 'Create Proposal', icon: Plus, onClick: (row) => handleCreateProposal(row), variant: 'primary' },
                { label: 'View', icon: Eye, onClick: (row) => setSelectedProposal(row), variant: 'outline' },
              ] : activeTab === 'proposals' ? data.map(row => row.status === 'PENDING' ? [
                { label: 'Approve', icon: CheckCircle, onClick: (row) => handleApproveProposal(row), variant: 'success' },
                { label: 'Reject', icon: XCircle, onClick: (row) => handleRejectProposal(row), variant: 'danger' },
                { label: 'View', icon: Eye, onClick: (row) => setSelectedProposal(row), variant: 'outline' },
              ] : row.status === 'APPROVED' ? [
                { label: 'Execute', icon: ArrowRight, onClick: (row) => handleExecuteTransfer(row), variant: 'primary' },
                { label: 'View', icon: Eye, onClick: (row) => setSelectedProposal(row), variant: 'outline' },
              ] : [
                { label: 'View', icon: Eye, onClick: (row) => setSelectedProposal(row), variant: 'outline' },
              ]) : activeTab === 'active' ? [
                { label: 'Complete', icon: CheckCircle, onClick: (row) => handleCompleteTransfer(row), variant: 'success' },
                { label: 'View', icon: Eye, onClick: (row) => setSelectedProposal(row), variant: 'outline' },
              ] : [
                { label: 'View', icon: Eye, onClick: (row) => setSelectedProposal(row), variant: 'outline' },
              ]}
            />
          )}
        </Card.Content>
      </Card>

      {/* Proposal Detail Modal */}
      {selectedProposal && (
        <Modal
          isOpen={true}
          onClose={() => setSelectedProposal(null)}
          title={activeTab === 'recommendations' ? 'Recommendation Details' : 'Proposal Details'}
          subtitle={`${selectedProposal.medicine_name} - ${selectedProposal.donor_hospital_name} → ${selectedProposal.recipient_hospital_name}`}
          size="lg"
          footer={
            <>
              <Button variant="secondary" onClick={() => setSelectedProposal(null)}>Close</Button>
              {activeTab === 'recommendations' && (
                <Button variant="primary" onClick={() => handleCreateProposal(selectedProposal)}>Create Proposal</Button>
              )}
              {activeTab === 'proposals' && selectedProposal.status === 'PENDING' && (
                <>
                  <Button variant="danger" onClick={() => handleRejectProposal(selectedProposal)}>Reject</Button>
                  <Button variant="success" onClick={() => handleApproveProposal(selectedProposal)}>Approve</Button>
                </>
              )}
              {activeTab === 'proposals' && selectedProposal.status === 'APPROVED' && (
                <Button variant="primary" onClick={() => handleExecuteTransfer(selectedProposal)}>Execute Transfer</Button>
              )}
              {activeTab === 'active' && (
                <Button variant="success" onClick={() => handleCompleteTransfer(selectedProposal)}>Mark Complete</Button>
              )}
            </>
          }
        >
          <div className="space-y-6">
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              <Card className="p-4">
                <p className="text-sm text-neutral-500 dark:text-neutral-400">Medicine</p>
                <p className="font-semibold text-neutral-900 dark:text-white">{selectedProposal.medicine_name}</p>
              </Card>
              <Card className="p-4">
                <p className="text-sm text-neutral-500 dark:text-neutral-400">Quantity</p>
                <p className="font-semibold text-neutral-900 dark:text-white">{selectedProposal.quantity?.toLocaleString()} units</p>
              </Card>
              <Card className="p-4">
                <p className="text-sm text-neutral-500 dark:text-neutral-400">Priority</p>
                <p className="font-semibold text-neutral-900 dark:text-white">{selectedProposal.priority_score ? `Score: ${selectedProposal.priority_score}` : selectedProposal.status}</p>
              </Card>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <Card className="p-4">
                <h4 className="font-medium text-neutral-900 dark:text-white mb-3 flex items-center gap-2">
                  <ArrowRight className="w-4 h-4 text-danger-500" />
                  Donor Hospital
                </h4>
                <p className="text-neutral-700 dark:text-neutral-300">{selectedProposal.donor_hospital_name}</p>
                <p className="text-sm text-neutral-500 dark:text-neutral-400 mt-1">
                  Days of Supply: {selectedProposal.donor_days_supply || '—'}
                </p>
                <p className="text-sm text-neutral-500 dark:text-neutral-400">
                  Current Stock: {selectedProposal.donor_quantity?.toLocaleString() || '—'}
                </p>
              </Card>
              <Card className="p-4">
                <h4 className="font-medium text-neutral-900 dark:text-white mb-3 flex items-center gap-2">
                  <ArrowRight className="w-4 h-4 text-success-500" />
                  Recipient Hospital
                </h4>
                <p className="text-neutral-700 dark:text-neutral-300">{selectedProposal.recipient_hospital_name}</p>
                <p className="text-sm text-neutral-500 dark:text-neutral-400 mt-1">
                  Days of Supply: {selectedProposal.recipient_days_supply || '—'}
                </p>
                <p className="text-sm text-neutral-500 dark:text-neutral-400">
                  Current Stock: {selectedProposal.recipient_quantity?.toLocaleString() || '—'}
                </p>
              </Card>
            </div>

            {selectedProposal.rationale && (
              <Card className="p-4 bg-info-50 dark:bg-info-900/20 border-info-200 dark:border-info-800">
                <h4 className="font-medium text-neutral-900 dark:text-white mb-2">Rationale</h4>
                <p className="text-sm text-neutral-700 dark:text-neutral-300 whitespace-pre-wrap">{selectedProposal.rationale}</p>
              </Card>
            )}

            {selectedProposal.notes && (
              <Card className="p-4">
                <h4 className="font-medium text-neutral-900 dark:text-white mb-2">Notes</h4>
                <p className="text-sm text-neutral-700 dark:text-neutral-300">{selectedProposal.notes}</p>
              </Card>
            )}
          </div>
        </Modal>
      )}
    </div>
  )
}