# MediChain AI — Backend Architecture (FastAPI + Supabase PostgreSQL)

## 1. Overview

The FastAPI backend is the authoritative application server for MediChain AI. It owns all business logic, domain validations, deterministic forecasting/optimization algorithms (Pandas, NumPy, Scikit-learn), transactional stock mutations (`SELECT ... FOR UPDATE`), audit logging, and Supabase Storage orchestration.

---

## 2. Backend Folder Structure

```
backend/
├── app/
│   ├── __init__.py
│   ├── main.py                      # FastAPI app factory, lifespan, CORS, exception handlers
│   ├── api/
│   │   ├── deps.py                  # Auth verification, DB RLS context session, RBAC guards
│   │   └── v1/
│   │       ├── router.py            # /api/v1 router aggregation
│   │       └── endpoints/
│   │           ├── health.py
│   │           ├── auth.py          # GET /auth/me (verified profile/role/permissions)
│   │           ├── users.py         # Admin user management (Supabase Admin API + public.users)
│   │           ├── hospitals.py
│   │           ├── medicines.py
│   │           ├── inventory.py
│   │           ├── consumption.py
│   │           ├── forecasting.py
│   │           ├── expiry.py
│   │           ├── transfers.py
│   │           ├── redistribution.py
│   │           ├── procurement.py
│   │           ├── simulator.py
│   │           ├── network_map.py
│   │           ├── analytics.py
│   │           ├── imports_exports.py
│   │           ├── alerts.py
│   │           └── ai_assistant.py
│   ├── core/
│   │   ├── config.py                # Pydantic Settings (env-only secrets, Supabase config)
│   │   ├── database.py              # Async SQLAlchemy engine, Supavisor args, RLS session helper
│   │   ├── security.py              # Supabase JWT verification (JWKS / JWT secret) & RBAC matrix
│   │   ├── supabase_client.py       # Server-only Supabase Admin & Storage client wrapper
│   │   ├── exceptions.py            # Custom domain exceptions & error codes
│   │   └── logging.py               # Structured JSON logging + audit helpers
│   ├── models/                      # SQLAlchemy 2.0 ORM models mapped to public.* tables
│   ├── schemas/                     # Pydantic v2 request/response envelopes
│   ├── repositories/                # Data-access layer, explicit locks, batch queries
│   │   ├── base.py
│   │   ├── user_repo.py
│   │   ├── hospital_repo.py
│   │   ├── medicine_repo.py
│   │   ├── inventory_repo.py        # FEFO + SELECT FOR UPDATE locking
│   │   ├── consumption_repo.py
│   │   ├── transfer_repo.py
│   │   ├── procurement_repo.py
│   │   ├── simulation_repo.py
│   │   └── alert_repo.py
│   ├── services/                    # Pure business logic & transaction orchestration
│   │   ├── user_service.py
│   │   ├── inventory_service.py
│   │   ├── consumption_service.py
│   │   ├── forecasting_service.py
│   │   ├── expiry_service.py
│   │   ├── transfer_service.py
│   │   ├── procurement_service.py
│   │   ├── simulation_service.py
│   │   ├── analytics_service.py
│   │   ├── storage_service.py       # Private bucket CSV & export signed URLs
│   │   └── assistant_service.py     # Guardrailed LLM query/explanation layer (read-only)
│   └── ai/                          # Deterministic Pandas, NumPy, Scikit-learn engine
│       ├── forecaster.py            # SMA, WMA, Holt-Winters, Scikit-learn ensemble
│       ├── stockout_predictor.py    # Days of supply & risk scoring
│       ├── expiry_analyzer.py       # FEFO & expiry waste risk scoring
│       ├── redistribution_optimizer.py
│       ├── procurement_planner.py   # Reorder point (ROP) & EOQ
│       └── explainer.py             # Deterministic rationale generator
├── alembic/                         # Authoritative Alembic migrations (tables + RLS SQL)
│   ├── env.py
│   └── versions/
├── tests/                           # Unit & PostgreSQL/RLS integration suites
├── alembic.ini
├── requirements.txt
└── .env.example
```

---

## 3. Clean Layer Separation

| Layer | Directory | Allowed Responsibilities | Forbidden |
|-------|-----------|--------------------------|-----------|
| **API / Transport** | `app/api/` | Parse requests, verify JWT, check RBAC dependency, call service, serialize envelope | Direct SQLAlchemy queries, raw stock math, trusting client roles |
| **Service** | `app/services/` | Domain rules, state machines, transaction boundaries, calling `ai/` and `repositories/` | Raw HTTP responses, direct JWT parsing |
| **Repository** | `app/repositories/` | SQLAlchemy queries, joins, batch loading (avoiding N+1), `SELECT ... FOR UPDATE` | HTTP exceptions, UI formatting, business decisions |
| **AI / ML Engine** | `app/ai/` | Pure Pandas, NumPy, and Scikit-learn computations on provided DataFrames/DTOs | Database mutations, inventing unverified stock data |
| **Core** | `app/core/` | Config, DB session/RLS setup, Supabase JWT verifier, Supabase server client | Domain workflows |

---

## 4. Database Session & RLS Enforcement Pattern

