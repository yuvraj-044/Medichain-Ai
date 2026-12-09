# MediChain AI

> **AI-Powered Healthcare Medicine Supply Intelligence Platform**

MediChain AI connects multiple healthcare facilities through centralized inventory intelligence. It predicts medicine shortages, identifies potential surplus inventory, detects medicine expiry risks, recommends stock redistribution, and generates procurement recommendations.

[![Python](https://img.shields.io/badge/Python-3.11+-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.109+-green.svg)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-18+-61DAFB.svg)](https://react.dev/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16+-336791.svg)](https://www.postgresql.org/)
[![Docker](https://img.shields.io/badge/Docker-24+-2496ED.svg)](https://www.docker.com/)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

## Features

### Core Intelligence Modules
- **🏥 Hospital Management** - Multi-facility network with geographic distribution
- **💊 Medicine Catalog** - 100+ medicines with forms, routes, storage requirements
- **📦 Inventory Management** - Batch-level tracking with expiry dates, quantities, reservations
- **📊 Consumption Tracking** - Historical usage patterns per hospital/department
- **🔮 Predictive Stockout Intelligence** - Ensemble forecasting (SMA, WMA, Holt-Winters, ARIMA)
- **⏰ Medicine Expiry Intelligence** - Risk scoring, FEFO redistribution, wastage prevention
- **🔄 Smart Resource Redistribution** - Validated transfers with donor protection rules
- **📋 Intelligent Procurement Planning** - Reorder points, safety stock, EOQ, supplier optimization
- **🤖 AI Decision Assistant** - Natural language queries with context-aware responses
- **🎮 Emergency Scenario Simulator** - Demand surge, supply disruption, facility outage
- **🗺️ Hospital Network Map** - Interactive Leaflet map with inventory status visualization
- **📈 Analytics & Reporting** - KPIs, trends, comparative analysis

### Technical Features
- **Modular Monolith Architecture** - Clean separation of concerns
- **RESTful API** - OpenAPI/Swagger documentation
- **JWT Authentication** - Role-based access control (5 roles)
- **Structured JSON Logging** - Correlation IDs for request tracing
- **Comprehensive Health Checks** - Database, Redis, disk space
- **Error Tracking** - Sentry integration (production)
- **Automated Backups** - pg_dump with compression, restore scripts
- **Multi-stage Docker Builds** - Optimized production images
- **Code Splitting** - Vite manualChunks for fast frontend loads

## Quick Start

### Prerequisites
- Docker 24+ and Docker Compose 2.20+
- Or: Python 3.11+, Node.js 20+, PostgreSQL 16+

### Option 1: Docker (Recommended)

```bash
# Clone repository
git clone https://github.com/your-org/MediChain-Ai.git
cd MediChain-Ai

# Start all services (backend, frontend, postgres, redis)
docker-compose up -d

# Run database migrations
docker-compose exec backend alembic upgrade head

# Seed development data (hospitals, medicines, inventory, users)
docker-compose exec backend python scripts/seed_data.py

# Access applications
# Frontend: http://localhost:5173
# Backend API: http://localhost:8000/docs
# Health check: http://localhost:8000/health
```

### Option 2: Local Development (FastAPI + Vite + SQLite or Supabase PostgreSQL)

```bash
# 1. Backend Setup
cd backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt -r requirements-dev.txt
cp .env.example .env
# Edit backend/.env: set SECRET_KEY (and optional SUPABASE_URL, SUPABASE_ANON_KEY,
# SUPABASE_SERVICE_ROLE_KEY, SUPABASE_JWT_SECRET, DATABASE_URL for Supabase Postgres)

# 2. Initialize / Migrate & Seed Demo Accounts + 3 Clinical Scenarios
alembic upgrade head    # for PostgreSQL / Supabase environments
python3 scripts/seed_demo.py --reset-demo

# 3. Start Backend Server (port 8000)
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# 4. Frontend Setup & Start (new terminal, port 5173)
cd frontend
npm install
cp .env.example .env
npm run dev
```

Open **http://localhost:5173** in your browser (API docs at **http://localhost:8000/docs**).

### Supabase Setup (Optional Hosted PostgreSQL + Auth + RLS)

1. Provision a Supabase project and obtain `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY`, `SUPABASE_JWT_SECRET`, and `DATABASE_URL` (`postgresql+asyncpg://...`).
2. Add these variables to `backend/.env` and `SUPABASE_URL` / `SUPABASE_ANON_KEY` to `frontend/.env` (**never expose `SUPABASE_SERVICE_ROLE_KEY` in `frontend/`**).
3. Run `alembic upgrade head` and apply [`supabase/migrations/0001_rls_and_schema_sync.sql`](supabase/migrations/0001_rls_and_schema_sync.sql) in the Supabase SQL Editor.
4. Sync demo accounts into Supabase Auth: `python3 scripts/seed_demo.py --reset-demo --sync-supabase`.

## Demo Roles & Credentials

All `@medichain.ai` accounts and clinical batches below are **simulated demo records**. Passwords are read from `DEMO_PASSWORD_*` environment variables (falling back to local development defaults only when `APP_ENV != production`):

| Role | Display Title | Login Email | Password Env Source | Local Dev Default | Scope & Purpose |
|---|---|---|---|---|---|
| `SUPER_ADMIN` | System Administrator | `superadmin@medichain.ai` | `DEMO_PASSWORD_SYSTEM_ADMIN` | `superadmin123` | Full network, hospitals, users, reports |
| `NETWORK_ADMIN` | Network Coordinator | `networkadmin@medichain.ai` | `DEMO_PASSWORD_NETWORK_ADMIN` | `networkadmin123` | Network transfers, approvals, simulations |
| `HOSPITAL_MANAGER` | Hospital Administrator | `hospitalmgr@medichain.ai` | `DEMO_PASSWORD_HOSPITAL_ADMIN` | `hospitalmgr123` | City General Hospital inventory, alerts & approvals |
| `PHARMACY_STAFF` | Inventory Manager | `pharmacist@medichain.ai` | `DEMO_PASSWORD_INVENTORY_MANAGER` | `pharmacist123` | City General Hospital batches, usage & delivery receipt |
| `PROCUREMENT_OFFICER` | Procurement Officer | `procurement@medichain.ai` | `DEMO_PASSWORD_PROCUREMENT_OFFICER` | `procurement123` | Suppliers, recommended purchases, Buy vs Transfer |
| `VIEWER` | Clinical Viewer | `viewer@medichain.ai` | `DEMO_PASSWORD_VIEWER` | `viewer123` | Read-only dashboards & analytics |

See [`docs/DEMO_ACCOUNTS.md`](docs/DEMO_ACCOUNTS.md) for safe reset commands and the 3 built-in clinical walkthrough scenarios.

## Running Tests & Troubleshooting

```bash
# Backend unit, smoke & E2E integration tests (232 tests)
cd backend && pytest -W ignore -v --tb=short

# Frontend component & workflow tests + production build
cd frontend && npx vitest run && npm run build
```

**Troubleshooting:**
- **Frontend shows connection error**: Verify FastAPI is running on port `8000` (`curl http://localhost:8000/health`).
- **Missing/stale demo stock**: Run `cd backend && python3 scripts/seed_demo.py --reset-demo`.
- **`403 Forbidden` when viewing another hospital**: Hospital-bound accounts (`HOSPITAL_MANAGER`, `PHARMACY_STAFF`, `PROCUREMENT_OFFICER`, `VIEWER`) are strictly isolated to their assigned hospital (`City General Hospital`). Sign in as `superadmin@medichain.ai` for network-wide views.
- **Additional Docs**: [`docs/USER_GUIDE.md`](docs/USER_GUIDE.md), [`docs/TESTING_GUIDE.md`](docs/TESTING_GUIDE.md), [`docs/FUNCTIONALITY_AUDIT.md`](docs/FUNCTIONALITY_AUDIT.md), [`docs/BUG_FIXES.md`](docs/BUG_FIXES.md).

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        Frontend (React + Vite)                   │
│  ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌─────────┐   │
│  │Dashboard│ │Hospitals│ │Medicines│ │Inventory│ │Forecast │   │
│  └────┬────┘ └────┬────┘ └────┬────┘ └────┬────┘ └────┬────┘   │
│       │           │           │           │           │         │
│       └───────────┴─────┬─────┴───────────┴───────────┘         │
│                         ▼                                        │
│              ┌─────────────────────┐                            │
│              │   API Client (Axios) │                           │
│              └──────────┬───────────┘                            │
└─────────────────────────┼────────────────────────────────────────┘
                          │ HTTPS/REST
┌─────────────────────────┼────────────────────────────────────────┐
│              ┌──────────┴───────────┐                            │
│              │    Nginx Reverse     │                            │
│              │      Proxy (SSL)     │                            │
│              └──────────┬───────────┘                            │
└─────────────────────────┼────────────────────────────────────────┘
                          │
        ┌─────────────────┼─────────────────┐
        ▼                 ▼                 ▼
┌───────────────┐ ┌───────────────┐ ┌───────────────┐
│   Backend     │ │   Backend     │ │   Backend     │
│  (Gunicorn +  │ │  (Gunicorn +  │ │  (Gunicorn +  │
│  Uvicorn x4)  │ │  Uvicorn x4)  │ │  Uvicorn x4)  │
└───────┬───────┘ └───────┬───────┘ └───────┬───────┘
        │                 │                 │
        └─────────────────┼─────────────────┘
                          │
        ┌─────────────────┼─────────────────┐
        ▼                 ▼                 ▼
┌───────────────┐ ┌───────────────┐ ┌───────────────┐
│  PostgreSQL   │ │    Redis      │ │   File/Blob   │
│  (Primary)    │ │  (Cache/Sess) │ │   Storage     │
└───────────────┘ └───────────────┘ └───────────────┘
```

### Backend Module Structure
```
backend/app/
├── api/v1/              # API routes (hospitals, medicines, inventory, etc.)
├── core/                # Config, database, logging, health, sentry, middleware
├── models/              # SQLAlchemy models
├── schemas/             # Pydantic request/response models
├── services/            # Business logic (forecasting, expiry, redistribution, etc.)
├── ai/                  # AI/ML engines (forecasting, expiry, redistribution, procurement)
└── scripts/             # Utilities (seed_data, backup, generate_secrets)
```

## API Endpoints

### Core Resources
- `GET/POST /api/v1/hospitals` - Hospital management
- `GET/POST /api/v1/medicines` - Medicine catalog
- `GET/POST /api/v1/inventory` - Inventory batches
- `GET/POST /api/v1/consumption` - Consumption records

### Intelligence
- `GET /api/v1/forecasting/hospital/{id}/medicine/{id}` - Stockout predictions
- `GET /api/v1/expiry/hospital/{id}` - Expiry risk analysis
- `POST /api/v1/redistribution/propose` - Transfer proposals
- `GET/POST /api/v1/procurement/recommendations` - Procurement plans

### Operations
- `GET/POST /api/v1/transfers` - Transfer workflow
- `POST /api/v1/simulations` - Emergency scenarios
- `GET /api/v1/network-map/hospitals` - Map data
- `GET /api/v1/analytics/dashboard` - KPIs

### AI Assistant
- `POST /api/v1/ai-assistant/ask` - Natural language queries
- `GET /api/v1/ai-assistant/suggestions` - Suggested questions

### Health & Monitoring
- `GET /health` - Basic health check
- `GET /health/detailed` - Full component status
- `GET /health/live` - Kubernetes liveness
- `GET /health/ready` - Kubernetes readiness

## Development

### Running Tests
```bash
# Backend tests
cd backend
python -m pytest tests/ -v --tb=short

# Frontend tests
cd frontend
npm test

# E2E tests
npm run test:e2e
```

### Code Quality
```bash
# Backend
cd backend
ruff check .        # Linting
black .             # Formatting
mypy .              # Type checking

# Frontend
cd frontend
npm run lint
npm run format
```

### Database Migrations
```bash
# Create new migration
cd backend
alembic revision --autogenerate -m "Description"

# Apply migrations
alembic upgrade head

# Rollback
alembic downgrade -1
```

## Production Deployment

### Docker Compose (Single VM)
```bash
# Generate secrets
cd backend && python scripts/generate_secrets.py

# Configure secrets and SSL certificates
# See docs/DEPLOYMENT.md for details

# Deploy
docker-compose -f docker-compose.prod.yml up -d --build

# Run migrations
docker-compose -f docker-compose.prod.yml exec backend alembic upgrade head
```

### Kubernetes
See `docs/DEPLOYMENT.md` for complete K8s manifests including:
- Deployments with HPA
- Ingress with TLS (cert-manager)
- ConfigMaps and Secrets
- ServiceMonitors for Prometheus

### Cloud Platforms
- **Fly.io**: `fly deploy` (backend), `fly deploy` (frontend)
- **Render**: Connect GitHub repo, auto-deploy
- **Vercel/Netlify**: Frontend static hosting
- **AWS/GCP/Azure**: Container services (ECS, Cloud Run, Container Apps)

## Monitoring & Operations

### Health Checks
```bash
# Basic
curl https://api.medichain.ai/health

# Detailed (operations)
curl https://api.medichain.ai/health/detailed

# Kubernetes probes
curl https://api.medichain.ai/health/live
curl https://api.medichain.ai/health/ready
```

### Logging
Structured JSON logs with correlation IDs:
```json
{
  "timestamp": "2024-12-07T10:30:00.123Z",
  "level": "INFO",
  "logger": "app.middleware.request",
  "message": "Request completed",
  "correlation_id": "a1b2c3d4...",
  "method": "GET",
  "path": "/api/v1/hospitals",
  "status_code": 200,
  "process_time_ms": 15.23
}
```

### Error Tracking
Sentry integration captures exceptions with full context (production only).

### Backups
```bash
# Create backup
docker-compose -f docker-compose.prod.yml exec backend /app/scripts/backup.sh backup

# List backups
docker-compose -f docker-compose.prod.yml exec backend /app/scripts/backup.sh list

# Restore
docker-compose -f docker-compose.prod.yml exec backend /app/scripts/backup.sh restore \
  --file /backups/medichain_20241207_020000.sql.gz
```

## Project Structure

```
MediChain-Ai/
├── backend/                 # FastAPI backend
│   ├── app/
│   │   ├── api/v1/         # API routes
│   │   ├── core/           # Config, DB, logging, health, sentry
│   │   ├── models/         # SQLAlchemy models
│   │   ├── schemas/        # Pydantic schemas
│   │   ├── services/       # Business logic
│   │   └── ai/             # AI/ML engines
│   ├── alembic/            # Database migrations
│   ├── scripts/            # Utilities (seed, backup, secrets)
│   ├── tests/              # Unit/integration tests
│   ├── Dockerfile          # Multi-stage build
│   └── requirements*.txt   # Dependencies
├── frontend/               # React + Vite frontend
│   ├── src/
│   │   ├── pages/          # Page components
│   │   ├── components/     # Reusable components
│   │   ├── services/       # API clients
│   │   └── hooks/          # Custom hooks
│   ├── nginx.conf          # Production nginx config
│   ├── Dockerfile          # Multi-stage build
│   └── vite.config.js      # Code splitting config
├── docs/                   # Documentation
│   ├── DEPLOYMENT.md       # Deployment guide
│   ├── DATABASE_BACKUP.md  # Backup/restore procedures
│   ├── SECURITY.md         # Security guidelines
│   └── PROGRESS.md         # Development progress
├── docker-compose.yml      # Local development
├── docker-compose.prod.yml # Production
├── nginx.prod.conf         # Production nginx (SSL, rate limiting)
└── README.md
```

## Security

- **Authentication**: JWT with HS256, access/refresh tokens
- **Authorization**: 5 roles (SUPER_ADMIN, NETWORK_ADMIN, HOSPITAL_MANAGER, PHARMACY_STAFF, VIEWER)
- **CORS**: Restricted origins, no wildcards in production
- **Rate Limiting**: Auth endpoints (10/min), API (100/sec), simulations (5/min)
- **Headers**: Security headers via Nginx (CSP, HSTS, X-Frame-Options, etc.)
- **Secrets**: External secret manager, Docker secrets, never in code
- **Encryption**: TLS 1.2+ in production, passwords bcrypt hashed
- **Audit**: All inventory movements logged

See `docs/SECURITY.md` for complete security guidelines.

## Contributing

1. Fork the repository
2. Create feature branch (`git checkout -b feature/amazing-feature`)
3. Commit changes (`git commit -m 'Add amazing feature'`)
4. Push to branch (`git push origin feature/amazing-feature`)
5. Open Pull Request

### Code Standards
- Python: Black formatting, Ruff linting, MyPy type hints
- JavaScript/TypeScript: ESLint, Prettier
- Tests required for new features
- Documentation updated with changes

## License

MIT License - see [LICENSE](LICENSE) for details.

## Acknowledgments

- **FastAPI** - Modern, fast web framework
- **React** - Component-based UI library
- **PostgreSQL** - Advanced open source database
- **Redis** - In-memory data structure store
- **Leaflet** - Interactive maps
- **Recharts** - Composable charting
- **scikit-learn** - Machine learning in Python
- **Google OR-Tools** - Optimization (optional)

## Support

- **Documentation**: See `docs/` directory
- **Issues**: GitHub Issues
- **Discussions**: GitHub Discussions
- **Security**: See `docs/SECURITY.md` for reporting vulnerabilities

---

**Built for hackathon demonstration and production deployment readiness.**