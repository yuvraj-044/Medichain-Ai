import { useEffect, useRef, useMemo } from 'react'
import { MapContainer, TileLayer, Marker, Popup, CircleMarker, Polyline, LayerGroup, useMap } from 'react-leaflet'
import L from 'leaflet'
import 'leaflet/dist/leaflet.css'
import { clsx } from 'clsx'
import { Hospital, Package, MapPin } from 'lucide-react'
import { Badge } from '../common/Badge'
import { Button } from '../common/Button'

function createColoredMarker(color, label) {
  return L.divIcon({
    className: 'custom-div-icon',
    html: `
      <div style="
        background: ${color};
        width: 34px;
        height: 34px;
        border-radius: 50% 50% 50% 0;
        transform: rotate(-45deg);
        border: 3px solid #FAF7F2;
        box-shadow: 0 2px 6px rgba(34,26,29,0.28);
        display: flex;
        align-items: center;
        justify-content: center;
      ">
        <span style="
          transform: rotate(45deg);
          display: inline-block;
          color: #FFFFFF;
          font-size: 13px;
          font-weight: 700;
          font-family: Sora, sans-serif;
        ">${label}</span>
      </div>
    `,
    iconSize: [34, 34],
    iconAnchor: [17, 34],
    popupAnchor: [0, -34],
  })
}

// Strict Warm Editorial Risk Palette
const RISK_COLORS = {
  CRITICAL: '#A93838', // Restrained Red
  HIGH: '#C87555',     // Terracotta
  MEDIUM: '#D6A34D',   // Muted Gold
  LOW: '#542B35',      // Deep Burgundy
  NONE: '#766A68',     // Warm Neutral
}

const HOSPITAL_TYPE_COLORS = {
  general: '#542B35',
  specialty: '#C87555',
  clinic: '#D6A34D',
  regional: '#8C6D62',
  district: '#766A68',
}

function getTransferColor(status) {
  switch (status?.toLowerCase()) {
    case 'completed':
    case 'received':
      return '#542B35'
    case 'in_transit':
    case 'dispatched':
      return '#C87555'
    case 'approved':
      return '#8C6D62'
    case 'pending':
    case 'pending_approval':
      return '#D6A34D'
    default:
      return '#A93838'
  }
}

function HospitalMarker({ hospital, onClick, showRisk = true }) {
  const position = [hospital.latitude, hospital.longitude]
  const riskLevel = hospital.stockout_risk_level || hospital.risk_level || 'NONE'
  const color = RISK_COLORS[riskLevel] || HOSPITAL_TYPE_COLORS[hospital.hospital_type] || '#542B35'
  const label = hospital.hospital_type?.charAt(0).toUpperCase() || 'H'

  return (
    <Marker position={position} icon={createColoredMarker(color, label)} onClick={onClick}>
      <Popup className="leaflet-popup-custom">
        <div className="p-1.5 min-w-[240px]">
          <div className="flex items-start justify-between gap-2 mb-2">
            <h4 className="font-display font-semibold text-[#221A1D]">{hospital.name}</h4>
            {showRisk && (
              <Badge variant={riskLevel.toLowerCase()} dot>
                {riskLevel}
              </Badge>
            )}
          </div>
          <div className="text-xs text-[#5B5052] space-y-1.5">
            <p className="flex items-center gap-1.5">
              <MapPin className="w-3.5 h-3.5 text-[#C87555]" />
              {hospital.address}
            </p>
            <p className="flex items-center gap-1.5">
              <Hospital className="w-3.5 h-3.5 text-[#542B35]" />
              {hospital.hospital_type?.replace('_', ' ')} • {hospital.bed_capacity} beds
            </p>
            <p className="flex items-center gap-1.5">
              <Package className="w-3.5 h-3.5 text-[#D6A34D]" />
              {hospital.total_medicines || 0} medicines • {hospital.stockout_risk_count || 0} risks
            </p>
          </div>
          <div className="mt-3 flex gap-2">
            <Button variant="outline" size="xs" onClick={() => onClick?.(hospital)} className="flex-1">
              View Details
            </Button>
          </div>
        </div>
      </Popup>
    </Marker>
  )
}

