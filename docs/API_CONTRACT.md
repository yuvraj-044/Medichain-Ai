# MediChain AI - API Contract

## Base URL
- Development: `http://localhost:8000/api/v1`
- Production: `https://api.medichain.ai/api/v1`

## Authentication
- **Identity Provider**: **Supabase Auth** (`@supabase/supabase-js` on client)
- **Type**: Bearer Token (Supabase Access JWT)
- **Header**: `Authorization: Bearer <supabase_access_token>`
- **Session Refresh & Logout**: Handled directly by Supabase Auth client (`supabase.auth.refreshSession()` / `supabase.auth.signOut()`). FastAPI does NOT mint tokens or set custom refresh cookies.
- **Authorization Source of Truth**: FastAPI cryptographically verifies the Supabase JWT (`JWKS` / `SUPABASE_JWT_SECRET`) and queries PostgreSQL `public.users` (`role`, `hospital_id`, `is_active`). Never trusts frontend role headers or `user_metadata`.

## Standard Headers
```
Content-Type: application/json
Accept: application/json
X-Request-ID: <uuid>  (optional, for tracing)
```

## Standard Response Format

### Success (Single Resource)
```json
{
  "data": { ... },
  "meta": { "timestamp": "2026-12-07T10:30:00Z" }
}
```

### Success (Collection)
```json
{
  "data": [ ... ],
  "meta": {
    "page": 1,
    "size": 20,
    "total": 100,
    "pages": 5,
    "timestamp": "2026-12-07T10:30:00Z"
  }
}
```

### Error Response
```json
{
  "error": "ERROR_CODE",
  "message": "Human readable description",
  "details": {
    "field_name": "Specific error message"
  },
  "meta": { "timestamp": "2026-12-07T10:30:00Z", "request_id": "uuid" }
}
```

### Error Codes
| Code | HTTP Status | Description |
|------|-------------|-------------|
| VALIDATION_ERROR | 422 | Request validation failed |
| NOT_FOUND | 404 | Resource not found |
| UNAUTHORIZED | 401 | Invalid/expired token |
| FORBIDDEN | 403 | Insufficient permissions |
| CONFLICT | 409 | Business rule violation |
| INTERNAL_ERROR | 500 | Server error |
| SERVICE_UNAVAILABLE | 503 | Dependency unavailable |

## Pagination
- Query: `?page=1&size=20`
- Default size: 20, Max: 100
- Response includes `meta.page`, `meta.size`, `meta.total`, `meta.pages`

## Filtering
- Exact: `?field=value`
- In: `?field__in=val1,val2,val3`
- Range: `?field__gte=10&field__lte=100`
- Date: `?field__gte=2026-01-01&field__lt=2026-02-01`
- Null: `?field__isnull=true`

## Sorting
- `?sort=field` (ascending)
- `?sort=-field` (descending)
- Multiple: `?sort=field1,-field2`

## Search
- `?search=query` (full-text on configured fields)

---

## API Endpoints

### Authentication & User Management

> **Supabase Auth Handles Sign-In / Refresh / Sign-Out**:
> The frontend calls `supabase.auth.signInWithPassword(...)`, `supabase.auth.refreshSession()`, and `supabase.auth.signOut()` directly against Supabase Auth (`VITE_SUPABASE_URL`), then attaches `Authorization: Bearer <supabase_access_token>` to all FastAPI requests.

#### GET /auth/me
**Get verified current user profile & authoritative permissions**
```json
// Response 200
{
  "data": {
    "id": "uuid",
    "email": "user@hospital.com",
    "full_name": "Dr. John Smith",
    "role": "HOSPITAL_MANAGER",
    "hospital_id": "uuid",
    "hospital_name": "City General Hospital",
    "permissions": ["inventory:read", "inventory:write", "transfers:create"],
    "is_active": true,
    "created_at": "2026-01-15T10:00:00Z"
  }
}
```

#### POST /users
**Provision a new hospital or network user** (`SUPER_ADMIN` or `NETWORK_ADMIN` only; creates user via Supabase Admin API + inserts `public.users`)
```json
// Request
{
  "email": "pharmacist@citygeneral.com",
  "full_name": "Dr. Jane Doe",
  "role": "PHARMACY_STAFF",
  "hospital_id": "uuid"
}

// Response 201
{
  "data": {
    "id": "uuid",
    "email": "pharmacist@citygeneral.com",
    "full_name": "Dr. Jane Doe",
    "role": "PHARMACY_STAFF",
    "hospital_id": "uuid",
    "is_active": true
  }
}
```

#### PATCH /users/{id}
**Update user role, hospital assignment, or active status** (`SUPER_ADMIN` required to assign/modify admin roles; writes `audit_logs`)
```json
// Request
{ "role": "HOSPITAL_MANAGER", "is_active": true }

// Response 200
{ "data": { "id": "uuid", "role": "HOSPITAL_MANAGER", "is_active": true } }
```

---

### Hospitals

