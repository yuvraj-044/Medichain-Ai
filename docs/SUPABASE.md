# MediChain AI — Supabase Architecture & Integration Guide

## 1. Overview

MediChain AI uses **Supabase** as its managed PostgreSQL platform, identity provider, file storage layer, and selective real-time event transport, while **FastAPI** remains the authoritative backend owning all business logic, domain workflows, concurrency controls, and deterministic AI/ML computations.

### Component Responsibilities

| Capability | Provider / Owner | Responsibility |
|-----------|------------------|----------------|
| Primary Relational Database | **Supabase PostgreSQL** | Single source of truth for all operational, audit, and simulation tables (`public.*`) and auth identities (`auth.users`) |
| Business Logic & Orchestration | **FastAPI (Python)** | Domain validation, FEFO allocation, transfer workflows, CSV parsing, AI/ML analytics, audit logging, and authorization enforcement |
| ORM & Data Access | **SQLAlchemy 2.0 + Repositories** | Async SQLAlchemy (`asyncpg`) models in `backend/app/models/` and repository queries/locking in `backend/app/repositories/` |
| Schema Migrations | **Alembic (Single Authority)** | All schema DDL, constraints, indexes, SQL helper functions, and RLS policies |
| Identity & Session Management | **Supabase Auth** | User sign-in, session issuance, password reset, MFA (optional), and JWT signing (`auth.users`) |
| Authorization Defense-in-Depth | **FastAPI RBAC + PostgreSQL RLS** | FastAPI verifies JWT + `public.users` role/hospital; PostgreSQL RLS enforces hospital-level row isolation |
| File Storage | **Supabase Storage** | Private buckets for CSV import batches, exported reports, and archival/simulation artifacts |
| Selective Real-Time Updates | **Supabase Realtime** | Postgres Changes broadcast on `alerts` and `transfers` tables only where useful |

---

## 2. Project Directory Layout for Supabase

```
MediChain-AI/
├── backend/
│   ├── alembic/                 # AUTHORITATIVE schema + RLS migrations
│   ├── alembic.ini
│   └── app/
│       ├── core/                # Supabase JWT verification, settings, DB engines
│       ├── repositories/        # SQLAlchemy queries, SELECT FOR UPDATE locking, RLS context
│       └── ...
├── supabase/
│   ├── config.toml              # Local Supabase CLI project configuration
│   ├── migrations/              # Synchronized mirror ONLY if CLI preview/branching requires it
│   └── seed.sql                 # Local bootstrap helpers / reference seed data
├── frontend/
│   ├── src/
│   └── .env.example
└── docs/
    ├── SUPABASE.md              # This document
    ├── AUTHENTICATION.md        # Supabase Auth + FastAPI JWT verification flow
    └── RLS_POLICIES.md          # PostgreSQL Row Level Security policy specifications
```

---

## 3. Database Connection Strategy

Supabase provides multiple PostgreSQL endpoints via **Supavisor** (connection pooler) and direct PostgreSQL connectivity. FastAPI and Alembic intentionally use different connection profiles:

### 3.1 Connection Profiles

| Workload | Connection Type | Port | Purpose & Notes |
|----------|----------------|------|-----------------|
| **FastAPI Runtime (API Requests)** | Supavisor Session Mode (`5432`) or Transaction Mode (`6543`) | `5432` or `6543` | High-concurrency async `asyncpg` pool. If using Transaction Mode (`6543`), disable prepared statement caching (`statement_cache_size=0` in `connect_args`). If using transaction-scoped `SET LOCAL` RLS claims per request, ensure connection pooler compatibility (Session Mode or transaction-scoped claims within explicit `BEGIN...COMMIT`). |
| **Alembic Migrations & DDL** | Direct PostgreSQL Connection | `5432` | Uses `DIRECT_DATABASE_URL`. Bypasses transaction pooling so DDL, advisory locks (`alembic_version`), triggers, and `ALTER TABLE ... ENABLE ROW LEVEL SECURITY` succeed cleanly. |
| **Local Development (`supabase start`)** | Local Supabase PostgreSQL container | `54322` | Same PostgreSQL + Auth + Storage + Realtime engine as production; zero SQLite divergence. |

