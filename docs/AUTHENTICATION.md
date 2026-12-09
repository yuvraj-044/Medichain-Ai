# MediChain AI — Authentication & Authorization Architecture

## 1. Design Principles

1. **Supabase Auth owns identity**: Registration, credential verification, password hashing, email verification, password reset, and access/refresh token issuance are delegated to Supabase Auth (`auth.users`).
2. **PostgreSQL `public.users` owns application roles & tenancy**: Application authorization (`role`, `hospital_id`, `is_active`) lives in `public.users`, linked 1:1 to `auth.users.id`.
3. **FastAPI verifies every protected request**: Every protected `/api/v1/*` endpoint verifies the Supabase JWT access token before executing business logic.
4. **Never trust client-supplied role claims**: Frontend state, custom HTTP headers (`X-User-Role`), query parameters, or client-editable Supabase `user_metadata` MUST NEVER be used for authorization decisions.
5. **Service-role key never leaves the backend**: `SUPABASE_SERVICE_ROLE_KEY` is restricted to trusted server-side admin provisioning and background tasks.

---

## 2. Identity Data Model (`auth.users` ↔ `public.users`)

Supabase manages credentials and session identities inside `auth.users`. MediChain AI maintains its domain user profile in `public.users`:

| Column | Type | Source of Truth | Notes |
|--------|------|-----------------|-------|
| `id` | `UUID PRIMARY KEY` | `auth.users(id)` | Foreign key `REFERENCES auth.users(id) ON DELETE CASCADE` |
| `email` | `VARCHAR(255) UNIQUE NOT NULL` | Synced from `auth.users.email` | Lowercased email identifier |
| `full_name` | `VARCHAR(255) NOT NULL` | Application profile | Display name |
| `role` | `user_role_enum NOT NULL` | **PostgreSQL `public.users` ONLY** | `SUPER_ADMIN`, `NETWORK_ADMIN`, `HOSPITAL_MANAGER`, `PHARMACY_STAFF`, `VIEWER` |
| `hospital_id` | `UUID NULLABLE` | **PostgreSQL `public.users` ONLY** | FK to `hospitals(id)`; required for `HOSPITAL_MANAGER` and `PHARMACY_STAFF` |
| `is_active` | `BOOLEAN NOT NULL DEFAULT TRUE` | PostgreSQL `public.users` | Inactive users are denied even with an unexpired Supabase JWT |
| `last_login` | `TIMESTAMPTZ NULLABLE` | FastAPI / DB | Updated safely on authenticated session check |
| `created_at` / `updated_at` | `TIMESTAMPTZ` | PostgreSQL | Audit timestamps |

> **Important Change**: `public.users` MUST NOT store `password_hash`. Password credentials live exclusively inside Supabase `auth.users`.

### Provisioning Integrity

- Self-signup on the public internet is **disabled** in production (`disable_signup = true` or invitation-only). Hospital accounts are provisioned by `SUPER_ADMIN` / `NETWORK_ADMIN` via FastAPI (`POST /api/v1/users`), which:
  1. Calls Supabase Admin API (`auth.admin.create_user(...)` or `invite_user_by_email(...)`) using `SUPABASE_SERVICE_ROLE_KEY`.
  2. Atomically inserts the corresponding `public.users` row with the assigned `role` and `hospital_id`.
  3. Rolls back the Supabase Auth user if the PostgreSQL insert fails.

---

## 3. End-to-End Authentication Flow

```
┌──────────────────┐         1. signInWithPassword()        ┌────────────────────────┐
│  React Frontend  │ ─────────────────────────────────────▶ │     Supabase Auth      │
│ (@supabase/      │ ◀───────────────────────────────────── │  (GoTrue / auth.users) │
│   supabase-js)   │   2. access_token (JWT) + refresh_tok  └────────────────────────┘
└──────────────────┘
         │
         │ 3. API Request + Header:
         │    Authorization: Bearer <access_token>
         ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                         FastAPI Backend Middleware / Dependency          │
│                                                                         │
│  4. Validate JWT signature (JWKS ES256/RS256 or SUPABASE_JWT_SECRET)    │
│     Verify: iss == <SUPABASE_URL>/auth/v1, aud == "authenticated", exp  │
│  5. Extract sub (UUID = auth.uid())                                     │
│  6. Query public.users WHERE id = :sub AND is_active = TRUE             │
│  7. Inject VerifiedUser(id, role, hospital_id) into request + DB RLS    │
└─────────────────────────────────────────────────────────────────────────┘
         │
         │ 8. Transaction + RBAC + RLS-scoped query
         ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                       Supabase PostgreSQL + RLS                          │
└─────────────────────────────────────────────────────────────────────────┘
```

### Step-by-Step Sequence

