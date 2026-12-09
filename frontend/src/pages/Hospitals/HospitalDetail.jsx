import { useState, useEffect } from 'react'
import { useParams, useNavigate, Link } from 'react-router-dom'
import {
  ArrowLeft,
  Building2,
  MapPin,
  Phone,
  Mail,
  BedDouble,
  Package,
  AlertTriangle,
  Activity,
} from 'lucide-react'
import { useHospital, useHospitalStats, useHospitalInventory, useHospitalExpiryAnalysis } from '../../hooks'
import { Button, Badge, PageSkeleton, EmptyState } from '../../components/common'

export default function HospitalDetail() {
  const { id } = useParams()
  const navigate = useNavigate()
  const [activeTab, setActiveTab] = useState('inventory')

  const { hospital, loading } = useHospital(id)
  const { stats } = useHospitalStats(id)
  const { inventory = [], loading: invLoading } = useHospitalInventory(id, { page_size: 50 })
  const { analysis: expiryAnalysis } = useHospitalExpiryAnalysis(id)

  useEffect(() => {
    window.scrollTo(0, 0)
  }, [id])

  if (loading) return <PageSkeleton />

  if (!hospital) {
    return (
      <div className="card p-8">
        <EmptyState
          iconType="network"
          title="Facility Not Found"
          description="The requested hospital record does not exist."
          action={{ children: 'Back to Hospitals', onClick: () => navigate('/hospitals') }}
        />
      </div>
    )
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center gap-3">
        <Button variant="outline" size="sm" onClick={() => navigate('/hospitals')} leftIcon={<ArrowLeft className="w-3.5 h-3.5" />}>
          Hospitals
        </Button>
        <span className="font-mono text-xs text-neutral-500">ID: {hospital.id}</span>
      </div>

      {/* Header Banner */}
      <div className="card p-6 flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4">
        <div className="space-y-2">
          <div className="flex items-center gap-2.5">
            <Badge variant="primary">{hospital.hospital_type}</Badge>
            <Badge variant={hospital.is_active ? 'low' : 'neutral'}>
              {hospital.is_active ? 'OPERATIONAL' : 'INACTIVE'}
            </Badge>
          </div>
          <h1 className="font-display text-2xl sm:text-3xl font-bold">{hospital.name}</h1>
          <div className="flex flex-wrap items-center gap-4 text-xs text-neutral-600 dark:text-neutral-400">
            <span className="flex items-center gap-1"><MapPin className="w-3.5 h-3.5" /> {hospital.address}</span>
            {hospital.contact_phone && <span className="flex items-center gap-1"><Phone className="w-3.5 h-3.5" /> {hospital.contact_phone}</span>}
            {hospital.contact_email && <span className="flex items-center gap-1"><Mail className="w-3.5 h-3.5" /> {hospital.contact_email}</span>}
            <span className="flex items-center gap-1 font-mono"><BedDouble className="w-3.5 h-3.5" /> {hospital.bed_capacity} beds</span>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <Link to="/forecasting" className="btn-outline btn-sm">Demand Forecast</Link>
          <Link to="/redistribution" className="btn-primary btn-sm">Redistribute Stock</Link>
        </div>
      </div>

      {/* KPI Strip */}
      <div className="grid grid-cols-2 lg:grid-cols-4 border border-neutral-200 dark:border-neutral-800 rounded-lg overflow-hidden bg-neutral-0 dark:bg-neutral-900 divide-y lg:divide-y-0 lg:divide-x divide-neutral-200 dark:divide-neutral-800">
        <div className="p-4">
          <div className="font-mono text-[11px] uppercase text-neutral-500 flex items-center gap-1.5">
            <Package className="w-3.5 h-3.5 text-primary-500" /> Tracked Batches
          </div>
          <div className="font-display text-2xl font-bold tabular-nums mt-1">{stats?.total_batches ?? 0}</div>
        </div>
        <div className="p-4">
          <div className="font-mono text-[11px] uppercase text-neutral-500 flex items-center gap-1.5">
            <Building2 className="w-3.5 h-3.5 text-info-500" /> Available Units
          </div>
          <div className="font-display text-2xl font-bold tabular-nums mt-1">{(stats?.available_quantity ?? 0).toLocaleString()}</div>
        </div>
        <div className="p-4">
          <div className="font-mono text-[11px] uppercase text-neutral-500 flex items-center gap-1.5">
            <AlertTriangle className="w-3.5 h-3.5 text-warning-500" /> Expiring (&le;30d)
          </div>
          <div className="font-display text-2xl font-bold tabular-nums mt-1 text-warning-500">{stats?.expiring_30_days ?? 0}</div>
        </div>
        <div className="p-4">
          <div className="font-mono text-[11px] uppercase text-neutral-500 flex items-center gap-1.5">
            <Activity className="w-3.5 h-3.5 text-success-500" /> 30d Dispensed
          </div>
          <div className="font-display text-2xl font-bold tabular-nums mt-1">{(stats?.consumed_last_30_days ?? 0).toLocaleString()}</div>
        </div>
      </div>

      {/* Tabs */}
      <div className="flex items-center gap-2 border-b border-neutral-200 dark:border-neutral-800">
        {[
          { id: 'inventory', label: `Medicine Stock (${inventory.length})` },
          { id: 'expiry', label: `Expiry Analysis (${expiryAnalysis?.batches_at_risk?.length || 0})` },
          { id: 'departments', label: `Wards & Coordinates` },
        ].map((t) => (
          <button
            key={t.id}
            onClick={() => setActiveTab(t.id)}
            className={`px-4 py-2.5 text-sm font-medium border-b-2 transition-colors ${
              activeTab === t.id
                ? 'border-primary-500 text-primary-600 dark:border-success-400 dark:text-success-400'
                : 'border-transparent text-neutral-500 hover:text-neutral-900 dark:hover:text-neutral-100'
            }`}
          >
            {t.label}
          </button>
        ))}
      </div>

      {activeTab === 'inventory' && (
        <div className="card overflow-hidden">
          {invLoading ? (
            <div className="p-6 text-sm text-neutral-500">Loading facility inventory...</div>
          ) : inventory.length > 0 ? (
            <div className="table-container">
              <table className="table">
                <thead>
                  <tr>
                    <th>Medicine</th>
                    <th className="text-right">Total On Hand</th>
                    <th className="text-right">Available</th>
                    <th className="text-right">Reserved</th>
                    <th className="text-right">Batches</th>
                  </tr>
                </thead>
                <tbody>
                  {inventory.map((item) => (
                    <tr key={item.medicine_id}>
                      <td className="font-medium">{item.medicine_name}</td>
                      <td className="text-right font-mono tabular-nums">{item.total_quantity?.toLocaleString()}</td>
                      <td className="text-right font-mono tabular-nums text-success-600 dark:text-success-400">{item.available_quantity?.toLocaleString()}</td>
                      <td className="text-right font-mono tabular-nums text-neutral-500">{item.reserved_quantity?.toLocaleString()}</td>
                      <td className="text-right font-mono tabular-nums">{item.batches?.length || 0}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <div className="p-8">
              <EmptyState iconType="data" title="No inventory at this facility" description="No active medicine batches recorded." />
            </div>
          )}
        </div>
      )}

      {activeTab === 'expiry' && (
        <div className="card overflow-hidden">
          {expiryAnalysis?.batches_at_risk?.length > 0 ? (
            <div className="table-container">
              <table className="table">
                <thead>
                  <tr>
                    <th>Batch</th>
                    <th>Medicine</th>
                    <th>Expiry Date</th>
                    <th className="text-right">Days Left</th>
                    <th className="text-right">Available</th>
                    <th>Risk</th>
                  </tr>
                </thead>
                <tbody>
                  {expiryAnalysis.batches_at_risk.slice(0, 25).map((b) => (
                    <tr key={b.batch_id}>
                      <td className="font-mono text-xs">{b.batch_number}</td>
                      <td className="font-medium">{b.medicine_name}</td>
                      <td className="font-mono text-xs">{b.expiry_date}</td>
                      <td className="text-right font-mono tabular-nums">{b.days_to_expiry}d</td>
                      <td className="text-right font-mono tabular-nums">{b.available_quantity}</td>
                      <td>
                        <Badge variant={b.risk_level === 'CRITICAL' ? 'critical' : b.risk_level === 'HIGH' ? 'high' : 'medium'}>
                          {b.risk_level}
                        </Badge>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <div className="p-8">
              <EmptyState iconType="expiry" title="No near-expiry batches" description="All batches at this hospital are within safe shelf life." />
            </div>
          )}
        </div>
      )}

      {activeTab === 'departments' && (
        <div className="card p-6 grid grid-cols-1 md:grid-cols-2 gap-6">
          <div>
            <div className="font-mono text-xs uppercase text-neutral-500 mb-3">Active Clinical Wards</div>
            <div className="flex flex-wrap gap-2">
              {(hospital.departments || []).map((dept) => (
                <Badge key={dept} variant="primary">{dept}</Badge>
              ))}
            </div>
          </div>
          <div>
            <div className="font-mono text-xs uppercase text-neutral-500 mb-3">Geolocation Telemetry</div>
            <div className="font-mono text-sm space-y-1">
              <div>LAT: {hospital.latitude}</div>
              <div>LON: {hospital.longitude}</div>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
