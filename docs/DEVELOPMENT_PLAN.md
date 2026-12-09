# MediChain AI — Ordered Development Plan (Supabase + PostgreSQL Architecture)

## Overview
This plan defines the exact ordered phases to migrate and build MediChain AI onto the **React + Vite + Tailwind / FastAPI / SQLAlchemy / Alembic / Supabase PostgreSQL + Auth + RLS + Storage + Realtime / Pandas-NumPy-Scikit-learn** architecture.

> **Governance Rule**: Documentation & architecture blueprint must be approved first. Do not begin application refactoring or migrations until user approval is granted.

---

## Phase 0: Architecture & Documentation Alignment (Current Stage)
- Finalize `CLAUDE.md` and all `docs/*.md` architecture specifications (`SUPABASE.md`, `DATABASE.md`, `AUTHENTICATION.md`, `RLS_POLICIES.md`, `BACKEND.md`, `FRONTEND.md`, `API_CONTRACT.md`, `SECURITY.md`, `TESTING.md`, `DEPLOYMENT.md`, `DEVELOPMENT_PLAN.md`, `PROGRESS.md`).
- Resolve missing product/environment decisions (Supabase project details, JWT verification mode, `VIEWER` tenant scope, `supabase/migrations/` mirror policy).
- Define `.env.example` templates with placeholder variables only.

## Phase 1: Supabase Infrastructure & Environment Setup
- Initialize `supabase/` directory (`config.toml`, `seed.sql`, `migrations/` policy).
- Provision Supabase project (or local `supabase start` CLI stack), configure Auth (disable open public signup in prod), create private Storage buckets (`csv-imports`, `report-exports`), and enable Realtime on `alerts` and `transfers` only.
- Configure `DATABASE_URL` (runtime pooled/session) and `DIRECT_DATABASE_URL` (direct `:5432` for Alembic).

## Phase 2: Database Schema, Alembic & PostgreSQL RLS Foundation
- Align `backend/app/models/` (`public.users` linked 1:1 to `auth.users(id)`, removing `password_hash`, plus all domain tables including `simulations`, `sim_inventory`, `import_jobs`, `audit_logs`).
- Remove legacy SQLite fallbacks in `backend/app/core/database.py` and configure `asyncpg` + Supavisor settings + transaction-scoped RLS context (`SET LOCAL ROLE authenticated` + `request.jwt.claims`).
- Author authoritative Alembic baseline/upgrade migrations creating all tables, constraints, indexes, SQL helper functions (`app_user_role()`, `app_user_hospital_id()`, `is_network_admin()`, `can_write_hospital()`), and PostgreSQL RLS policies (`docs/RLS_POLICIES.md`).
- Add `backend/app/repositories/` layer cleanly encapsulating SQLAlchemy queries and `SELECT ... FOR UPDATE` locking.
- Seed Supabase `auth.users` + `public.users` + sample hospital/medicine/inventory data via server-side script.

## Phase 3: Supabase Auth & FastAPI Security Layer
- Replace custom bcrypt/JWT-minting login & refresh-cookie endpoints with **Supabase JWT cryptographic verification** (JWKS / `SUPABASE_JWT_SECRET`, `exp`, `iss`, `aud="authenticated"`).
- Implement `get_current_user` resolving `role`, `hospital_id`, and `is_active` strictly from `public.users` (ignoring frontend role claims or `user_metadata`).
- Implement `GET /api/v1/auth/me` and Admin user management endpoints (`POST /users`, `PATCH /users/{id}`) backed by `SUPABASE_SERVICE_ROLE_KEY` server-side only.
- Update frontend `lib/supabase.js`, `AuthContext.jsx`, `Login.jsx`, and Axios interceptors (`api.js`) to authenticate via `@supabase/supabase-js` and hydrate roles from `/api/v1/auth/me`.

## Phase 4: Core Operational Modules, Transactions & Concurrency Locks
- Wire `hospitals`, `medicines`, `suppliers`, `inventory_batches`, `consumption`, `reservations`, and `stock_movements` strictly through `services/` -> `repositories/` using RLS-enforced PostgreSQL sessions.
- Enforce explicit PostgreSQL transactions + `SELECT ... FOR UPDATE` (`ORDER BY expiry_date ASC, id ASC`) across FEFO consumption, reservation, transfer dispatch, and transfer receipt.
- Eliminate N+1 query bottlenecks (batch loading in procurement/dashboard repositories).

## Phase 5: AI/ML Engine, Redistribution, Procurement & Isolated Simulator
- Validate Pandas, NumPy, and Scikit-learn pipelines (`forecaster.py`, `stockout_predictor.py`, `expiry_analyzer.py`, `redistribution_optimizer.py`, `procurement_planner.py`).
- Align API routes cleanly with `docs/API_CONTRACT.md` (fixing route drift across `/analytics/*`, `/redistribution/*`, `/network-map/*`, `/simulator/*`).
- Verify `simulations` and `sim_inventory` persistence in PostgreSQL and confirm zero writes to `inventory_batches`.
- Ensure any optional LLM assistant (`assistant_service.py`) is strictly read-only over verified DB/ML data and never invents inventory values or modifies stock.

## Phase 6: Supabase Storage & Selective Realtime Integration
- Implement CSV inventory import archival in private `csv-imports` bucket + transactional FastAPI validation (`import_jobs`).
- Implement analytics/report export upload to private `report-exports` bucket returning short-lived signed URLs.
- Wire selective frontend Supabase Realtime listeners (`useRealtimeAlerts.js`, `useRealtimeTransfers.js`) enforcing PostgreSQL RLS without custom FastAPI WebSockets.

## Phase 7: Frontend Polish & Complete API Integration
- Connect all React pages (`Dashboard`, `Inventory`, `Consumption`, `Forecasting`, `Expiry`, `Redistribution`, `Procurement`, `Simulator`, `NetworkMap`, `Analytics`, `Alerts`, `AdminUsers`) cleanly to aligned FastAPI endpoints and `/auth/me` RBAC guards.
- Fix existing hook param bugs (`useAnalytics.js` query params, `Forecasting.jsx` payload alignment).

## Phase 8: PostgreSQL RLS, Concurrency, Unit & E2E Verification
- Write and pass backend PostgreSQL integration tests: `test_auth_jwt.py`, `test_rls_isolation.py`, `test_concurrency_locks.py`, `test_simulation_isolation.py`.
- Configure and pass Vitest frontend unit tests + Playwright E2E tests + ESLint.
- Verify CI pipeline runs `alembic upgrade head` against clean PostgreSQL 16 and scans frontend bundles for zero leaked server secrets.

## Phase 9: Staging & Production Deployment
- Provision production Supabase project, run `alembic upgrade head` over `DIRECT_DATABASE_URL`, deploy FastAPI containers and Vite static bundle, and verify `/health/ready`, CSP headers, backups/PITR, and audit logging.
