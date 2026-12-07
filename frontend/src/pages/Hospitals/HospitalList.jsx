import { useState, useEffect, useCallback } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  Search,
  Plus,
  Filter,
  ChevronLeft,
  ChevronRight,
  Edit,
  Trash2,
  Eye,
  MapPin,
  Building2,
  Users,
  AlertTriangle,
  CheckCircle,
  XCircle,
} from 'lucide-react'
import { clsx } from 'clsx'
import { hospitalService } from '../../services/hospitalService'
import { formatNumber } from '../../utils/helpers'

const HOSPITAL_TYPES = ['GENERAL', 'SPECIALTY', 'TEACHING', 'CHILDREN', 'PSYCHIATRIC', 'REHABILITATION', 'LONG_TERM_CARE']

export default function HospitalList() {
  const navigate = useNavigate()
  const [hospitals, setHospitals] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [pagination, setPagination] = useState({ page: 1, size: 20, total: 0, pages: 0 })
  const [filters, setFilters] = useState({ search: '', hospital_type: '', is_active: '' })
  const [showFilters, setShowFilters] = useState(false)
  const [showModal, setShowModal] = useState(false)
  const [editingHospital, setEditingHospital] = useState(null)
  const [formData, setFormData] = useState(initialFormData)
  const [formErrors, setFormErrors] = useState({})
  const [submitting, setSubmitting] = useState(false)

  const initialFormData = {
    name: '',
    hospital_type: 'GENERAL',
    address: '',
    latitude: '',
    longitude: '',
    contact_phone: '',
    contact_email: '',
    bed_capacity: '',
    departments: '',
  }

  const fetchHospitals = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const params = {
        page: pagination.page,
        size: pagination.size,
        ...filters,
      }
      // Remove empty filters
      Object.keys(params).forEach(key => {
        if (params[key] === '' || params[key] === null || params[key] === undefined) {
          delete params[key]
        }
      })
      const data = await hospitalService.list(params)
      setHospitals(data.data)
      setPagination(prev => ({
        ...prev,
        total: data.meta.total,
        pages: data.meta.pages,
      }))
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to fetch hospitals')
    } finally {
      setLoading(false)
    }
  }, [pagination.page, pagination.size, filters])

  useEffect(() => {
    fetchHospitals()
  }, [fetchHospitals])

  const handleFilterChange = (key, value) => {
    setFilters(prev => ({ ...prev, [key]: value }))
    setPagination(prev => ({ ...prev, page: 1 }))
  }

  const handleSearch = (e) => {
    handleFilterChange('search', e.target.value)
  }

  const clearFilters = () => {
    setFilters({ search: '', hospital_type: '', is_active: '' })
    setPagination(prev => ({ ...prev, page: 1 }))
  }

  const openCreateModal = () => {
    setEditingHospital(null)
    setFormData(initialFormData)
    setFormErrors({})
    setShowModal(true)
  }

  const openEditModal = (hospital) => {
    setEditingHospital(hospital)
    setFormData({
      name: hospital.name,
      hospital_type: hospital.hospital_type,
      address: hospital.address,
      latitude: hospital.latitude?.toString() || '',
      longitude: hospital.longitude?.toString() || '',
      contact_phone: hospital.contact_phone || '',
      contact_email: hospital.contact_email || '',
      bed_capacity: hospital.bed_capacity?.toString() || '',
      departments: hospital.departments?.join(', ') || '',
    })
    setFormErrors({})
    setShowModal(true)
  }

  const closeModal = () => {
    setShowModal(false)
    setEditingHospital(null)
    setFormData(initialFormData)
    setFormErrors({})
  }

  const validateForm = () => {
    const errors = {}
    if (!formData.name.trim()) errors.name = 'Name is required'
    if (!formData.address.trim()) errors.address = 'Address is required'
    if (!formData.latitude) errors.latitude = 'Latitude is required'
    if (!formData.longitude) errors.longitude = 'Longitude is required'
    if (formData.latitude && (parseFloat(formData.latitude) < -90 || parseFloat(formData.latitude) > 90)) {
      errors.latitude = 'Latitude must be between -90 and 90'
    }
    if (formData.longitude && (parseFloat(formData.longitude) < -180 || parseFloat(formData.longitude) > 180)) {
      errors.longitude = 'Longitude must be between -180 and 180'
    }
    if (formData.contact_email && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(formData.contact_email)) {
      errors.contact_email = 'Invalid email format'
    }
    if (formData.bed_capacity && (parseInt(formData.bed_capacity) < 0 || isNaN(parseInt(formData.bed_capacity)))) {
      errors.bed_capacity = 'Bed capacity must be a positive number'
    }
    setFormErrors(errors)
    return Object.keys(errors).length === 0
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    if (!validateForm()) return

    setSubmitting(true)
    try {
      const data = {
        name: formData.name.trim(),
        hospital_type: formData.hospital_type,
        address: formData.address.trim(),
        latitude: parseFloat(formData.latitude),
        longitude: parseFloat(formData.longitude),
        contact_phone: formData.contact_phone.trim() || null,
        contact_email: formData.contact_email.trim() || null,
        bed_capacity: formData.bed_capacity ? parseInt(formData.bed_capacity) : 0,
        departments: formData.departments.split(',').map(d => d.trim()).filter(Boolean),
      }

      if (editingHospital) {
        await hospitalService.update(editingHospital.id, data)
      } else {
        await hospitalService.create(data)
      }
      closeModal()
      fetchHospitals()
    } catch (err) {
      const detail = err.response?.data?.detail
      if (detail && typeof detail === 'object') {
        setFormErrors(detail)
      } else {
        setFormErrors({ submit: detail || 'Failed to save hospital' })
      }
    } finally {
      setSubmitting(false)
    }
  }

  const handleDelete = async (hospital) => {
    if (!window.confirm(`Are you sure you want to deactivate "${hospital.name}"?`)) return
    try {
      await hospitalService.delete(hospital.id)
      fetchHospitals()
    } catch (err) {
      alert(err.response?.data?.detail || 'Failed to deactivate hospital')
    }
  }

  const getStatusBadge = (isActive) => (
    <span className={clsx('badge', isActive ? 'badge-low' : 'badge-neutral')}>
      {isActive ? 'Active' : 'Inactive'}
    </span>
  )

  const getTypeBadge = (type) => (
    <span className="badge badge-medium">{type}</span>
  )

  if (loading && hospitals.length === 0) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary-500" />
      </div>
    )
  }

  return (
    <div className="space-y-6">
      {/* Page header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-neutral-900 dark:text-white">Hospitals</h1>
          <p className="text-neutral-500 dark:text-neutral-400 mt-1">
            Manage healthcare facilities in your network
          </p>
        </div>
        <button onClick={openCreateModal} className="btn-primary">
          <Plus className="w-4 h-4" />
          Add Hospital
        </button>
      </div>

      {/* Search and filters */}
      <div className="card">
        <div className="p-4 border-b border-neutral-200 dark:border-neutral-700">
          <div className="flex flex-col sm:flex-row gap-4">
            <div className="relative flex-1 max-w-md">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-neutral-400" />
              <input
                type="text"
                placeholder="Search hospitals..."
                value={filters.search}
                onChange={handleSearch}
                className="input pl-10"
              />
            </div>
            <div className="flex flex-wrap gap-2">
              <button
                onClick={() => setShowFilters(!showFilters)}
                className={clsx('btn-secondary', showFilters && 'bg-primary-50 dark:bg-primary-900/30 text-primary-600 dark:text-primary-400')}
              >
                <Filter className="w-4 h-4 mr-1" />
                Filters
              </button>
            </div>
          </div>
        </div>

        {showFilters && (
          <div className="p-4 border-b border-neutral-200 dark:border-neutral-700 bg-neutral-50 dark:bg-neutral-900/50">
            <div className="flex flex-wrap gap-4 items-end">
              <div className="flex-1 min-w-[200px]">
                <label className="label">Hospital Type</label>
                <select
                  value={filters.hospital_type}
                  onChange={(e) => handleFilterChange('hospital_type', e.target.value)}
                  className="input"
                >
                  <option value="">All Types</option>
                  {HOSPITAL_TYPES.map(type => (
                    <option key={type} value={type}>{type.replace('_', ' ')}</option>
                  ))}
                </select>
              </div>
              <div className="flex-1 min-w-[200px]">
                <label className="label">Status</label>
                <select
                  value={filters.is_active}
                  onChange={(e) => handleFilterChange('is_active', e.target.value === 'true' ? true : e.target.value === 'false' ? false : '')}
                  className="input"
                >
                  <option value="">All Status</option>
                  <option value={true}>Active</option>
                  <option value={false}>Inactive</option>
                </select>
              </div>
              {filters.search || filters.hospital_type || filters.is_active !== '' ? (
                <button onClick={clearFilters} className="btn-ghost">
                  Clear Filters
                </button>
              ) : null}
            </div>
          </div>
        )}
      </div>

      {/* Hospital table */}
      <div className="card">
        {error && (
          <div className="p-4 bg-danger-50 dark:bg-danger-900/30 border-b border-danger-200 dark:border-danger-800">
            <p className="text-danger-700 dark:text-danger-400">{error}</p>
          </div>
        )}

        <div className="table-container">
          <table className="table">
            <thead>
              <tr>
                <th>Name</th>
                <th>Type</th>
                <th>Location</th>
                <th>Beds</th>
                <th>Departments</th>
                <th>Status</th>
                <th className="w-32">Actions</th>
              </tr>
            </thead>
            <tbody>
              {hospitals.length === 0 ? (
                <tr>
                  <td colSpan={7} className="py-12 text-center">
                    <div className="empty-state">
                      <Building2 className="empty-icon" />
                      <h3 className="empty-title">No hospitals found</h3>
                      <p className="empty-description">
                        {filters.search || filters.hospital_type || filters.is_active !== ''
                          ? 'Try adjusting your filters'
                          : 'Get started by adding your first hospital'}
                      </p>
                      <button onClick={openCreateModal} className="btn-primary">
                        <Plus className="w-4 h-4 mr-1" />
                        Add Hospital
                      </button>
                    </div>
                  </td>
                </tr>
              ) : (
                hospitals.map(hospital => (
                  <tr key={hospital.id}>
                    <td>
                      <div>
                        <p className="font-medium text-neutral-900 dark:text-white">{hospital.name}</p>
                        {hospital.contact_email && (
                          <p className="text-xs text-neutral-500 dark:text-neutral-400">{hospital.contact_email}</p>
                        )}
                      </div>
                    </td>
                    <td>{getTypeBadge(hospital.hospital_type)}</td>
                    <td>
                      <div className="flex items-center gap-1 text-sm text-neutral-600 dark:text-neutral-400">
                        <MapPin className="w-3.5 h-3.5" />
                        <span className="truncate max-w-xs">{hospital.address}</span>
                      </div>
                    </td>
                    <td className="text-neutral-900 dark:text-white">
                      {hospital.bed_capacity > 0 ? formatNumber(hospital.bed_capacity) : '—'}
                    </td>
                    <td>
                      <div className="flex flex-wrap gap-1">
                        {hospital.departments?.slice(0, 3).map((dept, i) => (
                          <span key={i} className="badge badge-neutral text-xs">{dept}</span>
                        ))}
                        {hospital.departments && hospital.departments.length > 3 && (
                          <span className="badge badge-neutral text-xs">
                            +{hospital.departments.length - 3} more
                          </span>
                        )}
                      </div>
                    </td>
                    <td>{getStatusBadge(hospital.is_active)}</td>
                    <td>
                      <div className="flex items-center gap-1">
                        <button
                          onClick={() => navigate(`/hospitals/${hospital.id}`)}
                          className="p-2 rounded-lg text-neutral-500 hover:text-primary-600 hover:bg-primary-50 dark:hover:bg-primary-900/30 transition-colors"
                          title="View details"
                        >
                          <Eye className="w-4 h-4" />
                        </button>
                        <button
                          onClick={() => openEditModal(hospital)}
                          className="p-2 rounded-lg text-neutral-500 hover:text-primary-600 hover:bg-primary-50 dark:hover:bg-primary-900/30 transition-colors"
                          title="Edit"
                        >
                          <Edit className="w-4 h-4" />
                        </button>
                        {hospital.is_active && (
                          <button
                            onClick={() => handleDelete(hospital)}
                            className="p-2 rounded-lg text-neutral-500 hover:text-danger-600 hover:bg-danger-50 dark:hover:bg-danger-900/30 transition-colors"
                            title="Deactivate"
                          >
                            <Trash2 className="w-4 h-4" />
                          </button>
                        )}
                      </div>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>

        {/* Pagination */}
        {pagination.pages > 1 && (
          <div className="p-4 border-t border-neutral-200 dark:border-neutral-700 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
            <div className="text-sm text-neutral-500 dark:text-neutral-400">
              Showing {((pagination.page - 1) * pagination.size) + 1} to{' '}
              {Math.min(pagination.page * pagination.size, pagination.total)} of{' '}
              {formatNumber(pagination.total)} hospitals
            </div>
            <div className="flex items-center gap-2">
              <button
                onClick={() => setPagination(prev => ({ ...prev, page: prev.page - 1 }))}
                disabled={pagination.page === 1}
                className="btn-secondary btn-sm"
              >
                <ChevronLeft className="w-4 h-4" />
              </button>
              <span className="px-3 text-sm font-medium text-neutral-700 dark:text-neutral-300">
                Page {pagination.page} of {pagination.pages}
              </span>
              <button
                onClick={() => setPagination(prev => ({ ...prev, page: prev.page + 1 }))}
                disabled={pagination.page === pagination.pages}
                className="btn-secondary btn-sm"
              >
                <ChevronRight className="w-4 h-4" />
              </button>
            </div>
          </div>
        )}
      </div>

      {/* Create/Edit Modal */}
      {showModal && (
        <div className="fixed inset-0 z-50 overflow-y-auto">
          <div className="flex min-h-full items-center justify-center p-4">
            <div className="fixed inset-0 bg-black/50" onClick={closeModal} />
            <div className="relative bg-white dark:bg-neutral-900 rounded-lg shadow-xl max-w-2xl w-full max-h-[90vh] overflow-auto">
              <div className="p-5 border-b border-neutral-200 dark:border-neutral-700 flex items-center justify-between">
                <h2 className="text-lg font-semibold text-neutral-900 dark:text-white">
                  {editingHospital ? 'Edit Hospital' : 'Add Hospital'}
                </h2>
                <button onClick={closeModal} className="p-1 rounded-lg text-neutral-500 hover:text-neutral-700 hover:bg-neutral-100 dark:hover:bg-neutral-800">
                  <XCircle className="w-5 h-5" />
                </button>
              </div>
              <form onSubmit={handleSubmit} className="p-5 space-y-4">
                {formErrors.submit && (
                  <div className="p-3 bg-danger-50 dark:bg-danger-900/30 border border-danger-200 dark:border-danger-800 rounded-md text-danger-700 dark:text-danger-400 text-sm">
                    {formErrors.submit}
                  </div>
                )}

                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div>
                    <label className="label">Name *</label>
                    <input
                      type="text"
                      value={formData.name}
                      onChange={(e) => setFormData(prev => ({ ...prev, name: e.target.value }))}
                      className={clsx('input', formErrors.name && 'border-danger-500 focus:border-danger-500 focus:ring-danger-500/20')}
                      placeholder="e.g., City General Hospital"
                    />
                    {formErrors.name && <p className="text-xs text-danger-600 dark:text-danger-400 mt-1">{formErrors.name}</p>}
                  </div>
                  <div>
                    <label className="label">Type *</label>
                    <select
                      value={formData.hospital_type}
                      onChange={(e) => setFormData(prev => ({ ...prev, hospital_type: e.target.value }))}
                      className="input"
                    >
                      {HOSPITAL_TYPES.map(type => (
                        <option key={type} value={type}>{type.replace('_', ' ')}</option>
                      ))}
                    </select>
                  </div>
                </div>

                <div>
                  <label className="label">Address *</label>
                  <textarea
                    value={formData.address}
                    onChange={(e) => setFormData(prev => ({ ...prev, address: e.target.value }))}
                    className={clsx('input', formErrors.address && 'border-danger-500 focus:border-danger-500 focus:ring-danger-500/20')}
                    rows={2}
                    placeholder="Full street address"
                  />
                  {formErrors.address && <p className="text-xs text-danger-600 dark:text-danger-400 mt-1">{formErrors.address}</p>}
                </div>

                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div>
                    <label className="label">Latitude *</label>
                    <input
                      type="number"
                      step="any"
                      value={formData.latitude}
                      onChange={(e) => setFormData(prev => ({ ...prev, latitude: e.target.value }))}
                      className={clsx('input', formErrors.latitude && 'border-danger-500 focus:border-danger-500 focus:ring-danger-500/20')}
                      placeholder="e.g., 40.7128"
                    />
                    {formErrors.latitude && <p className="text-xs text-danger-600 dark:text-danger-400 mt-1">{formErrors.latitude}</p>}
                  </div>
                  <div>
                    <label className="label">Longitude *</label>
                    <input
                      type="number"
                      step="any"
                      value={formData.longitude}
                      onChange={(e) => setFormData(prev => ({ ...prev, longitude: e.target.value }))}
                      className={clsx('input', formErrors.longitude && 'border-danger-500 focus:border-danger-500 focus:ring-danger-500/20')}
                      placeholder="e.g., -74.0060"
                    />
                    {formErrors.longitude && <p className="text-xs text-danger-600 dark:text-danger-400 mt-1">{formErrors.longitude}</p>}
                  </div>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div>
                    <label className="label">Contact Phone</label>
                    <input
                      type="tel"
                      value={formData.contact_phone}
                      onChange={(e) => setFormData(prev => ({ ...prev, contact_phone: e.target.value }))}
                      className="input"
                      placeholder="+1 (555) 123-4567"
                    />
                  </div>
                  <div>
                    <label className="label">Contact Email</label>
                    <input
                      type="email"
                      value={formData.contact_email}
                      onChange={(e) => setFormData(prev => ({ ...prev, contact_email: e.target.value }))}
                      className={clsx('input', formErrors.contact_email && 'border-danger-500 focus:border-danger-500 focus:ring-danger-500/20')}
                      placeholder="admin@hospital.org"
                    />
                    {formErrors.contact_email && <p className="text-xs text-danger-600 dark:text-danger-400 mt-1">{formErrors.contact_email}</p>}
                  </div>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div>
                    <label className="label">Bed Capacity</label>
                    <input
                      type="number"
                      min="0"
                      value={formData.bed_capacity}
                      onChange={(e) => setFormData(prev => ({ ...prev, bed_capacity: e.target.value }))}
                      className={clsx('input', formErrors.bed_capacity && 'border-danger-500 focus:border-danger-500 focus:ring-danger-500/20')}
                      placeholder="0"
                    />
                    {formErrors.bed_capacity && <p className="text-xs text-danger-600 dark:text-danger-400 mt-1">{formErrors.bed_capacity}</p>}
                  </div>
                  <div>
                    <label className="label">Departments</label>
                    <input
                      type="text"
                      value={formData.departments}
                      onChange={(e) => setFormData(prev => ({ ...prev, departments: e.target.value }))}
                      className="input"
                      placeholder="Emergency, Cardiology, Neurology (comma separated)"
                    />
                  </div>
                </div>

                <div className="flex justify-end gap-3 pt-4 border-t border-neutral-200 dark:border-neutral-700">
                  <button type="button" onClick={closeModal} className="btn-secondary">
                    Cancel
                  </button>
                  <button type="submit" className="btn-primary" disabled={submitting}>
                    {submitting ? 'Saving...' : (editingHospital ? 'Update' : 'Create')}
                  </button>
                </div>
              </form>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}