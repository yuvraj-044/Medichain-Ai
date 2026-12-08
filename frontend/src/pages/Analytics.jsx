import { useState, useEffect } from 'react'
import {
  BarChart2,
  TrendingUp,
  TrendingDown,
  Download,
  RefreshCw,
  Calendar,
  Filter,
  Package,
  Building2,
  Pill,
  DollarSign,
  Users,
  Clock,
  AlertTriangle,
} from 'lucide-react'
import { clsx } from 'clsx'
import { useDashboardAnalytics, useNetworkOverview, useConsumptionAnalytics, useInventoryAnalytics, useFinancialAnalytics } from '../hooks'
import {
  Card,
  Button,
  Select,
  Badge,
  DataTable,
  EmptyState,
  PageSkeleton,
  StatCard,
  StatGrid,
  Modal,
  Tabs,
  TabList,
  Tab,
  TabPanel,
} from '../components/common'
import { DateRangePicker } from '../components/forms'
import { LineChart, BarChart, PieChart, AreaChart } from '../components/charts'

export default function Analytics() {
  const [dateRange, setDateRange] = useState({ start: null, end: null })
  const [granularity, setGranularity] = useState('daily')
  const [activeReport, setActiveReport] = useState('overview')

  const { analytics: overview, loading: overviewLoading, refresh: refreshOverview } = useDashboardAnalytics({ date_range: dateRange, granularity })
  const { overview: network, loading: networkLoading } = useNetworkOverview({ date_range: dateRange })
  const { data: consumption, loading: consumptionLoading } = useConsumptionAnalytics({ date_range: dateRange, granularity })
  const { data: inventory, loading: inventoryLoading } = useInventoryAnalytics({ date_range: dateRange })
  const { data: financial, loading: financialLoading } = useFinancialAnalytics({ date_range: dateRange })

  const loading = overviewLoading || networkLoading || consumptionLoading || inventoryLoading || financialLoading

  const handleDateRangeChange = (range) => {
    setDateRange(range)
  }

  const handleExport = async (type) => {
    try {
      // This would call the export API
      console.log('Exporting', type)
    } catch (err) {
      console.error('Export failed:', err)
    }
  }

  const reports = [
    { id: 'overview', label: 'Overview', icon: BarChart2 },
    { id: 'network', label: 'Network', icon: Building2 },
    { id: 'consumption', label: 'Consumption', icon: Pill },
    { id: 'inventory', label: 'Inventory', icon: Package },
    { id: 'financial', label: 'Financial', icon: DollarSign },
  ]

  if (loading) {
    return <PageSkeleton />
  }

  return (
    <div className="space-y-6">
      {/* Page header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-neutral-900 dark:text-white">Analytics & Reporting</h1>
          <p className="text-neutral-500 dark:text-neutral-400 mt-1">
            Comprehensive insights across the hospital network
          </p>
        </div>
        <div className="flex items-center gap-2">
          <DateRangePicker
            name="date_range"
            value={dateRange}
            onChange={handleDateRangeChange}
            placeholder="Select date range"
            presets={[
              { label: 'Last 7 days', days: 7 },
              { label: 'Last 30 days', days: 30 },
              { label: 'Last 90 days', days: 90 },
              { label: 'This year', days: 365 },
            ]}
            className="w-48"
          />
          <Select
            value={granularity}
            onChange={(e) => setGranularity(e.target.value)}
            options={[
              { value: 'daily', label: 'Daily' },
              { value: 'weekly', label: 'Weekly' },
              { value: 'monthly', label: 'Monthly' },
            ]}
            className="w-32"
          />
          <Button variant="outline" onClick={() => refreshOverview()} leftIcon={<RefreshCw className="w-4 h-4" />}>
            Refresh
          </Button>
          <Button variant="outline" onClick={() => handleExport('pdf')} leftIcon={<Download className="w-4 h-4" />}>
            Export PDF
          </Button>
        </div>
      </div>

      {/* Report tabs */}
      <Card>
        <Card.Content className="pt-0">
          <Tabs defaultValue={activeReport} onValueChange={setActiveReport}>
            <TabList className="grid w-full grid-cols-5">
              {reports.map(report => (
                <Tab key={report.id} value={report.id} className="flex items-center justify-center gap-2">
                  <report.icon className="w-4 h-4" />
                  {report.label}
                </Tab>
              ))}
            </TabList>

            {/* Overview Tab */}
            <TabPanel value="overview">
              <div className="space-y-6 pt-6">
                {/* KPIs */}
                <StatGrid columns={4}>
                  <StatCard
                    title="Total Hospitals"
                    value={overview?.network?.total_hospitals || 0}
                    change={overview?.network?.hospitals_change || 0}
                    trend={(overview?.network?.hospitals_change || 0) >= 0 ? 'up' : 'down'}
                    icon={Building2}
                    iconColor="primary"
                  />
                  <StatCard
                    title="Total Medicines"
                    value={overview?.network?.total_medicines || 0}
                    change={overview?.network?.medicines_change || 0}
                    trend={(overview?.network?.medicines_change || 0) >= 0 ? 'up' : 'down'}
                    icon={Pill}
                    iconColor="success"
                  />
                  <StatCard
                    title="Total Consumption"
                    value={overview?.consumption?.total_consumption?.toLocaleString() || 0}
                    change={overview?.consumption?.consumption_change || 0}
                    trend={(overview?.consumption?.consumption_change || 0) >= 0 ? 'up' : 'down'}
                    icon={TrendingUp}
                    iconColor="info"
                  />
                  <StatCard
                    title="Inventory Value"
                    value={`$${((overview?.inventory?.total_value || 0) / 1000).toFixed(1)}K`}
                    change={overview?.inventory?.value_change || 0}
                    trend={(overview?.inventory?.value_change || 0) >= 0 ? 'up' : 'down'}
                    icon={DollarSign}
                    iconColor="warning"
                  />
                </StatGrid>

                {/* Charts row */}
                <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                  {/* Consumption Trend */}
                  <Card>
                    <Card.Header title="Consumption Trend" subtitle={`Granularity: ${granularity}`} />
                    <Card.Content>
                      {overview?.consumption?.trend?.length > 0 ? (
                        <LineChart
                          data={overview.consumption.trend}
                          xKey="date"
                          series={[
                            { key: 'consumption', name: 'Consumption', color: '#0d9488' },
                          ]}
                          height={300}
                        />
                      ) : (
                        <EmptyState iconType="forecast" title="No consumption data" size="sm" />
                      )}
                    </Card.Content>
                  </Card>

                  {/* Stock Levels */}
                  <Card>
                    <Card.Header title="Network Stock Levels" />
                    <Card.Content>
                      {overview?.inventory?.stock_distribution?.length > 0 ? (
                        <BarChart
                          data={overview.inventory.stock_distribution}
                          xKey="category"
                          series={[
                            { key: 'in_stock', name: 'In Stock', color: '#16a34a' },
                            { key: 'low_stock', name: 'Low Stock', color: '#ca8a04' },
                            { key: 'critical', name: 'Critical', color: '#dc2626' },
                          ]}
                          height={300}
                          stacked={true}
                        />
                      ) : (
                        <EmptyState iconType="medicine" title="No inventory data" size="sm" />
                      )}
                    </Card.Content>
                  </Card>
                </div>

                {/* Second chart row */}
                <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                  {/* Expiry Distribution */}
                  <Card>
                    <Card.Header title="Expiry Distribution" />
                    <Card.Content>
                      {overview?.expiry?.distribution?.length > 0 ? (
                        <PieChart
                          data={overview.expiry.distribution}
                          nameKey="label"
                          valueKey="value"
                          height={300}
                          innerRadius={60}
                        />
                      ) : (
                        <EmptyState iconType="expiry" title="No expiry data" size="sm" />
                      )}
                    </Card.Content>
                  </Card>

                  {/* Top Medicines */}
                  <Card>
                    <Card.Header title="Top Consumed Medicines" />
                    <Card.Content>
                      {overview?.consumption?.top_medicines?.length > 0 ? (
                        <BarChart
                          data={overview.consumption.top_medicines}
                          xKey="name"
                          series={[
                            { key: 'quantity', name: 'Units', color: '#0d9488', orientation: 'horizontal' },
                          ]}
                          height={300}
                          horizontal={true}
                        />
                      ) : (
                        <EmptyState iconType="medicine" title="No medicine data" size="sm" />
                      )}
                    </Card.Content>
                  </Card>
                </div>
              </div>
            </TabPanel>

            {/* Network Tab */}
            <TabPanel value="network">
              <div className="space-y-6 pt-6">
                <StatGrid columns={4}>
                  <StatCard title="Active Hospitals" value={network?.active_hospitals || 0} icon={Building2} iconColor="primary" />
                  <StatCard title="Total Beds" value={network?.total_beds?.toLocaleString() || 0} icon={Users} iconColor="success" />
                  <StatCard title="Regions Covered" value={network?.regions || 0} icon={Building2} iconColor="info" />
                  <StatCard title="Avg Occupancy" value={`${network?.avg_occupancy || 0}%`} icon={Users} iconColor="warning" />
                </StatGrid>

                <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                  <Card>
                    <Card.Header title="Hospitals by Type" />
                    <Card.Content>
                      {network?.by_type?.length > 0 ? (
                        <PieChart
                          data={network.by_type}
                          nameKey="type"
                          valueKey="count"
                          height={300}
                        />
                      ) : (
                        <EmptyState iconType="network" title="No hospital type data" size="sm" />
                      )}
                    </Card.Content>
                  </Card>

                  <Card>
                    <Card.Header title="Hospitals by Region" />
                    <Card.Content>
                      {network?.by_region?.length > 0 ? (
                        <BarChart
                          data={network.by_region}
                          xKey="region"
                          series={[{ key: 'count', name: 'Hospitals', color: '#0d9488' }]}
                          height={300}
                        />
                      ) : (
                        <EmptyState iconType="network" title="No region data" size="sm" />
                      )}
                    </Card.Content>
                  </Card>
                </div>

                <Card>
                  <Card.Header title="Hospital Performance" />
                  <Card.Content className="pt-0">
                    {network?.hospital_performance?.length > 0 ? (
                      <DataTable
                        columns={[
                          { key: 'name', header: 'Hospital' },
                          { key: 'type', header: 'Type' },
                          { key: 'beds', header: 'Beds', align: 'right' },
                          { key: 'occupancy', header: 'Occupancy', align: 'right', render: (v) => `${v}%` },
                          { key: 'medicines_tracked', header: 'Medicines', align: 'right' },
                          { key: 'stockout_risk', header: 'Stockout Risk', render: (v) => <Badge variant={v >= 80 ? 'danger' : v >= 50 ? 'warning' : 'success'}>{v}%</Badge> },
                        ]}
                        data={network.hospital_performance}
                        striped={true}
                        hoverable={true}
                      />
                    ) : (
                      <EmptyState iconType="network" title="No performance data" size="sm" />
                    )}
                  </Card.Content>
                </Card>
              </div>
            </TabPanel>

            {/* Consumption Tab */}
            <TabPanel value="consumption">
              <div className="space-y-6 pt-6">
                <StatGrid columns={4}>
                  <StatCard title="Total Units" value={consumption?.total_units?.toLocaleString() || 0} icon={Package} iconColor="primary" />
                  <StatCard title="Avg Daily" value={consumption?.avg_daily?.toLocaleString() || 0} icon={TrendingUp} iconColor="success" />
                  <StatCard title="Peak Day" value={consumption?.peak_day?.toLocaleString() || 0} icon={TrendingUp} iconColor="warning" />
                  <StatCard title="Trend" value={`${consumption?.trend_direction || 'stable'}`} icon={consumption?.trend_direction === 'up' ? TrendingUp : consumption?.trend_direction === 'down' ? TrendingDown : Minus} iconColor="info" />
                </StatGrid>

                <Card>
                  <Card.Header title="Consumption by Category" />
                  <Card.Content>
                    {consumption?.by_category?.length > 0 ? (
                      <BarChart
                        data={consumption.by_category}
                        xKey="category"
                        series={[{ key: 'quantity', name: 'Units', color: '#0d9488' }]}
                        height={350}
                      />
                    ) : (
                      <EmptyState iconType="medicine" title="No category data" size="sm" />
                    )}
                  </Card.Content>
                </Card>

                <Card>
                  <Card.Header title="Consumption by Hospital" />
                  <Card.Content>
                    {consumption?.by_hospital?.length > 0 ? (
                      <DataTable
                        columns={[
                          { key: 'hospital', header: 'Hospital' },
                          { key: 'total_units', header: 'Total Units', align: 'right', render: (v) => v.toLocaleString() },
                          { key: 'avg_daily', header: 'Avg Daily', align: 'right', render: (v) => v.toFixed(1) },
                          { key: 'top_medicine', header: 'Top Medicine' },
                          { key: 'growth', header: 'Growth', align: 'right', render: (v) => <span className={v >= 0 ? 'text-success-600' : 'text-danger-600'}>{v >= 0 ? '+' : ''}{v.toFixed(1)}%</span> },
                        ]}
                        data={consumption.by_hospital}
                        striped={true}
                        hoverable={true}
                      />
                    ) : (
                      <EmptyState iconType="network" title="No hospital consumption data" size="sm" />
                    )}
                  </Card.Content>
                </Card>
              </div>
            </TabPanel>

            {/* Inventory Tab */}
            <TabPanel value="inventory">
              <div className="space-y-6 pt-6">
                <StatGrid columns={4}>
                  <StatCard title="Total Batches" value={inventory?.total_batches || 0} icon={Package} iconColor="primary" />
                  <StatCard title="Total Quantity" value={inventory?.total_quantity?.toLocaleString() || 0} icon={Package} iconColor="success" />
                  <StatCard title="Total Value" value={`$${((inventory?.total_value || 0) / 1000).toFixed(1)}K`} icon={DollarSign} iconColor="info" />
                  <StatCard title="Expiring (30d)" value={inventory?.expiring_30d || 0} icon={Clock} iconColor="warning" />
                </StatGrid>

                <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                  <Card>
                    <Card.Header title="Stock by Category" />
                    <Card.Content>
                      {inventory?.by_category?.length > 0 ? (
                        <PieChart
                          data={inventory.by_category}
                          nameKey="category"
                          valueKey="value"
                          height={300}
                        />
                      ) : (
                        <EmptyState iconType="medicine" title="No category data" size="sm" />
                      )}
                    </Card.Content>
                  </Card>

                  <Card>
                    <Card.Header title="Stock by Hospital" />
                    <Card.Content>
                      {inventory?.by_hospital?.length > 0 ? (
                        <BarChart
                          data={inventory.by_hospital}
                          xKey="hospital"
                          series={[
                            { key: 'in_stock', name: 'In Stock', color: '#16a34a' },
                            { key: 'low_stock', name: 'Low Stock', color: '#ca8a04' },
                            { key: 'critical', name: 'Critical', color: '#dc2626' },
                          ]}
                          height={300}
                          stacked={true}
                        />
                      ) : (
                        <EmptyState iconType="network" title="No hospital data" size="sm" />
                      )}
                    </Card.Content>
                  </Card>
                </div>

                <Card>
                  <Card.Header title="Inventory Movements" />
                  <Card.Content className="pt-0">
                    {inventory?.movements?.length > 0 ? (
                      <DataTable
                        columns={[
                          { key: 'date', header: 'Date', render: (v) => new Date(v).toLocaleDateString() },
                          { key: 'type', header: 'Type', render: (v) => <Badge variant={v === 'in' ? 'success' : v === 'out' ? 'danger' : 'warning'}>{v}</Badge> },
                          { key: 'medicine', header: 'Medicine' },
                          { key: 'hospital', header: 'Hospital' },
                          { key: 'quantity', header: 'Qty', align: 'right', render: (v) => v.toLocaleString() },
                          { key: 'department', header: 'Department' },
                        ]}
                        data={inventory.movements}
                        striped={true}
                        hoverable={true}
                      />
                    ) : (
                      <EmptyState iconType="data" title="No movement data" size="sm" />
                    )}
                  </Card.Content>
                </Card>
              </div>
            </TabPanel>

            {/* Financial Tab */}
            <TabPanel value="financial">
              <div className="space-y-6 pt-6">
                <StatGrid columns={4}>
                  <StatCard title="Total Procurement" value={`$${((financial?.total_procurement || 0) / 1000).toFixed(1)}K`} icon={DollarSign} iconColor="primary" />
                  <StatCard title="Total Transfers" value={`$${((financial?.total_transfers || 0) / 1000).toFixed(1)}K`} icon={ArrowRightLeft} iconColor="success" />
                  <StatCard title="Waste Cost" value={`$${((financial?.waste_cost || 0) / 1000).toFixed(1)}K`} icon={AlertTriangle} iconColor="danger" />
                  <StatCard title="Avg Unit Cost" value={`$${(financial?.avg_unit_cost || 0).toFixed(2)}`} icon={DollarSign} iconColor="info" />
                </StatGrid>

                <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                  <Card>
                    <Card.Header title="Procurement by Month" />
                    <Card.Content>
                      {financial?.procurement_trend?.length > 0 ? (
                        <AreaChart
                          data={financial.procurement_trend}
                          xKey="month"
                          series={[{ key: 'amount', name: 'Procurement', color: '#0d9488' }]}
                          height={300}
                        />
                      ) : (
                        <EmptyState iconType="data" title="No procurement trend data" size="sm" />
                      )}
                    </Card.Content>
                  </Card>

                  <Card>
                    <Card.Header title="Cost by Category" />
                    <Card.Content>
                      {financial?.by_category?.length > 0 ? (
                        <PieChart
                          data={financial.by_category}
                          nameKey="category"
                          valueKey="cost"
                          height={300}
                        />
                      ) : (
                        <EmptyState iconType="medicine" title="No cost category data" size="sm" />
                      )}
                    </Card.Content>
                  </Card>
                </div>

                <Card>
                  <Card.Header title="Top Suppliers by Spend" />
                  <Card.Content className="pt-0">
                    {financial?.top_suppliers?.length > 0 ? (
                      <DataTable
                        columns={[
                          { key: 'name', header: 'Supplier' },
                          { key: 'orders', header: 'Orders', align: 'right' },
                          { key: 'total_spend', header: 'Total Spend', align: 'right', render: (v) => `$${v.toLocaleString()}` },
                          { key: 'avg_order', header: 'Avg Order', align: 'right', render: (v) => `$${v.toLocaleString()}` },
                          { key: 'on_time_rate', header: 'On-Time %', align: 'right', render: (v) => `${(v * 100).toFixed(1)}%` },
                        ]}
                        data={financial.top_suppliers}
                        striped={true}
                        hoverable={true}
                      />
                    ) : (
                      <EmptyState iconType="network" title="No supplier data" size="sm" />
                    )}
                  </Card.Content>
                </Card>
              </div>
            </TabPanel>
          </Tabs>
        </Card.Content>
      </Card>
    </div>
  )
}