function TransferLayer({ transfers = [] }) {
  return (
    <LayerGroup>
      {transfers.map((transfer, index) => {
        const from = transfer.from_hospital
        const to = transfer.to_hospital

        if (!from?.latitude || !from?.longitude || !to?.latitude || !to?.longitude) {
          return null
        }

        const fromPos = [from.latitude, from.longitude]
        const toPos = [to.latitude, to.longitude]
        const midLat = (fromPos[0] + toPos[0]) / 2
        const midLng = (fromPos[1] + toPos[1]) / 2
        const color = getTransferColor(transfer.status)

        return (
          <LayerGroup key={transfer.id || index}>
            <Polyline
              positions={[fromPos, toPos]}
              pathOptions={{
                color,
                weight: 2.5,
                opacity: 0.85,
                dashArray: transfer.status?.toLowerCase() === 'in_transit' ? '6 6' : undefined,
              }}
            />
            <Marker
              position={[midLat, midLng]}
              icon={L.divIcon({
                className: 'transfer-arrow',
                html: `
                  <div style="
                    transform: rotate(${(Math.atan2(toPos[0] - fromPos[0], toPos[1] - fromPos[1]) * 180) / Math.PI}deg);
                    color: ${color};
                    font-size: 14px;
                    font-weight: bold;
                  ">▶</div>
                `,
                iconSize: [20, 20],
                iconAnchor: [10, 10],
              })}
            >
              <Popup>
                <div className="p-1.5 min-w-[200px]">
                  <div className="flex items-center justify-between mb-2">
                    <h4 className="font-display font-semibold text-[#221A1D]">
                      Transfer #{transfer.id?.slice(-8) || index}
                    </h4>
                    <Badge
                      variant={
                        transfer.status?.toLowerCase() === 'completed' || transfer.status?.toLowerCase() === 'received'
                          ? 'success'
                          : transfer.status?.toLowerCase() === 'pending' || transfer.status?.toLowerCase() === 'pending_approval'
                          ? 'warning'
                          : 'primary'
                      }
                    >
                      {transfer.status?.replace('_', ' ')}
                    </Badge>
                  </div>
                  <div className="text-xs text-[#5B5052] space-y-1">
                    <p><strong>From:</strong> {from.name}</p>
                    <p><strong>To:</strong> {to.name}</p>
                    <p><strong>Medicine:</strong> {transfer.medicine_name}</p>
                    <p><strong>Quantity:</strong> {transfer.quantity?.toLocaleString()} units</p>
                    <p><strong>Requested:</strong> {transfer.requested_at ? new Date(transfer.requested_at).toLocaleDateString() : '—'}</p>
                  </div>
                </div>
              </Popup>
            </Marker>
          </LayerGroup>
        )
      })}
    </LayerGroup>
  )
}

function MapControls({ bounds }) {
  const map = useMap()

  useEffect(() => {
    if (bounds && bounds.length > 0) {
      const leafletBounds = L.latLngBounds(bounds)
      map.fitBounds(leafletBounds, { padding: [50, 50], maxZoom: 14 })
    }
  }, [bounds, map])

  return null
}

