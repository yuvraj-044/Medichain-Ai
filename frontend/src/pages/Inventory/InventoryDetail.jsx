import { useState, useEffect } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import {
  Package,
  ArrowLeft,
  Edit,
  Clock,
  AlertTriangle,
  Pill,
  Building2,
  DollarSign,
  Truck,
  RefreshCw,
  Trash2,
} from 'lucide-react'
import { clsx } from 'clsx'
import { inventoryService } from '../../services'
import { Card, Button, Badge, Modal, ConfirmDialog } from '../../components/common'
import { formatNumber } from '../../utils/helpers'

const TABS = [
  { id: 'overview', label: 'Overview', icon: Package },
  { id: 'movements', label: 'Movements', icon: Truck },
  { id: 'consumption', label: 'Consumption', icon: Pill },
]

export default function InventoryDetail() {
  const { id } = useParams()
  const navigate = useNavigate()
  const [batch, setBatch] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [activeTab, setActiveTab] = useState('overview')
  const [movements, setMovements] = useState([])
  const [movementsLoading, setMovementsLoading] = useState(false)
  const [deleteConfirm, setDeleteConfirm] = useState(false)

  useEffect(() => {
    const fetchBatch = async () => {
      setLoading(true)
      setError(null)
      try {
        const data = await inventoryService.getBatch(id)
        setBatch(data)
      } catch (err) {
        setError(err.response?.data?.detail || 'Failed to fetch batch')
      } finally {
        setLoading(false)
      }
    }
    fetchBatch()
  }, [id])

  useEffect(() => {
    if (batch?.id) {
      const fetchMovements = async () => {
        setMovementsLoading(true)
        try {
          const data = await inventoryService.getMovements({ batch_id: batch.id, page_size: 50 })
          setMovements(data.data || data)
        } catch (err) {
          console.error('Failed to fetch movements:', err)
        } finally {
          setMovementsLoading(false)
        }
      }
      fetchMovements()
    }
  }, [batch?.id])

  const handleBack = () => navigate('/inventory')

  const handleEdit = () => {
    navigate(`/inventory/${id}/edit`)
  }

  const handleDelete = async () => {
    try {
      await inventoryService.deleteBatch(id)
      navigate('/inventory')
    } catch (err) {
      console.error('Failed to delete batch:', err)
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

  if (error || !batch) {
    return (
      <div className="card p-12 text-center">
        <AlertTriangle className="w-12 h-12 text-danger-500 mx-auto mb-4" />
        <h2 className="text-xl font-semibold text-neutral-900 dark:text-white mb-2">Batch Not Found</h2>
        <p className="text-neutral-500 dark:text-neutral-400 mb-6">{error || 'The batch you\'re looking for does not exist.'}</p>
        <Button onClick={handleBack} leftIcon={<ArrowLeft className="w-4 h-4 mr-2" />}>
          Back to Inventory
        </Button>
      </div>
    )
  }

  const getStatusBadge = () => {
    const today = new Date()
    today.setHours(0, 0, 0, 0)
    const expiry = new Date(batch.expiry_date)
    const daysUntilExpiry = Math.ceil((expiry - today) / (1000 * 60 * 60 * 24))

    if (daysUntilExpiry < 0) {
      return <Badge variant="danger" size="lg" dot>Expired</Badge>
    } else if (daysUntilExpiry <= 7) {
      return <Badge variant="critical" size="lg" dot>Critical - {daysUntilExpiry} days</Badge>
    } else if (daysUntilExpiry <= 30) {
      return <Badge variant="warning" size="lg" dot>Warning - {daysUntilExpiry} days</Badge>
    } else if (batch.quantity <= (batch.safety_stock || 0)) {
      return <Badge variant="high" size="lg" dot>Low Stock</Badge>
    } else {
      return <Badge variant="low" size="lg" dot>In Stock</Badge>
    }
  }

  const getExpiryColor = () => {
    const today = new Date()
    today.setHours(0, 0, 0, 0)
    const expiry = new Date(batch.expiry_date)
    const daysUntilExpiry = Math.ceil((expiry - today) / (1000 * 60 * 60 * 24))

    if (daysUntilExpiry < 0) return 'text-danger-600 dark:text-danger-400'
    if (daysUntilExpiry <= 7) return 'text-danger-600 dark:text-danger-400'
    if (daysUntilExpiry <= 30) return 'text-warning-600 dark:text-warning-400'
    return 'text-success-600 dark:text-success-400'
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
              <h1 className="text-2xl font-bold text-neutral-900 dark:text-white">Batch {batch.batch_number}</h1>
              {getStatusBadge()}
            </div>
            <p className="text-neutral-500 dark:text-neutral-400 mt-1">
              {batch.medicine_name} at {batch.hospital_name}
            </p>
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
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <Card className="p-5">
          <div className="flex items-center gap-4">
            <div className="w-12 h-12 rounded-lg bg-primary-100 dark:bg-primary-900/30 text-primary-600 dark:text-primary-400 flex items-center justify-center">
              <Package className="w-6 h-6" />
            </div>
            <div>
              <p className="text-sm font-medium text-neutral-500 dark:text-neutral-400">Current Quantity</p>
              <p className="text-2xl font-bold text-neutral-900 dark:text-white">{formatNumber(batch.quantity || 0)}</p>
            </div>
          </div>
        </Card>
        <Card className="p-5">
          <div className="flex items-center gap-4">
            <div className="w-12 h-12 rounded-lg bg-success-100 dark:bg-success-900/30 text-success-600 dark:text-success-400 flex items-center justify-center">
              <DollarSign className="w-6 h-6" />
            </div>
            <div>
              <p className="text-sm font-medium text-neutral-500 dark:text-neutral-400">Unit Cost</p>
              <p className="text-2xl font-bold text-neutral-900 dark:text-white">${batch.unit_cost?.toFixed(2) || '0.00'}</p>
            </div>
          </div>
        </Card>
        <Card className="p-5">
          <div className="flex items-center gap-4">
            <div className="w-12 h-12 rounded-lg bg-warning-100 dark:bg-warning-900/30 text-warning-600 dark:text-warning-400 flex items-center justify-center">
              <Clock className="w-6 h-6" />
            </div>
            <div>
              <p className="text-sm font-medium text-neutral-500 dark:text-neutral-400">Expiry Date</p>
              <p className="text-2xl font-bold text-neutral-900 dark:text-white" style={{ color: getExpiryColor() }}>
                {new Date(batch.expiry_date).toLocaleDateString()}
              </p>
            </div>
          </div>
        </Card>
        <Card className="p-5">
          <div className="flex items-center gap-4">
            <div className="w-12 h-12 rounded-lg bg-info-100 dark:bg-info-900/30 text-info-600 dark:text-info-400 flex items-center justify-center">
              <Truck className="w-6 h-6" />
            </div>
            <div>
              <p className="text-sm font-medium text-neutral-500 dark:text-neutral-400">Total Value</p>
              <p className="text-2xl font-bold text-neutral-900 dark:text-white">${((batch.quantity || 0) * (batch.unit_cost || 0)).toFixed(2)}</p>
            </div>
          </div>
        </Card>
      </div>

      {/* Tab navigation */}
      <Card>
        <div className="border-b border-neutral-200 dark:border-neutral-700">
          <nav className="flex gap-1 p-1" aria-label="Batch tabs">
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
              {/* Basic Info */}
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                <div>
                  <h3 className="text-lg font-semibold text-neutral-900 dark:text-white mb-4 flex items-center gap-2">
                    <Pill className="w-5 h-5 text-primary-500" />
                    Medicine Details
                  </h3>
                  <dl className="space-y-3">
                    <div className="flex items-center gap-3">
                      <Pill className="w-5 h-5 text-neutral-400 flex-shrink-0" />
                      <dd className="text-neutral-700 dark:text-neutral-300">{batch.medicine_name}</dd>
                    </div>
                    {batch.medicine_category && (
                      <div className="flex items-center gap-3">
                        <Building2 className="w-5 h-5 text-neutral-400 flex-shrink-0" />
                        <dd className="text-neutral-700 dark:text-neutral-300">{batch.medicine_category}</dd>
                      </div>
                    )}
                    {batch.atc_code && (
                      <div className="flex items-center gap-3">
                        <Building2 className="w-5 h-5 text-neutral-400 flex-shrink-0" />
                        <dd className="text-neutral-700 dark:text-neutral-300">ATC: {batch.atc_code}</dd>
                      </div>
                    )}
                    <div className="flex items-center gap-3">
                      <Building2 className="w-5 h-5 text-neutral-400 flex-shrink-0" />
                      <dd className="text-neutral-700 dark:text-neutral-300">{batch.hospital_name}</dd>
                    </div>
                  </dl>
                </div>

                <div>
                  <h3 className="text-lg font-semibold text-neutral-900 dark:text-white mb-4 flex items-center gap-2">
                    <Package className="w-5 h-5 text-primary-500" />
                    Batch Information
                  </h3>
                  <dl className="space-y-3">
                    <div className="flex items-center gap-3">
                      <Package className="w-5 h-5 text-neutral-400 flex-shrink-0" />
                      <dd className="text-neutral-700 dark:text-neutral-300">Batch: {batch.batch_number}</dd>
                    </div>
                    <div className="flex items-center gap-3">
                      <Clock className="w-5 h-5 text-neutral-400 flex-shrink-0" />
                      <dd className="text-neutral-700 dark:text-neutral-300">
                        Manufactured: {batch.manufacturing_date ? new Date(batch.manufacturing_date).toLocaleDateString() : 'N/A'}
                      </dd>
                    </div>
                    <div className="flex items-center gap-3">
                      <Clock className="w-5 h-5 text-neutral-400 flex-shrink-0" />
                      <dd className="text-neutral-700 dark:text-neutral-300" style={{ color: getExpiryColor() }}>
                        Expires: {new Date(batch.expiry_date).toLocaleDateString()}
                      </dd>
                    </div>
                    {batch.supplier_name && (
                      <div className="flex items-center gap-3">
                        <Truck className="w-5 h-5 text-neutral-400 flex-shrink-0" />
                        <dd className="text-neutral-700 dark:text-neutral-300">Supplier: {batch.supplier_name}</dd>
                      </div>
                    )}
                  </dl>
                </div>
              </div>

              {/* Stock Levels */}
              <div className="card-hover p-4 bg-info-50 dark:bg-info-900/20 border border-info-200 dark:border-info-800 rounded-lg">
                <h3 className="font-semibold text-neutral-900 dark:text-white mb-3 flex items-center gap-2">
                  <Package className="w-5 h-5 text-info-500" />
                  Stock Levels
                </h3>
                <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                  <div>
                    <p className="text-2xl font-bold text-neutral-900 dark:text-white">{formatNumber(batch.quantity || 0)}</p>
                    <p className="text-sm text-neutral-500 dark:text-neutral-400">Current Stock</p>
                  </div>
                  <div>
                    <p className="text-2xl font-bold text-neutral-900 dark:text-white">{formatNumber(batch.reserved_quantity || 0)}</p>
                    <p className="text-sm text-neutral-500 dark:text-neutral-400">Reserved</p>
                  </div>
                  <div>
                    <p className="text-2xl font-bold text-neutral-900 dark:text-white">{formatNumber(batch.available_quantity || batch.quantity - (batch.reserved_quantity || 0))}</p>
                    <p className="text-sm text-neutral-500 dark:text-neutral-400">Available</p>
                  </div>
                  <div>
                    <p className="text-2xl font-bold text-neutral-900 dark:text-white">{formatNumber(batch.safety_stock || 0)}</p>
                    <p className="text-sm text-neutral-500 dark:text-neutral-400">Safety Stock</p>
                  </div>
                </div>
              </div>
            </div>
          )}

          {activeTab === 'movements' && (
            <div>
              {movementsLoading ? (
                <div className="flex items-center justify-center h-64">
                  <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary-500" />
                </div>
              ) : movements.length === 0 ? (
                <div className="text-center py-12">
                  <Package className="w-16 h-16 text-neutral-300 dark:text-neutral-600 mx-auto mb-4" />
                  <h3 className="text-lg font-semibold text-neutral-900 dark:text-white mb-2">No Movements</h3>
                  <p className="text-neutral-500 dark:text-neutral-400">No stock movements recorded for this batch.</p>
                </div>
              ) : (
                <div className="overflow-x-auto">
                  <table className="w-full">
                    <thead>
                      <tr className="border-b border-neutral-200 dark:border-neutral-700">
                        <th className="px-4 py-3 text-left text-xs font-medium text-neutral-500 dark:text-neutral-400 uppercase tracking-wider">Date</th>
                        <th className="px-4 py-3 text-left text-xs font-medium text-neutral-500 dark:text-neutral-400 uppercase tracking-wider">Type</th>
                        <th className="px-4 py-3 text-left text-xs font-medium text-neutral-500 dark:text-neutral-400 uppercase tracking-wider">Quantity</th>
                        <th className="px-4 py-3 text-left text-xs font-medium text-neutral-500 dark:text-neutral-400 uppercase tracking-wider">Department</th>
                        <th className="px-4 py-3 text-left text-xs font-medium text-neutral-500 dark:text-neutral-400 uppercase tracking-wider">Reference</th>
                        <th className="px-4 py-3 text-left text-xs font-medium text-neutral-500 dark:text-neutral-400 uppercase tracking-wider">User</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-neutral-200 dark:divide-neutral-700">
                      {movements.map((movement, index) => (
                        <tr key={index} className="hover:bg-neutral-50 dark:hover:bg-neutral-800/50">
                          <td className="px-4 py-3 text-sm text-neutral-700 dark:text-neutral-300">
                            {new Date(movement.created_at).toLocaleDateString()}
                          </td>
                          <td className="px-4 py-3 text-sm">
                            <Badge variant={
                              movement.type === 'in' ? 'success' :
                              movement.type === 'out' ? 'danger' :
                              movement.type === 'adjustment' ? 'warning' : 'neutral'
                            } size="sm">
                              {movement.type}
                            </Badge>
                          </td>
                          <td className="px-4 py-3 text-sm text-neutral-700 dark:text-neutral-300">
                            {movement.quantity > 0 ? '+' : ''}{formatNumber(movement.quantity)}
                          </td>
                          <td className="px-4 py-3 text-sm text-neutral-700 dark:text-neutral-300">
                            {movement.department_name || '—'}
                          </td>
                          <td className="px-4 py-3 text-sm text-neutral-700 dark:text-neutral-300">
                            {movement.reference_number || '—'}
                          </td>
                          <td className="px-4 py-3 text-sm text-neutral-700 dark:text-neutral-300">
                            {movement.user_name || '—'}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          )}

          {activeTab === 'consumption' && (
            <div className="text-center py-12">
              <Pill className="w-16 h-16 text-neutral-300 dark:text-neutral-600 mx-auto mb-4" />
              <h3 className="text-lg font-semibold text-neutral-900 dark:text-white mb-2">Consumption History</h3>
              <p className="text-neutral-500 dark:text-neutral-400 mb-4">
                Detailed consumption records by department will be shown here.
              </p>
              <Button variant="primary" disabled>
                Coming Soon
              </Button>
            </div>
          )}
        </div>
      </Card>
    </div>
  )
}