# MediChain AI — Deployment & Operations Guide (Supabase + FastAPI + Vite)

## 1. Deployment Architecture Overview

MediChain AI runs as a **stateless modular monolith backend (FastAPI)** paired with a **static React/Vite SPA** and a **managed Supabase platform**:

```
                     HTTPS (TLS)
┌────────────────┐       │       ┌────────────────────────────────────┐
│  Web Browser   │───────┼──────▶│  Frontend CDN / Nginx Static Host  │
│  (React SPA)   │       │       │  (Vite dist + VITE_SUPABASE_ANON)  │
└────────────────┘       │       └────────────────────────────────────┘
        │                │
        │ 1. Auth &      │ 2. Business API Requests
        │    Selective   │    (Authorization: Bearer <supabase_jwt>)
        │    Realtime    ▼
        │       ┌────────────────────────────────────────┐
        │       │   FastAPI Container (Stateless API)    │
        │       │   • Verifies Supabase JWT              │
        │       │   • Runs ML/AI, FEFO, Locks, Audits    │
        │       │   • Uses SUPABASE_SERVICE_ROLE_KEY     │
        │       │     server-side only (Admin/Storage)   │
        │       └────────────────────────────────────────┘
        │                         │
        ▼                         ▼ (asyncpg + SSL + RLS)
┌────────────────────────────────────────────────────────┐
│                    Supabase Platform                   │
│  • PostgreSQL + Supavisor Pooler + RLS                 │
│  • Supabase Auth (GoTrue / auth.users)                 │
│  • Supabase Storage (Private csv-imports/report-exp)   │
│  • Supabase Realtime (alerts & transfers only)         │
└────────────────────────────────────────────────────────┘
```

---

## 2. Environments

| Environment | Frontend | FastAPI Backend | Database / Auth / Storage |
|-------------|----------|-----------------|---------------------------|
| **Local Dev** | Vite Dev Server (`localhost:5173`) | Uvicorn (`localhost:8000`) | **Supabase CLI (`supabase start`)** on Docker (or dedicated dev Supabase project) |
| **Staging** | Vercel / Cloudflare Pages / Nginx | Containerized Uvicorn/Gunicorn | Dedicated Staging Supabase Project |
| **Production** | CDN / Nginx Static Assets | Auto-scaled FastAPI Containers | Production Supabase Project (PITR enabled) |

---

## 3. Prerequisites & Credentials Needed (Placeholders Only)

Never commit real credentials. Obtain these values from your Supabase Project Dashboard (`Settings > API` and `Settings > Database`) and store them in secret storage:

### Backend Secrets (`backend/.env` or Cloud Secret Manager)
```env
APP_ENV=production
DEBUG=false
CORS_ORIGINS=["https://<APP_DOMAIN>"]

SUPABASE_URL=<SUPABASE_URL>
SUPABASE_PROJECT_REF=<SUPABASE_PROJECT_REF>
SUPABASE_ANON_KEY=<SUPABASE_ANON_KEY>
SUPABASE_SERVICE_ROLE_KEY=<SUPABASE_SERVICE_ROLE_KEY>
SUPABASE_JWT_SECRET=<SUPABASE_JWT_SECRET>
SUPABASE_JWKS_URL=<SUPABASE_URL>/auth/v1/.well-known/jwks.json

# Supavisor Runtime Connection (Port 6543 Transaction or 5432 Session)
DATABASE_URL=postgresql+asyncpg://<DB_USER>:<DB_PASSWORD>@<POOLER_HOST>:<DB_PORT>/<DB_NAME>?ssl=require

# Direct Non-Pooled PostgreSQL Connection (Port 5432 - Required for Alembic DDL/RLS)
DIRECT_DATABASE_URL=postgresql+asyncpg://<DB_USER>:<DB_PASSWORD>@<DIRECT_DB_HOST>:5432/<DB_NAME>?ssl=require

SUPABASE_STORAGE_IMPORTS_BUCKET=csv-imports
SUPABASE_STORAGE_EXPORTS_BUCKET=report-exports
```

