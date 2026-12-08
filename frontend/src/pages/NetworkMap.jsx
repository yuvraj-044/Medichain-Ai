import { useState, useEffect, useRef } from 'react'
import { MapContainer, TileLayer, Marker, Popup, Polyline, CircleMarker } from 'react-leaflet'
import 'leaflet/dist/leaflet.css'
import {
  Building2,
  AlertTriangle,
  ArrowRightLeft,
  Search,
  Filter,
  RefreshCw,
  Layers,
  MapPin,
  Truck,
  Package,
  Minus,
  Plus,
  Home,
} from 'lucide-react'
import { clsx } from 'clsx'
import { useHospitalMap, useHospitals, useNetworkRiskSummary } from '../hooks'
import { hospitalService } from '../services'
import {
  Card,
  Button,
  Input,
  Select,
  Badge,
  DataTable,
  EmptyState,
  StatCard,
  StatGrid,
  Modal,
} from '../components/common'

// Fix for Leaflet marker icons
import L from 'leaflet'
import markerIcon from 'leaflet/dist/images/marker-icon.png'
import markerIcon2x from 'leaflet/dist/images/marker-icon-2x.png'
import markerShadow from 'leaflet/dist/images/marker-shadow.png'

delete L.Icon.Default.prototype._getIconUrl
L.Icon.Default.mergeOptions({
  iconRetinaUrl: markerIcon2x,
  iconUrl: markerIcon,
  shadowUrl: markerShadow,
})

const DEFAULT_CENTER = [39.8283, -98.5795] // Center of US
const DEFAULT_ZOOM = 4

// Custom marker icons for different risk levels
const createRiskIcon = (riskLevel, isDonor = false, isRecipient = false) => {
  const colors = {
    critical: '#dc2626',
    high: '#ea580c',
    medium: '#ca8a04',
    low: '#16a34a',
    normal: '#0d9488',
  }

  const color = colors[riskLevel?.toLowerCase()] || colors.normal
  const borderColor = isDonor ? '#16a34a' : isRecipient ? '#2563eb' : color

  return L.divIcon({
    className: 'custom-risk-marker',
    html: `
      <div style="
        width: 24px;
        height: 24px;
        border-radius: 50%;
        background: ${color};
        border: 3px solid ${borderColor};
        box-shadow: 0 2px 8px rgba(0,0,0,0.3);
        display: flex;
        align-items: center;
        justify-content: center;
      ">
        ${isDonor ? '<span style="color:white;font-size:10px;font-weight:bold;">↑</span>' : ''}
        ${isRecipient ? '<span style="color:white;font-size:10px;font-weight:bold;">↓</span>' : ''}
      </div>
    `,
    iconSize: [24, 24],
    iconAnchor: [12, 12],
    popupAnchor: [0, -12],
  })
}

const createTransferIcon = () => {
  return L.divIcon({
    className: 'transfer-marker',
    html: `
      <div style="
        width: 12px;
        height: 12px;
        border-radius: 50%;
        background: #0d9488;
        border: 2px solid white;
        box-shadow: 0 1px 4px rgba(0,0,0,0.2);
      ">
      </div>
    `,
    iconSize: [12, 12],
    iconAnchor: [6, 6],
  })
}