#### GET /hospitals
**List hospitals** (paginated, filterable)
```json
// Query: ?page=1&size=20&search=&hospital_type=GENERAL&is_active=true
// Response 200
{
  "data": [
    {
      "id": "uuid",
      "name": "City General Hospital",
      "hospital_type": "GENERAL",
      "address": "123 Main St, City",
      "latitude": 40.7128,
      "longitude": -74.0060,
      "contact_phone": "+1-555-0100",
      "contact_email": "admin@citygeneral.com",
      "bed_capacity": 500,
      "departments": ["Emergency", "ICU", "Surgery", "Pediatrics"],
      "is_active": true,
      "inventory_summary": {
        "total_medicines": 150,
        "total_batches": 450,
        "stockout_risk_count": 3,
        "expiry_risk_count": 5
      },
      "created_at": "2026-01-15T10:00:00Z"
    }
  ],
  "meta": { "page": 1, "size": 20, "total": 10, "pages": 1 }
}
```

#### POST /hospitals
**Create hospital** (NETWORK_ADMIN+)
```json
// Request
{
  "name": "New Hospital",
  "hospital_type": "GENERAL",
  "address": "456 Oak Ave",
  "latitude": 40.7589,
  "longitude": -73.9851,
  "contact_phone": "+1-555-0200",
  "contact_email": "admin@newhospital.com",
  "bed_capacity": 300,
  "departments": ["Emergency", "Internal Medicine"]
}

// Response 201
{ "data": { ...hospital object... } }
```

#### GET /hospitals/{id}
**Get hospital details**
```json
// Response 200
{
  "data": {
    "id": "uuid",
    "name": "City General Hospital",
    "hospital_type": "GENERAL",
    "address": "123 Main St",
    "latitude": 40.7128,
    "longitude": -74.0060,
    "contact_phone": "+1-555-0100",
    "contact_email": "admin@citygeneral.com",
    "bed_capacity": 500,
    "departments": ["Emergency", "ICU", "Surgery"],
    "is_active": true,
    "safety_stock": { "medicine_uuid": 50 },
    "procurement_lead_times": { "medicine_uuid": 7 },
    "created_at": "2026-01-15T10:00:00Z",
    "updated_at": "2026-06-01T14:30:00Z"
  }
}
```

#### PATCH /hospitals/{id}
**Update hospital** (NETWORK_ADMIN+)
```json
// Request (partial)
{ "bed_capacity": 550, "contact_phone": "+1-555-0199" }

// Response 200
{ "data": { ...updated hospital... } }
```

#### DELETE /hospitals/{id}
**Deactivate hospital** (NETWORK_ADMIN+)
```json
// Response 200
{ "data": { "message": "Hospital deactivated" } }
```

---

### Medicines

#### GET /medicines
**List medicines** (paginated, filterable)
```json
// Query: ?page=1&size=20&search=paracetamol&category=ANALGESIC&form=TABLET&is_active=true
// Response 200
{
  "data": [
    {
      "id": "uuid",
      "generic_name": "Paracetamol",
      "brand_name": "Tylenol",
      "strength": "500mg",
      "form": "TABLET",
      "route": "ORAL",
      "atc_code": "N02BE01",
      "category": "ANALGESIC",
      "storage_temp_min": 15.0,
      "storage_temp_max": 30.0,
      "cold_chain": false,
      "controlled_schedule": "NONE",
      "is_active": true
    }
  ],
  "meta": { ... }
}
```

#### POST /medicines
**Create medicine** (NETWORK_ADMIN+)
```json
// Request
{
  "generic_name": "Ibuprofen",
  "brand_name": "Advil",
  "strength": "400mg",
  "form": "TABLET",
  "route": "ORAL",
  "atc_code": "M01AE01",
  "category": "NSAID",
  "storage_temp_min": 15.0,
  "storage_temp_max": 30.0,
  "cold_chain": false,
  "controlled_schedule": "NONE"
}

// Response 201
{ "data": { ...medicine object... } }
```

#### GET /medicines/{id}
**Get medicine details**

#### PATCH /medicines/{id}
**Update medicine** (NETWORK_ADMIN+)

#### DELETE /medicines/{id}
**Deactivate medicine** (NETWORK_ADMIN+)

---

### Inventory

#### GET /inventory
**Network-wide inventory overview**
```json
// Query: ?hospital_id=&medicine_id=&low_stock=true&expiring_days=30&page=1&size=20
// Response 200
{
  "data": [
    {
      "hospital_id": "uuid",
      "hospital_name": "City General",
      "medicine_id": "uuid",
      "medicine_name": "Paracetamol 500mg TABLET",
      "total_quantity": 500,
      "available_quantity": 450,
      "reserved_quantity": 50,
      "batch_count": 3,
      "earliest_expiry": "2027-06-15",
      "days_of_supply": 15.2,
      "stockout_risk_score": 25,
      "expiry_risk_score": 10
    }
  ],
  "meta": { ... }
}
```

#### GET /inventory/hospitals/{hospital_id}
**Hospital-specific inventory**
```json
// Response 200
{
  "data": [
    {
      "medicine_id": "uuid",
      "medicine_name": "Paracetamol 500mg TABLET",
      "batches": [
        {
          "id": "uuid",
          "batch_number": "BATCH-2026-001",
          "quantity_on_hand": 200,
          "quantity_reserved": 0,
          "expiry_date": "2027-06-15",
          "manufacture_date": "2026-06-15",
          "unit_cost": 0.15,
          "storage_location": "Pharmacy A"
        }
      ],
      "total_quantity": 500,
      "available_quantity": 450,
      "reserved_quantity": 50,
      "days_of_supply": 15.2,
      "reorder_point": 350,
      "safety_stock": 100
    }
  ],
  "meta": { ... }
}
```

