import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  TrendingUp,
  AlertTriangle,
  Search,
  Filter,
  Plus,
  RefreshCw,
  Download,
  Calendar,
  Brain,
} from 'lucide-react'
import { clsx } from 'clsx'
import { useForecasts, useStockoutRisks, useNetworkRiskSummary, useCriticalShortages } from '../hooks'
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
} from '../components/common'
import { LineChart } from '../components/charts'
import { DateRangePicker } from '../components/forms'

export default function Forecasting() {
  const navigate = useNavigate()

  const [filters, setFilters] = useState({
    hospital_id: '',
    medicine_id: '',
    risk_level: '',
    date_range: { start: null, end: null },
    page: 1,
    page_size: 20,
  })

  const [hospitals, setHospitals] = useState([])
  const [medicines, setMedicines] = useState([])
  const [loadingOptions, setLoadingOptions] = useState(true)
  const [showGenerateModal, setShowGenerateModal] = useState(false)
  const [generateConfig, setGenerateConfig] = useState({
    hospital_id: '',
    medicine_ids: [],
    horizon_days: 30,
  })

  const {
    forecasts = [],
    pagination,
    loading,
    error,
    refresh,
    setPage,
    setPageSize,
    generate,
    generateAll,
    generating,
  } = useForecasts(filters)

  const { summary: riskSummary, loading: riskLoading, refresh: refreshRisk } = useNetworkRiskSummary()
  const { risks: criticalShortages, loading: criticalLoading } = useCriticalShortages({ limit: 10 })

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

  const handleGenerate = async () => {
    try {
      await generate(generateConfig)
      setShowGenerateModal(false)
    } catch (err) {
      console.error('Failed to generate forecast:', err)
    }
  }

  const columns = [
    { key: 'medicine_name', header: 'Medicine', sortable: true },
    { key: 'hospital_name', header: 'Hospital', sortable: true },
    { key: 'forecast_period', header: 'Period', sortable: true, render: (v) => `${v.start} to ${v.end}` },
    { key: 'predicted_consumption', header: 'Predicted Consumption', sortable: true, align: 'right', render: (v) => v.toLocaleString() },
    { key: 'confidence_level', header: 'Confidence', sortable: true, render: (v) => `${Math.round(v * 100)}%` },
    { key: 'risk_level', header: 'Risk Level', sortable: true, render: (v) => (
      <Badge variant={v?.toLowerCase()} dot>{v}</Badge>
    )},
    { key: 'created_at', header: 'Generated', sortable: true, render: (v) => new Date(v).toLocaleDateString() },
  ]

  if (loadingOptions) {
    return <PageSkeleton />
  }

  return (
    <div className="space-y-6">
      {/* Page header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-neutral-900 dark:text-white">Demand Forecasting</h1>
          <p className="text-neutral-500 dark:text-neutral-400 mt-1">
            AI-powered stockout predictions and demand forecasting
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Button variant="outline" onClick={refresh} leftIcon={<RefreshCw className="w-4 h-4" />} disabled={loading}>
            Refresh
          </Button>
          <Button onClick={() => setShowGenerateModal(true)} leftIcon={<Brain className="w-4 h-4" />} disabled={generating}>
            {generating ? 'Generating...' : 'Generate Forecast'}
          </Button>
        </div>
      </div>

      {/* Summary stats */}
      <StatGrid columns={4}>
        <StatCard
          title="Total Forecasts"
          value={pagination.total.toLocaleString()}
          icon={TrendingUp}
          iconColor="primary"
        />
        <StatCard
          title="Critical Shortages"
          value={riskSummary?.critical_count || 0}
          trend="up"
          change={riskSummary?.critical_change || 0}
          icon={AlertTriangle}
          iconColor="danger"
        />
        <StatCard
          title="High Risk Items"
          value={riskSummary?.high_count || 0}
          icon={AlertTriangle}
          iconColor="warning"
        />
        <StatCard
          title="Avg Confidence"
          value={`${Math.round((forecasts.reduce((sum, f) => sum + (f.confidence_level || 0), 0) / (forecasts.length || 1)) * 100)}%`}
          icon={Brain}
          iconColor="info"
        />
      </StatGrid>

      {/* Critical shortages alert */}
      {criticalShortages.length > 0 && (
        <Card className="border-danger-200 dark:border-danger-800">
          <Card.Header
            title="Critical Shortages Detected"
            subtitle={`${criticalShortages.length} items require immediate attention`}
            action={<AlertTriangle className="w-5 h-5 text-danger-500" />}
          />
          <Card.Content className="pt-0">
            <div className="overflow-x-auto">
              <table className="w-full">
                <thead>
                  <tr className="border-b border-neutral-200 dark:border-neutral-700">
                    <th className="px-4 py-3 text-left text-xs font-medium text-neutral-500 dark:text-neutral-400 uppercase tracking-wider">Medicine</th>
                    <th className="px-4 py-3 text-left text-xs font-medium text-neutral-500 dark:text-neutral-400 uppercase tracking-wider">Hospital</th>
                    <th className="px-4 py-3 text-left text-xs font-medium text-neutral-500 dark:text-neutral-400 uppercase tracking-wider">Days of Supply</th>
                    <th className="px-4 py-3 text-left text-xs font-medium text-neutral-500 dark:text-neutral-400 uppercase tracking-wider">Risk Level</th>
                    <th className="px-4 py-3 text-left text-xs font-medium text-neutral-500 dark:text-neutral-400 uppercase tracking-wider">Action</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-neutral-200 dark:divide-neutral-700">
                  {criticalShortages.slice(0, 5).map((risk, index) => (
                    <tr key={index} className="hover:bg-danger-50 dark:hover:bg-danger-900/20">
                      <td className="px-4 py-3 text-sm font-medium text-neutral-900 dark:text-white">{risk.medicine_name}</td>
                      <td className="px-4 py-3 text-sm text-neutral-700 dark:text-neutral-300">{risk.hospital_name}</td>
                      <td className="px-4 py-3 text-sm text-danger-600 dark:text-danger-400 font-medium">{risk.days_of_supply} days</td>
                      <td className="px-4 py-3 text-sm"><Badge variant="critical">Critical</Badge></td>
                      <td className="px-4 py-3 text-sm">
                        <Button variant="outline" size="sm">Transfer</Button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Card.Content>
        </Card>
      )}

      {/* Filters */}
      <Card>
        <Card.Content className="pt-0">
          <div className="flex flex-col lg:flex-row gap-4">
            <DateRangePicker
              name="date_range"
              value={filters.date_range}
              onChange={handleDateRangeChange}
              placeholder="Select date range"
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
              placeholder="Risk Level"
              value={filters.risk_level}
              onChange={(e) => handleFilterChange('risk_level', e.target.value)}
              options={[
                { value: '', label: 'All Levels' },
                { value: 'CRITICAL', label: 'Critical' },
                { value: 'HIGH', label: 'High' },
                { value: 'MEDIUM', label: 'Medium' },
                { value: 'LOW', label: 'Low' },
              ]}
              className="w-full lg:w-40"
            />
          </div>
        </Card.Content>
      </Card>

      {/* Forecasts table */}
      <Card>
        <Card.Content className="pt-0">
          {loading ? (
            <TableSkeleton columns={columns.length} rows={5} />
          ) : forecasts.length === 0 ? (
            <EmptyState
              iconType="forecast"
              title="No forecasts available"
              description="Generate forecasts to predict medicine demand and prevent stockouts."
              action={{ children: 'Generate Forecast', onClick: () => setShowGenerateModal(true) }}
              size="lg"
            />
          ) : (
            <DataTable
              columns={columns}
              data={forecasts}
              keyField="id"
              pagination={true}
              pageSize={filters.page_size}
              onPageChange={setPage}
              onPageSizeChange={setPageSize}
              sortable={true}
              searchable={false}
              onRowClick={(row) => navigate(`/forecasting/${row.id}`)}
              striped={true}
              hoverable={true}
              emptyMessage="No forecasts match your criteria"
            />
          )}
        </Card.Content>
      </Card>

      {/* Generate Forecast Modal */}
      <Modal
        isOpen={showGenerateModal}
        onClose={() => setShowGenerateModal(false)}
        title="Generate New Forecast"
        subtitle="Configure forecast parameters and generate predictions"
        size="lg"
        footer={
          <>
            <Button variant="secondary" onClick={() => setShowGenerateModal(false)}>Cancel</Button>
            <Button variant="primary" onClick={handleGenerate} loading={generating}>Generate</Button>
          </>
        }
      >
        <div className="space-y-4">
          <Select
            label="Hospital"
            name="hospital_id"
            value={generateConfig.hospital_id}
            onChange={(e) => setGenerateConfig(prev => ({ ...prev, hospital_id: e.target.value }))}
            options={hospitals.map(h => ({ value: h.id, label: h.name }))}
            placeholder="Select hospital (optional - all if empty)"
          />
          <div>
            <label className="block text-sm font-medium text-neutral-700 dark:text-neutral-300 mb-1.5">
              Medicines <span className="text-danger-500">*</span>
            </label>
            <select
              multiple
              value={generateConfig.medicine_ids}
              onChange={(e) => {
                const selected = Array.from(e.target.selectedOptions).map(o => o.value)
                setGenerateConfig(prev => ({ ...prev, medicine_ids: selected }))
              }}
              className="w-full px-4 py-2.5 border border-neutral-300 dark:border-neutral-600 rounded-lg bg-white dark:bg-neutral-800 text-neutral-900 dark:text-white min-h-[100px]"
            >
              {medicines.map(m => (
                <option key={m.id} value={m.id}>{m.name}</option>
              ))}
            </select>
            <p className="mt-1 text-sm text-neutral-500 dark:text-neutral-400">Hold Ctrl/Cmd to select multiple</p>
          </div>
          <Input
            label="Forecast Horizon (days)"
            type="number"
            name="horizon_days"
            value={generateConfig.horizon_days}
            onChange={(e) => setGenerateConfig(prev => ({ ...prev, horizon_days: parseInt(e.target.value) || 30 }))}
            min={7}
            max={365}
          />
        </div>
      </Modal>
    </div>
  )
}