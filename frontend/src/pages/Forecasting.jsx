import { useState, useEffect } from 'react'
import {
  TrendingUp,
  Brain,
  AlertTriangle,
  RefreshCw,
  ShieldAlert,
  Sparkles,
} from 'lucide-react'
import { useNetworkRiskSummary, useCriticalShortages } from '../hooks'
import { hospitalService, medicineService, forecastingService } from '../services'
import { Button, Select, Badge, EmptyState, PageSkeleton } from '../components/common'
import { AreaChart } from '../components/charts'
import toast from 'react-hot-toast'

export default function Forecasting() {
  const [hospitals, setHospitals] = useState([])
  const [medicines, setMedicines] = useState([])
  const [selectedHospital, setSelectedHospital] = useState('')
  const [selectedMedicine, setSelectedMedicine] = useState('')
  const [selectedModel, setSelectedModel] = useState('ensemble')
  const [horizonDays, setHorizonDays] = useState(30)

  const [forecastResult, setForecastResult] = useState(null)
  const [riskResult, setRiskResult] = useState(null)
  const [comparison, setComparison] = useState(null)
  const [explanation, setExplanation] = useState(null)
  const [running, setRunning] = useState(false)

  const { summary: riskSummary, loading: riskLoading, refresh: refreshRisk } = useNetworkRiskSummary()
  const { shortages = [], loading: shortagesLoading, refresh: refreshShortages } = useCriticalShortages({ page_size: 20 })

  useEffect(() => {
    Promise.all([
      hospitalService.list({ size: 100 }),
      medicineService.list({ size: 100 }),
    ])
      .then(([hRes, mRes]) => {
        const hList = Array.isArray(hRes) ? hRes : hRes?.data || []
        const mList = Array.isArray(mRes) ? mRes : mRes?.data || []
        setHospitals(hList)
        setMedicines(mList)
        if (hList[0]) setSelectedHospital(hList[0].id)
        if (mList[0]) setSelectedMedicine(mList[0].id)
      })
      .catch(() => {})
  }, [])

  const runForecastAnalysis = async (hospId = selectedHospital, medId = selectedMedicine) => {
    if (!hospId || !medId) return
    setRunning(true)
    try {
      const [fc, rk, cmp, exp] = await Promise.all([
        forecastingService.generateForecast({
          hospital_id: hospId,
          medicine_id: medId,
          horizon_days: Number(horizonDays),
          model: selectedModel,
          history_days: 90,
        }),
        forecastingService.assessStockoutRisk({
          hospital_id: hospId,
          medicine_id: medId,
          horizon_days: Number(horizonDays),
          model: selectedModel,
          history_days: 90,
        }),
        forecastingService.compareModels(hospId, medId, Math.min(30, Number(horizonDays))).catch(() => null),
        forecastingService.explainForecast(hospId, medId, Number(horizonDays), selectedModel).catch(() => null),
      ])
      setForecastResult(fc)
      setRiskResult(rk)
      setComparison(cmp)
      setExplanation(exp)
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Forecast computation failed')
    } finally {
      setRunning(false)
    }
  }

  useEffect(() => {
    if (selectedHospital && selectedMedicine) {
      runForecastAnalysis(selectedHospital, selectedMedicine)
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [selectedHospital, selectedMedicine, selectedModel, horizonDays])

  const chartData = (forecastResult?.forecast || []).map((pt) => ({
    date: pt.forecast_date,
    predicted: Number(pt.predicted_demand?.toFixed(2) ?? 0),
    upper: Number(pt.upper_bound?.toFixed(2) ?? 0),
    lower: Number(pt.lower_bound?.toFixed(2) ?? 0),
  }))

  if (riskLoading && !riskSummary) return <PageSkeleton />

  return (
    <div className="space-y-6">
      <div className="card p-5 flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4">
        <div>
          <div className="font-mono text-[11px] uppercase tracking-widest text-primary-500">
            Shortage Early Warning
          </div>
          <h1 className="font-display text-2xl font-bold mt-1">Medicine Expected to Run Out</h1>
          <p className="text-sm text-neutral-500 mt-0.5">
            Predicts upcoming medicine demand and warns early when stock may drop below safe levels before delivery arrives.
          </p>
        </div>
        <Button
          variant="outline"
          size="sm"
          onClick={() => { refreshRisk(); refreshShortages(); runForecastAnalysis() }}
          leftIcon={<RefreshCw className="w-3.5 h-3.5" />}
        >
          Re-evaluate
        </Button>
      </div>

      {/* Network Summary Bar */}
      <div className="grid grid-cols-2 lg:grid-cols-4 border border-neutral-200 dark:border-neutral-800 rounded-lg overflow-hidden bg-neutral-0 dark:bg-neutral-900 divide-y lg:divide-y-0 lg:divide-x divide-neutral-200 dark:divide-neutral-800">
        <div className="p-4">
          <div className="font-mono text-[11px] uppercase text-neutral-500">Pairs Assessed</div>
          <div className="font-display text-2xl font-bold tabular-nums mt-1">{riskSummary?.total_assessments ?? 0}</div>
        </div>
        <div className="p-4">
          <div className="font-mono text-[11px] uppercase text-danger-500">Critical Risk</div>
          <div className="font-display text-2xl font-bold tabular-nums mt-1 text-danger-500">{riskSummary?.critical_count ?? 0}</div>
        </div>
        <div className="p-4">
          <div className="font-mono text-[11px] uppercase text-warning-500">High Risk</div>
          <div className="font-display text-2xl font-bold tabular-nums mt-1 text-warning-500">{riskSummary?.high_count ?? 0}</div>
        </div>
        <div className="p-4">
          <div className="font-mono text-[11px] uppercase text-neutral-500">Active Model</div>
          <div className="font-mono text-lg font-bold uppercase mt-1 text-primary-500 dark:text-success-400">{selectedModel}</div>
        </div>
      </div>

      {/* Interactive Forecast Workbench */}
      <div className="card p-5 space-y-5">
        <div className="grid grid-cols-1 md:grid-cols-5 gap-3 items-end">
          <div className="md:col-span-2">
            <Select
              label="Hospital"
              value={selectedHospital}
              onChange={(e) => setSelectedHospital(e.target.value)}
              options={hospitals.map((h) => ({ value: h.id, label: h.name }))}
            />
          </div>
          <div className="md:col-span-1">
            <Select
              label="Medicine"
              value={selectedMedicine}
              onChange={(e) => setSelectedMedicine(e.target.value)}
              options={medicines.map((m) => ({ value: m.id, label: `${m.generic_name} ${m.strength}` }))}
            />
          </div>
          <Select
            label="Algorithm"
            value={selectedModel}
            onChange={(e) => setSelectedModel(e.target.value)}
            options={[
              { value: 'ensemble', label: 'Ensemble (Best)' },
              { value: 'holt_winters', label: 'Holt-Winters' },
              { value: 'wma', label: 'Weighted MA' },
              { value: 'sma', label: 'Simple MA' },
              { value: 'arima', label: 'ARIMA / AR(1)' },
            ]}
          />
          <div className="flex gap-2">
            <Select
              label="Horizon"
              value={String(horizonDays)}
              onChange={(e) => setHorizonDays(Number(e.target.value))}
              options={[
                { value: '7', label: '7 Days' },
                { value: '14', label: '14 Days' },
                { value: '30', label: '30 Days' },
                { value: '60', label: '60 Days' },
              ]}
            />
            <Button className="self-end" onClick={() => runForecastAnalysis()} disabled={running} leftIcon={<Brain className="w-4 h-4" />}>
              {running ? '...' : 'Run'}
            </Button>
          </div>
        </div>

        <div className="grid grid-cols-1 xl:grid-cols-12 gap-6 pt-2">
          {/* Forecast Chart */}
          <div className="xl:col-span-8 min-w-0">
            <div className="flex items-center justify-between mb-3">
              <div>
                <div className="font-mono text-[11px] uppercase text-neutral-500">
                  Predicted Demand Trajectory ({horizonDays}d)
                </div>
                <h2 className="font-display text-lg font-bold">
                  {forecastResult?.medicine_name || 'Select medicine'} · {forecastResult?.hospital_name || ''}
                </h2>
              </div>
              {forecastResult && (
                <div className="flex items-center gap-2 font-mono text-xs">
                  <Badge variant="medium">MAE: {Number(forecastResult.mae || 0).toFixed(2)}</Badge>
                  <Badge variant="low">CONF: {Math.round((forecastResult.confidence || 0) * 100)}%</Badge>
                </div>
              )}
            </div>

            {chartData.length > 0 ? (
              <AreaChart
                data={chartData}
                xKey="date"
                series={[
                  { key: 'upper', name: '95% Upper Bound', color: '#D6A34D' },
                  { key: 'predicted', name: 'Predicted Demand', color: '#C87555' },
                  { key: 'lower', name: '95% Lower Bound', color: '#8C6D62' },
                ]}
                height={300}
              />
            ) : (
              <EmptyState iconType="forecast" title="Select hospital & medicine" description="Run forecast to plot demand trajectory." />
            )}
          </div>

          {/* Risk Telemetry Panel */}
          <div className="xl:col-span-4 space-y-4">
            <div className="p-4 rounded-md border border-neutral-200 dark:border-neutral-800 bg-neutral-50 dark:bg-neutral-950/60 space-y-3">
              <div className="flex items-center justify-between">
                <span className="font-mono text-xs uppercase text-neutral-500">Stockout Risk Score</span>
                <Badge variant={
                  riskResult?.risk_level === 'CRITICAL' ? 'critical' :
                  riskResult?.risk_level === 'HIGH' ? 'high' :
                  riskResult?.risk_level === 'MEDIUM' ? 'medium' : 'low'
                }>
                  {riskResult?.risk_level || 'N/A'}
                </Badge>
              </div>
              <div className="flex items-baseline gap-2">
                <span className="font-display text-4xl font-bold tabular-nums">
                  {riskResult?.risk_score ?? 0}
                </span>
                <span className="font-mono text-sm text-neutral-500">/ 100</span>
              </div>
              <div className="grid grid-cols-2 gap-2 text-xs pt-2 border-t border-neutral-200 dark:border-neutral-800">
                <div>
                  <div className="text-neutral-500">Current Stock</div>
                  <div className="font-mono font-semibold">{riskResult?.current_stock ?? 0} units</div>
                </div>
                <div>
                  <div className="text-neutral-500">Days of Supply</div>
                  <div className="font-mono font-semibold">{Number(riskResult?.days_of_supply ?? 0).toFixed(1)} days</div>
                </div>
                <div>
                  <div className="text-neutral-500">Avg Daily Demand</div>
                  <div className="font-mono font-semibold">{Number(riskResult?.average_daily_demand ?? 0).toFixed(1)}/day</div>
                </div>
                <div>
                  <div className="text-neutral-500">Recommended</div>
                  <div className="font-mono font-semibold text-primary-600 dark:text-success-400">{riskResult?.recommended_action || 'MONITOR'}</div>
                </div>
              </div>
            </div>

            {explanation?.explanation && (
              <div className="p-4 rounded-md border border-neutral-200 dark:border-neutral-800 bg-neutral-0 dark:bg-neutral-900">
                <div className="flex items-center gap-1.5 font-mono text-[11px] uppercase text-primary-500 dark:text-success-400 mb-2">
                  <Sparkles className="w-3.5 h-3.5" /> Explainable AI Rationale
                </div>
                <p className="text-xs text-neutral-600 dark:text-neutral-300 whitespace-pre-line leading-relaxed max-h-48 overflow-y-auto">
                  {explanation.explanation}
                </p>
              </div>
            )}
          </div>
        </div>

        {/* Holdout Model Evaluation Table */}
        {comparison?.comparisons?.length > 0 && (
          <div className="pt-4 border-t border-neutral-200 dark:border-neutral-800">
            <div className="font-mono text-xs uppercase text-neutral-500 mb-2">
              Holdout Evaluation ({comparison.holdout_days}d test split) · Winner: <strong>{comparison.best_model}</strong>
            </div>
            <div className="table-container">
              <table className="table">
                <thead>
                  <tr>
                    <th>Model</th>
                    <th className="text-right">MAE</th>
                    <th className="text-right">RMSE</th>
                    <th className="text-right">MAPE</th>
                    <th className="text-right">95% Coverage</th>
                    <th>Selected</th>
                  </tr>
                </thead>
                <tbody>
                  {comparison.comparisons.map((c) => (
                    <tr key={c.model}>
                      <td className="font-mono font-semibold uppercase">{c.model}</td>
                      <td className="text-right font-mono">{Number(c.mae).toFixed(2)}</td>
                      <td className="text-right font-mono">{Number(c.rmse).toFixed(2)}</td>
                      <td className="text-right font-mono">{Number(c.mape).toFixed(1)}%</td>
                      <td className="text-right font-mono">{Math.round((c.coverage || 0) * 100)}%</td>
                      <td>{c.is_best ? <Badge variant="low">BEST</Badge> : '—'}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}
      </div>

      {/* Network Critical Shortages */}
      <div className="card overflow-hidden">
        <div className="px-5 py-4 border-b border-neutral-200 dark:border-neutral-800 flex items-center gap-2">
          <ShieldAlert className="w-4 h-4 text-danger-500" />
          <h2 className="font-display text-lg font-bold">Network-Wide Stockout Alerts</h2>
        </div>
        {shortagesLoading ? (
          <div className="p-6 text-sm text-neutral-500">Scanning network stockout alerts...</div>
        ) : shortages.length > 0 ? (
          <div className="table-container">
            <table className="table">
              <thead>
                <tr>
                  <th>Hospital</th>
                  <th>Medicine</th>
                  <th className="text-right">Stock</th>
                  <th className="text-right">Days Supply</th>
                  <th className="text-right">Risk Score</th>
                  <th>Action</th>
                </tr>
              </thead>
              <tbody>
                {shortages.map((s, idx) => (
                  <tr
                    key={`${s.hospital_id}-${s.medicine_id}-${idx}`}
                    className="cursor-pointer"
                    onClick={() => {
                      setSelectedHospital(s.hospital_id)
                      setSelectedMedicine(s.medicine_id)
                    }}
                  >
                    <td className="font-medium">{s.hospital_name}</td>
                    <td>{s.medicine_name}</td>
                    <td className="text-right font-mono tabular-nums">{s.current_stock}</td>
                    <td className="text-right font-mono tabular-nums">{Number(s.days_of_supply).toFixed(1)}d</td>
                    <td className="text-right">
                      <Badge variant={s.risk_score >= 80 ? 'critical' : 'high'}>
                        {s.risk_score}/100 ({s.risk_level})
                      </Badge>
                    </td>
                    <td className="font-mono text-xs">{s.recommended_action}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <div className="p-8">
            <EmptyState iconType="forecast" title="No critical shortages" description="All monitored hospital-medicine pairs are adequately stocked." />
          </div>
        )}
      </div>
    </div>
  )
}