#### GET /inventory/batches/{batch_id}
**Get batch details**

#### POST /inventory/adjust
**Adjust inventory** (PHARMACY_STAFF+)
```json
// Request
{
  "hospital_id": "uuid",
  "medicine_id": "uuid",
  "batch_id": "uuid",
  "quantity": 10,
  "movement_type": "ADJUSTMENT_IN",
  "reason": "Physical count correction",
  "notes": "Found 10 extra units during audit"
}

// Response 200
{
  "data": {
    "movement_id": "uuid",
    "new_quantity_on_hand": 210,
    "new_available_quantity": 210
  }
}
```

#### POST /inventory/reserve
**Reserve stock**
```json
// Request
{
  "hospital_id": "uuid",
  "medicine_id": "uuid",
  "batch_id": "uuid",
  "quantity": 20,
  "reason": "Surgery scheduled",
  "expires_at": "2026-12-10T18:00:00Z"
}

// Response 200
{ "data": { "reservation_id": "uuid", "expires_at": "2026-12-10T18:00:00Z" } }
```

#### DELETE /inventory/reserve/{reservation_id}
**Release reservation**

---

### Consumption

#### GET /consumption
**List consumption records**
```json
// Query: ?hospital_id=&medicine_id=&start_date=2026-11-01&end_date=2026-11-30&page=1&size=20
// Response 200
{
  "data": [
    {
      "id": "uuid",
      "hospital_id": "uuid",
      "hospital_name": "City General",
      "medicine_id": "uuid",
      "medicine_name": "Paracetamol 500mg TABLET",
      "batch_id": "uuid",
      "batch_number": "BATCH-2026-001",
      "quantity": 25,
      "consumption_date": "2026-11-15",
      "department": "Emergency",
      "patient_days": 120
    }
  ],
  "meta": { ... }
}
```

#### POST /consumption
**Record consumption** (PHARMACY_STAFF+)
```json
// Request
{
  "hospital_id": "uuid",
  "medicine_id": "uuid",
  "batch_id": "uuid",
  "quantity": 30,
  "consumption_date": "2026-12-07",
  "department": "ICU",
  "patient_days": 80,
  "notes": "High usage day"
}

// Response 201
{ "data": { "id": "uuid", "message": "Consumption recorded" } }
```

#### GET /consumption/summary
**Consumption summary for forecasting**
```json
// Query: ?hospital_id=&medicine_id=&days=90
// Response 200
{
  "data": {
    "hospital_id": "uuid",
    "medicine_id": "uuid",
    "period_days": 90,
    "total_consumed": 2250,
    "average_daily": 25.0,
    "std_daily": 5.2,
    "min_daily": 10,
    "max_daily": 45,
    "daily_series": [20, 25, 30, ...],  // Last 90 days
    "department_breakdown": {
      "Emergency": 800,
      "ICU": 600,
      "General": 850
    }
  }
}
```

---

### Forecasting

#### POST /forecasting/forecast
**Generate demand forecast for a hospital-medicine combination**
```json
// Request
{
  "hospital_id": "uuid",
  "medicine_id": "uuid",
  "horizon_days": 30,
  "model": "ensemble",
  "history_days": 90
}

// Response 200
{
  "data": {
    "hospital_id": "uuid",
    "medicine_id": "uuid",
    "hospital_name": "City General",
    "medicine_name": "Paracetamol 500mg TABLET",
    "model": "ensemble",
    "model_weights": { "sma": 0.2, "wma": 0.3, "holt_winters": 0.5 },
    "horizon_days": 30,
    "history_days": 90,
    "generated_at": "2026-12-07T10:30:00Z",
    "mae": 2.1,
    "confidence": 0.85,
    "forecast": [
      { "forecast_date": "2026-12-08", "predicted_demand": 25.2, "lower_bound": 20.1, "upper_bound": 30.3 },
      { "forecast_date": "2026-12-09", "predicted_demand": 24.8, "lower_bound": 19.5, "upper_bound": 30.1 }
    ]
  }
}
```

#### GET /forecasting/forecast/{hospital_id}/{medicine_id}
**Get demand forecast via GET**
```json
// Query: ?horizon_days=30&model=ensemble&history_days=90
// Response 200 (same as POST /forecasting/forecast)
```

#### POST /forecasting/forecast/batch
**Generate forecasts for all medicines at a hospital**
```json
// Request
{
  "hospital_id": "uuid",
  "horizon_days": 30,
  "model": "ensemble",
  "risk_threshold": 20
}

// Response 200
{
  "data": {
    "hospital_id": "uuid",
    "hospital_name": "City General",
    "model": "ensemble",
    "horizon_days": 30,
    "generated_at": "2026-12-07T10:30:00Z",
    "forecasts": [
      {
        "hospital_id": "uuid",
        "medicine_id": "uuid",
        "hospital_name": "City General",
        "medicine_name": "Paracetamol 500mg TABLET",
        "model": "ensemble",
        "model_weights": { "sma": 0.2, "wma": 0.3, "holt_winters": 0.5 },
        "horizon_days": 30,
        "history_days": 90,
        "generated_at": "2026-12-07T10:30:00Z",
        "mae": 2.1,
        "confidence": 0.85,
        "forecast": [...]
      }
    ]
  }
}
```

