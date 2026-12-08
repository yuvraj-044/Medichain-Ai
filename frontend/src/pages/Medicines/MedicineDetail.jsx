import { useState, useEffect } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import {
  Pill,
  ArrowLeft,
  Edit,
  Tag,
  FlaskConical,
  Shield,
  Snowflake,
  DollarSign,
  Package,
  AlertTriangle,
  Clock,
  TrendingUp,
  Building2,
  RefreshCw,
  Trash2,
  Settings,
  Eye,
} from 'lucide-react'
import { clsx } from 'clsx'
import { medicineService, inventoryService } from '../../services'
import { Card, Button, Badge, Modal, ConfirmDialog, StatCard, StatGrid, EmptyState, TableSkeleton, DataTable } from '../../components/common'
import { formatNumber } from '../../utils/helpers'

const TABS = [
  { id: 'overview', label: 'Overview', icon: Pill },
  { id: 'inventory', label: 'Network Inventory', icon: Package },
  { id: 'batches', label: 'Batches', icon: Package },
  { id: 'consumption', label: 'Consumption', icon: TrendingUp },
  { id: 'forecasting', label: 'Forecasting', icon: TrendingUp },
  { id: 'transfers', label: 'Transfers', icon: Building2 },
]

export default function MedicineDetail() {
  const { id } = useParams()
  const navigate = useNavigate()
  const [medicine, setMedicine] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [activeTab, setActiveTab] = useState('overview')
  const [inventory, setInventory] = useState([])
  const [inventoryLoading, setInventoryLoading] = useState(false)
  const [batches, setBatches] = useState([])
  const [batchesLoading, setBatchesLoading] = useState(false)
  const [consumption, setConsumption] = useState([])
  const [consumptionLoading, setConsumptionLoading] = useState(false)
  const [forecasts, setForecasts] = useState([])
  const [forecastsLoading, setForecastsLoading] = useState(false)
  const [transfers, setTransfers] = useState([])
  const [transfersLoading, setTransfersLoading] = useState(false)
  const [deleteConfirm, setDeleteConfirm] = useState(false)

  useEffect(() => {
    const fetchMedicine = async () => {
      setLoading(true)
      setError(null)
      try {
        const data = await medicineService.get(id)
        setMedicine(data)
      } catch (err) {
        setError(err.response?.data?.detail || 'Failed to fetch medicine')
      } finally {
        setLoading(false)
      }
    }
    fetchMedicine()
  }, [id])

  useEffect(() => {
    if (activeTab === 'inventory' && medicine?.id) {
      const fetchInventory = async () => {
        setInventoryLoading(true)
        try {
          const data = await inventoryService.getNetworkInventory({ medicine_id: medicine.id })
          setInventory(data.data || data)
        } catch (err) {
          console.error('Failed to fetch network inventory:', err)
        } finally {
          setInventoryLoading(false)
        }
      }
      fetchInventory()
    }
  }, [activeTab, medicine?.id])

  useEffect(() => {
    if (activeTab === 'batches' && medicine?.id) {
      const fetchBatches = async () => {
        setBatchesLoading(true)
        try {
          const data = await inventoryService.getBatches({ medicine_id: medicine.id, page_size: 100 })
          setBatches(data.data || data)
        } catch (err) {
          console.error('Failed to fetch batches:', err)
        } finally {
          setBatchesLoading(false)
        }
      }
      fetchBatches()
    }
  }, [activeTab, medicine?.id])

  useEffect(() => {
    if (activeTab === 'consumption' && medicine?.id) {
      const fetchConsumption = async () => {
        setConsumptionLoading(true)
        try {
          const data = await inventoryService.getConsumption({ medicine_id: medicine.id, page_size: 50 })
          setConsumption(data.data || data)
        } catch (err) {
          console.error('Failed to fetch consumption:', err)
        } finally {
          setConsumptionLoading(false)
        }
      }
      fetchConsumption()
    }
  }, [activeTab, medicine?.id])

  useEffect(() => {
    if (activeTab === 'forecasting' && medicine?.id) {
      const fetchForecasts = async () => {
        setForecastsLoading(true)
        try {
          // This would use the forecasting service
          setForecasts([])
        } catch (err) {
          console.error('Failed to fetch forecasts:', err)
        } finally {
          setForecastsLoading(false)
        }
      }
      fetchForecasts()
    }
  }, [activeTab, medicine?.id])

  useEffect(() => {
    if (activeTab === 'transfers' && medicine?.id) {
      const fetchTransfers = async () => {
        setTransfersLoading(true)
        try {
          // This would use the transfers service
          setTransfers([])
        } catch (err) {
          console.error('Failed to fetch transfers:', err)
        } finally {
          setTransfersLoading(false)
        }
      }
      fetchTransfers()
    }
  }, [activeTab, medicine?.id])

  const handleBack = () => navigate('/medicines')

  const handleEdit = () => {
    navigate(`/medicines/${id}/edit`)
  }

  const handleDelete = async () => {
    try {
      await medicineService.delete(id)
      navigate('/medicines')
    } catch (err) {
      console.error('Failed to delete medicine:', err)
    } finally {
      setDeleteConfirm(false)
    }
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary-500" />
      </div>
    )
  }

  if (error || !medicine) {
    return (
      <div className="card p-12 text-center">
        <Pill className="w-12 h-12 text-danger-500 mx-auto mb-4" />
        <h2 className="text-xl font-semibold text-neutral-900 dark:text-white mb-2">Medicine Not Found</h2>
        <p className="text-neutral-500 dark:text-neutral-400 mb-6">{error || 'The medicine you\'re looking for does not exist.'}</p>
        <Button onClick={handleBack} leftIcon={<ArrowLeft className="w-4 h-4 mr-2" />}>
          Back to Medicines
        </Button>
      </div>
    )
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-start sm:justify-between gap-4">
        <div className="flex items-start gap-4">
          <button onClick={handleBack} className="p-2 rounded-lg text-neutral-500 hover:text-neutral-700 hover:bg-neutral-100 dark:hover:bg-neutral-800 flex-shrink-0 mt-1">
            <ArrowLeft className="w-5 h-5" />
          </button>
          <div>
            <div className="flex items-center gap-3 flex-wrap">
              <div className="w-14 h-14 rounded-xl bg-success-100 dark:bg-success-900/30 text-success-600 dark:text-success-400 flex items-center justify-center">
                <Pill className="w-7 h-7" />
              </div>
              <div>
                <h1 className="text-2xl font-bold text-neutral-900 dark:text-white">{medicine.name}</h1>
                {medicine.generic_name && medicine.generic_name !== medicine.name && (
                  <p className="text-neutral-500 dark:text-neutral-400">Generic: {medicine.generic_name}</p>
                )}
              </div>
              <div className="flex items-center gap-2">
                {medicine.is_controlled && <Badge variant="warning" size="lg" dot><Shield className="w-3 h-3 mr-1" />Controlled</Badge>}
                {medicine.requires_cold_chain && <Badge variant="info" size="lg" dot><Snowflake className="w-3 h-3 mr-1" />Cold Chain</Badge>}
              </div>
            </div>
            <div className="flex items-center gap-4 mt-2 text-sm text-neutral-500 dark:text-neutral-400">
              {medicine.category && (
                <span className="flex items-center gap-1">
                  <Tag className="w-4 h-4" />
                  {medicine.category}
                </span>
              )}
              {medicine.atc_code && (
                <span className="flex items-center gap-1">
                  <Settings className="w-4 h-4" />
                  ATC: <span className="font-mono">{medicine.atc_code}</span>
                </span>
              )}
              {medicine.unit && (
                <span className="flex items-center gap-1">
                  <Package className="w-4 h-4" />
                  Unit: {medicine.unit}
                </span>
              )}
            </div>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <Button variant="secondary" onClick={handleEdit} leftIcon={<Edit className="w-4 h-4 mr-1" />}>
            Edit
          </Button>
          <Button variant="outline" onClick={() => setDeleteConfirm(true)} leftIcon={<Trash2 className="w-4 h-4 mr-1" />}>
            Delete
          </Button>
        </div>
      </div>

      {/* Quick stats */}
      <StatGrid columns={4}>
        <StatCard
          title="Network Stock"
          value={formatNumber(medicine.total_network_stock || 0)}
          icon={Package}
          iconColor="primary"
        />
        <StatCard
          title="Network Value"
          value={`$${formatNumber(medicine.total_network_value || 0)}`}
          icon={DollarSign}
          iconColor="success"
        />
        <StatCard
          title="Low Stock Hospitals"
          value={medicine.low_stock_hospitals || 0}
          trend="up"
          change={medicine.low_stock_change || 0}
          icon={AlertTriangle}
          iconColor="danger"
        />
        <StatCard
          title="Expiring Batches"
          value={medicine.expiring_batches || 0}
          trend="up"
          change={medicine.expiring_change || 0}
          icon={Clock}
          iconColor="warning"
        />
      </StatGrid>

      {/* Tab navigation */}
      <Card>
        <div className="border-b border-neutral-200 dark:border-neutral-700">
          <nav className="flex gap-1 p-1" aria-label="Medicine tabs">
            {TABS.map(tab => (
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
              </button>
            ))}
          </nav>
        </div>

        {/* Tab panels */}
        <div className="p-5">
          {activeTab === 'overview' && (
            <div className="space-y-6">
              {/* Properties */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                <Card className="p-4">
                  <h3 className="font-semibold text-neutral-900 dark:text-white mb-4 flex items-center gap-2">
                    <Settings className="w-5 h-5 text-primary-500" />
                    Properties
                  </h3>
                  <dl className="space-y-3">
                    <div className="flex items-center gap-3">
                      <Tag className="w-5 h-5 text-neutral-400 flex-shrink-0" />
                      <dd className="text-neutral-700 dark:text-neutral-300">Category: {medicine.category || '—'}</dd>
                    </div>
                    <div className="flex items-center gap-3">
                      <Settings className="w-5 h-5 text-neutral-400 flex-shrink-0" />
                      <dd className="text-neutral-700 dark:text-neutral-300 font-mono">ATC: {medicine.atc_code || '—'}</dd>
                    </div>
                    <div className="flex items-center gap-3">
                      <Package className="w-5 h-5 text-neutral-400 flex-shrink-0" />
                      <dd className="text-neutral-700 dark:text-neutral-300">Unit: {medicine.unit || '—'}</dd>
                    </div>
                    <div className="flex items-center gap-3">
                      <Shield className="w-5 h-5 text-neutral-400 flex-shrink-0" />
                      <dd className="text-neutral-700 dark:text-neutral-300">Controlled: {medicine.is_controlled ? 'Yes' : 'No'}</dd>
                    </div>
                    <div className="flex items-center gap-3">
                      <Snowflake className="w-5 h-5 text-neutral-400 flex-shrink-0" />
                      <dd className="text-neutral-700 dark:text-neutral-300">Cold Chain: {medicine.requires_cold_chain ? 'Yes' : 'No'}</dd>
                    </div>
                    {medicine.storage_temp_min !== null && medicine.storage_temp_max !== null && (
                      <div className="flex items-center gap-3">
                        <Snowflake className="w-5 h-5 text-neutral-400 flex-shrink-0" />
                        <dd className="text-neutral-700 dark:text-neutral-300">Storage: {medicine.storage_temp_min}°C to {medicine.storage_temp_max}°C</dd>
                      </div>
                    )}
                    {medicine.shelf_life_days && (
                      <div className="flex items-center gap-3">
                        <Clock className="w-5 h-5 text-neutral-400 flex-shrink-0" />
                        <dd className="text-neutral-700 dark:text-neutral-300">Shelf Life: {medicine.shelf_life_days} days</dd>
                      </div>
                    )}
                  </dl>
                </Card>

                <Card className="p-4">
                  <h3 className="font-semibold text-neutral-900 dark:text-white mb-4 flex items-center gap-2">
                    <DollarSign className="w-5 h-5 text-primary-500" />
                    Cost & Standards
                  </h3>
                  <dl className="space-y-3">
                    {medicine.standard_cost && (
                      <div className="flex items-center gap-3">
                        <DollarSign className="w-5 h-5 text-neutral-400 flex-shrink-0" />
                        <dd className="text-neutral-700 dark:text-neutral-300">Standard Cost: ${medicine.standard_cost.toFixed(2)}</dd>
                      </div>
                    )}
                    {medicine.form && (
                      <div className="flex items-center gap-3">
                        <FlaskConical className="w-5 h-5 text-neutral-400 flex-shrink-0" />
                        <dd className="text-neutral-700 dark:text-neutral-300">Form: {medicine.form}</dd>
                      </div>
                    )}
                    {medicine.strength && (
                      <div className="flex items-center gap-3">
                        <FlaskConical className="w-5 h-5 text-neutral-400 flex-shrink-0" />
                        <dd className="text-neutral-700 dark:text-neutral-300">Strength: {medicine.strength}</dd>
                      </div>
                    )}
                    {medicine.manufacturer && (
                      <div className="flex items-center gap-3">
                        <Building2 className="w-5 h-5 text-neutral-400 flex-shrink-0" />
                        <dd className="text-neutral-700 dark:text-neutral-300">Manufacturer: {medicine.manufacturer}</dd>
                      </div>
                    )}
                  </dl>
                </Card>
              </div>

              {/* Description */}
              {medicine.description && (
                <Card className="p-4">
                  <h3 className="font-semibold text-neutral-900 dark:text-white mb-4">Description</h3>
                  <p className="text-neutral-700 dark:text-neutral-300 whitespace-pre-wrap">{medicine.description}</p>
                </Card>
              )}

              {/* Quick Actions */}
              <Card className="p-4">
                <h3 className="font-semibold text-neutral-900 dark:text-white mb-4">Quick Actions</h3>
                <div className="flex flex-wrap gap-3">
                  <Button variant="outline" leftIcon={<Package className="w-4 h-4" />} onClick={() => navigate(`/inventory?medicine_id=${medicine.id}`)}>
                    View All Batches
                  </Button>
                  <Button variant="outline" leftIcon={<Building2 className="w-4 h-4" />} onClick={() => navigate(`/inventory?medicine_id=${medicine.id}`)}>
                    Network Inventory
                  </Button>
                  <Button variant="outline" leftIcon={<TrendingUp className="w-4 h-4" />} onClick={() => navigate(`/forecasting?medicine_id=${medicine.id}`)}>
                    View Forecasts
                  </Button>
                  <Button variant="outline" leftIcon={<AlertTriangle className="w-4 h-4" />} onClick={() => navigate(`/expiry?medicine_id=${medicine.id}`)}>
                    Expiry Analysis
                  </Button>
                </div>
              </Card>
            </div>
          )}

          {activeTab === 'inventory' && (
            <div>
              {inventoryLoading ? (
                <TableSkeleton columns={7} rows={5} />
              ) : inventory.length === 0 ? (
                <EmptyState iconType="medicine" title="No network inventory" description="This medicine has no inventory across the network." size="lg" />
              ) : (
                <DataTable
                  columns={[
                    { key: 'hospital_name', header: 'Hospital', sortable: true },
                    { key: 'quantity', header: 'Quantity', sortable: true, align: 'right', render: (v) => formatNumber(v) },
                    { key: 'available_quantity', header: 'Available', sortable: true, align: 'right', render: (v) => formatNumber(v) },
                    { key: 'reserved_quantity', header: 'Reserved', sortable: true, align: 'right', render: (v) => formatNumber(v) },
                    { key: 'safety_stock', header: 'Safety Stock', sortable: true, align: 'right', render: (v) => formatNumber(v) },
                    { key: 'status', header: 'Status', sortable: false, render: (_, row) => {
                      if (row.quantity <= (row.safety_stock || 0)) return <Badge variant="high" dot>Low Stock</Badge>
                      return <Badge variant="low" dot>OK</Badge>
                    }},
                    { key: 'total_value', header: 'Total Value', sortable: true, align: 'right', render: (_, row) => `$${formatNumber((row.quantity || 0) * (row.unit_cost || 0))}` },
                  ]}
                  data={inventory}
                  keyField="id"
                  striped={true}
                  hoverable={true}
                  onRowClick={(row) => navigate(`/hospitals/${row.hospital_id}`)}
                />
              )}
            </div>
          )}

          {activeTab === 'batches' && (
            <div>
              {batchesLoading ? (
                <TableSkeleton columns={7} rows={5} />
              ) : batches.length === 0 ? (
                <EmptyState iconType="medicine" title="No batches" description="No batches found for this medicine." size="lg" />
              ) : (
                <DataTable
                  columns={[
                    { key: 'batch_number', header: 'Batch Number', sortable: true },
                    { key: 'hospital_name', header: 'Hospital', sortable: true },
                    { key: 'quantity', header: 'Quantity', sortable: true, align: 'right', render: (v) => formatNumber(v) },
                    { key: 'expiry_date', header: 'Expiry Date', sortable: true, render: (v) => new Date(v).toLocaleDateString() },
                    { key: 'status', header: 'Status', sortable: false, render: (_, row) => {
                      const today = new Date()
                      today.setHours(0, 0, 0, 0)
                      const expiry = new Date(row.expiry_date)
                      const daysUntilExpiry = Math.ceil((expiry - today) / (1000 * 60 * 60 * 24))

                      if (daysUntilExpiry < 0) return <Badge variant="danger" dot>Expired</Badge>
                      if (daysUntilExpiry <= 30) return <Badge variant="warning" dot>Expires in {daysUntilExpiry}d</Badge>
                      if (row.quantity <= (row.safety_stock || 0)) return <Badge variant="high" dot>Low Stock</Badge>
                      return <Badge variant="low" dot>OK</Badge>
                    }},
                    { key: 'unit_cost', header: 'Unit Cost', sortable: true, align: 'right', render: (v) => v ? `$${v.toFixed(2)}` : '—' },
                  ]}
                  data={batches}
                  keyField="id"
                  striped={true}
                  hoverable={true}
                  onRowClick={(row) => navigate(`/inventory/${row.id}`)}
                />
              )}
            </div>
          )}

          {activeTab === 'consumption' && (
            <div>
              {consumptionLoading ? (
                <TableSkeleton columns={5} rows={5} />
              ) : consumption.length === 0 ? (
                <EmptyState iconType="medicine" title="No consumption data" description="No consumption records for this medicine." size="lg" />
              ) : (
                <DataTable
                  columns={[
                    { key: 'date', header: 'Date', sortable: true, render: (v) => new Date(v).toLocaleDateString() },
                    { key: 'hospital_name', header: 'Hospital', sortable: true },
                    { key: 'quantity', header: 'Quantity', sortable: true, align: 'right', render: (v) => formatNumber(v) },
                    { key: 'department_name', header: 'Department', sortable: true },
                    { key: 'unit', header: 'Unit', sortable: true },
                  ]}
                  data={consumption}
                  keyField="id"
                  striped={true}
                  hoverable={true}
                  onRowClick={(row) => navigate(`/hospitals/${row.hospital_id}`)}
                />
              )}
            </div>
          )}

          {activeTab === 'forecasting' && (
            <div>
              {forecastsLoading ? (
                <TableSkeleton columns={5} rows={5} />
              ) : forecasts.length === 0 ? (
                <EmptyState iconType="forecast" title="No forecasts" description="No forecasting data available for this medicine." size="lg" />
              ) : (
                <DataTable
                  columns={[
                    { key: 'hospital_name', header: 'Hospital', sortable: true },
                    { key: 'predicted_consumption', header: 'Predicted Consumption', sortable: true, align: 'right', render: (v) => formatNumber(v) },
                    { key: 'confidence_level', header: 'Confidence', sortable: true, render: (v) => `${Math.round(v * 100)}%` },
                    { key: 'risk_level', header: 'Risk Level', sortable: true, render: (v) => <Badge variant={v?.toLowerCase()} dot>{v}</Badge> },
                    { key: 'created_at', header: 'Generated', sortable: true, render: (v) => new Date(v).toLocaleDateString() },
                  ]}
                  data={forecasts}
                  keyField="id"
                  striped={true}
                  hoverable={true}
                />
              )}
            </div>
          )}

          {activeTab === 'transfers' && (
            <div>
              {transfersLoading ? (
                <TableSkeleton columns={6} rows={5} />
              ) : transfers.length === 0 ? (
                <EmptyState iconType="network" title="No transfers" description="No transfers involving this medicine." size="lg" />
              ) : (
                <DataTable
                  columns={[
                    { key: 'id', header: 'Transfer ID', sortable: true, render: (v) => `#${v.toString().slice(-6)}` },
                    { key: 'direction', header: 'Direction', sortable: true, render: (v) => (
                      <Badge variant={v === 'in' ? 'success' : 'info'}>{v === 'in' ? 'Incoming' : 'Outgoing'}</Badge>
                    )},
                    { key: 'donor_hospital_name', header: 'From', sortable: true },
                    { key: 'recipient_hospital_name', header: 'To', sortable: true },
                    { key: 'quantity', header: 'Quantity', sortable: true, align: 'right', render: (v) => formatNumber(v) },
                    { key: 'status', header: 'Status', sortable: true, render: (v) => <Badge variant={v === 'COMPLETED' ? 'success' : v === 'IN_TRANSIT' ? 'info' : 'warning'}>{v}</Badge> },
                    { key: 'created_at', header: 'Date', sortable: true, render: (v) => new Date(v).toLocaleDateString() },
                  ]}
                  data={transfers}
                  keyField="id"
                  striped={true}
                  hoverable={true}
                />
              )}
            </div>
          )}
        </div>
      </Card>

      {/* Delete Confirm Dialog */}
      <ConfirmDialog
        isOpen={deleteConfirm}
        onClose={() => setDeleteConfirm(false)}
        onConfirm={handleDelete}
        loading={false}
        title="Delete Medicine"
        message={`Are you sure you want to delete "${medicine.name}"? This action cannot be undone and will also remove all associated inventory data.`}
        confirmText="Delete"
        variant="danger"
      />
    </div>
  )
}