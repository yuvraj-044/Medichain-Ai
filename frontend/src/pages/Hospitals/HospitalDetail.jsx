import { useState, useEffect } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import {
  Building2,
  MapPin,
  Phone,
  Mail,
  Users,
  Bed,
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
} from 'lucide-react'
import { clsx } from 'clsx'
import { hospitalService } from '../../services/hospitalService'
import { formatNumber } from '../../utils/helpers'

const TABS = [
  { id: 'overview', label: 'Overview', icon: Building2 },
  { id: 'inventory', label: 'Inventory', icon: Package },
  { id: 'consumption', label: 'Consumption', icon: TrendingUp },
  { id: 'transfers', label: 'Transfers', icon: ArrowLeft },
  { id: 'analytics', label: 'Analytics', icon: Info },
]

export default function HospitalDetail() {
  const { id } = useParams()
  const navigate = useNavigate()
  const [hospital, setHospital] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [activeTab, setActiveTab] = useState('overview')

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

  const handleBack = () => navigate('/hospitals')

  const handleEdit = () => {
    navigate(`/hospitals/${id}/edit`)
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
        <AlertCircle className="w-12 h-12 text-danger-500 mx-auto mb-4" />
        <h2 className="text-xl font-semibold text-neutral-900 dark:text-white mb-2">Hospital Not Found</h2>
        <p className="text-neutral-500 dark:text-neutral-400 mb-6">{error || 'The hospital you\'re looking for does not exist.'}</p>
        <button onClick={handleBack} className="btn-primary">
          <ArrowLeft className="w-4 h-4 mr-2" />
          Back to Hospitals
        </button>
      </div>
    )
  }

  const getStatusBadge = (isActive) => (
    <span className={clsx('badge', isActive ? 'badge-low' : 'badge-neutral')}>
      {isActive ? 'Active' : 'Inactive'}
    </span>
  )

  const getTypeBadge = (type) => (
    <span className="badge badge-medium">{type.replace('_', ' ')}</span>
  )

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-start sm:justify-between gap-4">
        <div className="flex items-start gap-4">
          <button onClick={handleBack} className="p-2 rounded-lg text-neutral-500 hover:text-neutral-700 hover:bg-neutral-100 dark:hover:bg-neutral-800 flex-shrink-0 mt-1">
            <ArrowLeft className="w-5 h-5" />
          </button>
          <div>
            <div className="flex items-center gap-3">
              <h1 className="text-2xl font-bold text-neutral-900 dark:text-white">{hospital.name}</h1>
              {getStatusBadge(hospital.is_active)}
              {getTypeBadge(hospital.hospital_type)}
            </div>
            <p className="text-neutral-500 dark:text-neutral-400 mt-1">
              {hospital.departments?.length || 0} departments • {formatNumber(hospital.bed_capacity || 0)} beds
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

      {/* Quick stats */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="card p-5">
          <div className="flex items-center gap-4">
            <div className="w-12 h-12 rounded-lg bg-primary-100 dark:bg-primary-900/30 text-primary-600 dark:text-primary-400 flex items-center justify-center">
              <Bed className="w-6 h-6" />
            </div>
            <div>
              <p className="text-sm font-medium text-neutral-500 dark:text-neutral-400">Bed Capacity</p>
              <p className="text-2xl font-bold text-neutral-900 dark:text-white">{formatNumber(hospital.bed_capacity || 0)}</p>
            </div>
          </div>
        </div>
        <div className="card p-5">
          <div className="flex items-center gap-4">
            <div className="w-12 h-12 rounded-lg bg-success-100 dark:bg-success-900/30 text-success-600 dark:text-success-400 flex items-center justify-center">
              <Users className="w-6 h-6" />
            </div>
            <div>
              <p className="text-sm font-medium text-neutral-500 dark:text-neutral-400">Departments</p>
              <p className="text-2xl font-bold text-neutral-900 dark:text-white">{hospital.departments?.length || 0}</p>
            </div>
          </div>
        </div>
        <div className="card p-5">
          <div className="flex items-center gap-4">
            <div className="w-12 h-12 rounded-lg bg-warning-100 dark:bg-warning-900/30 text-warning-600 dark:text-warning-400 flex items-center justify-center">
              <AlertTriangle className="w-6 h-6" />
            </div>
            <div>
              <p className="text-sm font-medium text-neutral-500 dark:text-neutral-400">Stockout Risks</p>
              <p className="text-2xl font-bold text-neutral-900 dark:text-white">{hospital.inventory_summary?.stockout_risk_count || 0}</p>
            </div>
          </div>
        </div>
        <div className="card p-5">
          <div className="flex items-center gap-4">
            <div className="w-12 h-12 rounded-lg bg-danger-100 dark:bg-danger-900/30 text-danger-600 dark:text-danger-400 flex items-center justify-center">
              <Clock className="w-6 h-6" />
            </div>
            <div>
              <p className="text-sm font-medium text-neutral-500 dark:text-neutral-400">Expiry Risks</p>
              <p className="text-2xl font-bold text-neutral-900 dark:text-white">{hospital.inventory_summary?.expiry_risk_count || 0}</p>
            </div>
          </div>
        </div>
      </div>

      {/* Tab navigation */}
      <div className="card">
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
              {/* Location & Contact */}
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                <div>
                  <h3 className="text-lg font-semibold text-neutral-900 dark:text-white mb-4 flex items-center gap-2">
                    <MapPin className="w-5 h-5 text-primary-500" />
                    Location & Contact
                  </h3>
                  <dl className="space-y-3">
                    <div className="flex items-start gap-3">
                      <MapPin className="w-5 h-5 text-neutral-400 flex-shrink-0 mt-0.5" />
                      <dd className="text-neutral-700 dark:text-neutral-300">{hospital.address}</dd>
                    </div>
                    {hospital.contact_phone && (
                      <div className="flex items-center gap-3">
                        <Phone className="w-5 h-5 text-neutral-400 flex-shrink-0" />
                        <dd className="text-neutral-700 dark:text-neutral-300">{hospital.contact_phone}</dd>
                      </div>
                    )}
                    {hospital.contact_email && (
                      <div className="flex items-center gap-3">
                        <Mail className="w-5 h-5 text-neutral-400 flex-shrink-0" />
                        <dd className="text-neutral-700 dark:text-neutral-300">{hospital.contact_email}</dd>
                      </div>
                    )}
                    <div className="flex items-center gap-3">
                      <Info className="w-5 h-5 text-neutral-400 flex-shrink-0" />
                      <dd className="text-neutral-700 dark:text-neutral-300">
                        Coordinates: {hospital.latitude?.toFixed(4)}, {hospital.longitude?.toFixed(4)}
                      </dd>
                    </div>
                  </dl>
                </div>

                <div>
                  <h3 className="text-lg font-semibold text-neutral-900 dark:text-white mb-4 flex items-center gap-2">
                    <Building2 className="w-5 h-5 text-primary-500" />
                    Details
                  </h3>
                  <dl className="space-y-3">
                    <div className="flex items-center gap-3">
                      <Bed className="w-5 h-5 text-neutral-400 flex-shrink-0" />
                      <dd className="text-neutral-700 dark:text-neutral-300">{formatNumber(hospital.bed_capacity || 0)} beds</dd>
                    </div>
                    <div className="flex items-center gap-3">
                      <Users className="w-5 h-5 text-neutral-400 flex-shrink-0" />
                      <dd className="text-neutral-700 dark:text-neutral-300">
                        {hospital.departments?.map((d, i) => (
                          <span key={i} className="badge badge-neutral mr-1 mb-1">{d}</span>
                        ))}
                      </dd>
                    </div>
                    <div className="flex items-center gap-3">
                      <Info className="w-5 h-5 text-neutral-400 flex-shrink-0" />
                      <dd className="text-neutral-700 dark:text-neutral-300">
                        Created: {new Date(hospital.created_at).toLocaleDateString()}
                      </dd>
                    </div>
                    <div className="flex items-center gap-3">
                      <Info className="w-5 h-5 text-neutral-400 flex-shrink-0" />
                      <dd className="text-neutral-700 dark:text-neutral-300">
                        Updated: {new Date(hospital.updated_at).toLocaleDateString()}
                      </dd>
                    </div>
                  </dl>
                </div>
              </div>

              {/* Safety Stock & Procurement Lead Times */}
              {(hospital.safety_stock && Object.keys(hospital.safety_stock).length > 0) ||
              (hospital.procurement_lead_times && Object.keys(hospital.procurement_lead_times).length > 0) ? (
                <div>
                  <h3 className="text-lg font-semibold text-neutral-900 dark:text-white mb-4">Configuration</h3>
                  <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                    {hospital.safety_stock && Object.keys(hospital.safety_stock).length > 0 && (
                      <div>
                        <h4 className="font-medium text-neutral-700 dark:text-neutral-300 mb-2">Safety Stock Levels</h4>
                        <div className="flex flex-wrap gap-2">
                          {Object.entries(hospital.safety_stock).map(([medicine, qty]) => (
                            <span key={medicine} className="badge badge-medium">
                              {medicine}: {formatNumber(qty)}
                            </span>
                          ))}
                        </div>
                      </div>
                    )}
                    {hospital.procurement_lead_times && Object.keys(hospital.procurement_lead_times).length > 0 && (
                      <div>
                        <h4 className="font-medium text-neutral-700 dark:text-neutral-300 mb-2">Procurement Lead Times (days)</h4>
                        <div className="flex flex-wrap gap-2">
                          {Object.entries(hospital.procurement_lead_times).map(([medicine, days]) => (
                            <span key={medicine} className="badge badge-info">
                              {medicine}: {days}d
                            </span>
                          ))}
                        </div>
                      </div>
                    )}
                  </div>
                </div>
              ) : null}

              {/* Inventory Summary */}
              {hospital.inventory_summary && (
                <div className="card-hover p-4 bg-info-50 dark:bg-info-900/20 border border-info-200 dark:border-info-800 rounded-lg">
                  <h3 className="font-semibold text-neutral-900 dark:text-white mb-3 flex items-center gap-2">
                    <Package className="w-5 h-5 text-info-500" />
                    Inventory Summary
                  </h3>
                  <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                    <div>
                      <p className="text-2xl font-bold text-neutral-900 dark:text-white">
                        {hospital.inventory_summary.total_medicines || 0}
                      </p>
                      <p className="text-sm text-neutral-500 dark:text-neutral-400">Medicines Tracked</p>
                    </div>
                    <div>
                      <p className="text-2xl font-bold text-neutral-900 dark:text-white">
                        {hospital.inventory_summary.total_batches || 0}
                      </p>
                      <p className="text-sm text-neutral-500 dark:text-neutral-400">Total Batches</p>
                    </div>
                    <div>
                      <p className="text-2xl font-bold text-danger-600 dark:text-danger-400">
                        {hospital.inventory_summary.stockout_risk_count || 0}
                      </p>
                      <p className="text-sm text-neutral-500 dark:text-neutral-400">Stockout Risks</p>
                    </div>
                    <div>
                      <p className="text-2xl font-bold text-warning-600 dark:text-warning-400">
                        {hospital.inventory_summary.expiry_risk_count || 0}
                      </p>
                      <p className="text-sm text-neutral-500 dark:text-neutral-400">Expiry Risks</p>
                    </div>
                  </div>
                </div>
              )}
            </div>
          )}

          {activeTab === 'inventory' && (
            <div className="text-center py-12">
              <Package className="w-16 h-16 text-neutral-300 dark:text-neutral-600 mx-auto mb-4" />
              <h3 className="text-lg font-semibold text-neutral-900 dark:text-white mb-2">Inventory Management</h3>
              <p className="text-neutral-500 dark:text-neutral-400 mb-4">
                View and manage batch-level inventory for this hospital.
              </p>
              <button className="btn-primary" disabled>
                <ChevronRight className="w-4 h-4 mr-1" />
                Coming Soon
              </button>
            </div>
          )}

          {activeTab === 'consumption' && (
            <div className="text-center py-12">
              <TrendingUp className="w-16 h-16 text-neutral-300 dark:text-neutral-600 mx-auto mb-4" />
              <h3 className="text-lg font-semibold text-neutral-900 dark:text-white mb-2">Consumption Tracking</h3>
              <p className="text-neutral-500 dark:text-neutral-400 mb-4">
                Record and analyze medicine consumption by department.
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
                View incoming and outgoing medicine transfers.
              </p>
              <button className="btn-primary" disabled>
                <ChevronRight className="w-4 h-4 mr-1" />
                Coming Soon
              </button>
            </div>
          )}

          {activeTab === 'analytics' && (
            <div className="text-center py-12">
              <Info className="w-16 h-16 text-neutral-300 dark:text-neutral-600 mx-auto mb-4" />
              <h3 className="text-lg font-semibold text-neutral-900 dark:text-white mb-2">Analytics & Reports</h3>
              <p className="text-neutral-500 dark:text-neutral-400 mb-4">
                Detailed analytics and custom reports for this facility.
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