### 3.2 Environment Variable Placeholders

> **Security Rule**: Never hardcode or commit real Supabase URLs, project refs, keys, or database passwords. Store all secrets in `.env` files (excluded from git) or cloud secret managers.

**Backend (`backend/.env.example`)**:
```env
# Supabase Project Identifiers
SUPABASE_URL=<SUPABASE_URL>
SUPABASE_PROJECT_REF=<SUPABASE_PROJECT_REF>
SUPABASE_ANON_KEY=<SUPABASE_ANON_KEY>
SUPABASE_SERVICE_ROLE_KEY=<SUPABASE_SERVICE_ROLE_KEY>
SUPABASE_JWT_SECRET=<SUPABASE_JWT_SECRET>
SUPABASE_JWKS_URL=<SUPABASE_URL>/auth/v1/.well-known/jwks.json

# PostgreSQL Connections (Supabase)
DATABASE_URL=postgresql+asyncpg://<DB_USER>:<DB_PASSWORD>@<DB_HOST>:<DB_PORT>/<DB_NAME>?ssl=require
DIRECT_DATABASE_URL=postgresql+asyncpg://<DB_USER>:<DB_PASSWORD>@<DIRECT_DB_HOST>:5432/<DB_NAME>?ssl=require

# Storage Buckets
SUPABASE_STORAGE_IMPORTS_BUCKET=csv-imports
SUPABASE_STORAGE_EXPORTS_BUCKET=report-exports
```

**Frontend (`frontend/.env.example`)**:
```env
VITE_API_BASE_URL=/api/v1
VITE_SUPABASE_URL=<SUPABASE_URL>
VITE_SUPABASE_ANON_KEY=<SUPABASE_ANON_KEY>
```

> **CRITICAL**: `SUPABASE_SERVICE_ROLE_KEY`, `SUPABASE_JWT_SECRET`, `DATABASE_URL`, and `DIRECT_DATABASE_URL` MUST NEVER appear in `frontend/` or any `VITE_*` variable.

### 3.3 SQLAlchemy Engine Rules

- Async driver: `postgresql+asyncpg://`
- Always require SSL/TLS in staging and production (`ssl=require` / TLS context).
- Configure bounded SQLAlchemy connection pooling (`pool_size`, `max_overflow`, `pool_pre_ping=True`, `pool_recycle=1800`) sized within the Supabase plan's `max_connections` budget.
- If routing runtime traffic through Supavisor Transaction Mode (`:6543`), configure `connect_args={"statement_cache_size": 0, "prepared_statement_cache_size": 0}` so `asyncpg` does not fail on pooled prepared statements.

---

## 4. Schema Migration Strategy (Alembic as Single Authority)

MediChain AI follows **Architecture Rule 4**:

1. **Alembic (`backend/alembic/`) is the single authoritative schema migration workflow.**
   - Every table, foreign key (`REFERENCES auth.users(id)`), `CHECK` constraint, index, SQL helper function (`public.app_user_role()`, `public.app_user_hospital_id()`), and `CREATE POLICY` statement is versioned inside Alembic revisions.
2. **Preventing Competing Schema Histories**:
   - Do **not** author independent feature migrations in `supabase/migrations/` alongside Alembic.
   - `supabase/migrations/` remains empty by default when deploying schema exclusively via `alembic upgrade head`.
   - **Optional Synchronized Mirror**: If Supabase CLI branch previews or `supabase db reset` require SQL files in `supabase/migrations/`, generate them deterministically from Alembic using `alembic upgrade head --sql` (filtering or timestamping as a mirrored snapshot) via a single CI script—never hand-edited separately.