### Frontend Public Build Config (`frontend/.env` / Hosting Env)
```env
VITE_API_BASE_URL=https://<API_DOMAIN>/api/v1
VITE_SUPABASE_URL=<SUPABASE_URL>
VITE_SUPABASE_ANON_KEY=<SUPABASE_ANON_KEY>
```

> **CRITICAL**: Never set `SUPABASE_SERVICE_ROLE_KEY`, `SUPABASE_JWT_SECRET`, or any `DATABASE_URL` in frontend hosting variables.

---

## 4. Local Development Setup

### Step 1: Start Local Supabase Stack
```bash
# Requires Docker + Supabase CLI
supabase start
# Note the local API URL, Anon Key, Service Role Key, and DB URL output by CLI
```

### Step 2: Configure Env & Run Authoritative Alembic Migrations
```bash
cp backend/.env.example backend/.env
cp frontend/.env.example frontend/.env
# Fill placeholders from `supabase status` (or non-prod Supabase project)

cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# Apply ALL tables, constraints, helper functions, and RLS policies via Alembic
alembic upgrade head

# Seed reference data & initial test auth users (uses Admin API server-side)
python scripts/seed_data.py
```

### Step 3: Start Backend & Frontend
```bash
# Terminal 1: Backend API
cd backend && uvicorn app.main:app --reload --port 8000

# Terminal 2: Frontend SPA
cd frontend && npm install && npm run dev
```

---

## 5. Production Deployment Steps

1. **Supabase Project Configuration**:
   - Disable open public user registration (`Enable email signup = OFF` / invite-only) if accounts are strictly hospital-provisioned.
   - Configure email templates / SMTP for admin-invited users.
   - Create private Storage buckets `csv-imports` and `report-exports` (`public = false`).
   - Enable Supabase Realtime replication ONLY on `public.alerts` and `public.transfers`.
   - Confirm automated daily backups & Point-in-Time Recovery (PITR) are enabled on the Supabase project.
2. **Run Authoritative Schema + RLS Migrations**:
   - Execute `alembic upgrade head` from a CI/CD deployment job using `DIRECT_DATABASE_URL` (direct `:5432` connection, NOT transaction pooler `:6543`).
3. **Deploy FastAPI Backend**:
   - Run stateless containers with Gunicorn + Uvicorn workers (`uvicorn.workers.UvicornWorker`), `proxy-headers` enabled behind TLS termination.
   - Verify `/health` (liveness) and `/health/ready` (verifies Supabase PostgreSQL `SELECT 1` connectivity).
   - Disable `/docs` and `/redoc` in production (`APP_ENV=production`).
4. **Build & Deploy Frontend**:
   - Run `npm run build` with `VITE_API_BASE_URL`, `VITE_SUPABASE_URL`, `VITE_SUPABASE_ANON_KEY`.
   - Verify no `SUPABASE_SERVICE_ROLE_KEY` string appears in `frontend/dist/`.
   - Configure Nginx/CDN CSP headers allowing `connect-src 'self' https://<API_DOMAIN> <SUPABASE_URL> wss://<SUPABASE_PROJECT_REF>.supabase.co`.

---

## 6. Backup & Rollback Strategy

- **Primary Backups**: Managed Supabase daily snapshots + WAL PITR for production PostgreSQL.
- **Logical Verification Exports**: Scheduled `pg_dump` over `DIRECT_DATABASE_URL` stored in encrypted off-site backups when regulatory retention requires external copies (see `docs/DATABASE_BACKUP.md`).
- **Migration Rollbacks**:
  - Test `alembic downgrade -1` and forward migrations against staging before production deploys.
  - Deploy backward-compatible schema migrations first before cutting over application containers.

---

## 7. Operational Verification Checklist

- [ ] `alembic current` matches head revision on production DB
- [ ] `ENABLE ROW LEVEL SECURITY` verified on all `public` tables
- [ ] Unauthenticated requests to `/api/v1/*` return `401 Unauthorized`
- [ ] Frontend bundle contains zero service-role keys or DB URLs
- [ ] Supabase Storage buckets are private and reject unsigned public GET requests
- [ ] `alerts` and `transfers` Realtime events only reach authorized hospital sessions
- [ ] `/health/ready` returns `200 OK`