export function HospitalMap({
  hospitals = [],
  transfers = [],
  selectedHospitalId,
  onHospitalClick,
  onTransferClick,
  center = [0, 0],
  zoom = 6,
  height = 500,
  className = '',
  showRisk = true,
  showTransfers = true,
  minZoom = 3,
  maxZoom = 18,
  tileLayerUrl = 'https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png',
  tileLayerAttribution = '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
}) {
  const mapRef = useRef(null)
  const bounds = useMemo(() => {
    return hospitals.filter((h) => h.latitude && h.longitude).map((h) => [h.latitude, h.longitude])
  }, [hospitals])

  return (
    <div className={clsx('relative rounded-2xl border border-[#E4D9CB] overflow-hidden', className)} style={{ height }}>
      <MapContainer
        ref={mapRef}
        center={center}
        zoom={zoom}
        minZoom={minZoom}
        maxZoom={maxZoom}
        scrollWheelZoom={true}
        className="h-full w-full"
      >
        <TileLayer url={tileLayerUrl} attribution={tileLayerAttribution} />

        <LayerGroup>
          {hospitals
            .filter((h) => h.latitude && h.longitude)
            .map((hospital) => (
              <HospitalMarker
                key={hospital.id}
                hospital={hospital}
                selected={hospital.id === selectedHospitalId}
                showRisk={showRisk}
                onClick={() => onHospitalClick?.(hospital)}
              />
            ))}
        </LayerGroup>

        {showTransfers && transfers.length > 0 && (
          <TransferLayer transfers={transfers} onTransferClick={onTransferClick} />
        )}

        <MapControls bounds={bounds} />
      </MapContainer>

      <div className="absolute bottom-4 right-4 z-[400] bg-white border border-[#E4D9CB] rounded-xl p-3 shadow-md text-xs">
        <div className="font-semibold text-[#542B35] mb-2">Hospital Risk</div>
        <div className="space-y-1.5">
          {Object.entries(RISK_COLORS).map(([level, color]) => (
            <div key={level} className="flex items-center gap-2">
              <div className="w-3 h-3 rounded-full" style={{ backgroundColor: color }} />
              <span className="text-[#5B5052] capitalize">{level.toLowerCase()}</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}

export function HospitalMapFullscreen({
  hospitals = [],
  transfers = [],
  selectedHospitalId,
  onHospitalClick,
  onTransferClick,
  onClose,
  height = '100vh',
  className = '',
}) {
  return (
    <div className={clsx('fixed inset-0 z-50 flex', className)}>
      <HospitalMap
        hospitals={hospitals}
        transfers={transfers}
        selectedHospitalId={selectedHospitalId}
        onHospitalClick={onHospitalClick}
        onTransferClick={onTransferClick}
        height={height}
      />
      {onClose && (
        <button
          onClick={onClose}
          className="absolute top-4 right-4 z-[500] p-2 bg-white border border-[#E4D9CB] text-[#542B35] rounded-full shadow-md hover:bg-[#F0E5D8]"
          aria-label="Close map"
        >
          <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
          </svg>
        </button>
      )}
    </div>
  )
}

export function MiniMap({ hospitals = [], center = [0, 0], zoom = 5, height = 200, className = '' }) {
  const bounds = useMemo(() => {
    return hospitals.filter((h) => h.latitude && h.longitude).map((h) => [h.latitude, h.longitude])
  }, [hospitals])

  return (
    <div className={clsx('rounded-2xl border border-[#E4D9CB] overflow-hidden', className)} style={{ height }}>
      <MapContainer
        center={center}
        zoom={zoom}
        scrollWheelZoom={false}
        doubleClickZoom={false}
        touchZoom={false}
        boxZoom={false}
        keyboard={false}
        className="h-full w-full"
      >
        <TileLayer url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png" attribution="&copy; OpenStreetMap contributors" />
        <LayerGroup>
          {hospitals
            .filter((h) => h.latitude && h.longitude)
            .map((hospital) => (
              <CircleMarker
                key={hospital.id}
                center={[hospital.latitude, hospital.longitude]}
                radius={6}
                fillColor={RISK_COLORS[hospital.stockout_risk_level] || '#542B35'}
                fillOpacity={0.85}
                color="#FAF7F2"
                weight={2}
              >
                <Popup>
                  <div className="p-1">
                    <strong>{hospital.name}</strong>
                  </div>
                </Popup>
              </CircleMarker>
            ))}
        </LayerGroup>
        <MapControls bounds={bounds} />
      </MapContainer>
    </div>
  )
}