3. **Seed Data (`supabase/seed.sql` & `backend/scripts/seed_data.py`)**:
   - `supabase/seed.sql` provides lightweight SQL bootstrap data compatible with local `supabase db reset` (hospitals, medicines, suppliers, sample non-PII demo fixtures).
   - Auth-linked users (`auth.users` + `public.users`) are provisioned via the backend admin seed script using Supabase Admin API (`SUPABASE_SERVICE_ROLE_KEY`) so Auth identities and `public.users` records remain consistent.

---

## 5. Supabase Storage Integration

Supabase Storage is used only where durable binary/file object storage is needed:

| Bucket Name | Visibility | Allowed Content | Max Size | Path Convention | Access Pattern |
|-------------|-----------|-----------------|----------|-----------------|----------------|
| `csv-imports` | **Private** | `text/csv`, `application/vnd.ms-excel` | 10 MB | `{hospital_id}/{import_job_id}/{filename}.csv` | Uploaded via FastAPI (`POST /api/v1/imports/inventory`) or short-lived signed upload URL; FastAPI validates schema and records `import_jobs` |
| `report-exports` | **Private** | `text/csv`, `application/pdf`, `application/json` | 25 MB | `{hospital_id}/{export_id}/{filename}` | Generated by FastAPI analytics service; client downloads via short-lived signed URL (TTL <= 15 minutes) |

- All buckets MUST remain **private** (`public = false`).
- `storage.objects` is protected by RLS policies ensuring users can only access objects prefixed by their own `hospital_id` (or network admins across hospitals).
- FastAPI always validates CSV headers, row counts, medicine/hospital references, and positive quantities before mutating `inventory_batches` inside a PostgreSQL transaction.

---

## 6. Supabase Realtime Usage

Supabase Realtime is used **selectively** where push updates genuinely improve operational responsiveness, replacing stateful custom in-memory WebSocket registries in FastAPI:

### Enabled Realtime Channels (Postgres Changes)

1. **`alerts` table (`INSERT`, `UPDATE`)**:
   - Enables instant banner/bell notifications when FastAPI's alerting/forecasting services insert `CRITICAL` or `HIGH` stockout/expiry alerts.
   - Because `alerts` has PostgreSQL RLS enabled, Supabase Realtime automatically enforces RLS so hospital users only receive alerts for their own `hospital_id`.
2. **`transfers` table (`INSERT`, `UPDATE`)**:
   - Enables live status updates (`PENDING_APPROVAL` → `APPROVED` → `DISPATCHED` → `RECEIVED`) on the Redistribution dashboard and Network Map.
   - RLS ensures hospitals only receive change events where `from_hospital_id` or `to_hospital_id` matches their `hospital_id` (or all transfers for network admins).

### Explicitly Excluded from Realtime

- High-frequency tables (`consumption`, `stock_movements`, `inventory_batches`, `sim_inventory`) are **not** broadcast via Realtime to avoid noisy client chatter and bandwidth spikes; dashboards fetch aggregated/paginated views from FastAPI APIs.

---

## 7. Local Development vs. Cloud Supabase

| Mode | How to Run | Auth / Storage / Realtime | Schema & Data |
|------|-----------|---------------------------|---------------|
| **Local Supabase CLI (Recommended)** | `supabase start` (Docker-based full Supabase stack) | Local GoTrue Auth, Storage, Realtime containers | `alembic upgrade head` against local Postgres (`:54322`) + seed script |
| **Remote Dev Supabase Project** | Dedicated non-production Supabase project | Hosted Supabase Auth, Storage, Realtime | `alembic upgrade head` via `DIRECT_DATABASE_URL` |

> Legacy SQLite fallback (`sqlite+aiosqlite`) is retired under this architecture because SQLite cannot execute PostgreSQL `SELECT ... FOR UPDATE`, `CHECK` constraints parity, `uuid`/`jsonb` types, or PostgreSQL RLS policies.
