import seedData from './embeddedSeedData.json'

const DEMO_USERS = {
  'superadmin@medichain.ai': {
    id: '7298235f-2972-4b12-b025-ba835e2eb864',
    email: 'superadmin@medichain.ai',
    full_name: 'Super Admin',
    role: 'SUPER_ADMIN',
    hospital_id: null,
    hospital_name: null,
    permissions: ['*'],
    is_active: true,
  },
  'networkadmin@medichain.ai': {
    id: 'ab7cafb7-f65d-4079-9c76-8b4725d60b86',
    email: 'networkadmin@medichain.ai',
    full_name: 'Network Admin',
    role: 'NETWORK_ADMIN',
    hospital_id: null,
    hospital_name: null,
    permissions: ['hospitals:read', 'hospitals:write', 'inventory:read', 'transfers:approve'],
    is_active: true,
  },
  'hospitalmgr@medichain.ai': {
    id: '6e834285-4892-4ec4-a1b6-673060ab1d69',
    email: 'hospitalmgr@medichain.ai',
    full_name: 'Hospital Manager',
    role: 'HOSPITAL_MANAGER',
    hospital_id: '9c241882-5d15-43b1-9559-2e98a9c5b7ce',
    hospital_name: 'Demo General Hospital',
    permissions: ['inventory:read', 'inventory:write', 'transfers:create'],
    is_active: true,
  },
  'pharmacist@medichain.ai': {
    id: '4640ad0c-e4b5-464e-a4fa-4e04c2a8d42d',
    email: 'pharmacist@medichain.ai',
    full_name: 'Pharmacy Staff',
    role: 'PHARMACY_STAFF',
    hospital_id: '9c241882-5d15-43b1-9559-2e98a9c5b7ce',
    hospital_name: 'Demo General Hospital',
    permissions: ['inventory:read', 'inventory:write'],
    is_active: true,
  },
  'viewer@medichain.ai': {
    id: 'b0e0e11a-5f01-4c24-949b-ac6019e0e960',
    email: 'viewer@medichain.ai',
    full_name: 'Viewer User',
    role: 'VIEWER',
    hospital_id: '9c241882-5d15-43b1-9559-2e98a9c5b7ce',
    hospital_name: 'Demo General Hospital',
    permissions: ['inventory:read'],
    is_active: true,
  },
}

const paginate = (items, params = {}) => {
  const page = Number(params.page || 1)
  const size = Number(params.size || params.page_size || 20)
  const start = (page - 1) * size
  return {
    data: items.slice(start, start + size),
    meta: {
      page,
      size,
      total: items.length,
      pages: Math.max(1, Math.ceil(items.length / size)),
    },
  }
}

