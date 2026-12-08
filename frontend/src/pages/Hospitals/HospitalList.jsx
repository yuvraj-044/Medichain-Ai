import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  Building2,
  Search,
  Filter,
  Plus,
  RefreshCw,
  MapPin,
  Users,
  Building,
  Eye,
  Edit,
  MoreVertical,
} from 'lucide-react'
import { clsx } from 'clsx'
import { useHospitals } from '../../hooks'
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
} from '../../components/common'

export default function HospitalList() {
  const navigate = useNavigate()
  const [filters, setFilters] = useState({
    search: '',
    type: '',
    region: '',
    status: '',
    page: 1,
    page_size: 20,
  })
  const [regions, setRegions] = useState([])
  const [loadingOptions, setLoadingOptions] = useState(true)
  const [selectedHospital, setSelectedHospital] = useState(null)
  const [showDeleteConfirm, setShowDeleteConfirm] = useState(false)

  const {
    hospitals = [],
    pagination,
    loading,
    error,
    refresh,
    delete: deleteHospital,
    setPage,
    setPageSize,
  } = useHospitals(filters)

  useEffect(() => {
    const fetchRegions = async () => {
      // Extract unique regions from hospitals
      const uniqueRegions = [...new Set(hospitals.map(h => h.region).filter(Boolean))]
      setRegions(uniqueRegions)
      setLoadingOptions(false)
    }
    fetchRegions()
  }, [hospitals])

  const handleFilterChange = (key, value) => {
    setFilters(prev => ({ ...prev, [key]: value, page: 1 }))
  }

  const handleSearch = (e) => {
    handleFilterChange('search', e.target.value)
  }

  const handleDelete = async () => {
    if (selectedHospital) {
      try {
        await deleteHospital(selectedHospital.id)
        setShowDeleteConfirm(false)
        setSelectedHospital(null)
      } catch (err) {
        console.error('Failed to delete hospital:', err)
      }
    }
  }

  const columns = [
    { key: 'name', header: 'Hospital', sortable: true, render: (v, row) => (
      <div>
        <p className="font-medium text-neutral-900 dark:text-white">{v}</p>
        <p className="text-sm text-neutral-500 dark:text-neutral-400">{row.city}, {row.state}</p>
      </div>
    )},
    { key: 'type', header: 'Type', sortable: true, render: (v) => (
      <Badge variant="outline" size="sm">{v || 'General'}</Badge>
    )},
    { key: 'region', header: 'Region', sortable: true },
    { key: 'bed_capacity', header: 'Beds', sortable: true, align: 'right', render: (v) => v?.toLocaleString() || '—' },
    { key: 'is_active', header: 'Status', sortable: true, render: (v) => (
      <Badge variant={v ? 'success' : 'neutral'} dot>{v ? 'Active' : 'Inactive'}</Badge>
    )},
    { key: 'contact_email', header: 'Contact', sortable: false, render: (v, row) => (
      <div className="text-sm">
        {row.contact_email && <p>{row.contact_email}</p>}
        {row.contact_phone && <p className="text-neutral-500 dark:text-neutral-400">{row.contact_phone}</p>}
      </div>
    )},
  ]

  const handleRowClick = (row) => {
    navigate(`/hospitals/${row.id}`)
  }

  if (loadingOptions) {
    return <PageSkeleton />
  }

  const hasActiveFilters = Object.values(filters).some(v => v && v !== '')

  return (
    <div className="space-y-6">
      {/* Page header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-neutral-900 dark:text-white">Hospital Management</h1>
          <p className="text-neutral-500 dark:text-neutral-400 mt-1">
            Manage healthcare facilities in your network
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Button variant="outline" onClick={refresh} leftIcon={<RefreshCw className="w-4 h-4" />}>
            Refresh
          </Button>
          <Button onClick={() => navigate('/hospitals/new')} leftIcon={<Plus className="w-4 h-4" />}>
            Add Hospital
          </Button>
        </div>
      </div>

      {/* Summary stats */}
      <StatGrid columns={4}>
        <StatCard
          title="Total Hospitals"
          value={pagination.total.toLocaleString()}
          icon={Building2}
          iconColor="primary"
        />
        <StatCard
          title="Active"
          value={hospitals.filter(h => h.is_active).length}
          icon={Building2}
          iconColor="success"
        />
        <StatCard
          title="Total Beds"
          value={hospitals.reduce((sum, h) => sum + (h.bed_capacity || 0), 0).toLocaleString()}
          icon={Users}
          iconColor="info"
        />
        <StatCard
          title="Regions"
          value={regions.length}
          icon={MapPin}
          iconColor="warning"
        />
      </StatGrid>

      {/* Filters */}
      <Card>
        <Card.Content className="pt-0">
          <div className="flex flex-col lg:flex-row gap-4">
            <Input
              placeholder="Search hospitals..."
              value={filters.search}
              onChange={handleSearch}
              leftIcon={<Search className="w-4 h-4" />}
              className="flex-1"
            />
            <Select
              placeholder="All Types"
              value={filters.type}
              onChange={(e) => handleFilterChange('type', e.target.value)}
              options={[
                { value: '', label: 'All Types' },
                { value: 'General', label: 'General' },
                { value: 'Specialty', label: 'Specialty' },
                { value: 'Teaching', label: 'Teaching' },
                { value: 'Community', label: 'Community' },
                { value: 'Rural', label: 'Rural' },
              ]}
              className="w-full lg:w-40"
            />
            <Select
              placeholder="All Regions"
              value={filters.region}
              onChange={(e) => handleFilterChange('region', e.target.value)}
              options={regions.map(r => ({ value: r, label: r }))}
              className="w-full lg:w-40"
            />
            <Select
              placeholder="Status"
              value={filters.status}
              onChange={(e) => handleFilterChange('status', e.target.value)}
              options={[
                { value: '', label: 'All Status' },
                { value: 'true', label: 'Active' },
                { value: 'false', label: 'Inactive' },
              ]}
              className="w-full lg:w-32"
            />
            {hasActiveFilters && (
              <Button variant="ghost" size="sm" onClick={() => setFilters({ search: '', type: '', region: '', status: '', page: 1, page_size: 20 })} leftIcon={<Filter className="w-4 h-4" />}>
                Clear
              </Button>
            )}
          </div>
        </Card.Content>
      </Card>

      {/* Hospital table */}
      <Card>
        <Card.Content className="pt-0">
          {loading ? (
            <TableSkeleton columns={columns.length} rows={5} />
          ) : hospitals.length === 0 ? (
            <EmptyState
              iconType="network"
              title="No hospitals found"
              description={hasActiveFilters ? 'Try adjusting your filters' : 'Add your first hospital to get started'}
              action={!hasActiveFilters ? { children: 'Add Hospital', onClick: () => navigate('/hospitals/new') } : undefined}
              size="lg"
            />
          ) : (
            <DataTable
              columns={columns}
              data={hospitals}
              keyField="id"
              pagination={true}
              pageSize={filters.page_size}
              onPageChange={setPage}
              onPageSizeChange={setPageSize}
              sortable={true}
              searchable={false}
              onRowClick={handleRowClick}
              striped={true}
              hoverable={true}
              emptyMessage="No hospitals match your criteria"
              rowActions={hospitals.map(row => [
                { label: 'View', icon: Eye, onClick: (row) => navigate(`/hospitals/${row.id}`), variant: 'outline' },
                { label: 'Edit', icon: Edit, onClick: (row) => navigate(`/hospitals/${row.id}/edit`), variant: 'outline' },
                { label: 'Delete', icon: MoreVertical, onClick: (row) => { setSelectedHospital(row); setShowDeleteConfirm(true); }, variant: 'danger' },
              ])}
            />
          )}
        </Card.Content>
      </Card>

      {/* Delete Confirm Dialog */}
      <ConfirmDialog
        isOpen={showDeleteConfirm}
        onClose={() => { setShowDeleteConfirm(false); setSelectedHospital(null); }}
        onConfirm={handleDelete}
        loading={false}
        title="Delete Hospital"
        message={`Are you sure you want to delete "${selectedHospital?.name}"? This action cannot be undone.`}
        confirmText="Delete"
        variant="danger"
      />
    </div>
  )
}