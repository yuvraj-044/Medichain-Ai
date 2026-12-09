import { useState, useMemo } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  Building2,
  Search,
  RefreshCw,
  MapPin,
  BedDouble,
  Plus,
  ArrowUpRight,
} from 'lucide-react'
import { useHospitals } from '../../hooks'
import {
  Button,
  Input,
  Select,
  Badge,
  DataTable,
  EmptyState,
  PageSkeleton,
  Modal,
} from '../../components/common'
import toast from 'react-hot-toast'

export default function HospitalList() {
  const navigate = useNavigate()
  const [search, setSearch] = useState('')
  const [hospitalType, setHospitalType] = useState('')
  const [showCreateModal, setShowCreateModal] = useState(false)
  const [form, setForm] = useState({
    name: '',
    hospital_type: 'GENERAL',
    address: '',
    latitude: '40.7128',
    longitude: '-74.0060',
    contact_phone: '',
    contact_email: '',
    bed_capacity: '250',
  })

  const {
    hospitals = [],
    pagination,
    loading,
    refresh,
    create,
    creating,
    setPage,
    setPageSize,
  } = useHospitals({ page_size: 50 })

  const hospitalTypes = useMemo(() => {
    return [...new Set(hospitals.map((h) => h.hospital_type).filter(Boolean))]
  }, [hospitals])

  const filteredHospitals = useMemo(() => {
    const q = search.trim().toLowerCase()
    return hospitals.filter((h) => {
      const matchesSearch =
        !q ||
        h.name?.toLowerCase().includes(q) ||
        h.address?.toLowerCase().includes(q) ||
        h.hospital_type?.toLowerCase().includes(q)
      const matchesType = !hospitalType || h.hospital_type === hospitalType
      return matchesSearch && matchesType
    })
  }, [hospitals, search, hospitalType])

  const totalBeds = useMemo(
    () => hospitals.reduce((acc, h) => acc + (h.bed_capacity || 0), 0),
    [hospitals]
  )
  const activeCount = useMemo(
    () => hospitals.filter((h) => h.is_active).length,
    [hospitals]
  )

  const handleCreate = async (e) => {
    e.preventDefault()
    try {
      await create({
        name: form.name,
        hospital_type: form.hospital_type,
        address: form.address,
        latitude: parseFloat(form.latitude),
        longitude: parseFloat(form.longitude),
        contact_phone: form.contact_phone || undefined,
        contact_email: form.contact_email || undefined,
        bed_capacity: parseInt(form.bed_capacity, 10) || 100,
        departments: ['Emergency', 'ICU', 'Pharmacy'],
      })
      toast.success('Facility registered to network')
      setShowCreateModal(false)
      setForm({
        name: '',
        hospital_type: 'GENERAL',
        address: '',
        latitude: '40.7128',
        longitude: '-74.0060',
        contact_phone: '',
        contact_email: '',
        bed_capacity: '250',
      })
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Failed to create hospital')
    }
  }

  const columns = [
    {
      key: 'name',
      header: 'Facility',
      sortable: true,
      render: (v, row) => (
        <div>
          <div className="font-semibold text-neutral-900 dark:text-neutral-100 flex items-center gap-1.5">
            {v}
            <ArrowUpRight className="w-3.5 h-3.5 text-neutral-400" />
          </div>
          <div className="text-xs text-neutral-500 flex items-center gap-1 mt-0.5">
            <MapPin className="w-3 h-3" /> {row.address || 'Address not set'}
          </div>
        </div>
      ),
    },
    {
      key: 'hospital_type',
      header: 'Classification',
      sortable: true,
      render: (v) => <Badge variant="primary">{v || 'GENERAL'}</Badge>,
    },
    {
      key: 'bed_capacity',
      header: 'Beds',
      sortable: true,
      align: 'right',
      render: (v) => (
        <span className="font-mono tabular-nums font-medium">
          {(v || 0).toLocaleString()}
        </span>
      ),
    },
    {
      key: 'departments',
      header: 'Wards',
      render: (v) => (
        <span className="font-mono text-xs text-neutral-600 dark:text-neutral-400">
          {Array.isArray(v) ? `${v.length} depts` : '—'}
        </span>
      ),
    },
    {
      key: 'is_active',
      header: 'Status',
      sortable: true,
      render: (v) => (
        <Badge variant={v ? 'low' : 'neutral'}>{v ? 'ONLINE' : 'INACTIVE'}</Badge>
      ),
    },
    {
      key: 'contact_email',
      header: 'Dispatch Contact',
      render: (v, row) => (
        <div className="text-xs">
          <div className="text-neutral-800 dark:text-neutral-200">{v || '—'}</div>
          <div className="font-mono text-neutral-500">{row.contact_phone || ''}</div>
        </div>
      ),
    },
  ]

  if (loading && hospitals.length === 0) {
    return <PageSkeleton />
  }

  return (
    <div className="space-y-6">
      <div className="card p-5 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <div className="font-mono text-[11px] uppercase tracking-widest text-primary-500 dark:text-success-400">
            Facility Registry
          </div>
          <h1 className="font-display text-2xl font-bold mt-1">Hospital Network</h1>
          <p className="text-sm text-neutral-500 mt-0.5">
            {activeCount} active facilities · {totalBeds.toLocaleString()} total bed capacity
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Button variant="outline" size="sm" onClick={() => refresh()} leftIcon={<RefreshCw className="w-3.5 h-3.5" />}>
            Sync
          </Button>
          <Button size="sm" onClick={() => setShowCreateModal(true)} leftIcon={<Plus className="w-3.5 h-3.5" />}>
            Register Facility
          </Button>
        </div>
      </div>

      {/* Summary Strip */}
      <div className="grid grid-cols-1 sm:grid-cols-3 border border-neutral-200 dark:border-neutral-800 rounded-lg overflow-hidden bg-neutral-0 dark:bg-neutral-900 divide-y sm:divide-y-0 sm:divide-x divide-neutral-200 dark:divide-neutral-800">
        <div className="p-4 flex items-center justify-between">
          <div>
            <div className="font-mono text-[11px] uppercase text-neutral-500">Total Facilities</div>
            <div className="font-display text-2xl font-bold tabular-nums mt-1">{hospitals.length}</div>
          </div>
          <Building2 className="w-5 h-5 text-primary-500 dark:text-success-400" />
        </div>
        <div className="p-4 flex items-center justify-between">
          <div>
            <div className="font-mono text-[11px] uppercase text-neutral-500">Active Online</div>
            <div className="font-display text-2xl font-bold tabular-nums mt-1 text-success-600 dark:text-success-400">{activeCount}</div>
          </div>
          <Badge variant="low">OPERATIONAL</Badge>
        </div>
        <div className="p-4 flex items-center justify-between">
          <div>
            <div className="font-mono text-[11px] uppercase text-neutral-500">Network Bed Capacity</div>
            <div className="font-display text-2xl font-bold tabular-nums mt-1">{totalBeds.toLocaleString()}</div>
          </div>
          <BedDouble className="w-5 h-5 text-info-500" />
        </div>
      </div>

      {/* Filter Bar */}
      <div className="card p-4 flex flex-col sm:flex-row gap-3">
        <div className="flex-1">
          <Input
            placeholder="Search by hospital name, address, or type..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            leftIcon={<Search className="w-4 h-4" />}
          />
        </div>
        <div className="w-full sm:w-56">
          <Select
            value={hospitalType}
            onChange={(e) => setHospitalType(e.target.value)}
            options={[
              { value: '', label: 'All classifications' },
              ...hospitalTypes.map((t) => ({ value: t, label: t })),
            ]}
          />
        </div>
      </div>

      {/* Directory Table */}
      <div className="card overflow-hidden">
        {filteredHospitals.length > 0 ? (
          <DataTable
            columns={columns}
            data={filteredHospitals}
            loading={loading}
            pagination={pagination}
            onPageChange={setPage}
            onPageSizeChange={setPageSize}
            onRowClick={(row) => navigate(`/hospitals/${row.id}`)}
          />
        ) : (
          <div className="p-8">
            <EmptyState
              iconType="network"
              title="No matching hospitals"
              description="Adjust your search filter or register a new hospital."
            />
          </div>
        )}
      </div>

      <Modal
        isOpen={showCreateModal}
        onClose={() => setShowCreateModal(false)}
        title="Register Healthcare Facility"
        size="md"
      >
        <form onSubmit={handleCreate} className="space-y-4">
          <Input
            label="Hospital Name"
            required
            value={form.name}
            onChange={(e) => setForm({ ...form, name: e.target.value })}
            placeholder="e.g. St. Jude Regional Medical Center"
          />
          <div className="grid grid-cols-2 gap-3">
            <Select
              label="Classification"
              value={form.hospital_type}
              onChange={(e) => setForm({ ...form, hospital_type: e.target.value })}
              options={[
                { value: 'GENERAL', label: 'General' },
                { value: 'TEACHING', label: 'Teaching' },
                { value: 'SPECIALTY', label: 'Specialty' },
                { value: 'CHILDRENS', label: 'Childrens' },
                { value: 'REGIONAL', label: 'Regional' },
                { value: 'COMMUNITY', label: 'Community' },
              ]}
            />
            <Input
              label="Bed Capacity"
              type="number"
              required
              value={form.bed_capacity}
              onChange={(e) => setForm({ ...form, bed_capacity: e.target.value })}
            />
          </div>
          <Input
            label="Street Address"
            required
            value={form.address}
            onChange={(e) => setForm({ ...form, address: e.target.value })}
            placeholder="100 Clinical Plaza"
          />
          <div className="grid grid-cols-2 gap-3">
            <Input
              label="Latitude"
              type="number"
              step="any"
              required
              value={form.latitude}
              onChange={(e) => setForm({ ...form, latitude: e.target.value })}
            />
            <Input
              label="Longitude"
              type="number"
              step="any"
              required
              value={form.longitude}
              onChange={(e) => setForm({ ...form, longitude: e.target.value })}
            />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <Input
              label="Contact Email"
              type="email"
              value={form.contact_email}
              onChange={(e) => setForm({ ...form, contact_email: e.target.value })}
            />
            <Input
              label="Contact Phone"
              value={form.contact_phone}
              onChange={(e) => setForm({ ...form, contact_phone: e.target.value })}
            />
          </div>
          <div className="flex justify-end gap-2 pt-3 border-t border-neutral-200 dark:border-neutral-800">
            <Button type="button" variant="outline" onClick={() => setShowCreateModal(false)}>
              Cancel
            </Button>
            <Button type="submit" disabled={creating}>
              {creating ? 'Registering...' : 'Register Facility'}
            </Button>
          </div>
        </form>
      </Modal>
    </div>
  )
}
