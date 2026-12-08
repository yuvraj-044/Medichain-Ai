import { useEffect, useRef, useMemo } from 'react'
import { MapContainer, TileLayer, Marker, Popup, CircleMarker, LayerGroup, useMap } from 'react-leaflet'
import L from 'leaflet'
import 'leaflet/dist/leaflet.css'
import { clsx } from 'clsx'
import { Hospital, AlertTriangle, Package, MapPin, ArrowRight, ArrowLeft, Minus } from 'lucide-react'
import { Badge } from '../common/Badge'
import { Button } from '../common/Button'

// Fix Leaflet default marker icons
const DefaultIcon = L.icon({
  iconUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon.png',
  iconRetinaUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon-2x.png',
  shadowUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-shadow.png',
  iconSize: [25, 41],
  iconAnchor: [12, 41],
  popupAnchor: [1, -34],
  shadowSize: [41, 41],
})

const HospitalIcon = L.icon({
  iconUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon.png',
  iconRetinaUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon-2x.png',
  shadowUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-shadow.png',
  iconSize: [28, 46],
  iconAnchor: [14, 46],
  popupAnchor: [1, -40],
  shadowSize: [41, 41],
  className: 'hospital-marker',
})

// Custom marker with colored background
function createColoredMarker(color, label) {
  return L.divIcon({
    className: 'custom-div-icon',
    html: `
      <div style="
        background: ${color};
        width: 36px;
        height: 36px;
        border-radius: 50% 50% 50% 0;
        transform: rotate(-45deg);
        border: 3px solid white;
        box-shadow: 0 2px 8px rgba(0,0,0,0.3);
        display: flex;
        align-items: center;
        justify-content: center;
      ">
        <span style="
          transform: rotate(45deg);
          display: inline-block;
          color: white;
          font-size: 14px;
          font-weight: bold;
        ">${label}</span>
      </div>
    `,
    iconSize: [36, 36],
    iconAnchor: [18, 36],
    popupAnchor: [0, -36],
  })
}

// Risk level colors
const RISK_COLORS = {
  CRITICAL: '#dc2626',
  HIGH: '#ea580c',
  MEDIUM: '#ca8a04',
  LOW: '#16a34a',
  NONE: '#64748b',
}

const HOSPITAL_TYPE_COLORS = {
  general: '#0d9488',
  specialty: '#2563eb',
  clinic: '#16a34a',
  regional: '#9333ea',
  district: '#0891b2',
}

function HospitalMarker({ hospital, onClick, selected, showRisk = true }) {
  const position = [hospital.latitude, hospital.longitude]
  const riskLevel = hospital.stockout_risk_level || hospital.risk_level || 'NONE'
  const color = RISK_COLORS[riskLevel] || HOSPITAL_TYPE_COLORS[hospital.hospital_type] || '#64748b'
  const label = hospital.hospital_type?.charAt(0).toUpperCase() || 'H'

  return (
    <Marker
      position={position}
      icon={createColoredMarker(color, label)}
      onClick={onClick}
    >
      <Popup
        className="leaflet-popup-custom"
        onOpen={() => { }}
      >
        <div className="p-2 min-w-[240px]">
          <div className="flex items-start justify-between mb-2">
            <h4 className="font-semibold text-neutral-900 dark:text-white">{hospital.name}</h4>
            {showRisk && (
              <Badge variant={riskLevel.toLowerCase()} dot>
                {riskLevel}
              </Badge>
            )}
          </div>
          <div className="text-sm text-neutral-600 dark:text-neutral-400 space-y-1">
            <p className="flex items-center gap-1">
              <MapPin className="w-3.5 h-3.5" />
              {hospital.address}
            </p>
            <p className="flex items-center gap-1">
              <Hospital className="w-3.5 h-3.5" />
              {hospital.hospital_type?.replace('_', ' ')} • {hospital.bed_capacity} beds
            </p>
            {hospital.contact_phone && (
              <p className="flex items-center gap-1">
                <Package className="w-3.5 h-3.5" />
                {hospital.contact_phone}
              </p>
            )}
            <p className="flex items-center gap-1">
              <Package className="w-3.5 h-3.5" />
              {hospital.total_medicines || 0} medicines • {hospital.stockout_risk_count || 0} stockout risks
            </p>
          </div>
          <div className="mt-3 flex gap-2">
            <Button variant="outline" size="sm" onClick={() => onClick?.(hospital)} className="flex-1">
              View Details
            </Button>
          </div>
        </div>
      </Popup>
    </Marker>
  )
}

