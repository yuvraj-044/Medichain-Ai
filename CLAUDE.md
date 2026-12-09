# CLAUDE.md

## Role
Act as the lead full-stack engineer and AI systems architect for **MediChain AI** (Multi-Hospital Medicine Demand & Supply Chain Intelligence Network).

## Project Overview
MediChain AI connects hospitals across a network to:
- Track batch-level medicine inventory (`quantity_on_hand`, `quantity_reserved`, expiry dates, storage types)
- Analyze historical consumption and predict future medicine demand using Pandas, NumPy, and Scikit-learn
- Identify stockout and expiration risks early
- Recommend safe inter-hospital transfers (FEFO + protected donor stock)
- Recommend procurement replenishment (Reorder Point & EOQ)
- Run isolated emergency simulations without mutating real inventory
- Visualize network supply status and transfer flows interactively

## Technology Stack (Locked)
- **Frontend**: React 18, Vite, Tailwind CSS, `@supabase/supabase-js`, Axios, Leaflet, Recharts
- **Backend**: Python 3.11+, FastAPI (authoritative owner of all business logic)
- **Primary Database**: **Supabase PostgreSQL** (`public.*` domain schema + Supabase `auth.users`)
- **ORM & Data Access**: SQLAlchemy 2.0 (`asyncpg`) + `backend/app/repositories/` data-access layer
- **Migrations**: **Alembic** (single authoritative schema & RLS migration workflow)
- **Authentication**: **Supabase Auth** (JWT verification in FastAPI; authoritative roles in `public.users`)
- **Database Security**: **PostgreSQL Row Level Security (RLS)** for hospital-level data isolation
- **Storage**: **Supabase Storage** (private buckets for CSV imports and report exports where required)
- **Realtime**: **Supabase Realtime** (selective Postgres Changes for `alerts` and `transfers` only)
- **AI / ML**: Pandas, NumPy, Scikit-learn (deterministic, explainable algorithms; LLMs never invent stock)

## Repository Structure
```
MediChain-AI/
├── CLAUDE.md
├── README.md
├── docs/
│   ├── IDEA.md
│   ├── PROJECT_SCOPE.md
│   ├── FEATURES.md
│   ├── FRONTEND.md
│   ├── BACKEND.md
│   ├── DATABASE.md
│   ├── SUPABASE.md
│   ├── AUTHENTICATION.md
│   ├── RLS_POLICIES.md
│   ├── AI_ENGINE.md
│   ├── API_CONTRACT.md
│   ├── SIMULATION.md
│   ├── UI_DESIGN.md
│   ├── TESTING.md
│   ├── SECURITY.md
│   ├── DEPLOYMENT.md
│   ├── DEVELOPMENT_PLAN.md
│   ├── PROGRESS.md
│   └── DECISIONS.md
├── frontend/
│   ├── src/
│   └── .env.example
├── backend/
│   ├── app/
│   │   ├── api/
│   │   ├── core/
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── services/
│   │   ├── repositories/
│   │   ├── ai/
│   │   └── main.py
│   ├── alembic/
│   ├── tests/
│   ├── alembic.ini
│   └── .env.example
├── supabase/
│   ├── migrations/
│   ├── seed.sql
│   └── config.toml
├── data/
│   └── sample/
└── tests/
```

