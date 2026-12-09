# MediChain AI — Frontend Architecture (React + Vite + Tailwind CSS + Supabase)

## 1. Overview

The MediChain AI frontend is a single-page React 18 application built with **Vite** and **Tailwind CSS**, using:
- **Supabase JS (`@supabase/supabase-js`)** for user authentication/sessions and selective Realtime subscriptions (`alerts`, `transfers`)
- **FastAPI REST API (`/api/v1/*`)** via Axios for all domain data, operational mutations, forecasting, redistribution optimization, procurement plans, simulations, and analytics
- **Recharts** and **Leaflet** for analytical time-series visualization and interactive geospatial hospital network mapping

---

## 2. Frontend Folder Structure

```
frontend/
├── .env.example
├── index.html
├── package.json
├── tailwind.config.js
├── vite.config.js
└── src/
    ├── main.jsx
    ├── App.jsx
    ├── styles/
    │   └── index.css
    ├── lib/
    │   └── supabase.js              # Initialized with VITE_SUPABASE_URL + VITE_SUPABASE_ANON_KEY ONLY
    ├── contexts/
    │   ├── AuthContext.jsx          # Supabase session + authoritative /auth/me user/role hydration
    │   └── AlertContext.jsx         # Unread alerts state + selective Supabase Realtime channel
    ├── services/
    │   ├── api.js                   # Axios instance attaching Supabase access_token Bearer JWT
    │   ├── hospitalService.js
    │   ├── medicineService.js
    │   ├── inventoryService.js
    │   ├── consumptionService.js
    │   ├── forecastingService.js
    │   ├── expiryService.js
    │   ├── transferService.js
    │   ├── procurementService.js
    │   ├── simulatorService.js
    │   ├── networkMapService.js
    │   ├── analyticsService.js
    │   └── importExportService.js
    ├── hooks/
    │   ├── useAuth.js
    │   ├── useApi.js
    │   ├── useRealtimeAlerts.js     # Selective Realtime subscription on public.alerts
    │   └── useRealtimeTransfers.js  # Selective Realtime subscription on public.transfers
    ├── components/
    │   ├── common/
    │   ├── layout/
    │   ├── charts/
    │   ├── map/
    │   └── modals/
    ├── pages/
    │   ├── Login.jsx
    │   ├── Dashboard.jsx
    │   ├── Inventory.jsx
    │   ├── Consumption.jsx
    │   ├── Forecasting.jsx
    │   ├── Expiry.jsx
    │   ├── Redistribution.jsx
    │   ├── Procurement.jsx
    │   ├── Simulator.jsx
    │   ├── NetworkMap.jsx
    │   ├── Analytics.jsx
    │   ├── Hospitals.jsx
    │   ├── Medicines.jsx
    │   ├── Alerts.jsx
    │   └── AdminUsers.jsx
    └── utils/
```

---

## 3. Authentication & Security Boundaries

### 3.1 Session Flow (`AuthContext.jsx`)
1. On startup, `supabase.auth.getSession()` checks for an active Supabase Auth session and subscribes to `supabase.auth.onAuthStateChange(...)`.
2. On login (`Login.jsx`), the frontend calls `supabase.auth.signInWithPassword({ email, password })`.
3. Whenever a valid Supabase session exists, `AuthContext` immediately calls `GET /api/v1/auth/me` via `api.js` (which injects `Authorization: Bearer <session.access_token>`).
4. **Authoritative Profile**: All UI role checks (`canApproveTransfers`, `canEditInventory`, `hospitalScope`) read from the `/api/v1/auth/me` response returned by FastAPI/PostgreSQL—**never** from client-editable `user_metadata` or hardcoded browser flags. UI route guards are purely UX convenience; real authorization is enforced by FastAPI and PostgreSQL RLS.
5. On logout, `supabase.auth.signOut()` clears the Supabase session and resets local React state.

### 3.2 Strict Secret Exclusion Rule
- **NEVER** import, reference, or configure `SUPABASE_SERVICE_ROLE_KEY`, `SUPABASE_JWT_SECRET`, or PostgreSQL connection strings in `frontend/`.
- Only **public/publishable** client keys are permitted:

```env
# frontend/.env.example
VITE_API_BASE_URL=/api/v1
VITE_SUPABASE_URL=<SUPABASE_URL>
VITE_SUPABASE_ANON_KEY=<SUPABASE_ANON_KEY>
```

---

## 4. API Communication vs. Direct Supabase Usage

| Action | Transport | Reason |
|--------|-----------|--------|
| Login, logout, password reset, token refresh | `@supabase/supabase-js` Auth | Supabase manages credentials and JWT rotation |
| Live alert badges & transfer status banner updates | `@supabase/supabase-js` Realtime | Selective Postgres Changes on `alerts` and `transfers` (RLS-enforced) |
| All domain reads & mutations (inventory, FEFO deductions, transfers, forecasting, procurement, simulator, analytics, CSV import) | FastAPI `/api/v1/*` via Axios | FastAPI owns all business rules, `SELECT FOR UPDATE` locking, ML/AI pipelines, and audit logs |
| CSV report downloads | FastAPI -> Short-lived Supabase Storage signed URL | Enforces access control and prevents public bucket exposure |

---

## 5. Selective Supabase Realtime Integration

```javascript
// Conceptual pattern in src/hooks/useRealtimeAlerts.js
const channel = supabase
  .channel('hospital-alerts')
  .on(
    'postgres_changes',
    { event: 'INSERT', schema: 'public', table: 'alerts' },
    (payload) => onNewAlert(payload.new)
  )
  .subscribe();
```
- Because `public.alerts` and `public.transfers` enforce PostgreSQL RLS, Supabase Realtime delivers events strictly scoped to the authenticated user's `hospital_id` (or full network for `NETWORK_ADMIN` / `SUPER_ADMIN`).
- Custom WebSocket endpoints on FastAPI (`/ws`) are removed/retired in favor of stateless FastAPI HTTP endpoints + selective Supabase Realtime.

---

## 6. UI & Performance Guidelines

- Maintain `docs/UI_DESIGN.md` design system tokens, clear operational tables, status badges, and accessible contrast (`WCAG AA`).
- Vite route-based code splitting for heavy views (`Simulator.jsx`, `NetworkMap.jsx`, `Analytics.jsx`).
- Vite dev server proxies `/api` to FastAPI (`http://localhost:8000`) while Supabase Auth/Realtime traffic connects directly to `VITE_SUPABASE_URL` allowed in CSP headers (`docs/SECURITY.md`).