#### POST /forecasting/risk
**Assess stockout risk for a hospital-medicine combination**
```json
// Request
{
  "hospital_id": "uuid",
  "medicine_id": "uuid",
  "horizon_days": 30,
  "model": "ensemble",
  "history_days": 90
}

// Response 200
{
  "data": {
    "hospital_id": "uuid",
    "medicine_id": "uuid",
    "hospital_name": "City General",
    "medicine_name": "Paracetamol 500mg TABLET",
    "current_stock": 500,
    "safety_stock": 100,
    "average_daily_demand": 25.0,
    "days_of_supply": 15.2,
    "stockout_date": "2026-12-22",
    "stockout_probability": 0.15,
    "risk_score": 35,
    "risk_level": "LOW",
    "confidence": 0.85,
    "recommended_action": "MONITOR",
    "explanation": "Forecast for Paracetamol 500mg TABLET at City General: Average daily demand is 25.0 units. Current available stock is 400 units (500 total - 100 safety). This provides 15.2 days of supply. Stockout probability is 15% over 30 days. Risk score: 35/100 (LOW). Recommended action: MONITOR.",
    "forecast_horizon": 30,
    "generated_at": "2026-12-07T10:30:00Z"
  }
}
```

#### GET /forecasting/risk/{hospital_id}/{medicine_id}
**Get stockout risk assessment via GET**
```json
// Query: ?horizon_days=30&model=ensemble
// Response 200 (same as POST /forecasting/risk)
```

#### POST /forecasting/risk/batch
**Assess stockout risk for all medicines at a hospital**
```json
// Request
{
  "hospital_id": "uuid",
  "horizon_days": 30,
  "model": "ensemble",
  "risk_threshold": 20
}

// Response 200
{
  "data": {
    "hospital_id": "uuid",
    "horizon_days": 30,
    "model": "ensemble",
    "generated_at": "2026-12-07T10:30:00Z",
    "total_assessments": 150,
    "critical_count": 3,
    "high_count": 7,
    "assessments": [
      { ...StockoutRiskResponse... }
    ]
  }
}
```

#### GET /forecasting/alerts/critical
**Get critical stockout alerts across the network**
```json
// Query: ?horizon_days=30&model=ensemble&risk_threshold=80
// Response 200
{
  "data": [
    {
      "hospital_id": "uuid",
      "medicine_id": "uuid",
      "hospital_name": "City General",
      "medicine_name": "Insulin Glargine 100U/mL INJECTION",
      "risk_score": 95,
      "risk_level": "CRITICAL",
      "days_of_supply": 1.5,
      "stockout_date": "2026-12-09",
      "stockout_probability": 0.98,
      "current_stock": 20,
      "safety_stock": 50,
      "recommended_action": "IMMEDIATE_TRANSFER",
      "generated_at": "2026-12-07T10:30:00Z"
    }
  ]
}
```

#### GET /forecasting/alerts/hospital/{hospital_id}
**Get critical alerts for a specific hospital**
```json
// Query: ?horizon_days=30&model=ensemble&risk_threshold=60
// Response 200 (same format as /alerts/critical)
```

#### GET /forecasting/compare/{hospital_id}/{medicine_id}
**Compare forecasting models on holdout data**
```json
// Query: ?horizon_days=30
// Response 200
{
  "data": {
    "hospital_id": "uuid",
    "medicine_id": "uuid",
    "hospital_name": "City General",
    "medicine_name": "Paracetamol 500mg TABLET",
    "holdout_days": 30,
    "train_days": 60,
    "best_model": "ensemble",
    "comparisons": [
      {
        "model": "sma",
        "mae": 3.2,
        "rmse": 4.1,
        "mape": 18.5,
        "smape": 16.2,
        "coverage": 0.85,
        "predictions": [22.1, 24.5, ...],
        "is_best": false
      },
      {
        "model": "wma",
        "mae": 2.8,
        "rmse": 3.5,
        "mape": 15.2,
        "smape": 13.8,
        "coverage": 0.88,
        "predictions": [23.2, 25.1, ...],
        "is_best": false
      },
      {
        "model": "holt_winters",
        "mae": 2.1,
        "rmse": 2.9,
        "mape": 12.1,
        "smape": 11.5,
        "coverage": 0.92,
        "predictions": [24.8, 25.3, ...],
        "is_best": false
      },
      {
        "model": "ensemble",
        "mae": 1.9,
        "rmse": 2.5,
        "mape": 10.8,
        "smape": 10.2,
        "coverage": 0.94,
        "predictions": [24.9, 25.2, ...],
        "is_best": true
      }
    ],
    "generated_at": "2026-12-07T10:30:00Z"
  }
}
```

