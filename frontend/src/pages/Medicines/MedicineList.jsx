import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  Pill,
  Search,
  Filter,
  Plus,
  RefreshCw,
  Tag,
  FlaskConical,
  Eye,
  Edit,
  MoreVertical,
} from 'lucide-react'
import { clsx } from 'clsx'
import { useMedicines } from '../../hooks'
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

export default function MedicineList() {
  const navigate = useNavigate()
  const [filters, setFilters] = useState({
    search: '',
    category: '',
    atc_level1: '',
    status: '',
    page: 1,
    page_size: 20,
  })
  const [categories, setCategories] = useState([])
  const [atcCodes, setAtcCodes] = useState([])
  const [loadingOptions, setLoadingOptions] = useState(true)
  const [selectedMedicine, setSelectedMedicine] = useState(null)
  const [showDeleteConfirm, setShowDeleteConfirm] = useState(false)

  const {
    medicines = [],
    pagination,
    loading,
    error,
    refresh,
    delete: deleteMedicine,
    setPage,
    setPageSize,
  } = useMedicines(filters)

  useEffect(() => {
    const fetchOptions = async () => {
      const uniqueCategories = [...new Set(medicines.map(m => m.category).filter(Boolean))]
      const uniqueAtc = [...new Set(medicines.map(m => m.atc_code?.charAt(0)).filter(Boolean))]
      setCategories(uniqueCategories)
      setAtcCodes(uniqueAtc)
      setLoadingOptions(false)
    }
    fetchOptions()
  }, [medicines])

  const handleFilterChange = (key, value) => {
    setFilters(prev => ({ ...prev, [key]: value, page: 1 }))
  }

  const handleSearch = (e) => {
    handleFilterChange('search', e.target.value)
  }

  const handleDelete = async () => {
    if (selectedMedicine) {
      try {
        await deleteMedicine(selectedMedicine.id)
        setShowDeleteConfirm(false)
        setSelectedMedicine(null)
      } catch (err) {
        console.error('Failed to delete medicine:', err)
      }
    }
  }

  const columns = [
    { key: 'name', header: 'Medicine', sortable: true, render: (v, row) => (
      <div>
        <p className="font-medium text-neutral-900 dark:text-white">{v}</p>
        {row.generic_name && row.generic_name !== v && (
          <p className="text-sm text-neutral-500 dark:text-neutral-400">Generic: {row.generic_name}</p>
        )}
      </div>
    )},
    { key: 'category', header: 'Category', sortable: true, render: (v) => (
      <Badge variant="outline" size="sm">{v || '—'}</Badge>
    )},
    { key: 'atc_code', header: 'ATC Code', sortable: true, render: (v) => (
      <span className="font-mono text-sm">{v || '—'}</span>
    )},
    { key: 'unit', header: 'Unit', sortable: true, render: (v) => (
      <Badge variant="neutral" size="sm">{v || '—'}</Badge>
    )},
    { key: 'is_controlled', header: 'Controlled', sortable: true, render: (v) => (
      <Badge variant={v ? 'warning' : 'success'} size="sm" dot>{v ? 'Yes' : 'No'}</Badge>
    )},
    { key: 'requires_cold_chain', header: 'Cold Chain', sortable: true, render: (v) => (
      <Badge variant={v ? 'info' : 'success'} size="sm" dot>{v ? 'Yes' : 'No'}</Badge>
    )},
  ]

  const handleRowClick = (row) => {
    navigate(`/medicines/${row.id}`)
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
          <h1 className="text-2xl font-bold text-neutral-900 dark:text-white">Medicine Catalog</h1>
          <p className="text-neutral-500 dark:text-neutral-400 mt-1">
            Manage medicines with ATC codes and properties
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Button variant="outline" onClick={refresh} leftIcon={<RefreshCw className="w-4 h-4" />}>
            Refresh
          </Button>
          <Button onClick={() => navigate('/medicines/new')} leftIcon={<Plus className="w-4 h-4" />}>
            Add Medicine
          </Button>
        </div>
      </div>

      {/* Summary stats */}
      <StatGrid columns={4}>
        <StatCard
          title="Total Medicines"
          value={pagination.total.toLocaleString()}
          icon={Pill}
          iconColor="primary"
        />
        <StatCard
          title="Controlled Substances"
          value={medicines.filter(m => m.is_controlled).length}
          icon={Shield}
          iconColor="warning"
        />
        <StatCard
          title="Cold Chain Required"
          value={medicines.filter(m => m.requires_cold_chain).length}
          icon={FlaskConical}
          iconColor="info"
        />
        <StatCard
          title="Categories"
          value={categories.length}
          icon={Tag}
          iconColor="success"
        />
      </StatGrid>

      {/* Filters */}
      <Card>
        <Card.Content className="pt-0">
          <div className="flex flex-col lg:flex-row gap-4">
            <Input
              placeholder="Search medicines..."
              value={filters.search}
              onChange={handleSearch}
              leftIcon={<Search className="w-4 h-4" />}
              className="flex-1"
            />
            <Select
              placeholder="All Categories"
              value={filters.category}
              onChange={(e) => handleFilterChange('category', e.target.value)}
              options={categories.map(c => ({ value: c, label: c }))}
              className="w-full lg:w-40"
            />
            <Select
              placeholder="ATC Level 1"
              value={filters.atc_level1}
              onChange={(e) => handleFilterChange('atc_level1', e.target.value)}
              options={[
                { value: '', label: 'All' },
                { value: 'A', label: 'A - Alimentary Tract' },
                { value: 'B', label: 'B - Blood' },
                { value: 'C', label: 'C - Cardiovascular' },
                { value: 'D', label: 'D - Dermatologicals' },
                { value: 'G', label: 'G - Genito Urinary' },
                { value: 'H', label: 'H - Systemic Hormonal' },
                { value: 'J', label: 'J - Antiinfectives' },
                { value: 'L', label: 'L - Antineoplastic' },
                { value: 'M', label: 'M - Musculo-skeletal' },
                { value: 'N', label: 'N - Nervous System' },
                { value: 'P', label: 'P - Antiparasitic' },
                { value: 'R', label: 'R - Respiratory' },
                { value: 'S', label: 'S - Sensory Organs' },
                { value: 'V', label: 'V - Various' },
              ]}
              className="w-full lg:w-48"
            />
            <Select
              placeholder="Status"
              value={filters.status}
              onChange={(e) => handleFilterChange('status', e.target.value)}
              options={[
                { value: '', label: 'All Status' },
                { value: 'active', label: 'Active' },
                { value: 'inactive', label: 'Inactive' },
              ]}
              className="w-full lg:w-32"
            />
            {hasActiveFilters && (
              <Button variant="ghost" size="sm" onClick={() => setFilters({ search: '', category: '', atc_level1: '', status: '', page: 1, page_size: 20 })} leftIcon={<Filter className="w-4 h-4" />}>
                Clear
              </Button>
            )}
          </div>
        </Card.Content>
      </Card>

      {/* Medicine table */}
      <Card>
        <Card.Content className="pt-0">
          {loading ? (
            <TableSkeleton columns={columns.length} rows={5} />
          ) : medicines.length === 0 ? (
            <EmptyState
              iconType="medicine"
              title="No medicines found"
              description={hasActiveFilters ? 'Try adjusting your filters' : 'Add your first medicine to get started'}
              action={!hasActiveFilters ? { children: 'Add Medicine', onClick: () => navigate('/medicines/new') } : undefined}
              size="lg"
            />
          ) : (
            <DataTable
              columns={columns}
              data={medicines}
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
              emptyMessage="No medicines match your criteria"
              rowActions={medicines.map(row => [
                { label: 'View', icon: Eye, onClick: (row) => navigate(`/medicines/${row.id}`), variant: 'outline' },
                { label: 'Edit', icon: Edit, onClick: (row) => navigate(`/medicines/${row.id}/edit`), variant: 'outline' },
                { label: 'Delete', icon: MoreVertical, onClick: (row) => { setSelectedMedicine(row); setShowDeleteConfirm(true); }, variant: 'danger' },
              ])}
            />
          )}
        </Card.Content>
      </Card>

      {/* Delete Confirm Dialog */}
      <ConfirmDialog
        isOpen={showDeleteConfirm}
        onClose={() => { setShowDeleteConfirm(false); setSelectedMedicine(null); }}
        onConfirm={handleDelete}
        loading={false}
        title="Delete Medicine"
        message={`Are you sure you want to delete "${selectedMedicine?.name}"? This action cannot be undone.`}
        confirmText="Delete"
        variant="danger"
      />
    </div>
  )
}