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
  Pill,
  AlertTriangle,
  CheckCircle,
  XCircle,
} from 'lucide-react'
import { clsx } from 'clsx'
import { medicineService } from '../../services/medicineService'
import { formatNumber } from '../../utils/helpers'

const MEDICINE_FORMS = ['TABLET', 'CAPSULE', 'INJECTION', 'SYRUP', 'CREAM', 'OINTMENT', 'DROPS', 'INHALER', 'PATCH', 'SUPPOSITORY']
const MEDICINE_ROUTES = ['ORAL', 'INTRAVENOUS', 'INTRAMUSCULAR', 'SUBCUTANEOUS', 'TOPICAL', 'INHALATION', 'RECTAL', 'OPHTHALMIC', 'OTIC', 'NASAL']
const CONTROLLED_SCHEDULES = ['NONE', 'SCHEDULE_I', 'SCHEDULE_II', 'SCHEDULE_III', 'SCHEDULE_IV', 'SCHEDULE_V']

export default function MedicineList() {
  const navigate = useNavigate()
  const [medicines, setMedicines] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [pagination, setPagination] = useState({ page: 1, size: 20, total: 0, pages: 0 })
  const [filters, setFilters] = useState({ search: '', category: '', form: '', is_active: '' })
  const [showFilters, setShowFilters] = useState(false)
  const [showModal, setShowModal] = useState(false)
  const [editingMedicine, setEditingMedicine] = useState(null)
  const [formData, setFormData] = useState(initialFormData)
  const [formErrors, setFormErrors] = useState({})
  const [submitting, setSubmitting] = useState(false)

  const initialFormData = {
    generic_name: '',
    brand_name: '',
    strength: '',
    form: 'TABLET',
    route: 'ORAL',
    atc_code: '',
    category: 'GENERAL',
    storage_temp_min: '',
    storage_temp_max: '',
    cold_chain: false,
    controlled_schedule: 'NONE',
  }

  const fetchMedicines = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const params = {
        page: pagination.page,
        size: pagination.size,
        ...filters,
      }
      Object.keys(params).forEach(key => {
        if (params[key] === '' || params[key] === null || params[key] === undefined) {
          delete params[key]
        }
      })
      const data = await medicineService.list(params)
      setMedicines(data.data)
      setPagination(prev => ({
        ...prev,
        total: data.meta.total,
        pages: data.meta.pages,
      }))
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to fetch medicines')
    } finally {
      setLoading(false)
    }
  }, [pagination.page, pagination.size, filters])

  useEffect(() => {
    fetchMedicines()
  }, [fetchMedicines])

  const handleFilterChange = (key, value) => {
    setFilters(prev => ({ ...prev, [key]: value }))
    setPagination(prev => ({ ...prev, page: 1 }))
  }

  const handleSearch = (e) => {
    handleFilterChange('search', e.target.value)
  }

  const clearFilters = () => {
    setFilters({ search: '', category: '', form: '', is_active: '' })
    setPagination(prev => ({ ...prev, page: 1 }))
  }

  const openCreateModal = () => {
    setEditingMedicine(null)
    setFormData(initialFormData)
    setFormErrors({})
    setShowModal(true)
  }

  const openEditModal = (medicine) => {
    setEditingMedicine(medicine)
    setFormData({
      generic_name: medicine.generic_name,
      brand_name: medicine.brand_name || '',
      strength: medicine.strength,
      form: medicine.form,
      route: medicine.route,
      atc_code: medicine.atc_code || '',
      category: medicine.category,
      storage_temp_min: medicine.storage_temp_min?.toString() || '',
      storage_temp_max: medicine.storage_temp_max?.toString() || '',
      cold_chain: medicine.cold_chain,
      controlled_schedule: medicine.controlled_schedule,
    })
    setFormErrors({})
    setShowModal(true)
  }

  const closeModal = () => {
    setShowModal(false)
    setEditingMedicine(null)
    setFormData(initialFormData)
    setFormErrors({})
  }

  const validateForm = () => {
    const errors = {}
    if (!formData.generic_name.trim()) errors.generic_name = 'Generic name is required'
    if (!formData.strength.trim()) errors.strength = 'Strength is required'
    if (formData.storage_temp_min && (parseFloat(formData.storage_temp_min) < -80 || parseFloat(formData.storage_temp_min) > 50)) {
      errors.storage_temp_min = 'Temperature must be between -80°C and 50°C'
    }
    if (formData.storage_temp_max && (parseFloat(formData.storage_temp_max) < -80 || parseFloat(formData.storage_temp_max) > 50)) {
      errors.storage_temp_max = 'Temperature must be between -80°C and 50°C'
    }
    if (formData.storage_temp_min && formData.storage_temp_max && parseFloat(formData.storage_temp_min) > parseFloat(formData.storage_temp_max)) {
      errors.storage_temp_max = 'Max temperature must be greater than min temperature'
    }
    if (formData.atc_code && !/^[A-Z]\d{2}[A-Z]{2}\d{2}$/.test(formData.atc_code)) {
      errors.atc_code = 'ATC code format: A00AA00 (e.g., N02BE01)'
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
        generic_name: formData.generic_name.trim(),
        brand_name: formData.brand_name.trim() || null,
        strength: formData.strength.trim(),
        form: formData.form,
        route: formData.route,
        atc_code: formData.atc_code.trim() || null,
        category: formData.category.trim(),
        storage_temp_min: formData.storage_temp_min ? parseFloat(formData.storage_temp_min) : null,
        storage_temp_max: formData.storage_temp_max ? parseFloat(formData.storage_temp_max) : null,
        cold_chain: formData.cold_chain,
        controlled_schedule: formData.controlled_schedule,
      }

      if (editingMedicine) {
        await medicineService.update(editingMedicine.id, data)
      } else {
        await medicineService.create(data)
      }
      closeModal()
      fetchMedicines()
    } catch (err) {
      const detail = err.response?.data?.detail
      if (detail && typeof detail === 'object') {
        setFormErrors(detail)
      } else {
        setFormErrors({ submit: detail || 'Failed to save medicine' })
      }
    } finally {
      setSubmitting(false)
    }
  }

  const handleDelete = async (medicine) => {
    if (!window.confirm(`Are you sure you want to deactivate "${medicine.generic_name}"?`)) return
    try {
      await medicineService.delete(medicine.id)
      fetchMedicines()
    } catch (err) {
      alert(err.response?.data?.detail || 'Failed to deactivate medicine')
    }
  }

  const getStatusBadge = (isActive) => (
    <span className={clsx('badge', isActive ? 'badge-low' : 'badge-neutral')}>
      {isActive ? 'Active' : 'Inactive'}
    </span>
  )

  const getFormBadge = (form) => (
    <span className="badge badge-medium">{form}</span>
  )

  const getScheduleBadge = (schedule) => {
    if (schedule === 'NONE') return <span className="badge badge-neutral">None</span>
    return <span className="badge badge-high">{schedule.replace('_', ' ')}</span>
  }

  if (loading && medicines.length === 0) {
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
          <h1 className="text-2xl font-bold text-neutral-900 dark:text-white">Medicines</h1>
          <p className="text-neutral-500 dark:text-neutral-400 mt-1">
            Manage medicine catalog with ATC codes and storage requirements
          </p>
        </div>
        <button onClick={openCreateModal} className="btn-primary">
          <Plus className="w-4 h-4" />
          Add Medicine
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
                placeholder="Search medicines..."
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
                <label className="label">Category</label>
                <input
                  type="text"
                  value={filters.category}
                  onChange={(e) => handleFilterChange('category', e.target.value)}
                  className="input"
                  placeholder="Filter by category"
                />
              </div>
              <div className="flex-1 min-w-[200px]">
                <label className="label">Form</label>
                <select
                  value={filters.form}
                  onChange={(e) => handleFilterChange('form', e.target.value)}
                  className="input"
                >
                  <option value="">All Forms</option>
                  {MEDICINE_FORMS.map(form => (
                    <option key={form} value={form}>{form}</option>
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
              {filters.search || filters.category || filters.form || filters.is_active !== '' ? (
                <button onClick={clearFilters} className="btn-ghost">
                  Clear Filters
                </button>
              ) : null}
            </div>
          </div>
        )}
      </div>

      {/* Medicine table */}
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
                <th>Generic Name</th>
                <th>Brand Name</th>
                <th>Strength</th>
                <th>Form</th>
                <th>Route</th>
                <th>Category</th>
                <th>ATC Code</th>
                <th>Schedule</th>
                <th>Status</th>
                <th className="w-32">Actions</th>
              </tr>
            </thead>
            <tbody>
              {medicines.length === 0 ? (
                <tr>
                  <td colSpan={10} className="py-12 text-center">
                    <div className="empty-state">
                      <Pill className="empty-icon" />
                      <h3 className="empty-title">No medicines found</h3>
                      <p className="empty-description">
                        {filters.search || filters.category || filters.form || filters.is_active !== ''
                          ? 'Try adjusting your filters'
                          : 'Get started by adding your first medicine'}
                      </p>
                      <button onClick={openCreateModal} className="btn-primary">
                        <Plus className="w-4 h-4 mr-1" />
                        Add Medicine
                      </button>
                    </div>
                  </td>
                </tr>
              ) : (
                medicines.map(medicine => (
                  <tr key={medicine.id}>
                    <td>
                      <p className="font-medium text-neutral-900 dark:text-white">{medicine.generic_name}</p>
                    </td>
                    <td className="text-neutral-600 dark:text-neutral-400">
                      {medicine.brand_name || '—'}
                    </td>
                    <td className="text-neutral-700 dark:text-neutral-300">{medicine.strength}</td>
                    <td>{getFormBadge(medicine.form)}</td>
                    <td className="text-neutral-600 dark:text-neutral-400">{medicine.route}</td>
                    <td className="text-neutral-600 dark:text-neutral-400">{medicine.category}</td>
                    <td className="font-mono text-sm text-neutral-600 dark:text-neutral-400">
                      {medicine.atc_code || '—'}
                    </td>
                    <td>{getScheduleBadge(medicine.controlled_schedule)}</td>
                    <td>{getStatusBadge(medicine.is_active)}</td>
                    <td>
                      <div className="flex items-center gap-1">
                        <button
                          onClick={() => navigate(`/medicines/${medicine.id}`)}
                          className="p-2 rounded-lg text-neutral-500 hover:text-primary-600 hover:bg-primary-50 dark:hover:bg-primary-900/30 transition-colors"
                          title="View details"
                        >
                          <Eye className="w-4 h-4" />
                        </button>
                        <button
                          onClick={() => openEditModal(medicine)}
                          className="p-2 rounded-lg text-neutral-500 hover:text-primary-600 hover:bg-primary-50 dark:hover:bg-primary-900/30 transition-colors"
                          title="Edit"
                        >
                          <Edit className="w-4 h-4" />
                        </button>
                        {medicine.is_active && (
                          <button
                            onClick={() => handleDelete(medicine)}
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
              {formatNumber(pagination.total)} medicines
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
            <div className="relative bg-white dark:bg-neutral-900 rounded-lg shadow-xl max-w-3xl w-full max-h-[90vh] overflow-auto">
              <div className="p-5 border-b border-neutral-200 dark:border-neutral-700 flex items-center justify-between">
                <h2 className="text-lg font-semibold text-neutral-900 dark:text-white">
                  {editingMedicine ? 'Edit Medicine' : 'Add Medicine'}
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
                    <label className="label">Generic Name *</label>
                    <input
                      type="text"
                      value={formData.generic_name}
                      onChange={(e) => setFormData(prev => ({ ...prev, generic_name: e.target.value }))}
                      className={clsx('input', formErrors.generic_name && 'border-danger-500 focus:border-danger-500 focus:ring-danger-500/20')}
                      placeholder="e.g., Paracetamol"
                    />
                    {formErrors.generic_name && <p className="text-xs text-danger-600 dark:text-danger-400 mt-1">{formErrors.generic_name}</p>}
                  </div>
                  <div>
                    <label className="label">Brand Name</label>
                    <input
                      type="text"
                      value={formData.brand_name}
                      onChange={(e) => setFormData(prev => ({ ...prev, brand_name: e.target.value }))}
                      className="input"
                      placeholder="e.g., Tylenol"
                    />
                  </div>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                  <div>
                    <label className="label">Strength *</label>
                    <input
                      type="text"
                      value={formData.strength}
                      onChange={(e) => setFormData(prev => ({ ...prev, strength: e.target.value }))}
                      className={clsx('input', formErrors.strength && 'border-danger-500 focus:border-danger-500 focus:ring-danger-500/20')}
                      placeholder="e.g., 500mg"
                    />
                    {formErrors.strength && <p className="text-xs text-danger-600 dark:text-danger-400 mt-1">{formErrors.strength}</p>}
                  </div>
                  <div>
                    <label className="label">Form *</label>
                    <select
                      value={formData.form}
                      onChange={(e) => setFormData(prev => ({ ...prev, form: e.target.value }))}
                      className="input"
                    >
                      {MEDICINE_FORMS.map(f => (
                        <option key={f} value={f}>{f}</option>
                      ))}
                    </select>
                  </div>
                  <div>
                    <label className="label">Route *</label>
                    <select
                      value={formData.route}
                      onChange={(e) => setFormData(prev => ({ ...prev, route: e.target.value }))}
                      className="input"
                    >
                      {MEDICINE_ROUTES.map(r => (
                        <option key={r} value={r}>{r}</option>
                      ))}
                    </select>
                  </div>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                  <div>
                    <label className="label">ATC Code</label>
                    <input
                      type="text"
                      value={formData.atc_code}
                      onChange={(e) => setFormData(prev => ({ ...prev, atc_code: e.target.value.toUpperCase() }))}
                      className={clsx('input font-mono', formErrors.atc_code && 'border-danger-500 focus:border-danger-500 focus:ring-danger-500/20')}
                      placeholder="N02BE01"
                      maxLength={7}
                    />
                    {formErrors.atc_code && <p className="text-xs text-danger-600 dark:text-danger-400 mt-1">{formErrors.atc_code}</p>}
                    <p className="text-xs text-neutral-500 dark:text-neutral-400 mt-1">Format: A00AA00</p>
                  </div>
                  <div>
                    <label className="label">Category</label>
                    <input
                      type="text"
                      value={formData.category}
                      onChange={(e) => setFormData(prev => ({ ...prev, category: e.target.value }))}
                      className="input"
                      placeholder="e.g., ANALGESICS"
                    />
                  </div>
                  <div>
                    <label className="label">Controlled Schedule</label>
                    <select
                      value={formData.controlled_schedule}
                      onChange={(e) => setFormData(prev => ({ ...prev, controlled_schedule: e.target.value }))}
                      className="input"
                    >
                      {CONTROLLED_SCHEDULES.map(s => (
                        <option key={s} value={s}>{s === 'NONE' ? 'None' : s.replace('_', ' ')}</option>
                      ))}
                    </select>
                  </div>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                  <div>
                    <label className="label">Storage Temp Min (°C)</label>
                    <input
                      type="number"
                      step="0.1"
                      value={formData.storage_temp_min}
                      onChange={(e) => setFormData(prev => ({ ...prev, storage_temp_min: e.target.value }))}
                      className={clsx('input', formErrors.storage_temp_min && 'border-danger-500 focus:border-danger-500 focus:ring-danger-500/20')}
                      placeholder="e.g., 15"
                    />
                    {formErrors.storage_temp_min && <p className="text-xs text-danger-600 dark:text-danger-400 mt-1">{formErrors.storage_temp_min}</p>}
                  </div>
                  <div>
                    <label className="label">Storage Temp Max (°C)</label>
                    <input
                      type="number"
                      step="0.1"
                      value={formData.storage_temp_max}
                      onChange={(e) => setFormData(prev => ({ ...prev, storage_temp_max: e.target.value }))}
                      className={clsx('input', formErrors.storage_temp_max && 'border-danger-500 focus:border-danger-500 focus:ring-danger-500/20')}
                      placeholder="e.g., 30"
                    />
                    {formErrors.storage_temp_max && <p className="text-xs text-danger-600 dark:text-danger-400 mt-1">{formErrors.storage_temp_max}</p>}
                  </div>
                  <div className="flex items-end">
                    <label className="flex items-center gap-2 cursor-pointer w-full">
                      <input
                        type="checkbox"
                        checked={formData.cold_chain}
                        onChange={(e) => setFormData(prev => ({ ...prev, cold_chain: e.target.checked }))}
                        className="w-4 h-4 rounded border-neutral-300 text-primary-500 focus:ring-primary-500"
                      />
                      <span className="text-sm font-medium text-neutral-700 dark:text-neutral-300">Cold Chain Required</span>
                    </label>
                  </div>
                </div>

                <div className="flex justify-end gap-3 pt-4 border-t border-neutral-200 dark:border-neutral-700">
                  <button type="button" onClick={closeModal} className="btn-secondary">
                    Cancel
                  </button>
                  <button type="submit" className="btn-primary" disabled={submitting}>
                    {submitting ? 'Saving...' : (editingMedicine ? 'Update' : 'Create')}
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