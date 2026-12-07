export const API_ENDPOINTS = {
  AUTH: {
    LOGIN: '/auth/login',
    LOGOUT: '/auth/logout',
    REFRESH: '/auth/refresh',
    ME: '/auth/me',
  },
  HOSPITALS: {
    LIST: '/hospitals',
    CREATE: '/hospitals',
    GET: (id) => `/hospitals/${id}`,
    UPDATE: (id) => `/hospitals/${id}`,
    DELETE: (id) => `/hospitals/${id}`,
  },
  MEDICINES: {
    LIST: '/medicines',
    CREATE: '/medicines',
    GET: (id) => `/medicines/${id}`,
    UPDATE: (id) => `/medicines/${id}`,
    DELETE: (id) => `/medicines/${id}`,
  },
  INVENTORY: {
    NETWORK: '/inventory',
    HOSPITAL: (id) => `/inventory/hospitals/${id}`,
    BATCH: (id) => `/inventory/batches/${id}`,
    ADJUST: '/inventory/adjust',
    RESERVE: '/inventory/reserve',
    RELEASE: (id) => `/inventory/reserve/${id}`,
  },
  CONSUMPTION: {
    LIST: '/consumption',
    CREATE: '/consumption',
    SUMMARY: '/consumption/summary',
  },
  FORECASTING: {
    HOSPITAL_MEDICINE: (hospitalId, medicineId) => `/forecasting/hospitals/${hospitalId}/medicines/${medicineId}`,
    NETWORK: '/forecasting/network',
    EVALUATE: '/forecasting/evaluate',
  },
  EXPIRY: {
    NETWORK: '/expiry',
    HOSPITAL: (id) => `/expiry/hospitals/${id}`,
  },
  TRANSFERS: {
    LIST: '/transfers',
    CREATE: '/transfers',
    GET: (id) => `/transfers/${id}`,
    APPROVE: (id) => `/transfers/${id}/approve`,
    REJECT: (id) => `/transfers/${id}/reject`,
    DISPATCH: (id) => `/transfers/${id}/dispatch`,
    RECEIVE: (id) => `/transfers/${id}/receive`,
    CANCEL: (id) => `/transfers/${id}/cancel`,
    RECOMMENDATIONS: '/redistribution/recommendations',
    VALIDATE: '/redistribution/validate',
  },
  PROCUREMENT: {
    LIST: '/procurement',
    CREATE: '/procurement',
    PLAN: '/procurement/plan',
  },
  SIMULATOR: {
    LIST: '/simulator/scenarios',
    CREATE: '/simulator/scenarios',
    GET: (id) => `/simulator/scenarios/${id}`,
    RUN: (id) => `/simulator/scenarios/${id}/run`,
    DELETE: (id) => `/simulator/scenarios/${id}`,
  },
  NETWORK_MAP: {
    HOSPITALS: '/network-map/hospitals',
    TRANSFERS: '/network-map/transfers',
    DISTANCE_MATRIX: '/network-map/distance-matrix',
  },
  ANALYTICS: {
    DASHBOARD: '/analytics/dashboard',
    TRENDS: '/analytics/trends',
    EXPORT: '/analytics/export',
  },
  IMPORTS: {
    INVENTORY: '/imports/inventory',
    STATUS: (id) => `/imports/${id}`,
  },
  EXPORTS: {
    INVENTORY: '/exports/inventory',
  },
  ALERTS: {
    LIST: '/alerts',
    READ: (id) => `/alerts/${id}/read`,
    READ_ALL: '/alerts/read-all',
  },
}

export const PAGINATION = {
  DEFAULT_PAGE: 1,
  DEFAULT_SIZE: 20,
  MAX_SIZE: 100,
}

export const DATE_FORMATS = {
  DISPLAY: 'MMM d, yyyy',
  DISPLAY_TIME: 'MMM d, yyyy h:mm a',
  INPUT: 'yyyy-MM-dd',
  ISO: "yyyy-MM-dd'T'HH:mm:ss.SSSxxx",
}

export const STORAGE_KEYS = {
  ACCESS_TOKEN: 'access_token',
  REFRESH_TOKEN: 'refresh_token',
  THEME: 'theme',
  SIDEBAR_STATE: 'sidebar_open',
}

export const WS_EVENTS = {
  INVENTORY_UPDATED: 'inventory.updated',
  TRANSFER_STATUS_CHANGED: 'transfer.status_changed',
  FORECAST_GENERATED: 'forecast.generated',
  ALERT_CREATED: 'alert.created',
}

export const FILE_UPLOAD = {
  MAX_SIZE_MB: 10,
  ALLOWED_TYPES: ['text/csv', 'application/csv'],
  ALLOWED_EXTENSIONS: ['.csv'],
}

export const MAP_DEFAULTS = {
  CENTER: [40.7128, -74.0060],
  ZOOM: 10,
  MIN_ZOOM: 3,
  MAX_ZOOM: 18,
}

export const FORECAST_HORIZONS = [7, 14, 30, 60, 90]

export const RISK_THRESHOLDS = {
  critical: 80,
  high: 60,
  medium: 40,
  low: 20,
}

export const TRANSFER_STATUSES = [
  'DRAFT',
  'PENDING_APPROVAL',
  'APPROVED',
  'DISPATCHED',
  'IN_TRANSIT',
  'RECEIVED',
  'PARTIALLY_RECEIVED',
  'REJECTED',
  'CANCELLED',
]

export const PROCUREMENT_STATUSES = [
  'PLANNED',
  'APPROVED',
  'ORDERED',
  'SHIPPED',
  'RECEIVED',
  'CANCELLED',
]

export const SIMULATION_STATUSES = [
  'CREATED',
  'RUNNING',
  'COMPLETED',
  'FAILED',
  'CANCELLED',
]

export const HOSPITAL_TYPES = [
  'GENERAL',
  'SPECIALTY',
  'CLINIC',
  'TEACHING',
  'CHILDREN',
  'PSYCHIATRIC',
  'REHABILITATION',
]

export const MEDICINE_FORMS = [
  'TABLET',
  'CAPSULE',
  'INJECTION',
  'SYRUP',
  'CREAM',
  'OINTMENT',
  'DROPS',
  'INHALER',
  'PATCH',
  'SUPPOSITORY',
]

export const MEDICINE_ROUTES = [
  'ORAL',
  'INTRAVENOUS',
  'INTRAMUSCULAR',
  'SUBCUTANEOUS',
  'TOPICAL',
  'INHALATION',
  'RECTAL',
  'OPHTHALMIC',
  'OTIC',
  'NASAL',
]

export const MEDICINE_CATEGORIES = [
  'ANALGESIC',
  'ANTIBIOTIC',
  'ANTIVIRAL',
  'ANTIFUNGAL',
  'ANTIHYPERTENSIVE',
  'ANTIDIABETIC',
  'ANTICOAGULANT',
  'ANTICONVULSANT',
  'ANTIDEPRESSANT',
  'ANTIPSYCHOTIC',
  'ANESTHETIC',
  'VACCINE',
  'VITAMIN',
  'ELECTROLYTE',
  'OTHER',
]

export const CONTROLLED_SCHEDULES = [
  'NONE',
  'SCHEDULE_I',
  'SCHEDULE_II',
  'SCHEDULE_III',
  'SCHEDULE_IV',
  'SCHEDULE_V',
]