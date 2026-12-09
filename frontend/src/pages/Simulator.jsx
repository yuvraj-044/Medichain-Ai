import { useState } from 'react'
import {
  Zap,
  Play,
  RefreshCw,
  Trash2,
  AlertTriangle,
  Truck,
  ShoppingCart,
  Activity,
} from 'lucide-react'
import { useSimulations, usePresetScenarios } from '../hooks'
import { simulationService } from '../services'
import { Button, Badge, EmptyState, PageSkeleton, Modal, Input, Select } from '../components/common'
import { LineChart } from '../components/charts'
import toast from 'react-hot-toast'

export default function Simulator() {
  const [selectedResults, setSelectedResults] = useState(null)
  const [selectedSimName, setSelectedSimName] = useState('')
  const [runningPresetId, setRunningPresetId] = useState(null)
  const [showCustomModal, setShowCustomModal] = useState(false)
  const [customForm, setCustomForm] = useState({
    name: 'Regional Surge Stress Test',
    description: 'Custom 3x demand surge across all network hospitals',
    scenario_type: 'DEMAND_SURGE',
    duration_days: '14',
    surge_multiplier: '3.0',
  })

  const {
    simulations = [],
    loading,
    refresh,
    remove,
  } = useSimulations({ page_size: 20 })

  const { presets = [], loading: presetsLoading, runPreset } = usePresetScenarios()

  const handleRunPreset = async (preset) => {
    setRunningPresetId(preset.id)
    try {
      const res = await runPreset(preset.id, { duration_days: preset.duration_days })
      toast.success(`Simulation "${preset.name}" completed`)
      refresh()
      if (res?.results) {
        setSelectedSimName(preset.name)
        setSelectedResults(res.results)
      } else if (res?.id) {
        const fetched = await simulationService.getResults(res.id)
        setSelectedSimName(preset.name)
        setSelectedResults(fetched)
      }
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Simulation failed')
    } finally {
      setRunningPresetId(null)
    }
  }

  const handleRunCustom = async (e) => {
    e.preventDefault()
    try {
      const created = await simulationService.createScenario({
        name: customForm.name,
        description: customForm.description,
        scenario_type: customForm.scenario_type,
        duration_days: parseInt(customForm.duration_days, 10) || 14,
        affected_hospitals: 'all',
        affected_medicines: 'all',
        parameters: {
          demand_multiplier: parseFloat(customForm.surge_multiplier) || 3.0,
          surge_pattern: 'IMMEDIATE',
          disruption_type: 'COMPLETE',
          outage_type: 'COMPLETE',
        },
      })
      const runRes = await simulationService.runScenario(created.id, { auto_approve_emergency: true })
      toast.success('Custom simulation completed')
      setShowCustomModal(false)
      refresh()
      setSelectedSimName(customForm.name)
      setSelectedResults(runRes)
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Custom simulation failed')
    }
  }

  const handleInspect = async (sim) => {
    try {
      const res = await simulationService.getResults(sim.id)
      setSelectedSimName(sim.name)
      setSelectedResults(res)
    } catch {
      toast.error('Results not available yet — run the scenario first')
    }
  }

  if (presetsLoading && presets.length === 0) return <PageSkeleton />

  const snapshots = (selectedResults?.daily_snapshots || []).map((s) => ({
    day: `D${s.day}`,
    stock: s.total_stock ?? 0,
    shortages: s.shortage_count ?? 0,
  }))

  return (
    <div className="space-y-6">
      <div className="card p-5 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <div className="font-mono text-[11px] uppercase tracking-widest text-danger-500">
            Isolated Copy-on-Write Sandbox
          </div>
          <h1 className="font-display text-2xl font-bold mt-1">Emergency Scenario Simulator</h1>
          <p className="text-sm text-neutral-500 mt-0.5">
            Stress-test pandemic surges, supplier delays, and facility outages without touching live inventory
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Button variant="outline" size="sm" onClick={() => refresh()} leftIcon={<RefreshCw className="w-3.5 h-3.5" />}>
            Sync
          </Button>
          <Button size="sm" onClick={() => setShowCustomModal(true)} leftIcon={<Zap className="w-3.5 h-3.5" />}>
            Custom Scenario
          </Button>
        </div>
      </div>

      {/* 5 Built-in Crisis Presets */}
      <div>
        <div className="font-mono text-xs uppercase tracking-wider text-neutral-500 mb-3">
          Preset Emergency Protocols ({presets.length})
        </div>
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
          {presets.map((p) => (
            <div key={p.id} className="card p-5 flex flex-col justify-between gap-4">
              <div>
                <div className="flex items-center justify-between gap-2">
                  <Badge variant={p.scenario_type === 'COMBINED' ? 'critical' : 'high'}>
                    {p.scenario_type}
                  </Badge>
                  <span className="font-mono text-xs text-neutral-500">{p.duration_days} days</span>
                </div>
                <h3 className="font-display text-lg font-bold mt-2.5">{p.name}</h3>
                <p className="text-xs text-neutral-600 dark:text-neutral-400 mt-1 leading-relaxed">
                  {p.description}
                </p>
              </div>
              <Button
                size="sm"
                className="w-full"
                disabled={runningPresetId === p.id}
                onClick={() => handleRunPreset(p)}
                leftIcon={<Play className="w-3.5 h-3.5" />}
              >
                {runningPresetId === p.id ? 'Simulating...' : 'Execute Stress Test'}
              </Button>
            </div>
          ))}
        </div>
      </div>

      {/* Results Viewer */}
      {selectedResults && (
        <div className="card p-6 space-y-6 border-primary-500/40">
          <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2">
            <div>
              <div className="font-mono text-[11px] uppercase text-primary-500 dark:text-success-400">
                Simulation Telemetry Output
              </div>
              <h2 className="font-display text-xl font-bold">{selectedSimName}</h2>
            </div>
            <Button variant="outline" size="sm" onClick={() => setSelectedResults(null)}>
              Close Results
            </Button>
          </div>

          <div className="grid grid-cols-2 lg:grid-cols-4 border border-[#E4D9CB] rounded-2xl overflow-hidden bg-[#FAF7F2] divide-y lg:divide-y-0 lg:divide-x divide-[#E4D9CB]">
            <div className="p-4">
              <div className="text-xs font-semibold uppercase text-[#766A68] flex items-center gap-1">
                <AlertTriangle className="w-3.5 h-3.5 text-[#A93838]" /> Stockout Events
              </div>
              <div className="font-display text-2xl font-bold text-[#A93838] mt-1 tabular-nums">
                {selectedResults.total_stockout_events ?? 0}
              </div>
            </div>
            <div className="p-4">
              <div className="text-xs font-semibold uppercase text-[#766A68] flex items-center gap-1">
                <Truck className="w-3.5 h-3.5 text-[#542B35]" /> Transfers Executed
              </div>
              <div className="font-display text-2xl font-bold text-[#221A1D] mt-1 tabular-nums">
                {selectedResults.total_transfers_executed ?? 0}
              </div>
            </div>
            <div className="p-4">
              <div className="text-xs font-semibold uppercase text-[#766A68] flex items-center gap-1">
                <ShoppingCart className="w-3.5 h-3.5 text-[#B88735]" /> Emergency POs
              </div>
              <div className="font-display text-2xl font-bold text-[#221A1D] mt-1 tabular-nums">
                {selectedResults.total_procurement_orders ?? 0}
              </div>
            </div>
            <div className="p-4">
              <div className="text-xs font-semibold uppercase text-[#766A68] flex items-center gap-1">
                <Activity className="w-3.5 h-3.5 text-[#C87555]" /> Est. Response Cost
              </div>
              <div className="font-display text-2xl font-bold text-[#542B35] mt-1 tabular-nums">
                ${Math.round(selectedResults.total_cost ?? 0).toLocaleString()}
              </div>
            </div>
          </div>

          {snapshots.length > 0 && (
            <div>
              <div className="font-mono text-xs uppercase text-neutral-500 mb-2">
                Daily Network Stock Trajectory
              </div>
              <LineChart
                data={snapshots}
                xKey="day"
                series={[
                  { key: 'stock', name: 'Network Total Stock', color: '#C87555' },
                ]}
                height={250}
              />
            </div>
          )}

          {selectedResults.key_findings?.length > 0 && (
            <div className="p-4 rounded bg-neutral-50 dark:bg-neutral-950/60 border border-neutral-200 dark:border-neutral-800 space-y-1.5">
              <div className="font-mono text-xs uppercase font-semibold">Key Findings</div>
              <ul className="list-disc pl-5 text-xs space-y-1 text-neutral-700 dark:text-neutral-300">
                {selectedResults.key_findings.map((f, i) => (
                  <li key={i}>{f}</li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}

      {/* Past Simulations */}
      <div className="card overflow-hidden">
        <div className="px-5 py-4 border-b border-neutral-200 dark:border-neutral-800">
          <h2 className="font-display text-lg font-bold">Simulation Run Ledger ({simulations.length})</h2>
        </div>
        {loading && simulations.length === 0 ? (
          <div className="p-6 text-sm text-neutral-500">Loading simulation runs...</div>
        ) : simulations.length > 0 ? (
          <div className="table-container">
            <table className="table">
              <thead>
                <tr>
                  <th>Scenario Name</th>
                  <th>Type</th>
                  <th>Status</th>
                  <th>Created</th>
                  <th className="text-right">Actions</th>
                </tr>
              </thead>
              <tbody>
                {simulations.map((s) => (
                  <tr key={s.id}>
                    <td className="font-medium">{s.name}</td>
                    <td><Badge variant="primary">{s.scenario_type}</Badge></td>
                    <td>
                      <Badge variant={s.status === 'COMPLETED' ? 'low' : s.status === 'FAILED' ? 'critical' : 'medium'}>
                        {s.status}
                      </Badge>
                    </td>
                    <td className="font-mono text-xs text-neutral-500">
                      {s.created_at ? new Date(s.created_at).toLocaleString() : '—'}
                    </td>
                    <td className="text-right">
                      <div className="inline-flex gap-1.5">
                        <Button size="sm" variant="outline" onClick={() => handleInspect(s)}>
                          Inspect
                        </Button>
                        <Button
                          size="sm"
                          variant="outline-danger"
                          onClick={() => remove(s.id).then(() => toast.success('Simulation deleted')).catch(() => {})}
                        >
                          <Trash2 className="w-3.5 h-3.5" />
                        </Button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <div className="p-8">
            <EmptyState iconType="simulation" title="No simulation runs yet" description="Execute any preset crisis protocol above to view impact results." />
          </div>
        )}
      </div>

      {/* Custom Scenario Modal */}
      <Modal isOpen={showCustomModal} onClose={() => setShowCustomModal(false)} title="Configure Custom Crisis Scenario">
        <form onSubmit={handleRunCustom} className="space-y-4">
          <Input label="Scenario Name" required value={customForm.name} onChange={(e) => setCustomForm({ ...customForm, name: e.target.value })} />
          <div className="grid grid-cols-2 gap-3">
            <Select
              label="Scenario Type"
              value={customForm.scenario_type}
              onChange={(e) => setCustomForm({ ...customForm, scenario_type: e.target.value })}
              options={[
                { value: 'DEMAND_SURGE', label: 'Demand Surge' },
                { value: 'SUPPLY_DISRUPTION', label: 'Supply Disruption' },
                { value: 'FACILITY_OUTAGE', label: 'Facility Outage' },
                { value: 'COMBINED', label: 'Combined Disaster' },
              ]}
            />
            <Input label="Duration (Days)" type="number" min="1" max="90" required value={customForm.duration_days} onChange={(e) => setCustomForm({ ...customForm, duration_days: e.target.value })} />
          </div>
          <Input label="Demand Surge Multiplier" type="number" step="0.5" min="1" max="10" value={customForm.surge_multiplier} onChange={(e) => setCustomForm({ ...customForm, surge_multiplier: e.target.value })} />
          <div className="flex justify-end gap-2 pt-3 border-t border-neutral-200 dark:border-neutral-800">
            <Button type="button" variant="outline" onClick={() => setShowCustomModal(false)}>Cancel</Button>
            <Button type="submit">Run Custom Simulation</Button>
          </div>
        </form>
      </Modal>
    </div>
  )
}