#### GET /forecasting/explain/{hospital_id}/{medicine_id}
**Get human-readable forecast explanation**
```json
// Query: ?horizon_days=30&model=ensemble
// Response 200
{
  "data": {
    "hospital_id": "uuid",
    "medicine_id": "uuid",
    "hospital_name": "City General",
    "medicine_name": "Paracetamol 500mg TABLET",
    "explanation": "## Demand Forecast Explanation\n\n**Hospital:** City General\n**Medicine:** Paracetamol 500mg TABLET\n**Forecast Horizon:** 30 days\n**Model Used:** ensemble (sma: 20%, wma: 30%, holt_winters: 50%)\n\n### Forecast Summary\n- **Average Daily Demand:** 25.0 units\n- **Total Predicted Demand (30 days):** 750 units\n- **In-Sample MAE:** 2.1 units\n- **Confidence:** 85%\n\n### Model Details\n**Simple Moving Average (SMA):** 7-day window. Captures recent average demand. MAE: 3.2.\n**Weighted Moving Average (WMA):** Linear weights, 14-day window. More weight on recent data. MAE: 2.8.\n**Holt-Winters Exponential Smoothing:** Additive trend + weekly seasonality (7-day period). Alpha=0.3, Beta=0.1, Gamma=0.1. MAE: 2.1.\n**Ensemble:** Weighted combination (SMA: 20%, WMA: 30%, Holt-Winters: 50%). Best in-sample performance.\n\n### Key Assumptions\n- Demand patterns from the last 90 days are representative\n- No structural breaks expected (promotions, policy changes)\n- Weekly seasonality continues (7-day cycle)\n- Trend is additive and damped\n\n### Confidence Assessment\nThe forecast has 85% confidence based on in-sample error relative to mean demand. Prediction intervals widen with horizon due to accumulating uncertainty.",
    "generated_at": "2026-12-07T10:30:00Z"
  }
}
```

---

### Expiry

#### GET /expiry
**Network-wide expiry risks**
```json
// Query: ?days=90&risk_level=HIGH&page=1&size=20
// Response 200
{
  "data": [
    {
      "hospital_id": "uuid",
      "hospital_name": "City General",
      "medicine_id": "uuid",
      "medicine_name": "Epinephrine 1mg/mL INJECTION",
      "batch_id": "uuid",
      "batch_number": "BATCH-2025-045",
      "quantity": 50,
      "expiry_date": "2027-01-15",
      "days_to_expiry": 39,
      "risk_level": "HIGH",
      "unit_cost": 12.50,
      "expiring_value": 625.00,
      "fefo_position": 1
    }
  ],
  "meta": { ... }
}
```

#### GET /expiry/hospitals/{hospital_id}
**Hospital-specific expiry analysis**
```json
// Response 200
{
  "data": {
    "hospital_id": "uuid",
    "hospital_name": "City General",
    "total_batches": 450,
    "expired_batches": 2,
    "expiring_30_days": 5,
    "expiring_60_days": 12,
    "expiring_90_days": 25,
    "total_expiring_value": 15750.00,
    "risk_score": 35,
    "batches_at_risk": [...],
    "fefo_consumption_order": ["batch_uuid_1", "batch_uuid_2", ...]
  }
}
```

---

### Redistribution (Transfers)

#### GET /transfers
**List transfers** (paginated, filterable)
```json
// Query: ?status=PENDING_APPROVAL&from_hospital_id=&to_hospital_id=&page=1&size=20
// Response 200
{
  "data": [
    {
      "id": "uuid",
      "proposal_id": "uuid",
      "from_hospital_id": "uuid",
      "from_hospital_name": "Regional Medical Center",
      "to_hospital_id": "uuid",
      "to_hospital_name": "City General Hospital",
      "status": "PENDING_APPROVAL",
      "priority": "HIGH",
      "items": [
        {
          "medicine_id": "uuid",
          "medicine_name": "Paracetamol 500mg TABLET",
          "proposed_quantity": 35,
          "batches": [
            { "batch_id": "uuid", "batch_number": "BATCH-2026-001", "quantity": 35, "expiry_date": "2027-06-15" }
          ]
        }
      ],
      "total_quantity": 35,
      "transport_hours": 2.5,
      "estimated_cost": 75.00,
      "requested_by": "uuid",
      "requested_at": "2026-12-07T09:00:00Z",
      "approved_by": null,
      "approved_at": null
    }
  ],
  "meta": { ... }
}
```

#### POST /transfers
**Create transfer proposal** (HOSPITAL_MANAGER+ as donor, NETWORK_ADMIN as any)
```json
// Request
{
  "from_hospital_id": "uuid",
  "to_hospital_id": "uuid",
  "items": [
    {
      "medicine_id": "uuid",
      "batch_id": "uuid",
      "proposed_quantity": 35
    }
  ],
  "priority": "HIGH",
  "notes": "Urgent need at City General"
}

// Response 201
{
  "data": {
    "id": "uuid",
    "status": "PENDING_APPROVAL",
    "validation": {
      "is_valid": true,
      "errors": [],
      "warnings": ["Donor will have 12 days of supply remaining"]
    },
    "message": "Transfer proposal created, pending approval"
  }
}
```

#### GET /transfers/{id}
**Get transfer details**
```json
// Response 200
{
  "data": {
    "id": "uuid",
    "from_hospital_id": "uuid",
    "to_hospital_id": "uuid",
    "status": "APPROVED",
    "priority": "HIGH",
    "items": [...],
    "validation_result": { "is_valid": true, "errors": [], "warnings": [] },
    "requested_by": "uuid",
    "approved_by": "uuid",
    "dispatched_by": null,
    "received_by": null,
    "requested_at": "2026-12-07T09:00:00Z",
    "approved_at": "2026-12-07T10:30:00Z",
    "dispatched_at": null,
    "received_at": null,
    "transport_hours": 2.5,
    "estimated_arrival": "2026-12-07T13:00:00Z"
  }
}
```