## Core Architecture Rules (Mandatory)
1. **Supabase PostgreSQL is the primary database** across local development (Supabase CLI / Docker Postgres), staging, and production. Do not introduce SQLite fallbacks for runtime or integration verification.
2. **FastAPI owns all business logic**: domain validation, FEFO allocation, transfer workflow transitions, procurement calculations, CSV parsing, AI/ML analytics, and audit logging run exclusively in FastAPI services.
3. **Use SQLAlchemy + Repositories**: `backend/app/models/` defines ORM models; `backend/app/repositories/` encapsulates queries, transaction boundaries, and locks; `backend/app/services/` executes business rules; `backend/app/api/` handles HTTP routing/serialization only.
4. **Alembic is the single authoritative migration workflow**: All tables, constraints, indexes, SQL security helper functions, and PostgreSQL RLS policies are authored in `backend/alembic/versions/` and executed over `DIRECT_DATABASE_URL`. Keep `supabase/migrations/` synchronized ONLY via exported Alembic snapshots if required by Supabase CLI workflows—never maintain competing manual migration histories.
5. **Supabase Auth owns identity**: Users authenticate via Supabase Auth (`auth.users`). `public.users` references `auth.users(id)` and stores authoritative application `role`, `hospital_id`, and `is_active` (no `password_hash` in `public.users`).
6. **Verify Supabase access tokens in FastAPI**: Every protected endpoint MUST validate the Bearer JWT signature (via Supabase JWKS or `SUPABASE_JWT_SECRET`), `exp`, `iss`, and `aud="authenticated"`, then resolve the active user record from `public.users`.
7. **Never expose `SUPABASE_SERVICE_ROLE_KEY` in frontend code** or any `VITE_*` environment variable.
8. **Enforce PostgreSQL Row Level Security (RLS)** on all `public` tables for hospital-level data isolation (`HOSPITAL_MANAGER` and `PHARMACY_STAFF` isolated to their `hospital_id`; `NETWORK_ADMIN` and `SUPER_ADMIN` network-scoped; `VIEWER` read-only).
9. **Never trust frontend role information**: Never authorize based on client-sent headers, payloads, or Supabase `user_metadata`.
10. **Use PostgreSQL transactions** (`BEGIN ... COMMIT` / `async with db.begin():`) for all inventory mutations, consumption deductions, reservations, transfer dispatch/receipt, and CSV imports.
11. **Use row-level locking (`SELECT ... FOR UPDATE`)** on `inventory_batches` (ordered consistently by `expiry_date ASC, id ASC`) during stock deduction, reservation, dispatch, and receipt to prevent double allocation and deadlocks.
12. **Simulations never mutate real inventory**: Scenarios operate exclusively on `simulations` and `sim_inventory` copy-on-write records.
13. **LLMs never invent inventory values or directly modify stock**: All stock figures, forecasts, risk scores, transfer quantities, and EOQ/ROP recommendations come strictly from PostgreSQL + deterministic Pandas/NumPy/Scikit-learn pipelines.
14. **Store all credentials in environment variables**: Never hardcode or commit real Supabase URLs, keys, JWT secrets, or DB passwords.

## Core Modules (MVP)
1. Hospital & Medicine Master Catalog
2. Batch Inventory Management
3. Historical Consumption Tracking & CSV Import (Supabase Storage + FastAPI)
4. Demand Forecasting Engine (Pandas / NumPy / Scikit-learn)
5. Stockout Risk Predictor
6. Expiry Intelligence & FEFO Risk Engine
7. Smart Resource Redistribution Engine (with `SELECT FOR UPDATE` + Manual Approval)
8. Intelligent Procurement Planner (ROP / EOQ)
9. Emergency Scenario Simulator (Isolated Copy-on-Write)
10. Interactive Network Map
11. Analytics & Reporting (with private Supabase Storage exports)
12. Alerts & Selective Supabase Realtime (`alerts`, `transfers`)
13. Supabase Auth + PostgreSQL RLS + Admin User Management

## Critical Domain Business Rules
- Never transfer expired medicine (`expiry_date <= CURRENT_DATE` or `< min_transfer_shelf_life`).
- Never transfer reserved stock (`available = quantity_on_hand - quantity_reserved`).
- Never transfer below donor hospital protected stock (lead-time demand + safety stock).
- Require manual `NETWORK_ADMIN` / `SUPER_ADMIN` approval before transfer execution (except explicitly flagged isolated simulations).
- Deduct stock via FEFO (First-Expired, First-Out) within locked transactions.

## Documentation Map (Read Before Implementing)
1. `docs/SUPABASE.md` — Supabase integration, pooling vs direct DB, Storage, Realtime
2. `docs/DATABASE.md` — Tables, constraints, indexes, transactions, Alembic workflow
3. `docs/AUTHENTICATION.md` — Supabase Auth, JWT verification, `public.users` mapping
4. `docs/RLS_POLICIES.md` — Helper functions, table RLS matrix, storage RLS
5. `docs/BACKEND.md` & `docs/FRONTEND.md` — Layered architecture & Supabase client setup
6. `docs/API_CONTRACT.md` & `docs/SECURITY.md` — Endpoints & defense-in-depth rules
7. `docs/AI_ENGINE.md` & `docs/SIMULATION.md` — Deterministic ML/AI & isolated simulator
8. `docs/TESTING.md`, `docs/DEPLOYMENT.md`, `docs/DEVELOPMENT_PLAN.md`, `docs/PROGRESS.md`

## Definition of Done
- Database schema and RLS policies apply cleanly via `alembic upgrade head` against Supabase PostgreSQL.
- FastAPI verifies Supabase JWTs and enforces RBAC + PostgreSQL RLS isolation.
- Concurrency tests confirm `SELECT ... FOR UPDATE` prevents double allocation across concurrent requests.
- Simulations leave `inventory_batches` untouched.
- Unit, integration (including RLS tests), and E2E tests pass cleanly.