### 4.1 SQLAlchemy Async Engine (`app/core/database.py`)
- Connects strictly to Supabase PostgreSQL via `DATABASE_URL` (`postgresql+asyncpg://`).
- Passes SSL requirements and pool settings (`pool_size=10`, `max_overflow=20`, `pool_pre_ping=True`).
- If `DATABASE_URL` uses Supavisor transaction pooling (port `6543`), sets `connect_args={"statement_cache_size": 0, "prepared_statement_cache_size": 0}`.
- Alembic (`alembic/env.py`) uses `DIRECT_DATABASE_URL` (`:5432`) so schema and RLS DDL run directly without pooler limits.

### 4.2 Transaction-Scoped RLS Context (`get_rls_db`)
For authenticated user requests:
1. Verify Supabase JWT access token (`get_current_user`).
2. Begin a PostgreSQL transaction on the SQLAlchemy `AsyncSession`.
3. Execute transaction-local claims before running repository queries:
   ```sql
   SET LOCAL ROLE authenticated;
   SELECT set_config(
     'request.jwt.claims',
     json_build_object('sub', :user_id::text, 'role', 'authenticated')::text,
     true
   );
   ```
4. All subsequent queries in that transaction are automatically filtered/guarded by PostgreSQL RLS (`docs/RLS_POLICIES.md`), providing defense-in-depth alongside FastAPI service guards.

---

## 5. Authentication & Authorization (`app/core/security.py`, `app/api/deps.py`)

- **Supabase JWT Verification**:
  - Supports asymmetric Supabase JWKS (`<SUPABASE_URL>/auth/v1/.well-known/jwks.json`) and/or `SUPABASE_JWT_SECRET` depending on project configuration.
  - Validates `exp`, `iss` (`<SUPABASE_URL>/auth/v1`), `aud="authenticated"`, and `sub` UUID.
- **Authoritative Role Lookup**:
  - `get_current_user` queries `public.users WHERE id = :sub AND is_active = TRUE`.
  - Attaches `role` (`SUPER_ADMIN`, `NETWORK_ADMIN`, `HOSPITAL_MANAGER`, `PHARMACY_STAFF`, `VIEWER`) and `hospital_id` from PostgreSQL.
  - Never trusts frontend headers or JWT `user_metadata`.
- **Admin User Provisioning**:
  - `app/core/supabase_client.py` initializes the server-side Supabase client with `SUPABASE_SERVICE_ROLE_KEY` exclusively for admin user creation/invitation/deactivation and Storage signed URL generation.

---

## 6. Concurrency, Transactions & Simulation Safety

1. **Row-Level Locking (`SELECT ... FOR UPDATE`)**:
   - `InventoryRepository.lock_active_batches_fefo(hospital_id, medicine_id)` issues `.order_by(InventoryBatch.expiry_date.asc(), InventoryBatch.id.asc()).with_for_update()`.
   - Applied uniformly across: daily consumption deduction, stock reservation, transfer dispatch, and transfer receipt.
2. **Auditability**:
   - Every stock balance change inserts an immutable `stock_movements` record and an `audit_logs` entry inside the same database transaction.
3. **Simulation Isolation**:
   - `SimulationService` reads production snapshots into `simulations` and `sim_inventory` tables and executes multi-day crisis modeling purely on `sim_inventory` / memory structures. No code path in `simulation_service.py` ever writes to `inventory_batches` or `stock_movements`.
4. **LLM / AI Assistant Guardrails**:
   - `assistant_service.py` (optional NL interface) may only call read-only deterministic query services (inventory summaries, forecast outputs, transfer validation checks). LLMs MUST NOT invent inventory values or directly mutate stock.

---

## 7. Environment Configuration (`backend/.env.example`)

```env
APP_ENV=development
DEBUG=false
API_V1_PREFIX=/api/v1
CORS_ORIGINS=["http://localhost:5173"]

# Supabase Auth & Server API
SUPABASE_URL=<SUPABASE_URL>
SUPABASE_PROJECT_REF=<SUPABASE_PROJECT_REF>
SUPABASE_ANON_KEY=<SUPABASE_ANON_KEY>
SUPABASE_SERVICE_ROLE_KEY=<SUPABASE_SERVICE_ROLE_KEY>
SUPABASE_JWT_SECRET=<SUPABASE_JWT_SECRET>
SUPABASE_JWKS_URL=<SUPABASE_URL>/auth/v1/.well-known/jwks.json

# Supabase PostgreSQL
DATABASE_URL=postgresql+asyncpg://<DB_USER>:<DB_PASSWORD>@<DB_HOST>:<DB_PORT>/<DB_NAME>?ssl=require
DIRECT_DATABASE_URL=postgresql+asyncpg://<DB_USER>:<DB_PASSWORD>@<DIRECT_DB_HOST>:5432/<DB_NAME>?ssl=require

# Supabase Storage Buckets
SUPABASE_STORAGE_IMPORTS_BUCKET=csv-imports
SUPABASE_STORAGE_EXPORTS_BUCKET=report-exports

# Optional AI / Observability
OPENAI_API_KEY=
SENTRY_DSN=
```
