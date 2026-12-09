import { useState, useEffect, useMemo } from 'react'
import { useNavigate } from 'react-router-dom'
import { MapContainer, TileLayer, CircleMarker, Popup, Polyline } from 'react-leaflet'
import 'leaflet/dist/leaflet.css'
import { Building2, RefreshCw, Truck, ArrowUpRight } from 'lucide-react'
import { useHospitalMap } from '../hooks'
import { networkMapService } from '../services'
import { Button, Badge, PageSkeleton } from '../components/common'

const STATUS_COLOR = {
  critical: '#A93838', // Restrained Crimson Red
  warning: '#D6A34D',  // Muted Gold
  normal: '#542B35',   // Deep Burgundy
}

export default function NetworkMap() {
  const navigate = useNavigate()
  const { mapData, loading, refresh } = useHospitalMap()
  const [distanceMatrix, setDistanceMatrix] = useState(null)
  const [statusFilter, setStatusFilter] = useState('')

  useEffect(() => {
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

  const tileUrl = 'https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png'

  return (
    <div className="space-y-6">
      <div className="card p-6 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <div className="text-xs font-semibold uppercase tracking-wider text-[#C87555]">
            Geospatial Redistribution Network
          </div>
          <h1 className="font-display text-2xl font-bold text-[#221A1D] mt-1">Hospital Network Map</h1>
          <p className="text-sm text-[#5B5052] mt-0.5">
            {hospitals.length} geolocated hospitals · {transfers.length} active transfer corridors
          </p>
        </div>
        <div className="flex items-center gap-2.5">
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
            Refresh
          </Button>
        </div>
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-12 gap-6">
        <div className="xl:col-span-8 card overflow-hidden" style={{ height: 540 }}>
          <MapContainer center={center} zoom={10} style={{ height: '100%', width: '100%' }}>
            <TileLayer attribution="&copy; OpenStreetMap &copy; CARTO" url={tileUrl} />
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
                    fillOpacity: 0.78,
                    weight: 2,
                  }}
                >
                  <Popup>
                    <div className="space-y-1.5 min-w-[200px]">
                      <div className="font-display font-bold text-sm text-[#221A1D]">{h.name}</div>
                      <div className="text-xs text-[#5B5052]">
                        {h.hospital_type} · {h.bed_capacity} beds
                      </div>
                      <div className="text-xs text-[#542B35] font-medium">
                        Batches: {h.total_inventory_items} · Low: {h.low_stock_count} · Expiring: {h.expiring_count}
                      </div>
                      <button
                        type="button"
                        onClick={() => navigate(`/hospitals/${h.id}`)}
                        className="text-xs font-semibold text-[#C87555] hover:text-[#542B35] inline-flex items-center gap-1 pt-1"
                      >
                        Inspect Hospital <ArrowUpRight className="w-3 h-3" />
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
                pathOptions={{ color: '#C87555', weight: 3, dashArray: '6 6' }}
              />
            ))}
          </MapContainer>
        </div>

        {/* Facility Directory */}
        <div className="xl:col-span-4 card overflow-hidden flex flex-col" style={{ height: 540 }}>
          <div className="px-5 py-3.5 border-b border-[#E4D9CB] bg-[#FAF7F2] flex items-center justify-between">
            <span className="text-xs uppercase font-semibold tracking-wider text-[#542B35]">
              Hospitals ({hospitals.length})
            </span>
            <div className="flex items-center gap-2.5 text-[11px] font-medium text-[#5B5052]">
              <span className="inline-flex items-center gap-1">
                <span className="w-2 h-2 rounded-full bg-[#542B35]" /> OK
              </span>
              <span className="inline-flex items-center gap-1">
                <span className="w-2 h-2 rounded-full bg-[#D6A34D]" /> WARN
              </span>
              <span className="inline-flex items-center gap-1">
                <span className="w-2 h-2 rounded-full bg-[#A93838]" /> CRIT
              </span>
            </div>
          </div>
          <div className="flex-1 overflow-y-auto divide-y divide-[#EFE7DC]">
            {hospitals.map((h) => (
              <button
                key={h.id}
                type="button"
                onClick={() => navigate(`/hospitals/${h.id}`)}
                className="w-full px-5 py-3.5 text-left hover:bg-[#FAF7F2] transition-colors"
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="text-sm font-semibold text-[#221A1D] truncate flex items-center gap-2">
                    <Building2 className="w-3.5 h-3.5 text-[#C87555]" />
                    {h.name}
                  </span>
                  <Badge variant={h.status === 'critical' ? 'critical' : h.status === 'warning' ? 'high' : 'low'}>
                    {h.status || 'normal'}
                  </Badge>
                </div>
                <div className="text-xs text-[#5B5052] mt-1 flex items-center justify-between">
                  <span>
                    {h.total_inventory_items} batches · {h.low_stock_count} low stock
                  </span>
                  <span>{h.bed_capacity} beds</span>
                </div>
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* Transport Matrix Summary */}
      {distanceMatrix?.matrix?.length > 0 && (
        <div className="card-sand p-6">
          <div className="flex items-center gap-2 mb-4">
            <Truck className="w-4 h-4 text-[#542B35]" />
            <h2 className="font-display text-lg font-bold text-[#221A1D]">
              Closest Inter-Hospital Transport Corridors
            </h2>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
            {distanceMatrix.matrix.slice(0, 6).map((m, i) => (
              <div
                key={i}
                className="p-3.5 rounded-xl border border-[#E4D4C2] bg-white text-xs flex items-center justify-between"
              >
                <div className="truncate pr-2">
                  <div className="font-semibold text-[#221A1D] truncate">{m.from_hospital_name}</div>
                  <div className="text-[#5B5052] truncate">&rarr; {m.to_hospital_name}</div>
                </div>
                <div className="text-right flex-shrink-0 tabular-nums">
                  <div className="font-semibold text-[#542B35]">{Number(m.distance_km).toFixed(1)} km</div>
                  <div className="text-[#766A68]">{Number(m.transport_hours).toFixed(2)}h</div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}