function TransferLayer({ transfers = [], onTransferClick }) {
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

        // Create curved line
        const line = useMemo(() => {
          const latlngs = [fromPos, toPos]
          return L.polyline(latlngs, {
            color: transfer.status === 'completed' ? '#16a34a' :
                   transfer.status === 'in_transit' ? '#0d9488' :
                   transfer.status === 'approved' ? '#2563eb' :
                   transfer.status === 'pending' ? '#ca8a04' : '#dc2626',
            weight: 2,
            opacity: 0.8,
            dashArray: transfer.status === 'in_transit' ? '5, 10' : undefined,
            className: 'transfer-line',
          })
        }, [fromPos, toPos, transfer.status])

        // Arrow marker at midpoint
        const midLat = (fromPos[0] + toPos[0]) / 2
        const midLng = (fromPos[1] + toPos[1]) / 2

        return (
          <LayerGroup key={transfer.id || index}>
            <line />
            <Marker position={[midLat, midLng]} icon={L.divIcon({
              className: 'transfer-arrow',
              html: `
                <div style="
                  transform: rotate(${Math.atan2(toPos[0] - fromPos[0], toPos[1] - fromPos[1]) * 180 / Math.PI}deg);
                  color: ${transfer.status === 'completed' ? '#16a34a' :
                       transfer.status === 'in_transit' ? '#0d9488' :
                       transfer.status === 'approved' ? '#2563eb' :
                       transfer.status === 'pending' ? '#ca8a04' : '#dc2626'};
                  font-size: 16px;
                ">▶</div>
              `,
              iconSize: [20, 20],
              iconAnchor: [10, 10],
            })}>
              <Popup>
                <div className="p-2 min-w-[200px]">
                  <div className="flex items-center justify-between mb-2">
                    <h4 className="font-semibold text-neutral-900 dark:text-white">
                      Transfer #{transfer.id?.slice(-8) || index}
                    </h4>
                    <Badge variant={
                      transfer.status === 'completed' ? 'success' :
                      transfer.status === 'in_transit' ? 'info' :
                      transfer.status === 'approved' ? 'primary' :
                      transfer.status === 'pending' ? 'warning' : 'danger'
                    }>
                      {transfer.status?.replace('_', ' ')}
                    </Badge>
                  </div>
                  <div className="text-sm text-neutral-600 dark:text-neutral-400 space-y-1">
                    <p><strong>From:</strong> {from.name}</p>
                    <p><strong>To:</strong> {to.name}</p>
                    <p><strong>Medicine:</strong> {transfer.medicine_name}</p>
                    <p><strong>Quantity:</strong> {transfer.quantity?.toLocaleString()} units</p>
                    <p><strong>Requested:</strong> {transfer.requested_at ? new Date(transfer.requested_at).toLocaleDateString() : '—'}</p>
                    {transfer.completed_at && (
                      <p><strong>Completed:</strong> {new Date(transfer.completed_at).toLocaleDateString()}</p>
                    )}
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

function MapControls({ mapRef, bounds, onFitBounds, children }) {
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
  showClustering = false,
  minZoom = 3,
  maxZoom = 18,
  tileLayerUrl = 'https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png',
  tileLayerAttribution = '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
}) {
  const mapRef = useRef(null)
  const bounds = useMemo(() => {
    return hospitals
      .filter(h => h.latitude && h.longitude)
      .map(h => [h.latitude, h.longitude])
  }, [hospitals])

  return (
    <div className={clsx('rounded-xl border border-neutral-200 dark:border-neutral-700 overflow-hidden', className)} style={{ height }}>
      <MapContainer
        ref={mapRef}
        center={center}
        zoom={zoom}
        minZoom={minZoom}
        maxZoom={maxZoom}
        scrollWheelZoom={true}
        className="h-full w-full"
      >
        <TileLayer
          url={tileLayerUrl}
          attribution={tileLayerAttribution}
        />

        {/* Hospitals */}
        <LayerGroup>
          {hospitals.filter(h => h.latitude && h.longitude).map(hospital => (
            <HospitalMarker
              key={hospital.id}
              hospital={hospital}
              selected={hospital.id === selectedHospitalId}
              showRisk={showRisk}
              onClick={() => onHospitalClick?.(hospital)}
            />
          ))}
        </LayerGroup>

        {/* Transfers */}
        {showTransfers && transfers.length > 0 && (
          <TransferLayer transfers={transfers} onTransferClick={onTransferClick} />
        )}

        {/* Fit bounds on mount */}
        <MapControls bounds={bounds} />
      </MapContainer>

      {/* Legend */}
      <div className="absolute bottom-4 right-4 z-10 bg-white dark:bg-neutral-900 border border-neutral-200 dark:border-neutral-700 rounded-lg p-3 shadow-lg text-xs">
        <div className="font-medium text-neutral-900 dark:text-white mb-2">Hospital Risk</div>
        <div className="space-y-1.5">
          {Object.entries(RISK_COLORS).map(([level, color]) => (
            <div key={level} className="flex items-center gap-2">
              <div className="w-3 h-3 rounded-full" style={{ backgroundColor: color }} />
              <span className="text-neutral-600 dark:text-neutral-400 capitalize">{level.toLowerCase()}</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}

// Full-screen map with sidebar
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
          className="absolute top-4 right-4 z-10 p-2 bg-white dark:bg-neutral-900 border border-neutral-200 dark:border-neutral-700 rounded-full shadow-lg hover:bg-neutral-50 dark:hover:bg-neutral-800"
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

// Mini map for dashboard cards
export function MiniMap({
  hospitals = [],
  center = [0, 0],
  zoom = 5,
  height = 200,
  className = '',
}) {
  const bounds = useMemo(() => {
    return hospitals
      .filter(h => h.latitude && h.longitude)
      .map(h => [h.latitude, h.longitude])
  }, [hospitals])

  return (
    <div className={clsx('rounded-lg border border-neutral-200 dark:border-neutral-700 overflow-hidden', className)} style={{ height }}>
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
        <TileLayer
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
          attribution='&copy; OpenStreetMap contributors'
        />
        <LayerGroup>
          {hospitals.filter(h => h.latitude && h.longitude).map(hospital => (
            <CircleMarker
              key={hospital.id}
              center={[hospital.latitude, hospital.longitude]}
              radius={6}
              fillColor={RISK_COLORS[hospital.stockout_risk_level] || '#0d9488'}
              fillOpacity={0.8}
              color="white"
              weight={2}
              className="mini-map-marker"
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