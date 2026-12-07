import { useState, useEffect } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import {
  Pill,
  AlertTriangle,
  Clock,
  Package,
  TrendingUp,
  ArrowLeft,
  Edit,
  ChevronRight,
  CheckCircle,
  XCircle,
  AlertCircle,
  Info,
  Thermometer,
  Snowflake,
  Shield,
  Tag,
  ScanBarcode,
} from 'lucide-react'
import { clsx } from 'clsx'
import { medicineService } from '../../services/medicineService'
import { formatNumber } from '../../utils/helpers'

const TABS = [
  { id: 'overview', label: 'Overview', icon: Pill },
  { id: 'inventory', label: 'Inventory', icon: Package },
  { id: 'forecasting', label: 'Forecasting', icon: TrendingUp },
  { id: 'expiry', label: 'Expiry', icon: Clock },
  { id: 'transfers', label: 'Transfers', icon: ArrowLeft },
]

export default function MedicineDetail() {
  const { id } = useParams()
  const navigate = useNavigate()
  const [medicine, setMedicine] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [activeTab, setActiveTab] = useState('overview')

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

  const handleBack = () => navigate('/medicines')

  const handleEdit = () => {
    navigate(`/medicines/${id}/edit`)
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
        <AlertCircle className="w-12 h-12 text-danger-500 mx-auto mb-4" />
        <h2 className="text-xl font-semibold text-neutral-900 dark:text-white mb-2">Medicine Not Found</h2>
        <p className="text-neutral-500 dark:text-neutral-400 mb-6">{error || 'The medicine you\'re looking for does not exist.'}</p>
        <button onClick={handleBack} className="btn-primary">
          <ArrowLeft className="w-4 h-4 mr-2" />
          Back to Medicines
        </button>
      </div>
    )
  }

  const getStatusBadge = (isActive) => (
    <span className={clsx('badge', isActive ? 'badge-low' : 'badge-neutral')}>
      {isActive ? 'Active' : 'Inactive'}
    </span>
  )

  const getFormBadge = (form) => (
    <span className="badge badge-medium">{form}</span>
  )

  const getRouteBadge = (route) => (
    <span className="badge badge-info">{route}</span>
  )

  const getScheduleBadge = (schedule) => {
    if (schedule === 'NONE') return <span className="badge badge-neutral">None</span>
    return <span className="badge badge-high">{schedule.replace('_', ' ')}</span>
  }

  const getStorageDisplay = () => {
    const min = medicine.storage_temp_min
    const max = medicine.storage_temp_max
    if (min !== null && max !== null) {
      return `${min}°C - ${max}°C`
    } else if (min !== null) {
      return `≥ ${min}°C`
    } else if (max !== null) {
      return `≤ ${max}°C`
    }
    return 'Not specified'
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
              <h1 className="text-2xl font-bold text-neutral-900 dark:text-white">{medicine.generic_name}</h1>
              {medicine.brand_name && (
                <span className="badge badge-neutral text-sm">
                  {medicine.brand_name}
                </span>
              )}
              {getStatusBadge(medicine.is_active)}
              {getScheduleBadge(medicine.controlled_schedule)}
            </div>
            <p className="text-neutral-500 dark:text-neutral-400 mt-1 flex items-center gap-2">
              <span className="font-mono text-lg">{medicine.strength}</span>
              <span className="text-neutral-300 dark:text-neutral-600">|</span>
              <span>{getFormBadge(medicine.form)}</span>
              <span className="text-neutral-300 dark:text-neutral-600">|</span>
              <span>{getRouteBadge(medicine.route)}</span>
            </p>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <button onClick={handleEdit} className="btn-secondary">
            <Edit className="w-4 h-4 mr-1" />
            Edit
          </button>
        </div>
      </div>

      {/* Key info cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="card p-5">
          <div className="flex items-center gap-4">
            <div className="w-12 h-12 rounded-lg bg-primary-100 dark:bg-primary-900/30 text-primary-600 dark:text-primary-400 flex items-center justify-center">
              <Tag className="w-6 h-6" />
            </div>
            <div>
              <p className="text-sm font-medium text-neutral-500 dark:text-neutral-400">Category</p>
              <p className="text-lg font-bold text-neutral-900 dark:text-white">{medicine.category}</p>
            </div>
          </div>
        </div>
        <div className="card p-5">
          <div className="flex items-center gap-4">
            <div className="w-12 h-12 rounded-lg bg-info-100 dark:bg-info-900/30 text-info-600 dark:text-info-400 flex items-center justify-center">
              <ScanBarcode className="w-6 h-6" />
            </div>
            <div>
              <p className="text-sm font-medium text-neutral-500 dark:text-neutral-400">ATC Code</p>
              <p className="text-lg font-bold font-mono text-neutral-900 dark:text-white">
                {medicine.atc_code || '—'}
              </p>
            </div>
          </div>
        </div>
        <div className="card p-5">
          <div className="flex items-center gap-4">
            <div className="w-12 h-12 rounded-lg bg-warning-100 dark:bg-warning-900/30 text-warning-600 dark:text-warning-400 flex items-center justify-center">
              <Thermometer className="w-6 h-6" />
            </div>
            <div>
              <p className="text-sm font-medium text-neutral-500 dark:text-neutral-400">Storage Range</p>
              <p className="text-lg font-bold text-neutral-900 dark:text-white">{getStorageDisplay()}</p>
            </div>
          </div>
        </div>
        <div className="card p-5">
          <div className="flex items-center gap-4">
            <div className="w-12 h-12 rounded-lg bg-primary-100 dark:bg-primary-900/30 text-primary-600 dark:text-primary-400 flex items-center justify-center">
              <Snowflake className="w-6 h-6" />
            </div>
            <div>
              <p className="text-sm font-medium text-neutral-500 dark:text-neutral-400">Cold Chain</p>
              <p className="text-lg font-bold text-neutral-900 dark:text-white">
                {medicine.cold_chain ? 'Required' : 'Not Required'}
              </p>
            </div>
          </div>
        </div>
      </div>

      {/* Tab navigation */}
      <div className="card">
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
              {/* Classification & Regulatory */}
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                <div>
                  <h3 className="text-lg font-semibold text-neutral-900 dark:text-white mb-4 flex items-center gap-2">
                    <Shield className="w-5 h-5 text-primary-500" />
                    Classification
                  </h3>
                  <dl className="space-y-3">
                    <div className="flex items-center gap-3">
                      <Tag className="w-5 h-5 text-neutral-400 flex-shrink-0" />
                      <dd className="text-neutral-700 dark:text-neutral-300">{medicine.category}</dd>
                    </div>
                    <div className="flex items-center gap-3">
                      <Pill className="w-5 h-5 text-neutral-400 flex-shrink-0" />
                      <dd className="text-neutral-700 dark:text-neutral-300">{medicine.form}</dd>
                    </div>
                    <div className="flex items-center gap-3">
                      <ArrowLeft className="w-5 h-5 text-neutral-400 flex-shrink-0" />
                      <dd className="text-neutral-700 dark:text-neutral-300">{medicine.route}</dd>
                    </div>
                    <div className="flex items-center gap-3">
                      <Barcode2 className="w-5 h-5 text-neutral-400 flex-shrink-0" />
                      <dd className="text-neutral-700 dark:text-neutral-300 font-mono">{medicine.atc_code || 'Not assigned'}</dd>
                    </div>
                    <div className="flex items-center gap-3">
                      <Shield className="w-5 h-5 text-neutral-400 flex-shrink-0" />
                      <dd className="text-neutral-700 dark:text-neutral-300">
                        {medicine.controlled_schedule === 'NONE' ? 'Not controlled' : medicine.controlled_schedule.replace('_', ' ')}
                      </dd>
                    </div>
                  </dl>
                </div>

                <div>
                  <h3 className="text-lg font-semibold text-neutral-900 dark:text-white mb-4 flex items-center gap-2">
                    <Thermometer className="w-5 h-5 text-primary-500" />
                    Storage Requirements
                  </h3>
                  <dl className="space-y-3">
                    <div className="flex items-center gap-3">
                      <Thermometer className="w-5 h-5 text-neutral-400 flex-shrink-0" />
                      <dd className="text-neutral-700 dark:text-neutral-300">
                        Temperature Range: {getStorageDisplay()}
                      </dd>
                    </div>
                    <div className="flex items-center gap-3">
                      <Snowflake className="w-5 h-5 text-neutral-400 flex-shrink-0" />
                      <dd className="text-neutral-700 dark:text-neutral-300">
                        Cold Chain: {medicine.cold_chain ? 'Required (2°C - 8°C)' : 'Not required'}
                      </dd>
                    </div>
                    <div className="flex items-center gap-3">
                      <Shield className="w-5 h-5 text-neutral-400 flex-shrink-0" />
                      <dd className="text-neutral-700 dark:text-neutral-300">
                        Controlled Substance: {medicine.controlled_schedule !== 'NONE' ? 'Yes' : 'No'}
                      </dd>
                    </div>
                  </dl>
                </div>
              </div>

              {/* Metadata */}
              <div className="card-hover p-4 bg-neutral-50 dark:bg-neutral-900/50 border border-neutral-200 dark:border-neutral-700 rounded-lg">
                <h3 className="font-semibold text-neutral-900 dark:text-white mb-3 flex items-center gap-2">
                  <Info className="w-5 h-5 text-info-500" />
                  Metadata
                </h3>
                <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
                  <div>
                    <p className="text-neutral-500 dark:text-neutral-400">Created</p>
                    <p className="font-medium text-neutral-900 dark:text-white">{new Date(medicine.created_at).toLocaleDateString()}</p>
                  </div>
                  <div>
                    <p className="text-neutral-500 dark:text-neutral-400">Updated</p>
                    <p className="font-medium text-neutral-900 dark:text-white">{new Date(medicine.updated_at).toLocaleDateString()}</p>
                  </div>
                  <div>
                    <p className="text-neutral-500 dark:text-neutral-400">Status</p>
                    <p className="font-medium text-neutral-900 dark:text-white">{medicine.is_active ? 'Active' : 'Inactive'}</p>
                  </div>
                </div>
              </div>
            </div>
          )}

          {activeTab === 'inventory' && (
            <div className="text-center py-12">
              <Package className="w-16 h-16 text-neutral-300 dark:text-neutral-600 mx-auto mb-4" />
              <h3 className="text-lg font-semibold text-neutral-900 dark:text-white mb-2">Inventory Management</h3>
              <p className="text-neutral-500 dark:text-neutral-400 mb-4">
                View batch-level inventory across all hospitals for this medicine.
              </p>
              <button className="btn-primary" disabled>
                <ChevronRight className="w-4 h-4 mr-1" />
                Coming Soon
              </button>
            </div>
          )}

          {activeTab === 'forecasting' && (
            <div className="text-center py-12">
              <TrendingUp className="w-16 h-16 text-neutral-300 dark:text-neutral-600 mx-auto mb-4" />
              <h3 className="text-lg font-semibold text-neutral-900 dark:text-white mb-2">Demand Forecasting</h3>
              <p className="text-neutral-500 dark:text-neutral-400 mb-4">
                AI-powered consumption forecasts and stockout risk predictions.
              </p>
              <button className="btn-primary" disabled>
                <ChevronRight className="w-4 h-4 mr-1" />
                Coming Soon
              </button>
            </div>
          )}

          {activeTab === 'expiry' && (
            <div className="text-center py-12">
              <Clock className="w-16 h-16 text-neutral-300 dark:text-neutral-600 mx-auto mb-4" />
              <h3 className="text-lg font-semibold text-neutral-900 dark:text-white mb-2">Expiry Intelligence</h3>
              <p className="text-neutral-500 dark:text-neutral-400 mb-4">
                Track expiring batches and FEFO consumption order.
              </p>
              <button className="btn-primary" disabled>
                <ChevronRight className="w-4 h-4 mr-1" />
                Coming Soon
              </button>
            </div>
          )}

          {activeTab === 'transfers' && (
            <div className="text-center py-12">
              <ArrowLeft className="w-16 h-16 text-neutral-300 dark:text-neutral-600 mx-auto mb-4" />
              <h3 className="text-lg font-semibold text-neutral-900 dark:text-white mb-2">Transfer History</h3>
              <p className="text-neutral-500 dark:text-neutral-400 mb-4">
                View all transfers involving this medicine.
              </p>
              <button className="btn-primary" disabled>
                <ChevronRight className="w-4 h-4 mr-1" />
                Coming Soon
              </button>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}