#### POST /transfers/{id}/approve
**Approve transfer** (NETWORK_ADMIN)
```json
// Request (empty body)
// Response 200
{
  "data": {
    "id": "uuid",
    "status": "APPROVED",
    "approved_by": "uuid",
    "approved_at": "2026-12-07T10:30:00Z",
    "message": "Transfer approved, ready for dispatch"
  }
}
```

#### POST /transfers/{id}/reject
**Reject transfer** (NETWORK_ADMIN)
```json
// Request
{ "rejection_reason": "Donor stock too low after recent consumption" }

// Response 200
{ "data": { "id": "uuid", "status": "REJECTED", "rejection_reason": "..." } }
```

#### POST /transfers/{id}/dispatch
**Dispatch transfer** (PHARMACY_STAFF at donor hospital)
```json
// Request
{
  "dispatched_items": [
    { "item_id": "uuid", "batch_id": "uuid", "dispatched_quantity": 35 }
  ],
  "transport_hours": 2.5,
  "notes": "Dispatched via refrigerated van"
}

// Response 200
{
  "data": {
    "id": "uuid",
    "status": "DISPATCHED",
    "dispatched_by": "uuid",
    "dispatched_at": "2026-12-07T11:00:00Z",
    "estimated_arrival": "2026-12-07T13:30:00Z"
  }
}
```

#### POST /transfers/{id}/receive
**Receive transfer** (PHARMACY_STAFF at recipient hospital)
```json
// Request
{
  "received_items": [
    { "item_id": "uuid", "batch_id": "uuid", "received_quantity": 35, "condition": "GOOD" }
  ],
  "notes": "Received in good condition, verified batch numbers"
}

// Response 200
{
  "data": {
    "id": "uuid",
    "status": "RECEIVED",
    "received_by": "uuid",
    "received_at": "2026-12-07T13:30:00Z",
    "message": "Transfer completed successfully"
  }
}
```

#### POST /transfers/{id}/cancel
**Cancel transfer** (requester or NETWORK_ADMIN)

---

### Redistribution - Smart Recommendations

#### GET /redistribution/recommendations
**Get AI transfer recommendations**
```json
// Query: ?medicine_id=&risk_threshold=40
// Response 200
{
  "data": [
    {
      "medicine_id": "uuid",
      "medicine_name": "Paracetamol 500mg TABLET",
      "donor": {
        "hospital_id": "uuid",
        "hospital_name": "Regional Medical Center",
        "available_stock": 100,
        "transferable_stock": 60,
        "daily_demand": 4
      },
      "recipient": {
        "hospital_id": "uuid",
        "hospital_name": "City General Hospital",
        "current_stock": 10,
        "required_qty": 35,
        "risk_score": 85,
        "daily_demand": 5
      },
      "proposed_transfer_qty": 35,
      "batches": [
        { "batch_id": "uuid", "batch_number": "BATCH-2026-001", "quantity": 35, "expiry_date": "2027-06-15" }
      ],
      "transport_hours": 2.5,
      "estimated_cost": 75.00,
      "validation": { "is_valid": true, "errors": [], "warnings": [] },
      "rationale": "Recipient has CRITICAL stockout risk (85/100) with 2 days supply. Donor has 60 transferable units after protecting 7-day supply. Transfer 35 units covers 7-day lead time + safety stock.",
      "priority": "CRITICAL"
    }
  ],
  "meta": { ... }
}
```

#### POST /redistribution/validate
**Validate a transfer proposal before creation**
```json
// Request
{
  "from_hospital_id": "uuid",
  "to_hospital_id": "uuid",
  "items": [{ "medicine_id": "uuid", "batch_id": "uuid", "proposed_quantity": 35 }]
}

// Response 200
{
  "data": {
    "is_valid": true,
    "errors": [],
    "warnings": ["Donor will have 12 days of supply remaining"],
    "donor_remaining_stock": 65,
    "donor_protected_requirement": 48,
    "recipient_days_of_supply_after": 15
  }
}
```

---

### Procurement

#### GET /procurement
**List procurement orders**
```json
// Query: ?hospital_id=&status=PLANNED&page=1&size=20
// Response 200
{
  "data": [
    {
      "id": "uuid",
      "hospital_id": "uuid",
      "hospital_name": "City General",
      "medicine_id": "uuid",
      "medicine_name": "Insulin Glargine 100U/mL INJECTION",
      "suggested_quantity": 200,
      "approved_quantity": null,
      "unit_cost": 45.00,
      "total_cost": 9000.00,
      "expected_delivery_date": "2026-12-20",
      "status": "PLANNED",
      "priority": "CRITICAL",
      "supplier_id": "uuid",
      "supplier_name": "PharmaCorp"
    }
  ],
  "meta": { ... }
}
```

#### POST /procurement
**Create procurement order** (HOSPITAL_MANAGER+)
```json
// Request
{
  "hospital_id": "uuid",
  "medicine_id": "uuid",
  "suggested_quantity": 200,
  "supplier_id": "uuid",
  "expected_delivery_date": "2026-12-20",
  "priority": "HIGH"
}

// Response 201
{ "data": { ...procurement object... } }
```

