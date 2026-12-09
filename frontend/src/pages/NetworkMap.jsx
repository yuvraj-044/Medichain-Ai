import { useState, useEffect, useMemo } from 'react'
import { useNavigate } from 'react-router-dom'
import { MapContainer, TileLayer, CircleMarker, Popup, Polyline } from 'react-leaflet'
import 'leaflet/dist/leaflet.css'
import { Building2, RefreshCw, Truck, ArrowUpRight } from 'lucide-react'
import { useHospitalMap } from '../hooks'
import { networkMapService } from '../services'
import { Button, Badge, PageSkeleton } from '../components/common'

const STATUS_COLOR = {
  critical: '#d64227',
  warning: '#c97a10',
  normal: '#0a5c4a',
}

export default function NetworkMap() {
  const navigate = useNavigate()
  const { mapData, loading, refresh } = useHospitalMap()
  const [distanceMatrix, setDistanceMatrix] = useState(null)
  const [statusFilter, setStatusFilter] = useState('')
  const [isDark, setIsDark] = useState(false)

  useEffect(() => {
    setIsDark(document.documentElement.classList.contains('dark'))
    networkMapService.getDistanceMatrix().then(setDistanceMatrix).catch(() => {})
  }, [])

  const hospitals = useMemo(() => {
    const raw = mapData?.hospitals || []
    if (!statusFilter) return raw
    return raw.filter((h) => h.status === statusFilter)
  }, [mapData, statusFilter])

  const transfers = mapData?.transfers || []

  const center = useMemo(() => {
    if (hospitals.length === 0) return [40.7128, -74.006]
    const avgLat = hospitals.reduce((s, h) => s + Number(h.latitude), 0) / hospitals.length
    const avgLon = hospitals.reduce((s, h) => s + Number(h.longitude), 0) / hospitals.length
    return [avgLat, avgLon]
  }, [hospitals])

  if (loading && !mapData) return <PageSkeleton />

  const tileUrl = isDark
    ? 'https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png'
    : 'https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png'

  return (
    <div className="space-y-6">
      <div className="card p-5 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <div className="font-mono text-[11px] uppercase tracking-widest text-primary-500 dark:text-success-400">
            Geospatial Supply Telemetry
          </div>
          <h1 className="font-display text-2xl font-bold mt-1">Hospital Network Map</h1>
          <p className="text-sm text-neutral-500 mt-0.5">
            {hospitals.length} geolocated facilities · {transfers.length} active transfer corridors
          </p>
        </div>
        <div className="flex items-center gap-2">
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="input w-44 text-xs"
          >
            <option value="">All Statuses</option>
            <option value="normal">Normal</option>
            <option value="warning">Warning</option>
            <option value="critical">Critical</option>
          </select>
          <Button variant="outline" size="sm" onClick={() => refresh()} leftIcon={<RefreshCw className="w-3.5 h-3.5" />}>
            Sync
          </Button>
        </div>
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-12 gap-6">
        <div className="xl:col-span-8 card overflow-hidden" style={{ height: 540 }}>
          <MapContainer center={center} zoom={10} style={{ height: '100%', width: '100%' }}>
            <TileLayer
              attribution="&copy; OpenStreetMap &copy; CARTO"
              url={tileUrl}
            />
            {hospitals.map((h) => {
              const color = STATUS_COLOR[h.status] || STATUS_COLOR.normal
              return (
                <CircleMarker
                  key={h.id}
                  center={[h.latitude, h.longitude]}
                  radius={Math.max(8, Math.min(18, Math.sqrt(h.bed_capacity || 100) * 0.65))}
                  pathOptions={{
                    color,
                    fillColor: color,
                    fillOpacity: 0.75,
                    weight: 2,
                  }}
                >
                  <Popup>
                    <div className="space-y-1.5 min-w-[200px]">
                      <div className="font-bold text-sm">{h.name}</div>
                      <div className="text-xs text-neutral-600">{h.hospital_type} · {h.bed_capacity} beds</div>
                      <div className="text-xs font-mono">
                        Batches: {h.total_inventory_items} · Low Stock: {h.low_stock_count} · Expiring: {h.expiring_count}
                      </div>
                      <button
                        type="button"
                        onClick={() => navigate(`/hospitals/${h.id}`)}
                        className="text-xs font-semibold text-primary-600 hover:underline inline-flex items-center gap-1 pt-1"
                      >
                        Inspect Facility <ArrowUpRight className="w-3 h-3" />
                      </button>
                    </div>
                  </Popup>
                </CircleMarker>
              )
            })}

            {transfers.map((t) => (
              <Polyline
                key={t.id}
                positions={[
                  [t.from_latitude, t.from_longitude],
                  [t.to_latitude, t.to_longitude],
                ]}
                pathOptions={{ color: '#1d4e89', weight: 3, dashArray: '6 6' }}
              />
            ))}
          </MapContainer>
        </div>

        {/* Facility Sidebar */}
        <div className="xl:col-span-4 card overflow-hidden flex flex-col" style={{ height: 540 }}>
          <div className="px-4 py-3 border-b border-neutral-200 dark:border-neutral-800 flex items-center justify-between">
            <span className="font-mono text-xs uppercase font-semibold">Facility Directory ({hospitals.length})</span>
            <div className="flex items-center gap-2 text-[10px] font-mono">
              <span className="inline-flex items-center gap-1"><span className="w-2 h-2 rounded-full bg-primary-500" /> OK</span>
              <span className="inline-flex items-center gap-1"><span className="w-2 h-2 rounded-full bg-warning-500" /> WARN</span>
              <span className="inline-flex items-center gap-1"><span className="w-2 h-2 rounded-full bg-danger-500" /> CRIT</span>
            </div>
          </div>
          <div className="flex-1 overflow-y-auto divide-y divide-neutral-200/70 dark:divide-neutral-800">
            {hospitals.map((h) => (
              <button
                key={h.id}
                type="button"
                onClick={() => navigate(`/hospitals/${h.id}`)}
                className="w-full px-4 py-3 text-left hover:bg-neutral-100/60 dark:hover:bg-neutral-800/50 transition-colors"
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="text-sm font-semibold truncate flex items-center gap-1.5">
                    <Building2 className="w-3.5 h-3.5 text-neutral-400" />
                    {h.name}
                  </span>
                  <Badge variant={h.status === 'critical' ? 'critical' : h.status === 'warning' ? 'high' : 'low'}>
                    {h.status || 'normal'}
                  </Badge>
                </div>
                <div className="font-mono text-[11px] text-neutral-500 mt-1 flex items-center justify-between">
                  <span>{h.total_inventory_items} batches · {h.low_stock_count} low</span>
                  <span>{h.bed_capacity} beds</span>
                </div>
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* Transport Matrix Summary */}
      {distanceMatrix?.matrix?.length > 0 && (
        <div className="card p-5">
          <div className="flex items-center gap-2 mb-3">
            <Truck className="w-4 h-4 text-primary-500" />
            <h2 className="font-display text-lg font-bold">Closest Inter-Hospital Transport Corridors</h2>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
            {distanceMatrix.matrix.slice(0, 6).map((m, i) => (
              <div key={i} className="p-3 rounded border border-neutral-200 dark:border-neutral-800 text-xs flex items-center justify-between">
                <div className="truncate pr-2">
                  <div className="font-medium truncate">{m.from_hospital_name}</div>
                  <div className="text-neutral-500 truncate">&rarr; {m.to_hospital_name}</div>
                </div>
                <div className="text-right font-mono flex-shrink-0">
                  <div className="font-semibold">{Number(m.distance_km).toFixed(1)} km</div>
                  <div className="text-neutral-500">{Number(m.transport_hours).toFixed(2)}h</div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}