export default function NetworkMap() {
  const [mapCenter, setMapCenter] = useState(DEFAULT_CENTER)
  const [mapZoom, setMapZoom] = useState(DEFAULT_ZOOM)
  const [selectedHospital, setSelectedHospital] = useState(null)
  const [activeTransfers, setActiveTransfers] = useState([])
  const [riskSummary, setRiskSummary] = useState(null)
  const [filters, setFilters] = useState({
    show_risk: true,
    show_transfers: true,
    risk_level: '',
    hospital_type: '',
  })
  const [loading, setLoading] = useState(true)
  const mapRef = useRef(null)

  const { hospitals = [], loading: hospitalsLoading, error: hospitalsError } = useHospitals()
  const { mapData, loading: mapLoading, refresh: refreshMap } = useHospitalMap()
  const { summary, loading: riskLoading, refresh: refreshRisk } = useNetworkRiskSummary()

  useEffect(() => {
    const fetchData = async () => {
      setLoading(true)
      try {
        await Promise.all([refreshMap(), refreshRisk()])
        if (mapData?.hospitals) {
          setActiveTransfers(mapData.transfers || [])
        }
        if (summary) {
          setRiskSummary(summary)
        }
      } catch (err) {
        console.error('Failed to fetch map data:', err)
      } finally {
        setLoading(false)
      }
    }
    fetchData()
  }, [mapData, summary, refreshMap, refreshRisk])

  // Fit map to show all hospitals
  useEffect(() => {
    if (mapRef.current && hospitals.length > 0) {
      const bounds = L.latLngBounds(
        hospitals.map(h => [h.latitude, h.longitude])
      )
      mapRef.current.fitBounds(bounds, { padding: [50, 50] })
    }
  }, [hospitals])

  const handleHospitalClick = (hospital) => {
    setSelectedHospital(hospital)
  }

  const handleMapMove = (e) => {
    setMapCenter(e.target.getCenter())
    setMapZoom(e.target.getZoom())
  }

  const getRiskLevel = (hospital) => {
    if (!riskSummary?.risk_by_hospital) return 'normal'
    const risk = riskSummary.risk_by_hospital.find(r => r.hospital_id === hospital.id)
    return risk?.risk_level?.toLowerCase() || 'normal'
  }

  const isDonor = (hospital) => {
    return activeTransfers.some(t => t.donor_hospital_id === hospital.id)
  }

  const isRecipient = (hospital) => {
    return activeTransfers.some(t => t.recipient_hospital_id === hospital.id)
  }

  // Computed values for modal
  const hospitalTransfers = selectedHospital
    ? activeTransfers.filter(
        t => t.donor_hospital_id === selectedHospital.id || t.recipient_hospital_id === selectedHospital.id
      )
    : []

  if (loading || hospitalsLoading) {
    return (
      <div className="h-[calc(100vh-200px)] flex items-center justify-center">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary-500" />
      </div>
    )
  }

  return (
    <div className="space-y-6">
      {/* Page header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-neutral-900 dark:text-white">Hospital Network Map</h1>
          <p className="text-neutral-500 dark:text-neutral-400 mt-1">
            Visualize hospital locations, risk levels, and active transfers
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Button variant="outline" onClick={() => { refreshMap(); refreshRisk(); }} leftIcon={<RefreshCw className="w-4 h-4" />} disabled={loading}>
            Refresh
          </Button>
          <Button variant="outline" onClick={() => mapRef.current?.fitBounds(
            L.latLngBounds(hospitals.map(h => [h.latitude, h.longitude])),
            { padding: [50, 50] }
          )} leftIcon={<Home className="w-4 h-4" />}>
            Fit All
          </Button>
        </div>
      </div>

      {/* Summary stats */}
      <StatGrid columns={4}>
        <StatCard
          title="Hospitals in Network"
          value={hospitals.length}
          icon={Building2}
          iconColor="primary"
        />
        <StatCard
          title="Critical Risk"
          value={riskSummary?.critical_count || 0}
          icon={AlertTriangle}
          iconColor="danger"
        />
        <StatCard
          title="Active Transfers"
          value={activeTransfers.length}
          icon={Truck}
          iconColor="info"
        />
        <StatCard
          title="Total Beds"
          value={hospitals.reduce((sum, h) => sum + (h.bed_capacity || 0), 0).toLocaleString()}
          icon={Package}
          iconColor="success"
        />
      </StatGrid>

      {/* Map and sidebar */}
      <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
        {/* Sidebar */}
        <div className="lg:col-span-1 space-y-6">
          {/* Map controls */}
          <Card>
            <Card.Header title="Map Layers" />
            <Card.Content className="pt-0 space-y-4">
              <div className="space-y-3">
                <label className="flex items-center gap-3 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={filters.show_risk}
                    onChange={(e) => setFilters(prev => ({ ...prev, show_risk: e.target.checked }))}
                    className="w-4 h-4 text-primary-500 border-neutral-300 rounded focus:ring-primary-500"
                  />
                  <span className="text-sm font-medium text-neutral-700 dark:text-neutral-300">Risk Indicators</span>
                </label>
                <label className="flex items-center gap-3 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={filters.show_transfers}
                    onChange={(e) => setFilters(prev => ({ ...prev, show_transfers: e.target.checked }))}
                    className="w-4 h-4 text-primary-500 border-neutral-300 rounded focus:ring-primary-500"
                  />
                  <span className="text-sm font-medium text-neutral-700 dark:text-neutral-300">Active Transfers</span>
                </label>
              </div>

              <div>
                <label className="block text-sm font-medium text-neutral-700 dark:text-neutral-300 mb-1">Risk Filter</label>
                <Select
                  placeholder="All Risk Levels"
                  value={filters.risk_level}
                  onChange={(e) => setFilters(prev => ({ ...prev, risk_level: e.target.value }))}
                  options={[
                    { value: '', label: 'All Levels' },
                    { value: 'critical', label: 'Critical' },
                    { value: 'high', label: 'High' },
                    { value: 'medium', label: 'Medium' },
                    { value: 'low', label: 'Low' },
                    { value: 'normal', label: 'Normal' },
                  ]}
                />
              </div>
            </Card.Content>
          </Card>

          {/* Hospital list */}
          <Card className="flex-1 flex flex-col">
            <Card.Header
              title="Hospitals"
              subtitle={`${hospitals.length} facilities`}
              action={
                <Input
                  placeholder="Search hospitals..."
                  className="w-48"
                  leftIcon={<Search className="w-4 h-4" />}
                />
              }
            />
            <Card.Content className="pt-0 flex-1 overflow-hidden">
              {hospitals.length === 0 ? (
                <EmptyState iconType="network" title="No hospitals" description="Add hospitals to see them on the map." size="sm" />
              ) : (
                <div className="overflow-y-auto max-h-[400px]">
                  {hospitals
                    .filter(h => !filters.risk_level || getRiskLevel(h) === filters.risk_level)
                    .map(hospital => {
                      const risk = getRiskLevel(hospital)
                      const donor = isDonor(hospital)
                      const recipient = isRecipient(hospital)
                      return (
                        <button
                          key={hospital.id}
                          onClick={() => handleHospitalClick(hospital)}
                          className={clsx(
                            'w-full p-3 text-left rounded-lg transition-colors border-b border-neutral-100 dark:border-neutral-800 last:border-0',
                            selectedHospital?.id === hospital.id
                              ? 'bg-primary-50 dark:bg-primary-900/20 border-l-2 border-l-primary-500'
                              : 'hover:bg-neutral-50 dark:hover:bg-neutral-800/50'
                          )}
                        >
                          <div className="flex items-center gap-3">
                            <div className="relative">
                              <span className={clsx(
                                'w-3 h-3 rounded-full border-2 border-white dark:border-neutral-800',
                                risk === 'critical' && 'bg-danger-500',
                                risk === 'high' && 'bg-danger-400',
                                risk === 'medium' && 'bg-warning-500',
                                risk === 'low' && 'bg-success-500',
                                risk === 'normal' && 'bg-primary-500',
                              )} />
                              {donor && <span className="absolute -top-1 -right-1 w-4 h-4 rounded-full bg-success-500 text-white text-[8px] flex items-center justify-center font-bold">↑</span>}
                              {recipient && <span className="absolute -top-1 -right-1 w-4 h-4 rounded-full bg-primary-500 text-white text-[8px] flex items-center justify-center font-bold">↓</span>}
                            </div>
                            <div className="flex-1 min-w-0">
                              <p className="font-medium text-neutral-900 dark:text-white truncate">{hospital.name}</p>
                              <p className="text-xs text-neutral-500 dark:text-neutral-400 truncate">
                                {hospital.city}, {hospital.state} • {hospital.bed_capacity || 0} beds
                              </p>
                            </div>
                          </div>
                        </button>
                      )
                    })}
                </div>
              )}
            </Card.Content>
          </Card>
        </div>

        {/* Map */}
        <div className="lg:col-span-3 h-[600px] rounded-lg overflow-hidden border border-neutral-200 dark:border-neutral-700">
          <MapContainer
            ref={mapRef}
            center={mapCenter}
            zoom={mapZoom}
            onMoveEnd={handleMapMove}
            className="h-full w-full"
            scrollWheelZoom={true}
          >
            <TileLayer
              attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
              url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
            />

            {/* Active transfers - lines between hospitals */}
            {filters.show_transfers && activeTransfers.map(transfer => {
              const donor = hospitals.find(h => h.id === transfer.donor_hospital_id)
              const recipient = hospitals.find(h => h.id === transfer.recipient_hospital_id)
              if (!donor || !recipient) return null

              return (
                <Polyline
                  key={transfer.id}
                  positions={[
                    [donor.latitude, donor.longitude],
                    [recipient.latitude, recipient.longitude]
                  ]}
                  color="#0d9488"
                  weight={3}
                  dashArray="10, 5"
                  opacity={0.8}
                >
                  <Popup>
                    <div className="p-2 min-w-[200px]">
                      <p className="font-medium text-neutral-900 dark:text-white">Active Transfer</p>
                      <p className="text-sm text-neutral-600 dark:text-neutral-400">
                        {transfer.medicine_name} • {transfer.quantity?.toLocaleString()} units
                      </p>
                      <p className="text-xs text-neutral-500 dark:text-neutral-500 mt-1">
                        {donor.name} → {recipient.name}
                      </p>
                      <Badge variant="info" size="sm" className="mt-1">{transfer.status}</Badge>
                    </div>
                  </Popup>
                </Polyline>
              )
            })}

            {/* Hospital markers */}
            {hospitals
              .filter(h => !filters.risk_level || getRiskLevel(h) === filters.risk_level)
              .map(hospital => {
                const risk = getRiskLevel(hospital)
                const donor = isDonor(hospital)
                const recipient = isRecipient(hospital)

                return (
                  <Marker
                    key={hospital.id}
                    position={[hospital.latitude, hospital.longitude]}
                    icon={filters.show_risk ? createRiskIcon(risk, donor, recipient) : undefined}
                  >
                    <Popup>
                      <div className="p-2 min-w-[250px]">
                        <div className="flex items-center gap-2 mb-2">
                          <Building2 className="w-5 h-5 text-primary-500" />
                          <h3 className="font-semibold text-neutral-900 dark:text-white">{hospital.name}</h3>
                        </div>
                        <div className="space-y-1 text-sm">
                          <p className="text-neutral-600 dark:text-neutral-400">
                            <MapPin className="w-3 h-3 inline mr-1" /> {hospital.city}, {hospital.state}
                          </p>
                          <p className="text-neutral-600 dark:text-neutral-400">
                            <Package className="w-3 h-3 inline mr-1" /> {hospital.bed_capacity || 0} beds
                          </p>
                          <p className="text-neutral-600 dark:text-neutral-400">
                            <Building2 className="w-3 h-3 inline mr-1" /> {hospital.hospital_type || 'General'}
                          </p>
                          {filters.show_risk && (
                            <p className="text-neutral-600 dark:text-neutral-400">
                              <span className={clsx(
                                'inline-flex items-center gap-1 px-2 py-0.5 rounded text-xs font-medium',
                                risk === 'critical' && 'bg-danger-100 dark:bg-danger-900/30 text-danger-700 dark:text-danger-300',
                                risk === 'high' && 'bg-danger-100 dark:bg-danger-900/30 text-danger-700 dark:text-danger-300',
                                risk === 'medium' && 'bg-warning-100 dark:bg-warning-900/30 text-warning-700 dark:text-warning-300',
                                risk === 'low' && 'bg-success-100 dark:bg-success-900/30 text-success-700 dark:text-success-300',
                                risk === 'normal' && 'bg-primary-100 dark:bg-primary-900/30 text-primary-700 dark:text-primary-300',
                              )}>
                                Risk: {risk.charAt(0).toUpperCase() + risk.slice(1)}
                              </span>
                            </p>
                          )}
                          {donor && (
                            <p className="text-success-600 dark:text-success-400 text-sm">
                              📤 Donor in {activeTransfers.filter(t => t.donor_hospital_id === hospital.id).length} transfer(s)
                            </p>
                          )}
                          {recipient && (
                            <p className="text-primary-600 dark:text-primary-400 text-sm">
                              📥 Recipient in {activeTransfers.filter(t => t.recipient_hospital_id === hospital.id).length} transfer(s)
                            </p>
                          )}
                        </div>
                        <Button
                          variant="outline"
                          size="sm"
                          className="w-full mt-2"
                          onClick={() => handleHospitalClick(hospital)}
                        >
                          View Details
                        </Button>
                      </div>
                    </Popup>
                  </Marker>
                )
              })
            }

            {/* Risk circles for critical/high risk hospitals */}
            {filters.show_risk && hospitals
              .filter(h => ['critical', 'high'].includes(getRiskLevel(h)))
              .map(hospital => (
                <CircleMarker
                  key={`risk-${hospital.id}`}
                  center={[hospital.latitude, hospital.longitude]}
                  radius={getRiskLevel(hospital) === 'critical' ? 30 : 20}
                  pathOptions={{
                    color: getRiskLevel(hospital) === 'critical' ? '#dc2626' : '#ea580c',
                    fillColor: getRiskLevel(hospital) === 'critical' ? '#dc2626' : '#ea580c',
                    fillOpacity: 0.1,
                    weight: 2,
                    dashArray: '5, 5',
                  }}
                />
              ))
            }
          </MapContainer>
        </div>
      </div>

      {/* Hospital Detail Modal */}
      {selectedHospital && (
        <Modal
          isOpen={true}
          onClose={() => setSelectedHospital(null)}
          title={selectedHospital.name}
          subtitle={`${selectedHospital.city}, ${selectedHospital.state}`}
          size="lg"
          footer={
            <Button variant="secondary" onClick={() => setSelectedHospital(null)}>Close</Button>
          }
        >
          <div className="space-y-6">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <Card className="p-4">
                <p className="text-sm text-neutral-500 dark:text-neutral-400">Type</p>
                <p className="font-semibold text-neutral-900 dark:text-white">{selectedHospital.hospital_type || 'General'}</p>
              </Card>
              <Card className="p-4">
                <p className="text-sm text-neutral-500 dark:text-neutral-400">Bed Capacity</p>
                <p className="font-semibold text-neutral-900 dark:text-white">{selectedHospital.bed_capacity?.toLocaleString() || '—'}</p>
              </Card>
              <Card className="p-4">
                <p className="text-sm text-neutral-500 dark:text-neutral-400">Region</p>
                <p className="font-semibold text-neutral-900 dark:text-white">{selectedHospital.region || '—'}</p>
              </Card>
              <Card className="p-4">
                <p className="text-sm text-neutral-500 dark:text-neutral-400">Status</p>
                <p className="font-semibold text-neutral-900 dark:text-white">
                  <Badge variant={selectedHospital.is_active ? 'success' : 'neutral'}>
                    {selectedHospital.is_active ? 'Active' : 'Inactive'}
                  </Badge>
                </p>
              </Card>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <Card className="p-4">
                <h4 className="font-medium text-neutral-900 dark:text-white mb-2">Contact</h4>
                <p className="text-sm text-neutral-700 dark:text-neutral-300">{selectedHospital.contact_email || '—'}</p>
                <p className="text-sm text-neutral-700 dark:text-neutral-300">{selectedHospital.contact_phone || '—'}</p>
              </Card>
              <Card className="p-4">
                <h4 className="font-medium text-neutral-900 dark:text-white mb-2">Risk Assessment</h4>
                <p className="text-sm text-neutral-700 dark:text-neutral-300">
                  Risk Level: <Badge variant={getRiskLevel(selectedHospital)}>{getRiskLevel(selectedHospital).charAt(0).toUpperCase() + getRiskLevel(selectedHospital).slice(1)}</Badge>
                </p>
              </Card>
            </div>

            {/* Active transfers for this hospital */}
            {hospitalTransfers.length > 0 && (
              <Card>
                <Card.Header title="Active Transfers" subtitle={`${hospitalTransfers.length} transfers involving this hospital`} />
                <Card.Content className="pt-0">
                  <div className="space-y-3">
                    {hospitalTransfers.map(transfer => (
                      <div key={transfer.id} className="p-3 border border-neutral-200 dark:border-neutral-700 rounded-lg">
                        <div className="flex items-center justify-between">
                          <div className="flex items-center gap-3">
                            <Truck className="w-5 h-5 text-primary-500" />
                            <div>
                              <p className="font-medium text-neutral-900 dark:text-white">{transfer.medicine_name}</p>
                              <p className="text-sm text-neutral-500 dark:text-neutral-400">{transfer.quantity?.toLocaleString()} units</p>
                            </div>
                          </div>
                          <Badge variant="info">{transfer.status}</Badge>
                        </div>
                        <div className="flex items-center gap-2 mt-2 text-sm text-neutral-600 dark:text-neutral-400">
                          <span>From: {hospitals.find(h => h.id === transfer.donor_hospital_id)?.name}</span>
                          <ArrowRightLeft className="w-4 h-4 text-neutral-400" />
                          <span>To: {hospitals.find(h => h.id === transfer.recipient_hospital_id)?.name}</span>
                        </div>
                      </div>
                    ))}
                  </div>
                </Card.Content>
              </Card>
            )}
          </div>
        </Modal>
      )}
    </div>
  )
}