#### GET /procurement/plan
**Generate AI procurement plan**
```json
// Query: ?hospital_ids=uuid1,uuid2&horizon_days=90
// Response 200
{
  "data": {
    "items": [
      {
        "hospital_id": "uuid",
        "hospital_name": "City General",
        "medicine_id": "uuid",
        "medicine_name": "Insulin Glargine 100U/mL INJECTION",
        "current_stock": 20,
        "projected_demand": 450,
        "reorder_point": 150,
        "suggested_quantity": 500,
        "eoq": 400,
        "lead_time_days": 7,
        "unit_cost": 45.00,
        "total_cost": 22500.00,
        "priority": "CRITICAL",
        "supplier_id": "uuid",
        "supplier_name": "PharmaCorp"
      }
    ],
    "total_estimated_cost": 150000.00,
    "by_supplier": {
      "PharmaCorp": { "items": 15, "total_cost": 80000 },
      "MedSupply": { "items": 8, "total_cost": 45000 }
    },
    "generated_at": "2026-12-07T10:30:00Z"
  }
}
```

---

### Simulator

#### POST /simulator/scenarios
**Create emergency scenario**
```json
// Request
{
  "name": "Pandemic Surge - 3x Demand",
  "description": "Simulate 3x demand for 30 days across all hospitals",
  "config": {
    "type": "DEMAND_SURGE",
    "duration_days": 30,
    "demand_multiplier": 3.0,
    "affected_hospitals": "ALL",
    "affected_medicines": ["ANTIVIRAL", "ANTIBIOTIC", "RESPIRATORY"],
    "supply_disruption": {
      "supplier_ids": ["uuid1"],
      "disruption_days": 14
    }
  }
}

// Response 201
{
  "data": {
    "id": "uuid",
    "name": "Pandemic Surge - 3x Demand",
    "status": "CREATED",
    "created_at": "2026-12-07T10:30:00Z"
  }
}
```

#### POST /simulator/scenarios/{id}/run
**Run simulation**
```json
// Response 202 (async)
{
  "data": {
    "scenario_id": "uuid",
    "status": "RUNNING",
    "message": "Simulation started, check status endpoint"
  }
}
```

#### GET /simulator/scenarios/{id}
**Get simulation status/results**
```json
// Response 200
{
  "data": {
    "id": "uuid",
    "name": "Pandemic Surge",
    "status": "COMPLETED",
    "config": { ... },
    "results_summary": {
      "total_hospitals": 10,
      "medicines_affected": 25,
      "projected_stockouts": 45,
      "critical_gaps": 12,
      "recommended_transfers": 28,
      "emergency_procurement_needed": 15,
      "estimated_cost": 250000
    },
    "hospital_results": [
      {
        "hospital_id": "uuid",
        "hospital_name": "City General",
        "medicine_results": [
          {
            "medicine_id": "uuid",
            "medicine_name": "Remdesivir 100mg INJECTION",
            "initial_stock": 50,
            "final_stock": -120,  // Negative = shortage
            "peak_shortage": 150,
            "days_negative": 18,
            "transfers_received": 80,
            "procurement_received": 100
          }
        ]
      }
    ],
    "started_at": "2026-12-07T10:30:00Z",
    "completed_at": "2026-12-07T10:31:15Z",
    "duration_seconds": 75
  }
}
```

#### DELETE /simulator/scenarios/{id}
**Delete/Cancel scenario**

---

### Network Map

#### GET /network-map/hospitals
**Hospitals with geo data for map**
```json
// Query: ?medicine_id=&risk_level=CRITICAL
// Response 200
{
  "data": [
    {
      "id": "uuid",
      "name": "City General Hospital",
      "latitude": 40.7128,
      "longitude": -74.0060,
      "hospital_type": "GENERAL",
      "bed_capacity": 500,
      "status": "NORMAL",  // NORMAL, WARNING, CRITICAL
      "metrics": {
        "total_medicines": 150,
        "stockout_risk_count": 2,
        "expiry_risk_count": 3,
        "transfer_outgoing": 1,
        "transfer_incoming": 0
      }
    }
  ]
}
```

#### GET /network-map/transfers
**Active transfers for map visualization**
```json
// Response 200
{
  "data": [
    {
      "id": "uuid",
      "from_hospital": { "id": "uuid", "name": "Regional Medical", "lat": 40.75, "lon": -73.98 },
      "to_hospital": { "id": "uuid", "name": "City General", "lat": 40.71, "lon": -74.01 },
      "status": "IN_TRANSIT",
      "medicine_name": "Paracetamol 500mg TABLET",
      "quantity": 35,
      "progress": 0.6,  // 0-1
      "estimated_arrival": "2026-12-07T13:30:00Z"
    }
  ]
}
```

#### GET /network-map/distance-matrix
**Precomputed distances between hospitals**
```json
// Response 200
{
  "data": {
    "hospitals": [
      { "id": "uuid", "name": "Hospital A", "lat": 40.71, "lon": -74.01 },
      { "id": "uuid", "name": "Hospital B", "lat": 40.75, "lon": -73.98 }
    ],
    "matrix": {
      "hospital_a_id": {
        "hospital_b_id": { "distance_km": 8.5, "duration_minutes": 25 }
      }
    }
  }
}
```

---

### Analytics

