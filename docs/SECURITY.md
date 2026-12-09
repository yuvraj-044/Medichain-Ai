# MediChain AI — Security Architecture & Operational Controls

## 1. Security Defense-in-Depth Layers

MediChain AI protects healthcare supply-chain data through five integrated security layers:

1. **Supabase Auth Identity Layer**: Manages user credentials, password hashing, email verification, and signed JWT access tokens (`auth.users`).
2. **FastAPI Token Verification & RBAC Layer**: Verifies Supabase JWT cryptographic signatures (`JWKS` / `SUPABASE_JWT_SECRET`), `exp`, `iss`, and `aud="authenticated"`, then fetches authoritative `role`, `hospital_id`, and `is_active` from PostgreSQL `public.users`.
3. **PostgreSQL Row Level Security (RLS) Layer**: Enforces hospital-level data isolation inside the database engine (`docs/RLS_POLICIES.md`).
4. **Transactional Concurrency & Data Integrity Layer**: Prevents double allocation and race conditions via PostgreSQL transactions + `SELECT ... FOR UPDATE`.
5. **Transport, Storage, & Audit Layer**: TLS encryption, private Supabase Storage buckets with signed URLs, strict CORS/CSP headers, and immutable `audit_logs`.

---

## 2. Critical Architectural Security Rules

- **Never expose `SUPABASE_SERVICE_ROLE_KEY`** in frontend code, `VITE_*` env vars, client bundles, or public logs.
- **Never trust frontend role claims**: Ignore client headers, payloads, or Supabase `user_metadata` for authorization; authorize exclusively from PostgreSQL `public.users` + PostgreSQL RLS.
- **Never hardcode credentials**: All keys and connection strings live in environment variables or cloud secret managers (`docs/SUPABASE.md`).
- **Disable unauthenticated public signups** in production Supabase Auth settings; hospital accounts are provisioned by administrators (`SUPER_ADMIN` / `NETWORK_ADMIN`).
- **Protect LLM/AI surfaces**: LLMs (if configured via `assistant_service.py`) operate read-only over deterministic PostgreSQL outputs and MUST NOT invent inventory values or directly mutate stock.
- **Protect real stock during simulations**: Crisis scenarios write exclusively to `simulations` and `sim_inventory`.

---

## 3. Authentication & JWT Verification Controls

### 3.1 Token Validation Requirements
Every protected FastAPI route MUST reject requests when:
- `Authorization: Bearer <token>` is missing or malformed
- Signature fails verification against `<SUPABASE_URL>/auth/v1/.well-known/jwks.json` or `SUPABASE_JWT_SECRET`
- `alg` header is `none` or outside the expected allowlist (`ES256`, `RS256`, or `HS256`)
- `exp` is expired or `iss` != `<SUPABASE_URL>/auth/v1` or `aud` != `"authenticated"`
- Corresponding row in `public.users` does not exist or `is_active = FALSE`

### 3.2 User Provisioning & Role Assignment
- Only `SUPER_ADMIN` can assign `SUPER_ADMIN` or `NETWORK_ADMIN` roles.
- `NETWORK_ADMIN` can provision `HOSPITAL_MANAGER`, `PHARMACY_STAFF`, and `VIEWER` accounts.
- Any `role` or `hospital_id` change in `public.users` writes an immutable `audit_logs` record.

---

## 4. Authorization & RBAC Permissions Matrix

| Permission | `SUPER_ADMIN` | `NETWORK_ADMIN` | `HOSPITAL_MANAGER` | `PHARMACY_STAFF` | `VIEWER` |
|------------|:-------------:|:---------------:|:------------------:|:----------------:|:--------:|
| `hospitals:read` | All | All | Active Network | Active Network | Active Network / Scoped* |
| `hospitals:write` | Yes | Yes | No | No | No |
| `users:manage` | All | Hospital staff | No | No | No |
| `inventory:read` | All | All | Own Hospital | Own Hospital | Scoped* |
| `inventory:write` | All | All | Own Hospital | Own Hospital (batches/adjust) | No |
| `consumption:record` | All | All | Own Hospital | Own Hospital | No |
| `transfers:propose` | All | All | Own Hospital | Own Hospital (draft/propose) | No |
| `transfers:approve` | Yes | Yes | No | No | No |
| `transfers:dispatch` | All | All | Donor Hospital | Donor Hospital | No |
| `transfers:receive` | All | All | Recipient Hospital | Recipient Hospital | No |
| `procurement:write` | All | All | Own Hospital | Draft Only | No |
| `simulations:run` | Yes | Yes | Yes | Own Scope | No |
| `audit_logs:read` | All | All | Own Hospital | Own Actions | No |

*\*`VIEWER` scoping (`hospital_id` vs unassigned network read-only) is documented in `docs/RLS_POLICIES.md`.*

---

## 5. Database & Row Level Security Controls

- All tables in `public` MUST have `ENABLE ROW LEVEL SECURITY` configured via Alembic migrations.
- `anon` role has zero read/write policies on domain tables.
- FastAPI request sessions apply `SET LOCAL ROLE authenticated` and transaction-scoped `request.jwt.claims` (`sub` = verified user UUID) so RLS enforces tenant isolation at the SQL layer.
- `stock_movements` and `audit_logs` have no `UPDATE` or `DELETE` policies for `authenticated` users.

---

## 6. Storage, Input Validation & Network Hardening

### 6.1 Supabase Storage Security
- Buckets (`csv-imports`, `report-exports`) MUST be **private**.
- Enforce allowed MIME types (`text/csv`, `application/pdf`, `application/json`) and max file sizes (`<= 10 MB` CSV imports).
- Validate CSV headers, sanitize formula-injection prefixes (`=`, `+`, `-`, `@` in exported CSV cells), and restrict signed download URLs to `<= 15 minutes` TTL.

### 6.2 API Input & Transport Security
- **Pydantic v2 Strict Schemas**: Validate UUIDs, positive quantities, non-negative costs, valid ISO dates, and finite geospatial coordinates.
- **CORS**: Explicit origin allowlist from `CORS_ORIGINS` env var; never wildcard `*` with credentials enabled.
- **Rate Limiting**: Enforce per-IP and per-user rate limits on auth-adjacent, export, and simulation run endpoints.
- **Security Headers / CSP**:
  - `Strict-Transport-Security: max-age=31536000; includeSubDomains`
  - `X-Content-Type-Options: nosniff`
  - `X-Frame-Options: DENY`
  - `Content-Security-Policy`: Restrict `connect-src` strictly to `'self'`, configured API origin, `<SUPABASE_URL>`, and `wss://<SUPABASE_PROJECT_REF>.supabase.co` (for Supabase Realtime).
- **Disable OpenAPI Swagger Docs** (`docs_url=None, redoc_url=None`) in production unless explicitly gated.

---

## 7. Audit Logging & Secret Management

### Mandatory Audited Events
- `user.provisioned`, `user.role_changed`, `user.deactivated`
- `inventory.batch_received`, `inventory.adjusted`, `inventory.expired_write_off`
- `transfer.proposed`, `transfer.approved`, `transfer.rejected`, `transfer.dispatched`, `transfer.received`, `transfer.cancelled`
- `procurement.created`, `procurement.approved`
- `import.started`, `import.completed`, `export.generated`

### Secrets Checklist
- Store `SUPABASE_SERVICE_ROLE_KEY`, `SUPABASE_JWT_SECRET`, `DATABASE_URL`, and `DIRECT_DATABASE_URL` in secret managers (never in git or frontend env vars).
- Rotate database passwords and JWT/service keys immediately upon suspected exposure.