export function resolveStandaloneResponse(config) {
  const rawUrl = config.url || ''
  const url = rawUrl.replace(/^\/api\/v1/, '').split('?')[0]
  const method = (config.method || 'get').toLowerCase()
  const params = config.params || {}
  const body = typeof config.data === 'string' ? JSON.parse(config.data || '{}') : config.data || {}

  if (url === '/auth/login' && method === 'post') {
    const email = (body.email || 'superadmin@medichain.ai').toLowerCase()
    const user = DEMO_USERS[email] || DEMO_USERS['superadmin@medichain.ai']
    return {
      status: 200,
      data: {
        access_token: `standalone-token-${user.role.toLowerCase()}`,
        token_type: 'bearer',
        expires_in: 28800,
        user,
      },
    }
  }

  if (url === '/auth/me') {
    const rawUser = localStorage.getItem('user') || sessionStorage.getItem('user')
    const user = rawUser ? JSON.parse(rawUser) : DEMO_USERS['superadmin@medichain.ai']
    return { status: 200, data: { data: user } }
  }

  if (url === '/auth/logout') {
    return { status: 200, data: { data: { message: 'Logged out' } } }
  }

  if (url === '/analytics/dashboard') {
    const s = seedData.summary
    return {
      status: 200,
      data: {
        network_overview: {
          total_hospitals: s.total_hospitals,
          total_medicines: s.total_medicines,
          active_transfers: seedData.transfers.length,
          completed_transfers: 0,
        },
        inventory: {
          total_batches: s.total_batches,
          total_units: s.total_units,
          total_available: s.total_available,
          total_value: s.total_value,
          expiring_30_days: s.expiring_30_days,
          expiring_value: 0,
        },
        consumption: {
          total_consumption: seedData.consumption_trend.reduce((a, b) => a + b.consumption, 0),
          avg_daily: Math.round(
            seedData.consumption_trend.reduce((a, b) => a + b.consumption, 0) /
              Math.max(1, seedData.consumption_trend.length)
          ),
          trend: seedData.consumption_trend,
        },
        recent_activity: seedData.recent_movements,
      },
    }
  }

  if (url === '/analytics/consumption') {
    const total = seedData.consumption_trend.reduce((a, b) => a + b.consumption, 0)
    return {
      status: 200,
      data: {
        total_consumed: total,
        avg_daily: Math.round(total / Math.max(1, seedData.consumption_trend.length)),
        trend: seedData.consumption_trend,
        top_medicines: seedData.top_consumed_medicines,
      },
    }
  }

  if (url === '/analytics/inventory') {
    const byCat = {}
    for (const row of seedData.stockout_predictions) {
      byCat[row.category] = (byCat[row.category] || 0) + row.inventory_value
    }
    return {
      status: 200,
      data: {
        expiry_distribution: [
          { bucket: 'Expired', count: 0 },
          { bucket: '0-30d', count: seedData.summary.expiring_30_days },
          { bucket: '31-90d', count: seedData.summary.expiring_90_days - seedData.summary.expiring_30_days },
          { bucket: '90d+', count: seedData.summary.total_batches - seedData.summary.expiring_90_days },
        ],
        by_category: Object.entries(byCat).map(([category, value]) => ({
          category,
          value: Math.round(value),
        })),
      },
    }
  }

  if (url === '/analytics/network-overview') {
    return { status: 200, data: { hospitals: seedData.hospitals } }
  }

  if (url === '/hospitals') {
    let items = seedData.hospitals
    if (params.search) {
      const q = params.search.toLowerCase()
      items = items.filter((h) => h.name.toLowerCase().includes(q) || h.address.toLowerCase().includes(q))
    }
    return { status: 200, data: paginate(items, params) }
  }

  if (url.startsWith('/hospitals/')) {
    const id = url.split('/')[2]
    const h = seedData.hospitals.find((x) => x.id === id) || seedData.hospitals[0]
    return { status: 200, data: h }
  }

  if (url === '/medicines') {
    let items = seedData.medicines
    if (params.search) {
      const q = params.search.toLowerCase()
      items = items.filter((m) => m.generic_name.toLowerCase().includes(q) || m.category.toLowerCase().includes(q))
    }
    return { status: 200, data: paginate(items, params) }
  }

  if (url === '/inventory' || url === '/inventory/batches') {
    let items = seedData.inventory_batches
    if (params.hospital_id) {
      items = items.filter((b) => b.hospital_id === params.hospital_id)
    }
    return { status: 200, data: paginate(items, params) }
  }

  if (url === '/forecasting/network-summary' || url === '/forecasting/stockout-risks') {
    const assessments = seedData.stockout_predictions.slice(0, 100)
    const critical_count = seedData.stockout_predictions.filter((r) => r.risk_level === 'CRITICAL').length
    const high_count = seedData.stockout_predictions.filter((r) => r.risk_level === 'HIGH').length
    return {
      status: 200,
      data: {
        horizon_days: 30,
        model: 'trained_ml_ensemble',
        total_assessments: assessments.length,
        critical_count,
        high_count,
        assessments,
        top_risks: assessments.slice(0, 10),
      },
    }
  }

  if (url.startsWith('/forecasting/forecasts')) {
    const first = seedData.stockout_predictions[0]
    return {
      status: 200,
      data: {
        data: [
          {
            hospital_id: first.hospital_id,
            medicine_id: first.medicine_id,
            hospital_name: first.hospital_name,
            medicine_name: first.medicine_name,
            model: 'trained_ridge_ensemble',
            horizon_days: 30,
            mae: seedData.model_metrics.demand_regressor.mae,
            confidence: seedData.model_metrics.stockout_classifier.accuracy,
            forecast: seedData.consumption_trend.slice(-14).map((p) => ({
              forecast_date: p.date,
              predicted_demand: Math.round(first.avg_daily_demand * 10) / 10,
              upper_bound: Math.round(first.avg_daily_demand * 1.35 * 10) / 10,
              lower_bound: Math.max(0, Math.round(first.avg_daily_demand * 0.65 * 10) / 10),
            })),
          },
        ],
        meta: { page: 1, size: 20, total: 1, pages: 1 },
      },
    }
  }

  if (url === '/expiry/statistics' || url === '/expiry/analysis/network') {
    const batches = seedData.inventory_batches
    return {
      status: 200,
      data: {
        total_batches: seedData.summary.total_batches,
        total_quantity: seedData.summary.total_available,
        total_value: seedData.summary.total_value,
        expired_batches: 0,
        expiring_30_days: seedData.summary.expiring_30_days,
        expiring_60_days: seedData.summary.expiring_90_days,
        expiring_90_days: seedData.summary.expiring_90_days,
        batches_at_risk: batches.filter((b) => b.days_until_expiry <= 90).slice(0, 30),
      },
    }
  }

  if (url === '/expiry/batches/expiring') {
    const items = seedData.inventory_batches.filter((b) => b.days_until_expiry <= 90)
    return { status: 200, data: paginate(items, params) }
  }

  if (url === '/procurement/statistics') {
    const needed = seedData.will_stockout_soon
    return {
      status: 200,
      data: {
        total_recommendations: needed.length,
        total_estimated_cost: Math.round(needed.slice(0, 50).reduce((s, r) => s + r.safety_stock * r.unit_cost, 0)),
        by_urgency: {
          EMERGENCY: needed.filter((r) => r.risk_level === 'CRITICAL').length,
          EXPEDITED: needed.filter((r) => r.risk_level === 'HIGH').length,
        },
      },
    }
  }

  if (url === '/network-map/hospitals') {
    return {
      status: 200,
      data: {
        hospitals: seedData.hospitals,
        transfers: seedData.transfers,
      },
    }
  }

  if (url.startsWith('/transfers')) {
    return { status: 200, data: paginate(seedData.transfers, params) }
  }

  if (url === '/notifications') {
    return { status: 200, data: { data: seedData.alerts, unread_count: seedData.alerts.length } }
  }

  if (url === '/ai/assistant/status') {
    return {
      status: 200,
      data: { llm_configured: false, active_provider: 'trained_ml_standalone' },
    }
  }

  if (url === '/ai/assistant/query' || url === '/ai/assistant/summarize') {
    const topCrit = seedData.will_stockout_soon.slice(0, 5)
    const lines = topCrit
      .map((r) => `• ${r.medicine_name} at ${r.hospital_name}: ${r.available_quantity} avail (${r.days_of_supply}d supply, ${r.risk_level})`)
      .join('\n')
    return {
      status: 200,
      data: {
        answer: `Embedded ML Telemetry Summary (${seedData.summary.total_hospitals} hospitals, ${seedData.summary.critical_stockout_items} critical stockout alerts):\n${lines}`,
        sources: ['medichain_seeded_data.json', 'medichain_trained_model.json'],
      },
    }
  }

  return { status: 200, data: { data: [], meta: { page: 1, size: 20, total: 0, pages: 1 } } }
}