#### GET /analytics/dashboard
**Dashboard KPIs**
```json
// Response 200
{
  "data": {
    "overview": {
      "total_hospitals": 10,
      "total_medicines": 250,
      "total_batches": 2500,
      "total_inventory_value": 2500000
    },
    "risks": {
      "critical_stockouts": 3,
      "high_stockouts": 7,
      "expiring_30_days": 15,
      "expiring_value": 45000
    },
    "transfers": {
      "pending_approval": 5,
      "in_transit": 3,
      "completed_this_month": 42,
      "completion_rate": 0.92
    },
    "forecast_accuracy": {
      "mae": 2.1,
      "mape": 12.5,
      "within_pi": 0.91
    },
    "procurement": {
      "pending_orders": 12,
      "orders_this_month": 28,
      "budget_utilization": 0.68
    }
  }
}
```

#### GET /analytics/trends
**Consumption/inventory trends**
```json
// Query: ?hospital_id=&medicine_id=&metric=consumption&days=90
// Response 200
{
  "data": {
    "metric": "consumption",
    "period_days": 90,
    "data_points": [
      { "date": "2026-09-01", "value": 22.5 },
      { "date": "2026-09-02", "value": 24.1 }
    ],
    "summary": { "avg": 25.2, "min": 10, "max": 45, "trend": "STABLE" }
  }
}
```

#### GET /analytics/reports/stockout-risk
**Stockout risk report**

#### GET /analytics/reports/expiry
**Expiry report**

#### GET /analytics/reports/transfers
**Transfer efficiency report**

#### POST /analytics/export
**Export report as CSV/Excel (stored in private Supabase Storage `report-exports` bucket; returns short-lived signed URL)**
```json
// Request
{ "report_type": "stockout_risk", "format": "csv", "filters": { "hospital_id": "uuid" } }

// Response 200
{ "data": { "download_url": "https://<SUPABASE_PROJECT_REF>.supabase.co/storage/v1/object/sign/report-exports/...", "expires_at": "2026-12-07T11:30:00Z" } }
```

---

### Imports/Exports

#### POST /imports/inventory
**Import inventory from CSV (archived in private Supabase Storage `csv-imports` bucket, validated & committed transactionally by FastAPI)**
```json
// Multipart form: file=@inventory.csv
// CSV columns: hospital_name, medicine_generic_name, strength, form, batch_number, quantity, expiry_date, unit_cost

// Response 202
{
  "data": {
    "import_id": "uuid",
    "status": "PROCESSING",
    "message": "Import started, check status endpoint"
  }
}
```

#### GET /imports/{import_id}
**Get import status**
```json
// Response 200
{
  "data": {
    "id": "uuid",
    "status": "COMPLETED",
    "total_rows": 500,
    "successful": 495,
    "failed": 5,
    "errors": [
      { "row": 123, "error": "Medicine not found: InvalidName 500mg TABLET" }
    ],
    "completed_at": "2026-12-07T10:35:00Z"
  }
}
```

#### GET /exports/inventory
**Export inventory to CSV**
```json
// Query: ?hospital_id=&format=csv
// Response: CSV file download
```

---

### Alerts

#### GET /alerts
**List alerts**
```json
// Query: ?is_read=false&severity=CRITICAL&page=1&size=20
// Response 200
{
  "data": [
    {
      "id": "uuid",
      "hospital_id": "uuid",
      "hospital_name": "City General",
      "medicine_id": "uuid",
      "medicine_name": "Insulin Glargine",
      "alert_type": "STOCKOUT_RISK",
      "severity": "CRITICAL",
      "title": "Critical stockout risk: Insulin Glargine",
      "message": "Only 2 days of supply remaining. Immediate action required.",
      "metadata": { "days_of_supply": 2, "risk_score": 95 },
      "is_read": false,
      "created_at": "2026-12-07T08:00:00Z"
    }
  ],
  "meta": { ... }
}
```

#### PATCH /alerts/{id}/read
**Mark alert as read**

#### PATCH /alerts/read-all
**Mark all alerts as read**

---

## Selective Realtime Updates (Supabase Realtime)

> Custom FastAPI WebSocket endpoints (`/ws`) are retired. Selective real-time updates use **Supabase Realtime Postgres Changes** over RLS-enforced tables so hospital tenants only receive authorized events.

### Subscribed Tables
1. **`public.alerts`** (`INSERT`, `UPDATE`): Triggers live alert notifications for the user's `hospital_id` (or all hospitals for `NETWORK_ADMIN` / `SUPER_ADMIN`).
2. **`public.transfers`** (`INSERT`, `UPDATE`): Pushes workflow status updates (`PENDING_APPROVAL`, `APPROVED`, `DISPATCHED`, `RECEIVED`) to involved donor/recipient hospitals and admins.

```javascript
// Authenticated frontend subscription via @supabase/supabase-js
const channel = supabase
  .channel('medichain-live')
  .on('postgres_changes', { event: '*', schema: 'public', table: 'alerts' }, handleAlertChange)
  .on('postgres_changes', { event: '*', schema: 'public', table: 'transfers' }, handleTransferChange)
  .subscribe();
```

---

## Rate Limiting
- Authenticated: 1000 requests/minute
- Unauthenticated: 100 requests/minute
- Headers: `X-RateLimit-Limit`, `X-RateLimit-Remaining`, `X-RateLimit-Reset`

## Versioning
- URL path versioning: `/api/v1/`
- Breaking changes → new version
- Deprecation notice 3 months before removal