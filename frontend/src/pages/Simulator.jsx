import { useState, useEffect, useCallback } from 'react'
import {
  Activity,
  Play,
  Pause,
  Square,
  RefreshCw,
  RotateCcw,
  BarChart2,
  AlertTriangle,
  CheckCircle,
  XCircle,
  Clock,
  Zap,
  Settings,
  Download,
  Eye,
  Copy,
  Trash2,
  Plus,
  Filter,
  Search,
} from 'lucide-react'
import { clsx } from 'clsx'
import { useSimulation, usePresetScenarios, useSimulationResults } from '../hooks'
import { simulationService } from '../services'
import {
  Card,
  Button,
  Input,
  Select,
  Badge,
  DataTable,
  EmptyState,
  CardSkeleton,
  TableSkeleton,
  StatCard,
  StatGrid,
  Modal,
  ConfirmDialog,
} from '../components/common'
import { DateRangePicker } from '../components/forms'

export default function Simulator() {
  const [activeTab, setActiveTab] = useState('run')
  const [filters, setFilters] = useState({
    scenario_type: '',
    status: '',
    date_range: { start: null, end: null },
    page: 1,
    page_size: 20,
  })
  const [presets, setPresets] = useState([])
  const [loadingPresets, setLoadingPresets] = useState(true)
  const [selectedSimulation, setSelectedSimulation] = useState(null)
  const [showCreateModal, setShowCreateModal] = useState(false)
  const [createForm, setCreateForm] = useState({
    name: '',
    description: '',
    scenario_type: 'custom',
    parameters: {},
    duration_days: 30,
  })
  const [compareIds, setCompareIds] = useState([])
  const [showCompareModal, setShowCompareModal] = useState(false)
  const [comparison, setComparison] = useState(null)

  const {
    simulations = [],
    pagination,
    loading,
    error,
    refresh,
    runSimulation,
    cancelSimulation,
    resetSimulation,
    deleteSimulation,
    setPage,
    setPageSize,
    running,
  } = useSimulation(filters)

  const { presets: presetList, loading: presetsLoading, refresh: refreshPresets } = usePresetScenarios()

  useEffect(() => {
    const fetchPresets = async () => {
      setLoadingPresets(true)
      try {
        const data = await simulationService.getPresets()
        setPresets(data.presets || data)
      } catch (err) {
        console.error('Failed to fetch presets:', err)
      } finally {
        setLoadingPresets(false)
      }
    }
    fetchPresets()
  }, [])

  useEffect(() => {
    if (presetList.length > 0) {
      setPresets(presetList)
    }
  }, [presetList])

  const handleFilterChange = (key, value) => {
    setFilters(prev => ({ ...prev, [key]: value, page: 1 }))
  }

  const handleRunPreset = async (preset) => {
    try {
      await runSimulation({
        name: `${preset.name} - ${new Date().toLocaleDateString()}`,
        scenario_type: preset.id,
        parameters: preset.default_parameters,
        duration_days: preset.default_duration || 30,
      })
    } catch (err) {
      console.error('Failed to run simulation:', err)
    }
  }

  const handleRunCustom = async () => {
    try {
      await runSimulation(createForm)
      setShowCreateModal(false)
      setCreateForm({
        name: '',
        description: '',
        scenario_type: 'custom',
        parameters: {},
        duration_days: 30,
      })
    } catch (err) {
      console.error('Failed to run simulation:', err)
    }
  }

  const handleCancel = async (id) => {
    try {
      await cancelSimulation(id)
    } catch (err) {
      console.error('Failed to cancel simulation:', err)
    }
  }

  const handleReset = async (id) => {
    try {
      await resetSimulation(id)
    } catch (err) {
      console.error('Failed to reset simulation:', err)
    }
  }

  const handleDelete = async (id) => {
    try {
      await deleteSimulation(id)
    } catch (err) {
      console.error('Failed to delete simulation:', err)
    }
  }

  const handleCompare = async () => {
    if (compareIds.length < 2) return
    try {
      const comp = await simulationService.compare(compareIds)
      setComparison(comp)
      setShowCompareModal(true)
    } catch (err) {
      console.error('Failed to compare simulations:', err)
    }
  }

  const columns = [
    { key: 'name', header: 'Simulation', sortable: true, render: (v, row) => (
      <div>
        <p className="font-medium text-neutral-900 dark:text-white">{v}</p>
        <p className="text-xs text-neutral-500 dark:text-neutral-400">{row.scenario_type}</p>
      </div>
    )},
    { key: 'scenario_type', header: 'Type', sortable: true },
    { key: 'status', header: 'Status', sortable: true, render: (v) => {
      const variants = {
        'PENDING': 'neutral',
        'RUNNING': 'info',
        'COMPLETED': 'success',
        'FAILED': 'danger',
        'CANCELLED': 'warning',
      }
      return <Badge variant={variants[v] || 'neutral'} dot>{v}</Badge>
    }},
    { key: 'progress', header: 'Progress', sortable: true, align: 'center', render: (v) => (
      <div className="w-32">
        <div className="h-2 bg-neutral-200 dark:bg-neutral-700 rounded-full overflow-hidden">
          <div className="h-full bg-primary-500 transition-all" style={{ width: `${v}%` }} />
        </div>
        <span className="text-xs text-neutral-500 dark:text-neutral-400">{v}%</span>
      </div>
    )},
    { key: 'duration_days', header: 'Duration', sortable: true, align: 'center', render: (v) => `${v} days` },
    { key: 'created_at', header: 'Created', sortable: true, render: (v) => new Date(v).toLocaleString() },
    { key: 'completed_at', header: 'Completed', sortable: true, render: (v) => v ? new Date(v).toLocaleString() : '—' },
  ]

  const presetCards = presets.map(preset => (
    <div
      key={preset.id}
      className="p-4 border border-neutral-200 dark:border-neutral-700 rounded-lg hover:border-primary-300 dark:hover:border-primary-700 transition-colors cursor-pointer group"
      onClick={() => handleRunPreset(preset)}
    >
      <div className="flex items-start gap-3">
        <div className={clsx(
          'w-10 h-10 rounded-lg flex items-center justify-center flex-shrink-0',
          preset.icon_color === 'danger' && 'bg-danger-100 dark:bg-danger-900/30 text-danger-600 dark:text-danger-400',
          preset.icon_color === 'warning' && 'bg-warning-100 dark:bg-warning-900/30 text-warning-600 dark:text-warning-400',
          preset.icon_color === 'info' && 'bg-info-100 dark:bg-info-900/30 text-info-600 dark:text-info-400',
          preset.icon_color === 'success' && 'bg-success-100 dark:bg-success-900/30 text-success-600 dark:text-success-400',
        )}
        >
          {preset.icon && <preset.icon className="w-5 h-5" />}
        </div>
        <div className="flex-1 min-w-0">
          <h4 className="font-medium text-neutral-900 dark:text-white group-hover:text-primary-600 dark:group-hover:text-primary-400 transition-colors">
            {preset.name}
          </h4>
          <p className="text-sm text-neutral-500 dark:text-neutral-400 mt-1 line-clamp-2">{preset.description}</p>
          <div className="flex items-center gap-4 mt-2 text-xs text-neutral-500 dark:text-neutral-400">
            <span className="flex items-center gap-1"><Clock className="w-3 h-3" /> {preset.default_duration || 30} days</span>
            <span className="flex items-center gap-1"><Zap className="w-3 h-3" /> {preset.complexity || 'Medium'}</span>
          </div>
        </div>
        <Button variant="outline" size="sm" className="opacity-0 group-hover:opacity-100 transition-opacity">Run</Button>
      </div>
    </div>
  ))

  return (
    <div className="space-y-6">
      {/* Page header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-neutral-900 dark:text-white">Emergency Scenario Simulator</h1>
          <p className="text-neutral-500 dark:text-neutral-400 mt-1">
            Test your network resilience against various disruption scenarios
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Button variant="outline" onClick={refresh} leftIcon={<RefreshCw className="w-4 h-4" />} disabled={loading}>
            Refresh
          </Button>
          <Button onClick={() => setShowCreateModal(true)} leftIcon={<Plus className="w-4 h-4" />}>
            Custom Simulation
          </Button>
        </div>
      </div>

      {/* Tab navigation */}
      <Card>
        <div className="border-b border-neutral-200 dark:border-neutral-700">
          <nav className="flex gap-1 p-1" aria-label="Simulator tabs">
            {[
              { id: 'run', label: 'Run Simulation', icon: Play, count: simulations.length },
              { id: 'presets', label: 'Preset Scenarios', icon: Zap, count: presets.length },
              { id: 'history', label: 'Simulation History', icon: BarChart2, count: pagination?.total },
              { id: 'compare', label: 'Compare Results', icon: Settings, count: compareIds.length },
            ].map(tab => (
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
                {tab.count !== undefined && (
                  <span className={clsx(
                    'px-2 py-0.5 text-xs font-medium rounded-full',
                    activeTab === tab.id ? 'bg-white/20 text-white' : 'bg-neutral-100 dark:bg-neutral-800 text-neutral-600 dark:text-neutral-400'
                  )}>
                    {tab.count}
                  </span>
                )}
              </button>
            ))}
          </nav>
        </div>

        <Card.Content className="pt-0">
          {activeTab === 'presets' && (
            <div className="space-y-6">
              {/* Preset scenarios grid */}
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                {presetsLoading ? (
                  Array.from({ length: 6 }).map((_, i) => (
                    <CardSkeleton key={i} />
                  ))
                ) : presets.length === 0 ? (
                  <div className="col-span-full">
                    <EmptyState iconType="data" title="No preset scenarios" description="Preset scenarios will appear here." size="lg" />
                  </div>
                ) : (
                  presetCards
                )}
              </div>

              {/* Preset descriptions */}
              <div className="border-t border-neutral-200 dark:border-neutral-700 pt-6">
                <h3 className="text-lg font-semibold text-neutral-900 dark:text-white mb-4">Scenario Details</h3>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  {presets.map(preset => (
                    <Card key={preset.id} className="p-4">
                      <div className="flex items-start gap-3 mb-3">
                        <div className={clsx(
                          'w-8 h-8 rounded-lg flex items-center justify-center flex-shrink-0',
                          preset.icon_color === 'danger' && 'bg-danger-100 dark:bg-danger-900/30 text-danger-600 dark:text-danger-400',
                          preset.icon_color === 'warning' && 'bg-warning-100 dark:bg-warning-900/30 text-warning-600 dark:text-warning-400',
                          preset.icon_color === 'info' && 'bg-info-100 dark:bg-info-900/30 text-info-600 dark:text-info-400',
                          preset.icon_color === 'success' && 'bg-success-100 dark:bg-success-900/30 text-success-600 dark:text-success-400',
                        )}
                        >
                          {preset.icon && <preset.icon className="w-4 h-4" />}
                        </div>
                        <div>
                          <h4 className="font-medium text-neutral-900 dark:text-white">{preset.name}</h4>
                          <p className="text-sm text-neutral-500 dark:text-neutral-400">{preset.category}</p>
                        </div>
                      </div>
                      <p className="text-sm text-neutral-700 dark:text-neutral-300 mb-3">{preset.description}</p>
                      <div className="flex flex-wrap gap-2 text-xs">
                        {preset.parameters && Object.entries(preset.parameters).map(([key, value]) => (
                          <Badge key={key} variant="outline" size="sm">{key}: {value}</Badge>
                        ))}
                      </div>
                    </Card>
                  ))}
                </div>
              </div>
            </div>
          )}

          {activeTab === 'run' && (
            <div className="space-y-6">
              {/* Running simulations */}
              {(running && running.length > 0) && (
                <Card>
                  <Card.Header title="Running Simulations" subtitle={`${running.length} in progress`} />
                  <Card.Content className="pt-0">
                    <div className="space-y-4">
                      {running.map(sim => (
                        <div key={sim.id} className="p-4 border border-neutral-200 dark:border-neutral-700 rounded-lg bg-info-50 dark:bg-info-900/20">
                          <div className="flex items-center justify-between mb-2">
                            <div>
                              <p className="font-medium text-neutral-900 dark:text-white">{sim.name}</p>
                              <p className="text-sm text-neutral-500 dark:text-neutral-400">{sim.scenario_type}</p>
                            </div>
                            <div className="flex items-center gap-4">
                              <div className="w-32">
                                <div className="h-2 bg-neutral-200 dark:bg-neutral-700 rounded-full overflow-hidden">
                                  <div className="h-full bg-primary-500 transition-all" style={{ width: `${sim.progress}%` }} />
                                </div>
                              </div>
                              <span className="text-sm font-medium text-primary-600 dark:text-primary-400">{sim.progress}%</span>
                              <Button variant="outline" size="sm" onClick={() => handleCancel(sim.id)}>Cancel</Button>
                            </div>
                          </div>
                          <div className="text-xs text-neutral-500 dark:text-neutral-400">
                            Started: {new Date(sim.started_at).toLocaleString()}
                            {sim.estimated_completion && ` • Est. completion: ${new Date(sim.estimated_completion).toLocaleString()}`}
                          </div>
                        </div>
                      ))}
                    </div>
                  </Card.Content>
                </Card>
              )}

              {/* Completed simulations */}
              <Card>
                <Card.Header title="Recent Simulations" />
                <Card.Content className="pt-0">
                  {loading ? (
                    <TableSkeleton columns={columns.length} rows={5} />
                  ) : simulations.length === 0 ? (
                    <EmptyState
                      iconType="data"
                      title="No simulations run yet"
                      description="Run a preset scenario or create a custom simulation to get started."
                      action={{ children: 'Run Preset', onClick: () => setActiveTab('presets') }}
                      size="lg"
                    />
                  ) : (
                    <DataTable
                      columns={columns}
                      data={simulations}
                      keyField="id"
                      pagination={true}
                      pageSize={filters.page_size}
                      onPageChange={setPage}
                      onPageSizeChange={setPageSize}
                      sortable={true}
                      searchable={false}
                      striped={true}
                      hoverable={true}
                      emptyMessage="No simulations match your criteria"
                      rowActions={simulations.map(row => {
                        const actions = []
                        if (row.status === 'RUNNING') {
                          actions.push({ label: 'Cancel', icon: Square, onClick: (row) => handleCancel(row.id), variant: 'danger' })
                        }
                        if (row.status === 'COMPLETED') {
                          actions.push({ label: 'View Results', icon: Eye, onClick: (row) => setSelectedSimulation(row), variant: 'primary' })
                          actions.push({ label: 'Compare', icon: Settings, onClick: (row) => setCompareIds(prev => [...prev, row.id]), variant: 'outline' })
                          actions.push({ label: 'Reset', icon: RotateCcw, onClick: (row) => handleReset(row.id), variant: 'outline' })
                        }
                        if (row.status === 'FAILED' || row.status === 'CANCELLED') {
                          actions.push({ label: 'Reset', icon: RotateCcw, onClick: (row) => handleReset(row.id), variant: 'outline' })
                        }
                        actions.push({ label: 'Delete', icon: Trash2, onClick: (row) => handleDelete(row.id), variant: 'danger' })
                        return actions
                      })}
                    />
                  )}
                </Card.Content>
              </Card>
            </div>
          )}

          {activeTab === 'history' && (
            <Card>
              <Card.Header title="Simulation History" subtitle="All completed and archived simulations" />
              <Card.Content className="pt-0">
                {loading ? (
                  <TableSkeleton columns={columns.length} rows={5} />
                ) : simulations.length === 0 ? (
                  <EmptyState iconType="data" title="No simulation history" description="Completed simulations will appear here." size="lg" />
                ) : (
                  <DataTable
                    columns={columns}
                    data={simulations}
                    keyField="id"
                    pagination={true}
                    pageSize={filters.page_size}
                    onPageChange={setPage}
                    onPageSizeChange={setPageSize}
                    sortable={true}
                    searchable={false}
                    striped={true}
                    hoverable={true}
                    emptyMessage="No simulations match your criteria"
                    rowActions={simulations.map(row => [
                      { label: 'View Results', icon: Eye, onClick: (row) => setSelectedSimulation(row), variant: 'primary' },
                      { label: 'Compare', icon: Settings, onClick: (row) => setCompareIds(prev => [...prev, row.id]), variant: 'outline' },
                      { label: 'Delete', icon: Trash2, onClick: (row) => handleDelete(row.id), variant: 'danger' },
                    ])}
                  />
                )}
              </Card.Content>
            </Card>
          )}

          {activeTab === 'compare' && (
            <div className="space-y-6">
              <Card>
                <Card.Header title="Compare Simulations" subtitle="Select 2 or more completed simulations to compare results" />
                <Card.Content className="pt-0">
                  {compareIds.length === 0 ? (
                    <EmptyState
                      iconType="data"
                      title="No simulations selected"
                      description="Click 'Compare' on completed simulations in the History or Run tabs to add them here."
                      size="lg"
                    />
                  ) : (
                    <div className="space-y-4">
                      {simulations.filter(s => compareIds.includes(s.id)).map(sim => (
                        <div key={sim.id} className="flex items-center justify-between p-4 border border-neutral-200 dark:border-neutral-700 rounded-lg">
                          <div className="flex items-center gap-4">
                            <Badge variant={sim.status === 'COMPLETED' ? 'success' : 'neutral'} dot>{sim.status}</Badge>
                            <div>
                              <p className="font-medium text-neutral-900 dark:text-white">{sim.name}</p>
                              <p className="text-sm text-neutral-500 dark:text-neutral-400">{sim.scenario_type} • {sim.duration_days} days</p>
                            </div>
                          </div>
                          <Button variant="ghost" size="sm" onClick={() => setCompareIds(prev => prev.filter(id => id !== sim.id))}>
                            <XCircle className="w-4 h-4" />
                          </Button>
                        </div>
                      ))}
                      <div className="flex justify-end">
                        <Button variant="primary" onClick={handleCompare} disabled={compareIds.length < 2 || loading}>
                          <BarChart2 className="w-4 h-4 mr-2" />
                          Compare {compareIds.length} Simulations
                        </Button>
                      </div>
                    </div>
                  )}
                </Card.Content>
              </Card>

              {comparison && (
                <Card>
                  <Card.Header title="Comparison Results" subtitle={`Comparing ${comparison.simulations?.length || 0} simulations`} />
                  <Card.Content className="pt-0">
                    <div className="space-y-6">
                      {comparison.metrics && (
                        <div>
                          <h4 className="font-medium text-neutral-900 dark:text-white mb-4">Key Metrics Comparison</h4>
                          <div className="overflow-x-auto">
                            <table className="w-full text-sm">
                              <thead>
                                <tr className="border-b border-neutral-200 dark:border-neutral-700">
                                  <th className="px-4 py-2 text-left text-xs font-medium text-neutral-500 dark:text-neutral-400 uppercase">Metric</th>
                                  {comparison.simulations?.map(s => (
                                    <th key={s.id} className="px-4 py-2 text-right text-xs font-medium text-neutral-500 dark:text-neutral-400 uppercase">{s.name}</th>
                                  ))}
                                </tr>
                              </thead>
                              <tbody className="divide-y divide-neutral-200 dark:divide-neutral-700">
                                {Object.entries(comparison.metrics).map(([metric, values]) => (
                                  <tr key={metric} className="hover:bg-neutral-50 dark:hover:bg-neutral-800/50">
                                    <td className="px-4 py-2 text-neutral-700 dark:text-neutral-300">{metric}</td>
                                    {comparison.simulations?.map(s => (
                                      <td key={s.id} className="px-4 py-2 text-right font-mono text-neutral-700 dark:text-neutral-300">
                                        {values[s.id] !== undefined ? values[s.id] : '—'}
                                      </td>
                                    ))}
                                  </tr>
                                ))}
                              </tbody>
                            </table>
                          </div>
                        </div>
                      )}

                      {comparison.recommendations && comparison.recommendations.length > 0 && (
                        <div>
                          <h4 className="font-medium text-neutral-900 dark:text-white mb-4">Recommendations</h4>
                          <div className="space-y-2">
                            {comparison.recommendations.map((rec, i) => (
                              <Card key={i} className="p-4 border-info-200 dark:border-info-800 bg-info-50 dark:bg-info-900/20">
                                <p className="text-sm text-info-900 dark:text-info-100">{rec}</p>
                              </Card>
                            ))}
                          </div>
                        </div>
                      )}
                    </div>
                  </Card.Content>
                </Card>
              )}
            </div>
          )}
        </Card.Content>
      </Card>

      {/* Create Custom Simulation Modal */}
      <Modal
        isOpen={showCreateModal}
        onClose={() => { setShowCreateModal(false); setCreateForm({ name: '', description: '', scenario_type: 'custom', parameters: {}, duration_days: 30 }); }}
        title="Create Custom Simulation"
        subtitle="Configure a custom emergency scenario"
        size="lg"
        footer={
          <>
            <Button variant="secondary" onClick={() => { setShowCreateModal(false); setCreateForm({ name: '', description: '', scenario_type: 'custom', parameters: {}, duration_days: 30 }); }}>Cancel</Button>
            <Button variant="primary" onClick={handleRunCustom} disabled={!createForm.name || loading}>Run Simulation</Button>
          </>
        }
      >
        <div className="space-y-4">
          <Input
            label="Simulation Name"
            name="name"
            value={createForm.name}
            onChange={(e) => setCreateForm(prev => ({ ...prev, name: e.target.value }))}
            placeholder="e.g., Holiday Surge + Supply Chain Disruption"
          />
          <Input
            label="Description"
            name="description"
            value={createForm.description}
            onChange={(e) => setCreateForm(prev => ({ ...prev, description: e.target.value }))}
            placeholder="Describe the scenario..."
            multiline
            rows={3}
          />
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <Input
              label="Duration (days)"
              type="number"
              name="duration_days"
              value={createForm.duration_days}
              onChange={(e) => setCreateForm(prev => ({ ...prev, duration_days: parseInt(e.target.value) || 30 }))}
              min={1}
              max={365}
            />
            <Select
              label="Scenario Type"
              name="scenario_type"
              value={createForm.scenario_type}
              onChange={(e) => setCreateForm(prev => ({ ...prev, scenario_type: e.target.value }))}
              options={[
                { value: 'custom', label: 'Custom' },
                { value: 'demand_surge', label: 'Demand Surge' },
                { value: 'supply_disruption', label: 'Supply Disruption' },
                { value: 'combined_crisis', label: 'Combined Crisis' },
              ]}
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-neutral-700 dark:text-neutral-300 mb-2">Parameters (JSON)</label>
            <textarea
              value={JSON.stringify(createForm.parameters, null, 2)}
              onChange={(e) => {
                try {
                  setCreateForm(prev => ({ ...prev, parameters: JSON.parse(e.target.value) }))
                } catch {
                  // Invalid JSON, ignore
                }
              }}
              className="w-full px-4 py-2.5 border border-neutral-300 dark:border-neutral-600 rounded-lg bg-white dark:bg-neutral-800 text-neutral-900 dark:text-white font-mono text-sm min-h-[120px] resize-y"
              placeholder='{"demand_multiplier": 2.0, "affected_categories": ["antibiotics"], "supply_reduction": 0.3}'
            />
            <p className="mt-1 text-sm text-neutral-500 dark:text-neutral-400">Enter scenario parameters as JSON</p>
          </div>
        </div>
      </Modal>

      {/* Simulation Results Modal */}
      {selectedSimulation && (
        <Modal
          isOpen={true}
          onClose={() => setSelectedSimulation(null)}
          title="Simulation Results"
          subtitle={`${selectedSimulation.name} - ${selectedSimulation.scenario_type}`}
          size="xl"
          footer={
            <>
              <Button variant="secondary" onClick={() => setSelectedSimulation(null)}>Close</Button>
              <Button variant="outline" onClick={() => setCompareIds(prev => [...prev, selectedSimulation.id])}>
                <Settings className="w-4 h-4 mr-2" /> Add to Comparison
              </Button>
            </>
          }
        >
          {selectedSimulation.results ? (
            <div className="space-y-6 max-h-[70vh] overflow-y-auto">
              {/* Summary stats */}
              <StatGrid columns={4}>
                <StatCard title="Hospitals Affected" value={selectedSimulation.results.affected_hospitals || 0} icon={Activity} iconColor="danger" />
                <StatCard title="Medicines Impacted" value={selectedSimulation.results.affected_medicines || 0} icon={AlertTriangle} iconColor="warning" />
                <StatCard title="Projected Shortages" value={selectedSimulation.results.projected_shortages || 0} icon={XCircle} iconColor="danger" />
                <StatCard title="Est. Cost Impact" value={`$${(selectedSimulation.results.estimated_cost_impact || 0).toLocaleString()}`} icon={Activity} iconColor="info" />
              </StatGrid>

              {/* Key findings */}
              {selectedSimulation.results.key_findings && selectedSimulation.results.key_findings.length > 0 && (
                <Card className="p-4 border-warning-200 dark:border-warning-800 bg-warning-50 dark:bg-warning-900/20">
                  <h4 className="font-medium text-warning-900 dark:text-warning-100 mb-3 flex items-center gap-2">
                    <AlertTriangle className="w-5 h-5" />
                    Key Findings
                  </h4>
                  <ul className="space-y-2 text-sm text-warning-800 dark:text-warning-200">
                    {selectedSimulation.results.key_findings.map((finding, i) => (
                      <li key={i} className="flex items-start gap-2">
                        <span className="flex-shrink-0">•</span>
                        <span>{finding}</span>
                      </li>
                    ))}
                  </ul>
                </Card>
              )}

              {/* Recommendations */}
              {selectedSimulation.results.recommendations && selectedSimulation.results.recommendations.length > 0 && (
                <Card>
                  <Card.Header title="Recommended Actions" />
                  <Card.Content className="pt-0">
                    <div className="space-y-2">
                      {selectedSimulation.results.recommendations.map((rec, i) => (
                        <div key={i} className="p-4 border border-neutral-200 dark:border-neutral-700 rounded-lg">
                          <p className="text-sm text-neutral-700 dark:text-neutral-300">{rec}</p>
                        </div>
                      ))}
                    </div>
                  </Card.Content>
                </Card>
              )}

              {/* Detailed results by hospital */}
              {selectedSimulation.results.by_hospital && selectedSimulation.results.by_hospital.length > 0 && (
                <Card>
                  <Card.Header title="Impact by Hospital" />
                  <Card.Content className="pt-0">
                    <div className="overflow-x-auto">
                      <table className="w-full text-sm">
                        <thead>
                          <tr className="border-b border-neutral-200 dark:border-neutral-700">
                            <th className="px-4 py-2 text-left text-xs font-medium text-neutral-500 dark:text-neutral-400 uppercase">Hospital</th>
                            <th className="px-4 py-2 text-right text-xs font-medium text-neutral-500 dark:text-neutral-400 uppercase">Shortages</th>
                            <th className="px-4 py-2 text-right text-xs font-medium text-neutral-500 dark:text-neutral-400 uppercase">Stockout Risk</th>
                            <th className="px-4 py-2 text-right text-xs font-medium text-neutral-500 dark:text-neutral-400 uppercase">Est. Cost</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-neutral-200 dark:divide-neutral-700">
                          {selectedSimulation.results.by_hospital.map((h, i) => (
                            <tr key={i} className="hover:bg-neutral-50 dark:hover:bg-neutral-800/50">
                              <td className="px-4 py-2 text-neutral-700 dark:text-neutral-300">{h.hospital_name}</td>
                              <td className="px-4 py-2 text-right text-danger-600 dark:text-danger-400 font-medium">{h.shortages}</td>
                              <td className="px-4 py-2 text-right text-warning-600 dark:text-warning-400">{h.stockout_risk}%</td>
                              <td className="px-4 py-2 text-right text-neutral-700 dark:text-neutral-300">${h.estimated_cost?.toLocaleString() || 0}</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </Card.Content>
                </Card>
              )}
            </div>
          ) : (
            <div className="flex items-center justify-center h-64">
              <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary-500" />
            </div>
          )}
        </Modal>
      )}

      {/* Comparison Modal */}
      {showCompareModal && (
        <Modal
          isOpen={showCompareModal}
          onClose={() => setShowCompareModal(false)}
          title="Simulation Comparison"
          subtitle="Side-by-side analysis of selected simulations"
          size="xl"
          footer={
            <Button variant="secondary" onClick={() => setShowCompareModal(false)}>Close</Button>
          }
        >
          {comparison ? (
            <div className="space-y-6 max-h-[70vh] overflow-y-auto">
              <StatGrid columns={comparison.simulations?.length || 4}>
                {comparison.simulations?.map(s => (
                  <StatCard
                    key={s.id}
                    title={s.name}
                    value={`${s.projected_shortages || 0} shortages`}
                    icon={Activity}
                    iconColor="info"
                  />
                ))}
              </StatGrid>

              {comparison.metrics && (
                <Card>
                  <Card.Header title="Metrics Comparison" />
                  <Card.Content className="pt-0">
                    <div className="overflow-x-auto">
                      <table className="w-full text-sm">
                        <thead>
                          <tr className="border-b border-neutral-200 dark:border-neutral-700">
                            <th className="px-4 py-2 text-left text-xs font-medium text-neutral-500 dark:text-neutral-400 uppercase">Metric</th>
                            {comparison.simulations?.map(s => (
                              <th key={s.id} className="px-4 py-2 text-right text-xs font-medium text-neutral-500 dark:text-neutral-400 uppercase">{s.name}</th>
                            ))}
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-neutral-200 dark:divide-neutral-700">
                          {Object.entries(comparison.metrics).map(([metric, values]) => (
                            <tr key={metric} className="hover:bg-neutral-50 dark:hover:bg-neutral-800/50">
                              <td className="px-4 py-2 text-neutral-700 dark:text-neutral-300">{metric}</td>
                              {comparison.simulations?.map(s => (
                                <td key={s.id} className="px-4 py-2 text-right font-mono text-neutral-700 dark:text-neutral-300">
                                  {values[s.id] !== undefined ? values[s.id] : '—'}
                                </td>
                              ))}
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </Card.Content>
                </Card>
              )}

              {comparison.recommendations && comparison.recommendations.length > 0 && (
                <Card>
                  <Card.Header title="Consolidated Recommendations" />
                  <Card.Content className="pt-0">
                    <div className="space-y-2">
                      {comparison.recommendations.map((rec, i) => (
                        <Card key={i} className="p-4 border-info-200 dark:border-info-800 bg-info-50 dark:bg-info-900/20">
                          <p className="text-sm text-info-900 dark:text-info-100">{rec}</p>
                        </Card>
                      ))}
                    </div>
                  </Card.Content>
                </Card>
              )}
            </div>
          ) : (
            <div className="flex items-center justify-center h-64">
              <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary-500" />
            </div>
          )}
        </Modal>
      )}
    </div>
  )
}