1. **Login**: Frontend calls `supabase.auth.signInWithPassword({ email, password })` (or magic link/SSO if enabled later).
2. **Session Management**: `@supabase/supabase-js` stores the session and refreshes expired access tokens automatically before expiry using Supabase Auth's refresh endpoint.
3. **API Requests**: Frontend Axios interceptor fetches the active access token via `supabase.auth.getSession()` and attaches `Authorization: Bearer <access_token>` on all FastAPI requests.
4. **Profile Hydration**: Frontend calls `GET /api/v1/auth/me` after login to obtain the **authoritative** `role`, `hospital_id`, `hospital_name`, and computed `permissions` from FastAPI/PostgreSQL.
5. **Logout**: Frontend calls `supabase.auth.signOut()` to revoke the Supabase session locally and server-side, then clears React Query/app state.

---

## 4. FastAPI JWT Verification Specification

FastAPI implements a single centralized security dependency module (`backend/app/core/security.py` + `backend/app/api/deps.py`):

### Required Verification Checks

Every request to a protected endpoint MUST verify:
1. **Presence & Format**: `Authorization: Bearer <token>` header exists and contains a valid 3-part JWT.
2. **Algorithm & Cryptographic Signature**:
   - **Asymmetric (JWKS — preferred for Supabase projects using ES256/RS256)**: Verify signature against cached public keys fetched from `<SUPABASE_URL>/auth/v1/.well-known/jwks.json` (with automatic cache refresh on unknown `kid`).
   - **Symmetric Legacy / Local HS256**: Verify signature with `SUPABASE_JWT_SECRET` using explicit `algorithms=["HS256"]` allowlist.
   - **Never allow `alg: none`** or untrusted unverified decode paths in non-test environments.
3. **Standard Claims**:
   - `exp`: Token is not expired (small clock skew leeway `<= 30s` max).
   - `iss`: Matches `<SUPABASE_URL>/auth/v1`.
   - `aud`: Contains `"authenticated"`.
   - `sub`: Valid UUID string representing `auth.users.id`.
4. **Authoritative User Lookup (`public.users`)**:
   - Look up `public.users` by `id = UUID(sub)`.
   - Reject with `401 Unauthorized` if no profile row exists or `is_active == False`.
   - Attach authoritative `role`, `hospital_id`, and permissions derived strictly from `public.users` (never from `token.user_metadata` or `token.app_metadata` alone).

---

## 5. Role-Based Access Control (RBAC) Matrix

| Role | Scope | Capabilities |
|------|-------|--------------|
| `SUPER_ADMIN` | Global Network | Full system control, user creation/role assignment (`NETWORK_ADMIN` / `SUPER_ADMIN`), audit review, hospital & catalog management |
| `NETWORK_ADMIN` | Global Network | Manage hospitals, catalogs, network-wide inventory visibility, approve/reject transfers, review procurement, run simulations |
| `HOSPITAL_MANAGER` | Assigned `hospital_id` | Full inventory, consumption, forecasting, expiry, transfer proposal creation, and procurement planning for their hospital |
| `PHARMACY_STAFF` | Assigned `hospital_id` | Record daily consumption, manage batch stock adjustments, dispatch outgoing approved transfers, receive incoming transfers |
| `VIEWER` | Read-Only (`hospital_id` scoped if set; network read-only if `hospital_id IS NULL` — see Decision Log) | Read dashboards, reports, alerts, and inventory status without mutation rights |

### Authorization Enforcement Rules

1. **FastAPI Dependency Guards**:
   - `get_current_user`: Verifies Supabase JWT and loads active `public.users` row.
   - `require_permissions(...)`: Checks role permission matrix before calling services.
   - `require_hospital_access(hospital_id)`: Confirms `user.is_network_admin` OR `user.hospital_id == hospital_id`.
2. **PostgreSQL RLS Backstop**:
   - Even if a developer forgets a `WHERE hospital_id = ...` clause in a query, PostgreSQL RLS enforces the same hospital boundary inside the database transaction (see `docs/RLS_POLICIES.md`).

---

## 6. Deprecated Custom Auth Endpoints

With Supabase Auth adopted as the identity provider:
- **Removed from FastAPI**: Local password verification (`bcrypt`), custom JWT minting (`create_access_token` / `create_refresh_token`), custom `POST /api/v1/auth/login`, `POST /api/v1/auth/refresh`, and custom `httpOnly` cookie refresh rotation.
- **Retained / Updated in FastAPI**:
  - `GET /api/v1/auth/me` — Returns verified current user profile (`id`, `email`, `full_name`, `role`, `hospital_id`, `permissions`).
  - `GET /api/v1/users`, `POST /api/v1/users`, `PATCH /api/v1/users/{id}`, `DELETE /api/v1/users/{id}` — Admin-only endpoints backed by Supabase Admin API + `public.users`.
