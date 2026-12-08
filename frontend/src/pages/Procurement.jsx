import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  ShoppingCart,
  Search,
  Filter,
  RefreshCw,
  Plus,
  Eye,
  Truck,
  Clock,
  CheckCircle,
  XCircle,
  DollarSign,
  Package,
  AlertTriangle,
  Download,
  FileText,
} from 'lucide-react'
import { clsx } from 'clsx'
import { useProcurementRecommendations, usePurchaseOrders, useSuppliers, useSupplierPerformance } from '../hooks'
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

export default function Procurement() {
  const navigate = useNavigate()
  const [activeTab, setActiveTab] = useState('recommendations')

  const [filters, setFilters] = useState({
    hospital_id: '',
    medicine_id: '',
    supplier_id: '',
    status: '',
    date_range: { start: null, end: null },
    page: 1,
    page_size: 20,
  })

  const [hospitals, setHospitals] = useState([])
  const [medicines, setMedicines] = useState([])
  const [suppliers, setSuppliers] = useState([])
  const [loadingOptions, setLoadingOptions] = useState(true)
  const [selectedOrder, setSelectedOrder] = useState(null)
  const [showCreateModal, setShowCreateModal] = useState(false)
  const [createForm, setCreateForm] = useState({
    recommendation_id: '',
    supplier_id: '',
    quantity: '',
    notes: '',
    expected_delivery_date: '',
  })

  const {
    recommendations = [],
    pagination: recPagination,
    loading: recLoading,
    refresh: refreshRec,
    setPage: setRecPage,
    setPageSize: setRecPageSize,
  } = useProcurementRecommendations(filters)

  const {
    orders = [],
    pagination: orderPagination,
    loading: orderLoading,
    refresh: refreshOrders,
    createOrder,
    approveOrder,
    receiveOrder,
    cancelOrder,
    setPage: setOrderPage,
    setPageSize: setOrderPageSize,
  } = usePurchaseOrders(filters)

  const {
    suppliers: supplierList = [],
    loading: supplierLoading,
    refresh: refreshSuppliers,
  } = useSuppliers()

  useEffect(() => {
    const fetchOptions = async () => {
      setLoadingOptions(true)
      try {
        const [hospitalsRes, medicinesRes, suppliersRes] = await Promise.all([
          hospitalService.list({ page_size: 1000 }),
          medicineService.list({ page_size: 1000 }),
          supplierList, // Already fetched
        ])
        setHospitals(hospitalsRes.data || hospitalsRes)
        setMedicines(medicinesRes.data || medicinesRes)
        setSuppliers(suppliersRes.data || suppliersRes)
      } catch (err) {
        console.error('Failed to fetch options:', err)
      } finally {
        setLoadingOptions(false)
      }
    }
    fetchOptions()
  }, [supplierList])

  const handleFilterChange = (key, value) => {
    setFilters(prev => ({ ...prev, [key]: value, page: 1 }))
  }

  const handleCreateOrder = async () => {
    try {
      await createOrder(createForm)
      setShowCreateModal(false)
      setCreateForm({
        recommendation_id: '',
        supplier_id: '',
        quantity: '',
        notes: '',
        expected_delivery_date: '',
      })
    } catch (err) {
      console.error('Failed to create order:', err)
    }
  }

  const recColumns = [
    { key: 'medicine_name', header: 'Medicine', sortable: true },
    { key: 'hospital_name', header: 'Hospital', sortable: true },
    { key: 'current_stock', header: 'Current Stock', sortable: true, align: 'right', render: (v) => v.toLocaleString() },
    { key: 'safety_stock', header: 'Safety Stock', sortable: true, align: 'right', render: (v) => v.toLocaleString() },
    { key: 'recommended_qty', header: 'Recommended Qty', sortable: true, align: 'right', render: (v) => v.toLocaleString() },
    { key: 'estimated_cost', header: 'Est. Cost', sortable: true, align: 'right', render: (v) => `$${v.toFixed(2)}` },
    { key: 'urgency', header: 'Urgency', sortable: true, render: (v) => (
      <Badge variant={v === 'URGENT' ? 'critical' : v === 'HIGH' ? 'high' : v === 'MEDIUM' ? 'medium' : 'low'} dot>{v}</Badge>
    )},
    { key: 'status', header: 'Status', sortable: true, render: (v) => (
      <Badge variant={v === 'PENDING' ? 'warning' : v === 'ORDERED' ? 'info' : v === 'COMPLETED' ? 'success' : 'neutral'}>{v}</Badge>
    )},
  ]

  const orderColumns = [
    { key: 'id', header: 'Order ID', sortable: true, render: (v) => `#${v.toString().slice(-6)}` },
    { key: 'medicine_name', header: 'Medicine', sortable: true },
    { key: 'hospital_name', header: 'Hospital', sortable: true },
    { key: 'supplier_name', header: 'Supplier', sortable: true },
    { key: 'quantity', header: 'Qty', sortable: true, align: 'right', render: (v) => v.toLocaleString() },
    { key: 'total_cost', header: 'Total Cost', sortable: true, align: 'right', render: (v) => `$${v.toFixed(2)}` },
    { key: 'status', header: 'Status', sortable: true, render: (v) => {
      const variants = {
        'DRAFT': 'neutral',
        'PENDING_APPROVAL': 'warning',
        'APPROVED': 'info',
        'ORDERED': 'primary',
        'SHIPPED': 'info',
        'RECEIVED': 'success',
        'COMPLETED': 'low',
        'CANCELLED': 'danger',
      }
      return <Badge variant={variants[v] || 'neutral'} dot>{v}</Badge>
    }},
    { key: 'expected_delivery_date', header: 'Expected Delivery', sortable: true, render: (v) => v ? new Date(v).toLocaleDateString() : '—' },
  ]

  const supplierColumns = [
    { key: 'name', header: 'Supplier', sortable: true },
    { key: 'contact_person', header: 'Contact', sortable: true },
    { key: 'email', header: 'Email', sortable: true },
    { key: 'phone', header: 'Phone', sortable: true },
    { key: 'rating', header: 'Rating', sortable: true, align: 'center', render: (v) => (
      <span className="flex items-center gap-1">
        <span className="text-warning-500">★</span>
        <span className="font-medium">{v?.toFixed(1) || '—'}</span>
      </span>
    )},
    { key: 'on_time_delivery_rate', header: 'On-Time %', sortable: true, align: 'center', render: (v) => `${(v * 100).toFixed(1)}%` },
    { key: 'total_orders', header: 'Total Orders', sortable: true, align: 'right', render: (v) => v.toLocaleString() },
  ]

  const getTabData = () => {
    switch (activeTab) {
      case 'recommendations':
        return { data: recommendations, loading: recLoading, pagination: recPagination, columns: recColumns, setPage: setRecPage, setPageSize: setRecPageSize, refresh: refreshRec }
      case 'orders':
        return { data: orders, loading: orderLoading, pagination: orderPagination, columns: orderColumns, setPage: setOrderPage, setPageSize: setOrderPageSize, refresh: refreshOrders }
      case 'suppliers':
        return { data: supplierList, loading: supplierLoading, pagination: { total: supplierList.length }, columns: supplierColumns, setPage: () => {}, setPageSize: () => {}, refresh: refreshSuppliers }
      default:
        return { data: [], loading: false, pagination: { total: 0 }, columns: [], setPage: () => {}, setPageSize: () => {}, refresh: () => {} }
    }
  }

  const { data, loading, pagination, columns, setPage, setPageSize, refresh } = getTabData()

  if (loadingOptions) {
    return <PageSkeleton />
  }

  const tabs = [
    { id: 'recommendations', label: 'Recommendations', icon: AlertTriangle, count: recPagination?.total },
    { id: 'orders', label: 'Purchase Orders', icon: FileText, count: orderPagination?.total },
    { id: 'suppliers', label: 'Suppliers', icon: Truck, count: supplierList?.length },
  ]

  return (
    <div className="space-y-6">
      {/* Page header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-neutral-900 dark:text-white">Intelligent Procurement Planning</h1>
          <p className="text-neutral-500 dark:text-neutral-400 mt-1">
            AI-powered purchase recommendations and order management
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Button variant="outline" onClick={refresh} leftIcon={<RefreshCw className="w-4 h-4" />} disabled={loading}>
            Refresh
          </Button>
          {(activeTab === 'recommendations' || activeTab === 'orders') && (
            <Button onClick={() => setShowCreateModal(true)} leftIcon={<Plus className="w-4 h-4" />}>
              Create Order
            </Button>
          )}
        </div>
      </div>

      {/* Summary stats */}
      <StatGrid columns={4}>
        <StatCard
          title="Pending Recommendations"
          value={recommendations.filter(r => r.status === 'PENDING').length}
          icon={AlertTriangle}
          iconColor="warning"
        />
        <StatCard
          title="Active Orders"
          value={orders.filter(o => ['PENDING_APPROVAL', 'APPROVED', 'ORDERED', 'SHIPPED'].includes(o.status)).length}
          icon={FileText}
          iconColor="info"
        />
        <StatCard
          title="Orders This Month"
          value={orders.filter(o => {
            const date = new Date(o.created_at)
            const now = new Date()
            return date.getMonth() === now.getMonth() && date.getFullYear() === now.getFullYear()
          }).length}
          icon={ShoppingCart}
          iconColor="primary"
        />
        <StatCard
          title="Total Procurement Value"
          value={`$${orders.reduce((sum, o) => sum + (o.total_cost || 0), 0).toLocaleString()}`}
          icon={DollarSign}
          iconColor="success"
        />
      </StatGrid>

      {/* Tab navigation */}
      <Card>
        <div className="border-b border-neutral-200 dark:border-neutral-700">
          <nav className="flex gap-1 p-1" aria-label="Procurement tabs">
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
                    <p className="font-medium text-info-900 dark:text-info-100">Procurement Recommendations</p>
                    <p className="text-sm text-info-700 dark:text-info-300">
                      AI-generated purchase recommendations based on stockout predictions and safety stock levels.
                      Convert to purchase orders when ready.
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
              iconType={activeTab === 'recommendations' ? 'forecast' : activeTab === 'orders' ? 'data' : 'network'}
              title={
                activeTab === 'recommendations' ? 'No procurement recommendations' :
                activeTab === 'orders' ? 'No purchase orders' : 'No suppliers'
              }
              description={
                activeTab === 'recommendations' ? 'Run procurement analysis to generate recommendations.' :
                activeTab === 'orders' ? 'Create orders from recommendations or manually.' : 'Add suppliers to manage procurement relationships.'
              }
              size="lg"
            />
          ) : (
            <DataTable
              columns={columns}
              data={data}
              keyField="id"
              pagination={activeTab !== 'suppliers'}
              pageSize={filters.page_size}
              onPageChange={setPage}
              onPageSizeChange={setPageSize}
              sortable={true}
              searchable={false}
              striped={true}
              hoverable={true}
              emptyMessage="No items match your criteria"
              rowActions={activeTab === 'recommendations' ? data.map(row => row.status === 'PENDING' ? [
                { label: 'Create Order', icon: Plus, onClick: (row) => { setCreateForm(prev => ({ ...prev, recommendation_id: row.id, quantity: row.recommended_qty })); setShowCreateModal(true); }, variant: 'primary' },
                { label: 'View', icon: Eye, onClick: (row) => setSelectedOrder(row), variant: 'outline' },
              ] : [
                { label: 'View', icon: Eye, onClick: (row) => setSelectedOrder(row), variant: 'outline' },
              ]) : activeTab === 'orders' ? data.map(row => {
                const actions = []
                if (row.status === 'PENDING_APPROVAL') {
                  actions.push({ label: 'Approve', icon: CheckCircle, onClick: (row) => approveOrder(row.id), variant: 'success' })
                  actions.push({ label: 'Cancel', icon: XCircle, onClick: (row) => cancelOrder(row.id), variant: 'danger' })
                }
                if (row.status === 'APPROVED' || row.status === 'ORDERED') {
                  actions.push({ label: 'Mark Received', icon: CheckCircle, onClick: (row) => receiveOrder(row.id), variant: 'primary' })
                }
                if (['DRAFT', 'PENDING_APPROVAL', 'APPROVED', 'ORDERED', 'SHIPPED'].includes(row.status)) {
                  actions.push({ label: 'Cancel', icon: XCircle, onClick: (row) => cancelOrder(row.id), variant: 'danger' })
                }
                actions.push({ label: 'View', icon: Eye, onClick: (row) => setSelectedOrder(row), variant: 'outline' })
                return actions
              }) : [
                { label: 'View', icon: Eye, onClick: (row) => setSelectedOrder(row), variant: 'outline' },
              ]}
            />
          )}
        </Card.Content>
      </Card>

      {/* Create Order Modal */}
      <Modal
        isOpen={showCreateModal}
        onClose={() => { setShowCreateModal(false); setCreateForm({ recommendation_id: '', supplier_id: '', quantity: '', notes: '', expected_delivery_date: '' }); }}
        title="Create Purchase Order"
        subtitle="Configure order details and select supplier"
        size="lg"
        footer={
          <>
            <Button variant="secondary" onClick={() => { setShowCreateModal(false); setCreateForm({ recommendation_id: '', supplier_id: '', quantity: '', notes: '', expected_delivery_date: '' }); }}>Cancel</Button>
            <Button variant="primary" onClick={handleCreateOrder} disabled={!createForm.supplier_id || !createForm.quantity}>Create Order</Button>
          </>
        }
      >
        <div className="space-y-4">
          {createForm.recommendation_id && (
            <div className="p-4 bg-info-50 dark:bg-info-900/20 border border-info-200 dark:border-info-800 rounded-lg">
              <p className="text-sm font-medium text-info-900 dark:text-info-100">Based on Recommendation</p>
              <p className="text-sm text-info-700 dark:text-info-300">
                {recommendations.find(r => r.id === createForm.recommendation_id)?.medicine_name} for {recommendations.find(r => r.id === createForm.recommendation_id)?.hospital_name}
              </p>
            </div>
          )}
          <Select
            label="Supplier"
            name="supplier_id"
            value={createForm.supplier_id}
            onChange={(e) => setCreateForm(prev => ({ ...prev, supplier_id: e.target.value }))}
            options={suppliers.map(s => ({ value: s.id, label: `${s.name} (${(s.rating || 0).toFixed(1)}★, ${((s.on_time_delivery_rate || 0) * 100).toFixed(0)}% on-time)` }))}
            placeholder="Select supplier"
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
            <Input
              label="Expected Delivery Date"
              type="date"
              name="expected_delivery_date"
              value={createForm.expected_delivery_date}
              onChange={(e) => setCreateForm(prev => ({ ...prev, expected_delivery_date: e.target.value }))}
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
      </Modal>

      {/* Order Detail Modal */}
      {selectedOrder && (
        <Modal
          isOpen={true}
          onClose={() => setSelectedOrder(null)}
          title={activeTab === 'recommendations' ? 'Recommendation Details' : 'Order Details'}
          subtitle={`${selectedOrder.medicine_name} - ${selectedOrder.hospital_name}`}
          size="lg"
          footer={
            <>
              <Button variant="secondary" onClick={() => setSelectedOrder(null)}>Close</Button>
              {activeTab === 'recommendations' && selectedOrder.status === 'PENDING' && (
                <Button variant="primary" onClick={() => { setCreateForm(prev => ({ ...prev, recommendation_id: selectedOrder.id, quantity: selectedOrder.recommended_qty })); setShowCreateModal(true); setSelectedOrder(null); }}>Create Order</Button>
              )}
              {activeTab === 'orders' && selectedOrder.status === 'PENDING_APPROVAL' && (
                <>
                  <Button variant="danger" onClick={() => cancelOrder(selectedOrder.id)}>Cancel</Button>
                  <Button variant="success" onClick={() => approveOrder(selectedOrder.id)}>Approve</Button>
                </>
              )}
              {activeTab === 'orders' && (selectedOrder.status === 'APPROVED' || selectedOrder.status === 'ORDERED') && (
                <>
                  <Button variant="danger" onClick={() => cancelOrder(selectedOrder.id)}>Cancel</Button>
                  <Button variant="primary" onClick={() => receiveOrder(selectedOrder.id)}>Mark Received</Button>
                </>
              )}
              {activeTab === 'orders' && selectedOrder.status === 'SHIPPED' && (
                <>
                  <Button variant="danger" onClick={() => cancelOrder(selectedOrder.id)}>Cancel</Button>
                  <Button variant="primary" onClick={() => receiveOrder(selectedOrder.id)}>Mark Received</Button>
                </>
              )}
            </>
          }
        >
          <div className="space-y-6">
            <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
              <Card className="p-4">
                <p className="text-sm text-neutral-500 dark:text-neutral-400">Medicine</p>
                <p className="font-semibold text-neutral-900 dark:text-white">{selectedOrder.medicine_name}</p>
              </Card>
              <Card className="p-4">
                <p className="text-sm text-neutral-500 dark:text-neutral-400">Quantity</p>
                <p className="font-semibold text-neutral-900 dark:text-white">{selectedOrder.quantity?.toLocaleString() || selectedOrder.recommended_qty?.toLocaleString()} units</p>
              </Card>
              <Card className="p-4">
                <p className="text-sm text-neutral-500 dark:text-neutral-400">Status</p>
                <p className="font-semibold text-neutral-900 dark:text-white">
                  <Badge variant={
                    activeTab === 'recommendations' ? (
                      selectedOrder.status === 'PENDING' ? 'warning' :
                      selectedOrder.status === 'ORDERED' ? 'info' : 'success'
                    ) : (
                      selectedOrder.status === 'DRAFT' ? 'neutral' :
                      selectedOrder.status === 'PENDING_APPROVAL' ? 'warning' :
                      selectedOrder.status === 'APPROVED' ? 'info' :
                      selectedOrder.status === 'ORDERED' ? 'primary' :
                      selectedOrder.status === 'SHIPPED' ? 'info' :
                      selectedOrder.status === 'RECEIVED' ? 'success' :
                      selectedOrder.status === 'COMPLETED' ? 'low' : 'danger'
                    )
                  } size="sm">
                    {selectedOrder.status}
                  </Badge>
                </p>
              </Card>
              <Card className="p-4">
                <p className="text-sm text-neutral-500 dark:text-neutral-400">Est. Cost</p>
                <p className="font-semibold text-neutral-900 dark:text-white">${(selectedOrder.estimated_cost || selectedOrder.total_cost || 0).toFixed(2)}</p>
              </Card>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <Card className="p-4">
                <h4 className="font-medium text-neutral-900 dark:text-white mb-3">Hospital</h4>
                <p className="text-neutral-700 dark:text-neutral-300">{selectedOrder.hospital_name}</p>
                {selectedOrder.current_stock !== undefined && (
                  <p className="text-sm text-neutral-500 dark:text-neutral-400 mt-1">
                    Current Stock: {selectedOrder.current_stock?.toLocaleString()}
                  </p>
                )}
                {selectedOrder.safety_stock !== undefined && (
                  <p className="text-sm text-neutral-500 dark:text-neutral-400">
                    Safety Stock: {selectedOrder.safety_stock?.toLocaleString()}
                  </p>
                )}
              </Card>
              <Card className="p-4">
                <h4 className="font-medium text-neutral-900 dark:text-white mb-3">Supplier</h4>
                <p className="text-neutral-700 dark:text-neutral-300">{selectedOrder.supplier_name || 'Not assigned'}</p>
                {selectedOrder.expected_delivery_date && (
                  <p className="text-sm text-neutral-500 dark:text-neutral-400 mt-1">
                    Expected Delivery: {new Date(selectedOrder.expected_delivery_date).toLocaleDateString()}
                  </p>
                )}
              </Card>
            </div>

            {selectedOrder.notes && (
              <Card className="p-4">
                <h4 className="font-medium text-neutral-900 dark:text-white mb-2">Notes</h4>
                <p className="text-sm text-neutral-700 dark:text-neutral-300">{selectedOrder.notes}</p>
              </Card>
            )}

            {selectedOrder.timeline && selectedOrder.timeline.length > 0 && (
              <Card className="p-4">
                <h4 className="font-medium text-neutral-900 dark:text-white mb-3">Timeline</h4>
                <div className="space-y-3">
                  {selectedOrder.timeline.map((event, i) => (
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