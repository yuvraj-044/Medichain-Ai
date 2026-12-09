import { useParams, useNavigate } from 'react-router-dom'
import { ArrowLeft, Pill, Snowflake, Shield, Thermometer, Building2 } from 'lucide-react'
import { useMedicine, useMedicineNetworkStats } from '../../hooks'
import { Button, Badge, PageSkeleton, EmptyState } from '../../components/common'

export default function MedicineDetail() {
  const { id } = useParams()
  const navigate = useNavigate()
  const { medicine, loading } = useMedicine(id)
  const { stats, loading: statsLoading } = useMedicineNetworkStats(id)

  if (loading) return <PageSkeleton />

  if (!medicine) {
    return (
      <div className="card p-8">
        <EmptyState
          iconType="medicines"
          title="Medicine Not Found"
          description="This medicine record could not be located."
          action={{ children: 'Back to Catalog', onClick: () => navigate('/medicines') }}
        />
      </div>
    )
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center gap-3">
        <Button variant="outline" size="sm" onClick={() => navigate('/medicines')} leftIcon={<ArrowLeft className="w-3.5 h-3.5" />}>
          Catalog
        </Button>
        <span className="font-mono text-xs text-neutral-500">ATC: {medicine.atc_code || 'N/A'}</span>
      </div>

      <div className="card p-6 flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4">
        <div className="space-y-2">
          <div className="flex flex-wrap items-center gap-2">
            <Badge variant="primary">{medicine.category}</Badge>
            <Badge variant="neutral">{medicine.form} · {medicine.route}</Badge>
            {medicine.cold_chain && (
              <Badge variant="medium"><Snowflake className="w-3 h-3" /> COLD CHAIN</Badge>
            )}
            {medicine.controlled_schedule && medicine.controlled_schedule !== 'NONE' && (
              <Badge variant="high"><Shield className="w-3 h-3" /> {medicine.controlled_schedule}</Badge>
            )}
          </div>
          <h1 className="font-display text-2xl sm:text-3xl font-bold">
            {medicine.generic_name} <span className="font-mono text-xl text-neutral-500">{medicine.strength}</span>
          </h1>
          <div className="flex flex-wrap items-center gap-4 text-xs text-neutral-600 dark:text-neutral-400">
            {medicine.brand_name && <span>Brand: <strong>{medicine.brand_name}</strong></span>}
            <span className="flex items-center gap-1 font-mono">
              <Thermometer className="w-3.5 h-3.5" />
              Storage: {medicine.storage_temp_min ?? 15}°C – {medicine.storage_temp_max ?? 25}°C
            </span>
          </div>
        </div>
      </div>

      {/* Network Distribution */}
      <div className="grid grid-cols-2 lg:grid-cols-4 border border-neutral-200 dark:border-neutral-800 rounded-lg overflow-hidden bg-neutral-0 dark:bg-neutral-900 divide-y lg:divide-y-0 lg:divide-x divide-neutral-200 dark:divide-neutral-800">
        <div className="p-4">
          <div className="font-mono text-[11px] uppercase text-neutral-500">Total Network Stock</div>
          <div className="font-display text-2xl font-bold tabular-nums mt-1">{(stats?.total_stock ?? 0).toLocaleString()}</div>
        </div>
        <div className="p-4">
          <div className="font-mono text-[11px] uppercase text-neutral-500">Available Units</div>
          <div className="font-display text-2xl font-bold tabular-nums mt-1 text-success-600 dark:text-success-400">{(stats?.total_available ?? 0).toLocaleString()}</div>
        </div>
        <div className="p-4">
          <div className="font-mono text-[11px] uppercase text-neutral-500">Hospitals Stocking</div>
          <div className="font-display text-2xl font-bold tabular-nums mt-1">{stats?.hospitals_stocking ?? 0}</div>
        </div>
        <div className="p-4">
          <div className="font-mono text-[11px] uppercase text-neutral-500">30d Consumed</div>
          <div className="font-display text-2xl font-bold tabular-nums mt-1">{(stats?.consumed_last_30_days ?? 0).toLocaleString()}</div>
        </div>
      </div>

      <div className="card overflow-hidden">
        <div className="px-5 py-4 border-b border-neutral-200 dark:border-neutral-800 flex items-center gap-2">
          <Building2 className="w-4 h-4 text-primary-500" />
          <h2 className="font-display text-lg font-bold">Distribution by Hospital</h2>
        </div>
        {statsLoading ? (
          <div className="p-6 text-sm text-neutral-500">Loading facility breakdown...</div>
        ) : stats?.by_hospital?.length > 0 ? (
          <div className="table-container">
            <table className="table">
              <thead>
                <tr>
                  <th>Hospital</th>
                  <th className="text-right">On Hand</th>
                  <th className="text-right">Available</th>
                  <th className="text-right">Batches</th>
                  <th>Earliest Expiry</th>
                </tr>
              </thead>
              <tbody>
                {stats.by_hospital.map((h) => (
                  <tr key={h.hospital_id} className="cursor-pointer" onClick={() => navigate(`/hospitals/${h.hospital_id}`)}>
                    <td className="font-medium">{h.hospital_name}</td>
                    <td className="text-right font-mono tabular-nums">{h.quantity_on_hand?.toLocaleString()}</td>
                    <td className="text-right font-mono tabular-nums text-success-600 dark:text-success-400">{h.available_quantity?.toLocaleString()}</td>
                    <td className="text-right font-mono tabular-nums">{h.batch_count}</td>
                    <td className="font-mono text-xs">{h.earliest_expiry}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <div className="p-8">
            <EmptyState iconType="data" title="No stock in network" description="No active batches found for this medicine." />
          </div>
        )}
      </div>
    </div>
  )
}
