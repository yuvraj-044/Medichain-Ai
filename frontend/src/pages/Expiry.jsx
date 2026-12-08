import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  Clock,
  AlertTriangle,
  Search,
  Filter,
  RefreshCw,
  Download,
  Calendar,
  Package,
  Trash2,
  Eye,
} from 'lucide-react'
import { clsx } from 'clsx'
import { useExpiringBatches, useExpiryStats, useWasteReport } from '../hooks'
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
  Modal,
  ConfirmDialog,
} from '../components/common'
import { DateRangePicker } from '../components/forms'

export default function Expiry() {
  const navigate = useNavigate()

  const [filters, setFilters] = useState({
    hospital_id: '',
    medicine_id: '',
    expiry_risk: '',
    date_range: { start: null, end: null },
    page: 1,
    page_size: 20,
  })

  const [hospitals, setHospitals] = useState([])
  const [medicines, setMedicines] = useState([])
  const [loadingOptions, setLoadingOptions] = useState(true)
  const [showWasteReportModal, setShowWasteReportModal] = useState(false)
  const [wasteReport, setWasteReport] = useState(null)

  const {
    batches = [],
    pagination,
    loading,
    error,
    refresh,
    setPage,
    setPageSize,
  } = useExpiringBatches(filters)

  const { stats, loading: statsLoading, refresh: refreshStats } = useExpiryStats()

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

  const handleFilterChange = (key, value) => {
    setFilters(prev => ({ ...prev, [key]: value, page: 1 }))
  }

  const handleDateRangeChange = (range) => {
    handleFilterChange('date_range', range)
  }

  const handleGenerateWasteReport = async () => {
    try {
      const report = await useWasteReport.getWasteReport(filters)
      setWasteReport(report)
      setShowWasteReportModal(true)
    } catch (err) {
      console.error('Failed to generate waste report:', err)
    }
  }

  const columns = [
    { key: 'batch_number', header: 'Batch Number', sortable: true },
    { key: 'medicine_name', header: 'Medicine', sortable: true },
    { key: 'hospital_name', header: 'Hospital', sortable: true },
    { key: 'quantity', header: 'Quantity', sortable: true, align: 'right', render: (v) => v.toLocaleString() },
    { key: 'expiry_date', header: 'Expiry Date', sortable: true, render: (v) => new Date(v).toLocaleDateString() },
    { key: 'days_until_expiry', header: 'Days Until Expiry', sortable: true, align: 'center', render: (v, row) => {
      if (v < 0) return <span className="text-danger-600 dark:text-danger-400 font-bold">Expired ({Math.abs(v)}d)</span>
      if (v <= 7) return <span className="text-danger-600 dark:text-danger-400 font-bold">{v}d</span>
      if (v <= 30) return <span className="text-warning-600 dark:text-warning-400 font-bold">{v}d</span>
      return <span className="text-success-600 dark:text-success-400">{v}d</span>
    }},
    { key: 'risk_level', header: 'Risk Level', sortable: true, render: (v) => (
      <Badge variant={v?.toLowerCase()} dot>{v}</Badge>
    )},
    { key: 'unit_cost', header: 'Unit Cost', sortable: true, align: 'right', render: (v) => v ? `$${v.toFixed(2)}` : '—' },
    { key: 'total_value', header: 'Total Value', sortable: true, align: 'right', render: (_, row) => `$${((row.quantity || 0) * (row.unit_cost || 0)).toFixed(2)}` },
  ]

  if (loadingOptions) {
    return <PageSkeleton />
  }

  return (
    <div className="space-y-6">
      {/* Page header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-neutral-900 dark:text-white">Medicine Expiry Intelligence</h1>
          <p className="text-neutral-500 dark:text-neutral-400 mt-1">
            Track expiring batches and prevent medicine waste
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Button variant="outline" onClick={refresh} leftIcon={<RefreshCw className="w-4 h-4" />} disabled={loading}>
            Refresh
          </Button>
          <Button variant="outline" onClick={handleGenerateWasteReport} leftIcon={<Download className="w-4 h-4" />}>
            Waste Report
          </Button>
        </div>
      </div>

      {/* Summary stats */}
      <StatGrid columns={4}>
        <StatCard
          title="Expired"
          value={stats?.expired_count || 0}
          trend="up"
          change={stats?.expired_change || 0}
          icon={AlertTriangle}
          iconColor="danger"
        />
        <StatCard
          title="Critical (≤7 days)"
          value={stats?.critical_count || 0}
          trend="up"
          change={stats?.critical_change || 0}
          icon={Clock}
          iconColor="danger"
        />
        <StatCard
          title="Warning (≤30 days)"
          value={stats?.warning_count || 0}
          icon={Clock}
          iconColor="warning"
        />
        <StatCard
          title="Total at Risk Value"
          value={`$${((stats?.at_risk_value || 0) / 1000).toFixed(1)}K`}
          icon={Package}
          iconColor="info"
        />
      </StatGrid>

      {/* Filters */}
      <Card>
        <Card.Content className="pt-0">
          <div className="flex flex-col lg:flex-row gap-4">
            <DateRangePicker
              name="date_range"
              value={filters.date_range}
              onChange={handleDateRangeChange}
              placeholder="Select expiry range"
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
                { value: '', label: 'All Risks' },
                { value: 'expired', label: 'Expired' },
                { value: 'critical', label: 'Critical (≤7 days)' },
                { value: 'warning', label: 'Warning (≤30 days)' },
                { value: 'ok', label: 'OK (>30 days)' },
              ]}
              className="w-full lg:w-40"
            />
          </div>
        </Card.Content>
      </Card>

      {/* Expiring batches table */}
      <Card>
        <Card.Content className="pt-0">
          {loading ? (
            <TableSkeleton columns={columns.length} rows={5} />
          ) : batches.length === 0 ? (
            <EmptyState
              iconType="expiry"
              title="No expiring batches found"
              description="All batches are within safe expiry windows."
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
              striped={true}
              hoverable={true}
              emptyMessage="No batches match your criteria"
              rowClassName={(row) => {
                if (row.days_until_expiry < 0) return 'bg-danger-50 dark:bg-danger-900/20'
                if (row.days_until_expiry <= 7) return 'bg-warning-50 dark:bg-warning-900/20'
                return ''
              }}
            />
          )}
        </Card.Content>
      </Card>

      {/* Waste Report Modal */}
      <Modal
        isOpen={showWasteReportModal}
        onClose={() => setShowWasteReportModal(false)}
        title="Medicine Waste Report"
        subtitle="Estimated financial impact of expired and expiring medicines"
        size="lg"
        footer={
          <Button variant="secondary" onClick={() => setShowWasteReportModal(false)}>Close</Button>
        }
      >
        {wasteReport ? (
          <div className="space-y-6">
            <StatGrid columns={4}>
              <StatCard title="Expired Batches" value={wasteReport.expired_batches?.toLocaleString() || 0} icon={Trash2} iconColor="danger" />
              <StatCard title="Expired Quantity" value={wasteReport.expired_quantity?.toLocaleString() || 0} icon={Package} iconColor="danger" />
              <StatCard title="Expired Value" value={`$${(wasteReport.expired_value || 0).toLocaleString()}`} icon={<Trash2 className="w-6 h-6" />} iconColor="danger" />
              <StatCard title="Expiring Value (30d)" value={`$${(wasteReport.expiring_30d_value || 0).toLocaleString()}`} icon={<Clock className="w-6 h-6" />} iconColor="warning" />
            </StatGrid>

            {wasteReport.by_hospital && wasteReport.by_hospital.length > 0 && (
              <div>
                <h4 className="font-semibold text-neutral-900 dark:text-white mb-3">By Hospital</h4>
                <div className="overflow-x-auto">
                  <table className="w-full text-sm">
                    <thead>
                      <tr className="border-b border-neutral-200 dark:border-neutral-700">
                        <th className="px-4 py-2 text-left text-xs font-medium text-neutral-500 dark:text-neutral-400 uppercase">Hospital</th>
                        <th className="px-4 py-2 text-right text-xs font-medium text-neutral-500 dark:text-neutral-400 uppercase">Expired Qty</th>
                        <th className="px-4 py-2 text-right text-xs font-medium text-neutral-500 dark:text-neutral-400 uppercase">Expired Value</th>
                        <th className="px-4 py-2 text-right text-xs font-medium text-neutral-500 dark:text-neutral-400 uppercase">Expiring Value</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-neutral-200 dark:divide-neutral-700">
                      {wasteReport.by_hospital.map((h, i) => (
                        <tr key={i} className="hover:bg-neutral-50 dark:hover:bg-neutral-800/50">
                          <td className="px-4 py-2 text-neutral-700 dark:text-neutral-300">{h.hospital_name}</td>
                          <td className="px-4 py-2 text-right text-neutral-700 dark:text-neutral-300">{h.expired_quantity?.toLocaleString() || 0}</td>
                          <td className="px-4 py-2 text-right text-danger-600 dark:text-danger-400">${(h.expired_value || 0).toLocaleString()}</td>
                          <td className="px-4 py-2 text-right text-warning-600 dark:text-warning-400">${(h.expiring_30d_value || 0).toLocaleString()}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            )}
          </div>
        ) : (
          <div className="flex items-center justify-center h-64">
            <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary-500" />
          </div>
        )}
      </Modal>
    </div>
  )
}