import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  Package,
  Search,
  Filter,
  Plus,
  Download,
  RefreshCw,
  AlertTriangle,
  Clock,
  Pill,
  Building2,
} from 'lucide-react'
import { clsx } from 'clsx'
import { useInventoryBatches, useInventorySummary } from '../hooks'
import { hospitalService, medicineService } from '../services'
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
} from '../components/common'
import { Modal } from '../components/common'

export default function Inventory() {
  const navigate = useNavigate()

  // Filters
  const [filters, setFilters] = useState({
    hospital_id: '',
    medicine_id: '',
    status: '',
    expiry_risk: '',
    search: '',
    page: 1,
    page_size: 20,
  })

  const [hospitals, setHospitals] = useState([])
  const [medicines, setMedicines] = useState([])
  const [loadingOptions, setLoadingOptions] = useState(true)

  // Fetch data
  const {
    batches = [],
    pagination,
    loading,
    error,
    refresh,
    setPage,
    setPageSize,
  } = useInventoryBatches(filters)

  const { summary, loading: summaryLoading } = useInventorySummary()

  // Fetch filter options
  useEffect(() => {
    const fetchOptions = async () => {
      setLoadingOptions(true)
      try {
        const [hospitalsRes, medicinesRes] = await Promise.all([
          hospitalService.list({ page_size: 1000 }),
          medicineService.list({ page_size: 1000 }),
        ])
        setHospitals(hospitalsRes.data || hospitalsRes)
        setMedicines(medicinesRes.data || medicinesRes)
      } catch (err) {
        console.error('Failed to fetch options:', err)
      } finally {
        setLoadingOptions(false)
      }
    }
    fetchOptions()
  }, [])

  // Handle filter changes
  const handleFilterChange = (key, value) => {
    setFilters(prev => ({ ...prev, [key]: value, page: 1 }))
  }

  const handleSearch = (e) => {
    handleFilterChange('search', e.target.value)
  }

  const clearFilters = () => {
    setFilters({
      hospital_id: '',
      medicine_id: '',
      status: '',
      expiry_risk: '',
      search: '',
      page: 1,
      page_size: 20,
    })
  }

  const hasActiveFilters = Object.values(filters).some(v => v && v !== '')

  // Columns for DataTable
  const columns = [
    { key: 'batch_number', header: 'Batch Number', sortable: true },
    { key: 'medicine_name', header: 'Medicine', sortable: true },
    { key: 'hospital_name', header: 'Hospital', sortable: true },
    { key: 'quantity', header: 'Quantity', sortable: true, align: 'right', render: (v) => v.toLocaleString() },
    { key: 'expiry_date', header: 'Expiry Date', sortable: true, render: (v) => new Date(v).toLocaleDateString() },
    { key: 'status', header: 'Status', sortable: false, render: (_, row) => {
      const today = new Date()
      today.setHours(0, 0, 0, 0)
      const expiry = new Date(row.expiry_date)
      const daysUntilExpiry = Math.ceil((expiry - today) / (1000 * 60 * 60 * 24))

      if (daysUntilExpiry < 0) {
        return <Badge variant="danger" dot>Expired</Badge>
      } else if (daysUntilExpiry <= 30) {
        return <Badge variant="warning" dot>Expires in {daysUntilExpiry}d</Badge>
      } else if (row.quantity <= (row.safety_stock || 0)) {
        return <Badge variant="high" dot>Low Stock</Badge>
      } else {
        return <Badge variant="low" dot>OK</Badge>
      }
    }},
    { key: 'unit_cost', header: 'Unit Cost', sortable: true, align: 'right', render: (v) => v ? `$${v.toFixed(2)}` : '—' },
  ]

  const handleRowClick = (row) => {
    navigate(`/inventory/${row.id}`)
  }

  if (loadingOptions) {
    return <PageSkeleton />
  }

  return (
    <div className="space-y-6">
      {/* Page header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-neutral-900 dark:text-white">Inventory Management</h1>
          <p className="text-neutral-500 dark:text-neutral-400 mt-1">
            Track batch-level inventory across all hospitals
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Button variant="outline" onClick={refresh} leftIcon={<RefreshCw className="w-4 h-4" />}>
            Refresh
          </Button>
          <Button onClick={() => navigate('/inventory/new')} leftIcon={<Plus className="w-4 h-4" />}>
            Add Batch
          </Button>
        </div>
      </div>

      {/* Summary stats */}
      <StatGrid columns={4}>
        <StatCard
          title="Total Batches"
          value={(summary?.total_batches || 0).toLocaleString()}
          icon={Package}
          iconColor="primary"
        />
        <StatCard
          title="Total Quantity"
          value={(summary?.total_quantity || 0).toLocaleString()}
          icon={Package}
          iconColor="success"
        />
        <StatCard
          title="Low Stock Alerts"
          value={(summary?.low_stock_count || 0).toLocaleString()}
          trend="up"
          change={summary?.low_stock_change || 0}
          icon={AlertTriangle}
          iconColor="danger"
        />
        <StatCard
          title="Expiring Soon"
          value={(summary?.expiring_30_days || 0).toLocaleString()}
          trend="up"
          change={summary?.expiring_change || 0}
          icon={Clock}
          iconColor="warning"
        />
      </StatGrid>

      {/* Filters */}
      <Card>
        <Card.Content className="pt-0">
          <div className="flex flex-col lg:flex-row gap-4">
            <Input
              placeholder="Search batches, medicines, hospitals..."
              value={filters.search}
              onChange={handleSearch}
              leftIcon={<Search className="w-4 h-4" />}
              className="flex-1"
            />
            <Select
              placeholder="All Hospitals"
              value={filters.hospital_id}
              onChange={(e) => handleFilterChange('hospital_id', e.target.value)}
              options={hospitals.map(h => ({ value: h.id, label: h.name }))}
              className="w-full lg:w-48"
            />
            <Select
              placeholder="All Medicines"
              value={filters.medicine_id}
              onChange={(e) => handleFilterChange('medicine_id', e.target.value)}
              options={medicines.map(m => ({ value: m.id, label: m.name }))}
              className="w-full lg:w-48"
            />
            <Select
              placeholder="Expiry Risk"
              value={filters.expiry_risk}
              onChange={(e) => handleFilterChange('expiry_risk', e.target.value)}
              options={[
                { value: '', label: 'All' },
                { value: 'expired', label: 'Expired' },
                { value: 'critical', label: 'Critical (≤7 days)' },
                { value: 'warning', label: 'Warning (≤30 days)' },
                { value: 'ok', label: 'OK (>30 days)' },
              ]}
              className="w-full lg:w-40"
            />
            {hasActiveFilters && (
              <Button variant="ghost" size="sm" onClick={clearFilters} leftIcon={<Filter className="w-4 h-4" />}>
                Clear
              </Button>
            )}
          </div>
        </Card.Content>
      </Card>

      {/* Batch table */}
      <Card>
        <Card.Content className="pt-0">
          {loading ? (
            <TableSkeleton columns={columns.length} rows={5} />
          ) : batches.length === 0 ? (
            <EmptyState
              iconType="medicine"
              title="No batches found"
              description={hasActiveFilters ? 'Try adjusting your filters' : 'Add your first inventory batch to get started'}
              action={!hasActiveFilters ? { children: 'Add Batch', onClick: () => navigate('/inventory/new') } : undefined}
              size="lg"
            />
          ) : (
            <DataTable
              columns={columns}
              data={batches}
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
              emptyMessage="No batches match your criteria"
            />
          )}
        </Card.Content>
      </Card>
    </div>
  )
}