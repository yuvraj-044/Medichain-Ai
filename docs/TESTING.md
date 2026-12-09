# MediChain AI — Testing & Verification Strategy

## 1. Overview & Testing Pyramid

MediChain AI follows a strict multi-layer verification strategy aligned with **Supabase PostgreSQL**, **FastAPI**, **PostgreSQL RLS**, and **deterministic AI/ML**:

1. **Backend Unit Tests (`backend/tests/unit/`)**: Fast, pure-Python tests for Pandas/NumPy/Scikit-learn forecasting, stockout risk scoring, FEFO allocation logic, EOQ/ROP math, and Pydantic schemas.
2. **Backend Integration & Security Tests (`backend/tests/integration/`)**: Real **PostgreSQL** tests (local Supabase CLI Postgres or Docker PostgreSQL 16) verifying Alembic migrations, SQLAlchemy repositories, `SELECT ... FOR UPDATE` concurrency locking, Supabase JWT verification, and **PostgreSQL RLS hospital isolation**.
3. **Frontend Unit & Component Tests (`frontend/src/**/*.test.*`)**: Vitest + React Testing Library verifying Supabase session context, `/auth/me` role-based UI rendering, forms, and API error handling.
4. **End-to-End Tests (`tests/e2e/`)**: Playwright suites verifying real user journeys (login → inventory → transfer proposal/approval/dispatch/receive → simulation → analytics).

> **Zero SQLite Policy for Integration Tests**: Integration, concurrency, and RLS suites MUST run against PostgreSQL because SQLite does not support `SELECT ... FOR UPDATE`, PostgreSQL `ENUM`/domain `CHECK` behavior parity, or Row Level Security (`CREATE POLICY`).

---

## 2. Test Directory Structure

```
MediChain-AI/
├── backend/
│   └── tests/
│       ├── conftest.py              # PostgreSQL async test engine, Alembic bootstrap, JWT fixtures
│       ├── factories.py             # Test data factories (hospitals, medicines, batches, users)
│       ├── unit/
│       │   ├── test_forecasting.py
│       │   ├── test_stockout_predictor.py
│       │   ├── test_expiry_analyzer.py
│       │   ├── test_redistribution_optimizer.py
│       │   ├── test_procurement_planner.py
│       │   └── test_llm_guardrails.py
│       └── integration/
│           ├── test_alembic_migrations.py
│           ├── test_auth_jwt.py         # JWKS/JWT verification & zero-trust user_metadata checks
│           ├── test_rls_isolation.py    # Cross-hospital SELECT/INSERT/UPDATE/DELETE RLS checks
│           ├── test_concurrency_locks.py# Concurrent SELECT FOR UPDATE anti-double-allocation tests
│           ├── test_transfers_workflow.py
│           ├── test_simulation_isolation.py
│           └── test_storage_imports.py
└── tests/
    └── e2e/
        ├── playwright.config.ts
        ├── auth.spec.ts
        ├── inventory_transfer.spec.ts
        └── simulator.spec.ts
```

---

## 3. Mandatory Security, RLS & Concurrency Test Cases

### 3.1 Supabase Auth & Token Verification (`test_auth_jwt.py`)
- Reject missing/malformed `Authorization: Bearer` headers (`401`).
- Reject expired JWTs, wrong `iss`, wrong `aud` (must be `"authenticated"`), or tampered signatures (`401`).
- Reject `alg=none` tokens (`401`).
- Reject valid Supabase JWT if corresponding `public.users` row is missing or `is_active=False` (`401`).
- **Anti-Spoofing Verification**: Embed fake `role="SUPER_ADMIN"` inside JWT `user_metadata` for a `PHARMACY_STAFF` user and confirm FastAPI + PostgreSQL enforce `PHARMACY_STAFF` permissions strictly from `public.users`.

### 3.2 PostgreSQL RLS Hospital Isolation (`test_rls_isolation.py`)
Execute queries under `SET LOCAL ROLE authenticated` with `request.jwt.claims` set to test users:
- `HOSPITAL_MANAGER` / `PHARMACY_STAFF` at Hospital A:
  - Can `SELECT`/`INSERT`/`UPDATE` `inventory_batches`, `consumption`, `procurement`, `alerts` for Hospital A.
  - Gets **0 rows** when querying Hospital B `inventory_batches` or `procurement`, and fails RLS policy checks on `INSERT`/`UPDATE` with `hospital_id = Hospital B`.
  - Can see `transfers` where `from_hospital_id = Hospital A` OR `to_hospital_id = Hospital A`, and cannot see Hospital B ↔ Hospital C transfers.
- `VIEWER`:
  - Blocked from `INSERT`/`UPDATE`/`DELETE` across all operational tables.
- `anon` role:
  - Returns 0 rows and raises permission denied on every domain table.
- Immutable ledgers (`stock_movements`, `audit_logs`):
  - `UPDATE` and `DELETE` fail for all non-superuser roles.

### 3.3 Concurrency & Row-Level Locking (`test_concurrency_locks.py`)
- Spawn concurrent async tasks (`asyncio.gather`) attempting to dispatch/consume more total units than available on the same `inventory_batches` row (`quantity_on_hand=50`).
- Verify `SELECT ... FOR UPDATE` serializes access so only valid requests succeed, the losing concurrent request returns `409 Conflict`, and `quantity_on_hand` never becomes negative or violates `chk_reserved_lte_on_hand`.

### 3.4 Simulation & AI Safety Tests
- Run `POST /simulator/scenarios/{id}/run` across `DEMAND_SURGE`, `SUPPLY_DISRUPTION`, and `FACILITY_OUTAGE`, then assert `COUNT(*)` and `SUM(quantity_on_hand)` on production `inventory_batches` and `stock_movements` remain bit-for-bit identical before and after simulation.
- Verify Pandas/NumPy/Scikit-learn outputs are deterministic given fixed seed/inputs and LLM explainer helpers reject or never mutate stock.

---

## 4. Test Execution Commands

```bash
# 1. Start local PostgreSQL / Supabase test instance
supabase start

# 2. Apply authoritative Alembic migrations to test database
cd backend
DIRECT_DATABASE_URL="postgresql+asyncpg://<TEST_USER>:<TEST_PASS>@localhost:54322/postgres" alembic upgrade head

# 3. Run unit tests
pytest tests/unit -v

# 4. Run PostgreSQL integration, RLS & concurrency tests
TEST_DATABASE_URL="postgresql+asyncpg://<TEST_USER>:<TEST_PASS>@localhost:54322/postgres" pytest tests/integration -v

# 5. Run coverage report (target: >=85% backend services/repos/ai)
pytest --cov=app --cov-report=term-missing

# 6. Frontend unit tests
cd ../frontend
npm test

# 7. E2E Playwright suite
cd ../tests/e2e
npx playwright test
```

---

## 5. CI Pipeline Gates

Every pull request must pass in CI (using a PostgreSQL 16 service container):
1. `alembic upgrade head` executes cleanly on an empty database (verifying tables, constraints, indexes, helper functions, and RLS policies).
2. Secret scan confirms `SUPABASE_SERVICE_ROLE_KEY`, `DATABASE_URL`, and real keys are absent from `frontend/` and git history.
3. All backend unit, integration, RLS isolation, and concurrency tests pass (`0` failures).
4. Frontend build (`npm run build`) and Vitest suite pass with zero `VITE_SUPABASE_SERVICE_ROLE_KEY` references in `dist/`.
