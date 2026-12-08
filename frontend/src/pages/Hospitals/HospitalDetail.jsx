import { useState, useEffect } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import {
  Building2,
  ArrowLeft,
  Edit,
  MapPin,
  Users,
  Phone,
  Mail,
  Clock,
  Package,
  AlertTriangle,
  Pill,
  TrendingUp,
  Truck,
  RefreshCw,
  Trash2,
  Settings,
  Shield,
  Activity,
} from 'lucide-react'
import { clsx } from 'clsx'
import { hospitalService, inventoryService, medicineService } from '../../services'
import { Card, Button, Badge, Modal, ConfirmDialog, StatCard, StatGrid, EmptyState, TableSkeleton, DataTable } from '../../components/common'
import { LineChart } from '../../components/charts'
import { formatNumber } from '../../utils/helpers'

const TABS = [
  { id: 'overview', label: 'Overview', icon: Building2 },
  { id: 'inventory', label: 'Inventory', icon: Package },
  { id: 'consumption', label: 'Consumption', icon: Pill },
  { id: 'forecasting', label: 'Forecasting', icon: TrendingUp },
  { id: 'transfers', label: 'Transfers', icon: Truck },
  { id: 'activity', label: 'Activity', icon: Activity },
]

export default function HospitalDetail() {
  const { id } = useParams()
  const navigate = useNavigate()
  const [hospital, setHospital] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [activeTab, setActiveTab] = useState('overview')
  const [inventory, setInventory] = useState([])
  const [inventoryLoading, setInventoryLoading] = useState(false)
  const [consumption, setConsumption] = useState([])
  const [consumptionLoading, setConsumptionLoading] = useState(false)
  const [forecasts, setForecasts] = useState([])
  const [forecastsLoading, setForecastsLoading] = useState(false)
  const [transfers, setTransfers] = useState([])
  const [transfersLoading, setTransfersLoading] = useState(false)
  const [deleteConfirm, setDeleteConfirm] = useState(false)

  useEffect(() => {
    const fetchHospital = async () => {
      setLoading(true)
      setError(null)
      try {
        const data = await hospitalService.get(id)
        setHospital(data)
      } catch (err) {
        setError(err.response?.data?.detail || 'Failed to fetch hospital')
      } finally {
        setLoading(false)
      }
    }
    fetchHospital()
  }, [id])

  useEffect(() => {
    if (activeTab === 'inventory' && hospital?.id) {
      const fetchInventory = async () => {
        setInventoryLoading(true)
        try {
          const data = await inventoryService.getHospitalInventory(hospital.id)
          setInventory(data.data || data)
        } catch (err) {
          console.error('Failed to fetch inventory:', err)
        } finally {
          setInventoryLoading(false)
        }
      }
      fetchInventory()
    }
  }, [activeTab, hospital?.id])

  useEffect(() => {
    if (activeTab === 'consumption' && hospital?.id) {
      const fetchConsumption = async () => {
        setConsumptionLoading(true)
        try {
          const data = await inventoryService.getConsumption({ hospital_id: hospital.id, page_size: 50 })
          setConsumption(data.data || data)
        } catch (err) {
          console.error('Failed to fetch consumption:', err)
        } finally {
          setConsumptionLoading(false)
        }
      }
      fetchConsumption()
    }
  }, [activeTab, hospital?.id])

  useEffect(() => {
    if (activeTab === 'forecasting' && hospital?.id) {
      const fetchForecasts = async () => {
        setForecastsLoading(true)
        try {
          // This would use the forecasting hook/service
          setForecasts([])
        } catch (err) {
          console.error('Failed to fetch forecasts:', err)
        } finally {
          setForecastsLoading(false)
        }
      }
      fetchForecasts()
    }
  }, [activeTab, hospital?.id])

  useEffect(() => {
    if (activeTab === 'transfers' && hospital?.id) {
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
  }, [activeTab, hospital?.id])

  const handleBack = () => navigate('/hospitals')

  const handleEdit = () => {
    navigate(`/hospitals/${id}/edit`)
  }

  const handleDelete = async () => {
    try {
      await hospitalService.delete(id)
      navigate('/hospitals')
    } catch (err) {
      console.error('Failed to delete hospital:', err)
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

  if (error || !hospital) {
    return (
      <div className="card p-12 text-center">
        <Building2 className="w-12 h-12 text-danger-500 mx-auto mb-4" />
        <h2 className="text-xl font-semibold text-neutral-900 dark:text-white mb-2">Hospital Not Found</h2>
        <p className="text-neutral-500 dark:text-neutral-400 mb-6">{error || 'The hospital you\'re looking for does not exist.'}</p>
        <Button onClick={handleBack} leftIcon={<ArrowLeft className="w-4 h-4 mr-2" />}>
          Back to Hospitals
        </Button>
      </div>
    )
  }

  const getStatusBadge = () => {
    return hospital.is_active ? (
      <Badge variant="success" size="lg" dot>Active</Badge>
    ) : (
      <Badge variant="neutral" size="lg" dot>Inactive</Badge>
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
              <div className="w-14 h-14 rounded-xl bg-primary-100 dark:bg-primary-900/30 text-primary-600 dark:text-primary-400 flex items-center justify-center">
                <Building2 className="w-7 h-7" />
              </div>
              <div>
                <h1 className="text-2xl font-bold text-neutral-900 dark:text-white">{hospital.name}</h1>
                <p className="text-neutral-500 dark:text-neutral-400">{hospital.city}, {hospital.state} • {hospital.region}</p>
              </div>
              {getStatusBadge()}
            </div>
            <div className="flex items-center gap-4 mt-2 text-sm text-neutral-500 dark:text-neutral-400">
              {hospital.hospital_type && (
                <span className="flex items-center gap-1">
                  <Shield className="w-4 h-4" />
                  {hospital.hospital_type}
                </span>
              )}
              {hospital.bed_capacity && (
                <span className="flex items-center gap-1">
                  <Users className="w-4 h-4" />
                  {hospital.bed_capacity.toLocaleString()} beds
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
          title="Bed Capacity"
          value={hospital.bed_capacity?.toLocaleString() || '—'}
          icon={Users}
          iconColor="primary"
        />
        <StatCard
          title="Total Batches"
          value={(hospital.total_batches || 0).toLocaleString()}
          icon={Package}
          iconColor="success"
        />
        <StatCard
          title="Low Stock Alerts"
          value={(hospital.low_stock_count || 0).toLocaleString()}
          trend="up"
          change={hospital.low_stock_change || 0}
          icon={AlertTriangle}
          iconColor="danger"
        />
        <StatCard
          title="Expiring Soon"
          value={(hospital.expiring_30_days || 0).toLocaleString()}
          trend="up"
          change={hospital.expiring_change || 0}
          icon={Clock}
          iconColor="warning"
        />
      </StatGrid>

      {/* Tab navigation */}
      <Card>
        <div className="border-b border-neutral-200 dark:border-neutral-700">
          <nav className="flex gap-1 p-1" aria-label="Hospital tabs">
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
              {/* Contact & Location */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                <Card className="p-4">
                  <h3 className="font-semibold text-neutral-900 dark:text-white mb-4 flex items-center gap-2">
                    <MapPin className="w-5 h-5 text-primary-500" />
                    Location
                  </h3>
                  <dl className="space-y-3">
                    <div className="flex items-center gap-3">
                      <MapPin className="w-5 h-5 text-neutral-400 flex-shrink-0" />
                      <dd className="text-neutral-700 dark:text-neutral-300">
                        {hospital.address || '—'}, {hospital.city}, {hospital.state} {hospital.postal_code || ''}
                      </dd>
                    </div>
                    {hospital.latitude && hospital.longitude && (
                      <div className="flex items-center gap-3">
                        <MapPin className="w-5 h-5 text-neutral-400 flex-shrink-0" />
                        <dd className="text-neutral-700 dark:text-neutral-300 font-mono text-sm">
                          {hospital.latitude.toFixed(4)}, {hospital.longitude.toFixed(4)}
                        </dd>
                      </div>
                    )}
                    {hospital.region && (
                      <div className="flex items-center gap-3">
                        <Building2 className="w-5 h-5 text-neutral-400 flex-shrink-0" />
                        <dd className="text-neutral-700 dark:text-neutral-300">{hospital.region}</dd>
                      </div>
                    )}
                  </dl>
                </Card>

                <Card className="p-4">
                  <h3 className="font-semibold text-neutral-900 dark:text-white mb-4 flex items-center gap-2">
                    <Phone className="w-5 h-5 text-primary-500" />
                    Contact
                  </h3>
                  <dl className="space-y-3">
                    {hospital.contact_email && (
                      <div className="flex items-center gap-3">
                        <Mail className="w-5 h-5 text-neutral-400 flex-shrink-0" />
                        <dd className="text-neutral-700 dark:text-neutral-300">{hospital.contact_email}</dd>
                      </div>
                    )}
                    {hospital.contact_phone && (
                      <div className="flex items-center gap-3">
                        <Phone className="w-5 h-5 text-neutral-400 flex-shrink-0" />
                        <dd className="text-neutral-700 dark:text-neutral-300">{hospital.contact_phone}</dd>
                      </div>
                    )}
                    {hospital.website && (
                      <div className="flex items-center gap-3">
                        <Settings className="w-5 h-5 text-neutral-400 flex-shrink-0" />
                        <dd className="text-neutral-700 dark:text-neutral-300"><a href={hospital.website} target="_blank" rel="noopener noreferrer" className="text-primary-600 hover:underline">{hospital.website}</a></dd>
                      </div>
                    )}
                  </dl>
                </Card>
              </div>

              {/* Inventory Summary */}
              <Card className="p-4">
                <h3 className="font-semibold text-neutral-900 dark:text-white mb-4 flex items-center gap-2">
                  <Package className="w-5 h-5 text-primary-500" />
                  Inventory Summary
                </h3>
                <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                  <div>
                    <p className="text-2xl font-bold text-neutral-900 dark:text-white">{formatNumber(hospital.total_quantity || 0)}</p>
                    <p className="text-sm text-neutral-500 dark:text-neutral-400">Total Units</p>
                  </div>
                  <div>
                    <p className="text-2xl font-bold text-neutral-900 dark:text-white">{formatNumber(hospital.total_value || 0)}</p>
                    <p className="text-sm text-neutral-500 dark:text-neutral-400">Total Value</p>
                  </div>
                  <div>
                    <p className="text-2xl font-bold text-danger-600 dark:text-danger-400">{formatNumber(hospital.critical_shortages || 0)}</p>
                    <p className="text-sm text-neutral-500 dark:text-neutral-400">Critical Shortages</p>
                  </div>
                  <div>
                    <p className="text-2xl font-bold text-warning-600 dark:text-warning-400">{formatNumber(hospital.expiring_30_days || 0)}</p>
                    <p className="text-sm text-neutral-500 dark:text-neutral-400">Expiring (30 days)</p>
                  </div>
                </div>
              </Card>

              {/* Quick Actions */}
              <Card className="p-4">
                <h3 className="font-semibold text-neutral-900 dark:text-white mb-4">Quick Actions</h3>
                <div className="flex flex-wrap gap-3">
                  <Button variant="outline" leftIcon={<Package className="w-4 h-4" />} onClick={() => navigate(`/inventory?hospital_id=${hospital.id}`)}>
                    View Inventory
                  </Button>
                  <Button variant="outline" leftIcon={<Truck className="w-4 h-4" />} onClick={() => navigate(`/transfers?hospital_id=${hospital.id}`)}>
                    View Transfers
                  </Button>
                  <Button variant="outline" leftIcon={<Pill className="w-4 h-4" />} onClick={() => navigate(`/forecasting?hospital_id=${hospital.id}`)}>
                    View Forecasts
                  </Button>
                  <Button variant="outline" leftIcon={<Activity className="w-4 h-4" />} onClick={() => navigate(`/simulator?hospital_id=${hospital.id}`)}>
                    Run Simulation
                  </Button>
                </div>
              </Card>
            </div>
          )}

          {activeTab === 'inventory' && (
            <div>
              {inventoryLoading ? (
                <TableSkeleton columns={6} rows={5} />
              ) : inventory.length === 0 ? (
                <EmptyState iconType="medicine" title="No inventory batches" description="This hospital has no inventory batches recorded." size="lg" />
              ) : (
                <DataTable
                  columns={[
                    { key: 'batch_number', header: 'Batch Number', sortable: true },
                    { key: 'medicine_name', header: 'Medicine', sortable: true },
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
                  data={inventory}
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
                <TableSkeleton columns={6} rows={5} />
              ) : consumption.length === 0 ? (
                <EmptyState iconType="medicine" title="No consumption records" description="No consumption data recorded for this hospital." size="lg" />
              ) : (
                <DataTable
                  columns={[
                    { key: 'date', header: 'Date', sortable: true, render: (v) => new Date(v).toLocaleDateString() },
                    { key: 'medicine_name', header: 'Medicine', sortable: true },
                    { key: 'quantity', header: 'Quantity', sortable: true, align: 'right', render: (v) => formatNumber(v) },
                    { key: 'department_name', header: 'Department', sortable: true },
                    { key: 'unit', header: 'Unit', sortable: true },
                  ]}
                  data={consumption}
                  keyField="id"
                  striped={true}
                  hoverable={true}
                />
              )}
            </div>
          )}

          {activeTab === 'forecasting' && (
            <div>
              {forecastsLoading ? (
                <TableSkeleton columns={5} rows={5} />
              ) : forecasts.length === 0 ? (
                <EmptyState iconType="forecast" title="No forecasts" description="No forecasting data available for this hospital." size="lg" />
              ) : (
                <DataTable
                  columns={[
                    { key: 'medicine_name', header: 'Medicine', sortable: true },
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
                <EmptyState iconType="network" title="No transfers" description="No transfers involving this hospital." size="lg" />
              ) : (
                <DataTable
                  columns={[
                    { key: 'id', header: 'Transfer ID', sortable: true, render: (v) => `#${v.toString().slice(-6)}` },
                    { key: 'medicine_name', header: 'Medicine', sortable: true },
                    { key: 'direction', header: 'Direction', sortable: true, render: (v) => (
                      <Badge variant={v === 'in' ? 'success' : 'info'}>{v === 'in' ? 'Incoming' : 'Outgoing'}</Badge>
                    )},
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

          {activeTab === 'activity' && (
            <EmptyState iconType="data" title="Activity Log" description="Activity history will be displayed here." size="lg" />
          )}
        </div>
      </Card>

      {/* Delete Confirm Dialog */}
      <ConfirmDialog
        isOpen={deleteConfirm}
        onClose={() => setDeleteConfirm(false)}
        onConfirm={handleDelete}
        loading={false}
        title="Delete Hospital"
        message={`Are you sure you want to delete "${hospital.name}"? This action cannot be undone and will also remove all associated inventory data.`}
        confirmText="Delete"
        variant="danger"
      />
    </div>
  )
}