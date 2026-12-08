# MediChain AI - Deployment Guide

## Environments

### Local Development
- **Frontend**: `http://localhost:5173` (Vite dev server)
- **Backend**: `http://localhost:8000` (FastAPI + Uvicorn with hot reload)
- **Database**: SQLite (`medichain_dev.db`) or PostgreSQL (Docker)
- **Redis**: Optional (for caching, sessions, rate limiting)

### Staging
- **Frontend**: `https://staging.medichain.ai` (Vercel/Netlify/Cloudflare Pages)
- **Backend**: `https://staging-api.medichain.ai` (Fly.io/Render/Railway/K8s)
- **Database**: PostgreSQL (managed)
- **Redis**: Managed instance

### Production
- **Frontend**: `https://app.medichain.ai` (CDN + static hosting behind Nginx)
- **Backend**: `https://api.medichain.ai` (Gunicorn + Uvicorn workers, behind Nginx)
- **Database**: PostgreSQL 16+ (managed, HA, automated backups, PITR)
- **Redis**: 7+ (managed cluster, maxmemory policy)
- **Monitoring**: Sentry (errors), Prometheus/Grafana (metrics), structured JSON logs
- **SSL**: Let's Encrypt via Certbot (auto-renewal)

## Prerequisites

### System Requirements
- **Python**: 3.11+
- **Node.js**: 20+ (LTS)
- **PostgreSQL**: 16+ (production), 15+ (staging)
- **Redis**: 7+ (production)
- **Docker**: 24+ with BuildKit (for multi-stage builds)
- **Docker Compose**: 2.20+

### Local Setup

#### 1. Clone and Configure
```bash
git clone <repo-url>
cd MediChain-Ai

# Backend
cd backend
cp .env.example .env
# Edit .env with local settings

# Frontend
cd ../frontend
cp .env.example .env
# Edit .env with local API URL
```

#### 2. Database Setup (PostgreSQL via Docker)
```bash
# Start PostgreSQL
docker run -d \
  --name medichain-postgres \
  -e POSTGRES_USER=medichain \
  -e POSTGRES_PASSWORD=medichain \
  -e POSTGRES_DB=medichain_dev \
  -p 5432:5432 \
  postgres:16

# Or use SQLite (no setup needed)
# Set DATABASE_URL=sqlite+aiosqlite:///./medichain_dev.db in .env
```

#### 3. Backend Installation
```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt -r requirements-dev.txt

# Run migrations
alembic upgrade head

# Seed development data
python scripts/seed_data.py

# Start server (with hot reload)
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

#### 4. Frontend Installation
```bash
cd frontend

# Install dependencies
npm install

# Start dev server
npm run dev
```

#### 5. Verify Installation
- Frontend: http://localhost:5173
- Backend API: http://localhost:8000/api/v1/docs
- Health check: http://localhost:8000/health
- Detailed health: http://localhost:8000/health/detailed

### Development Data Seeding
```python
# backend/scripts/seed_data.py
# Creates:
# - 10 hospitals (mixed types, geographic spread)
# - 100 medicines (various categories, forms, storage reqs)
# - Inventory batches for each hospital (5-20 per medicine)
# - 90 days consumption history per hospital-medicine
# - Safety stock and lead times
# - 3 users per hospital (manager, staff, viewer)
# - 1 network admin, 1 super admin
```

## Docker Deployment

### Multi-Stage Backend Dockerfile (Production Ready)

The backend uses a multi-stage Dockerfile with three targets:

```dockerfile
# backend/Dockerfile

# Stage 1: Builder - Install dependencies
FROM python:3.11-slim as builder
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential libpq-dev && rm -rf /var/lib/apt/lists/*
COPY requirements.txt requirements-dev.txt ./
RUN pip install --no-cache-dir --user -r requirements.txt

# Stage 2: Production - Minimal runtime with Gunicorn
FROM python:3.11-slim as production
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq5 curl && rm -rf /var/lib/apt/lists/*
RUN useradd --create-home --shell /bin/bash --uid 1000 app
WORKDIR /app
COPY --from=builder /root/.local /home/app/.local
ENV PATH=/home/app/.local/bin:$PATH
COPY --chown=app:app app/ ./app/
COPY --chown=app:app alembic/ ./alembic/
COPY --chown=app:app alembic.ini ./
COPY --chown=app:app scripts/ ./scripts/
USER app
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=10s --start-period=10s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1
CMD ["gunicorn", "app.main:app", \
     "--workers", "4", \
     "--worker-class", "uvicorn.workers.UvicornWorker", \
     "--bind", "0.0.0.0:8000", \
     "--timeout", "120", \
     "--keep-alive", "5", \
     "--max-requests", "1000", \
     "--max-requests-jitter", "50", \
     "--access-logfile", "-", \
     "--error-logfile", "-", \
     "--log-level", "info"]

# Stage 3: Development - With hot reload
FROM production as development
USER root
COPY --from=builder /root/.local /root/.local
ENV PATH=/root/.local/bin:$PATH
COPY requirements-dev.txt ./
RUN pip install --no-cache-dir -r requirements-dev.txt
USER app
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]
```

**Key Production Features:**
- Gunicorn with 4 Uvicorn workers (adjust based on CPU cores)
- Proper timeouts (120s), keep-alive (5s), max-requests (1000) for memory management
- Non-root user (UID 1000)
- Health check endpoint
- Minimal attack surface (no build tools, dev dependencies)

### Frontend Dockerfile (Production Ready)

```dockerfile
# frontend/Dockerfile

# Build stage
FROM node:20-alpine as builder
WORKDIR /app
COPY package*.json ./
RUN npm ci
COPY . .
RUN npm run build

# Production stage with Nginx
FROM nginx:alpine as production
COPY --from=builder /app/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf
EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
```

**Nginx Configuration (frontend/nginx.conf):**
- Gzip compression
- Security headers (X-Frame-Options, X-Content-Type-Options, X-XSS-Protection)
- Client-side routing support (try_files $uri $uri/ /index.html)
- API proxy to backend
- Static asset caching (1 year, immutable)

### Docker Compose (Local Full Stack)

```bash
# Start all services
docker-compose up -d

# View logs
docker-compose logs -f backend

# Run migrations
docker-compose exec backend alembic upgrade head

# Seed data
docker-compose exec backend python scripts/seed_data.py

# Stop
docker-compose down

# Stop with volumes (data loss!)
docker-compose down -v
```

### Docker Compose Production

```bash
# Build and start production stack
docker-compose -f docker-compose.yml -f docker-compose.prod.yml up -d --build

# Or use the production compose directly (includes base config)
docker-compose -f docker-compose.prod.yml up -d --build

# View logs
docker-compose -f docker-compose.prod.yml logs -f

# Scale backend (requires load balancer config update)
docker-compose -f docker-compose.prod.yml up -d --scale backend=3
```

**Production Compose Features (docker-compose.prod.yml):**
- Multi-stage builds (production targets)
- Secrets for passwords (postgres_password.txt)
- Resource limits and reservations
- Health checks with start_period
- Restart policies
- Nginx reverse proxy with SSL termination
- Certbot for Let's Encrypt certificates
- Internal network (172.20.0.0/16)
- Only localhost ports exposed (127.0.0.1:xxx)

## Production Deployment Options

### Option 1: Kubernetes (Recommended for Scale)

See `docs/DEPLOYMENT.md` for full K8s manifests including:
- Namespace, ConfigMap, Secrets
- Backend Deployment (3 replicas, HPA ready)
- Frontend Deployment (3 replicas)
- Ingress with TLS (cert-manager)
- ServiceMonitor for Prometheus
- PodDisruptionBudget for HA

### Option 2: Platform-as-a-Service

#### Fly.io (Backend)
```toml
# fly.toml
app = "medichain-api"
primary_region = "iad"

[build]
  dockerfile = "Dockerfile"

[env]
  DATABASE_URL = "postgresql+asyncpg://..."
  REDIS_URL = "redis://..."
  CORS_ORIGINS = '["https://app.medichain.ai"]'

[http_service]
  internal_port = 8000
  force_https = true
  auto_stop_machines = false
  min_machines_running = 2

[[vm]]
  memory = "512mb"
  cpu_kind = "shared"
  cpus = 1
```

#### Render (Backend + PostgreSQL + Redis)
```yaml
# render.yaml
services:
  - type: web
    name: medichain-api
    runtime: docker
    dockerfilePath: ./backend/Dockerfile
    envVars:
      - key: DATABASE_URL
        fromDatabase:
          name: medichain-db
          property: connectionString
      - key: REDIS_URL
        fromService:
          type: redis
          name: medichain-redis
          property: connectionString
      - key: SECRET_KEY
        generateValue: true
      - key: CORS_ORIGINS
        value: '["https://app.medichain.ai"]'
    healthCheckPath: /health
    autoDeploy: true

databases:
  - name: medichain-db
    databaseName: medichain
    user: medichain

redis:
  - name: medichain-redis
    maxmemoryPolicy: allkeys-lru
```

#### Vercel/Netlify/Cloudflare Pages (Frontend)
```json
// vercel.json
{
  "buildCommand": "npm run build",
  "outputDirectory": "dist",
  "framework": "vite",
  "rewrites": [{ "source": "/(.*)", "destination": "/index.html" }],
  "headers": [{
    "source": "/(.*)",
    "headers": [
      { "key": "X-Content-Type-Options", "value": "nosniff" },
      { "key": "X-Frame-Options", "value": "DENY" },
      { "key": "Referrer-Policy", "value": "strict-origin-when-cross-origin" }
    ]
  }]
}
```

### Option 3: Docker Compose on Single VM

```bash
# 1. Generate secrets
cd backend && python scripts/generate_secrets.py

# 2. Create secret files
mkdir -p secrets certs
echo "your-generated-postgres-password" > secrets/postgres_password.txt
chmod 600 secrets/postgres_password.txt

# 3. Obtain SSL certificates (Let's Encrypt)
# Option A: Certbot on host
# sudo certbot certonly --standalone -d api.medichain.ai -d app.medichain.ai
# cp /etc/letsencrypt/live/api.medichain.ai/* certs/

# Option B: Use docker-compose certbot profile
docker-compose -f docker-compose.prod.yml --profile ssl-setup up certbot

# 4. Deploy
docker-compose -f docker-compose.prod.yml up -d

# 5. Run migrations
docker-compose -f docker-compose.prod.yml exec backend alembic upgrade head

# 6. Verify
curl -f https://api.medichain.ai/health
curl -f https://app.medichain.ai/
```

## CI/CD Pipeline

### GitHub Actions

```yaml
# .github/workflows/deploy.yml
name: Deploy

on:
  push:
    branches: [main]
  workflow_dispatch:

jobs:
  test:
    uses: ./.github/workflows/test.yml

  build-backend:
    needs: test
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Set up Docker Buildx
        uses: docker/setup-buildx-action@v3
      - name: Login to GHCR
        uses: docker/login-action@v3
        with:
          registry: ghcr.io
          username: ${{ github.actor }}
          password: ${{ secrets.GITHUB_TOKEN }}
      - name: Build and push backend
        uses: docker/build-push-action@v5
        with:
          context: ./backend
          push: true
          target: production
          tags: ghcr.io/${{ github.repository }}/backend:${{ github.sha }}
          cache-from: type=gha
          cache-to: type=gha,mode=max

  build-frontend:
    needs: test
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Build and push frontend
        uses: docker/build-push-action@v5
        with:
          context: ./frontend
          push: true
          target: production
          tags: ghcr.io/${{ github.repository }}/frontend:${{ github.sha }}

  deploy-staging:
    needs: [build-backend, build-frontend]
    runs-on: ubuntu-latest
    environment: staging
    steps:
      - name: Deploy to staging
        run: |
          # Update staging with new images
          kubectl set image deployment/medichain-backend \
            backend=ghcr.io/${{ github.repository }}/backend:${{ github.sha }} \
            -n medichain-staging
          kubectl rollout status deployment/medichain-backend -n medichain-staging

  deploy-production:
    needs: deploy-staging
    runs-on: ubuntu-latest
    environment: production
    steps:
      - name: Deploy to production
        run: |
          kubectl set image deployment/medichain-backend \
            backend=ghcr.io/${{ github.repository }}/backend:${{ github.sha }} \
            -n medichain
          kubectl rollout status deployment/medichain-backend -n medichain
```

### Testing Workflow

```yaml
# .github/workflows/test.yml
name: Test

on: [push, pull_request]

jobs:
  backend-test:
    runs-on: ubuntu-latest
    services:
      postgres:
        image: postgres:16
        env:
          POSTGRES_USER: medichain
          POSTGRES_PASSWORD: medichain
          POSTGRES_DB: medichain_test
        ports: ["5432:5432"]
        options: >-
          --health-cmd "pg_isready -U medichain"
          --health-interval 10s
          --health-timeout 5s
          --health-retries 5
      redis:
        image: redis:7
        ports: ["6379:6379"]
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.11"
      - name: Install dependencies
        run: |
          cd backend
          pip install -r requirements.txt -r requirements-dev.txt
      - name: Run migrations
        run: |
          cd backend
          DATABASE_URL=postgresql+asyncpg://medichain:medichain@localhost:5432/medichain_test alembic upgrade head
      - name: Run tests
        run: |
          cd backend
          DATABASE_URL=postgresql+asyncpg://medichain:medichain@localhost:5432/medichain_test \
          python -m pytest tests/ -v --tb=short

  frontend-test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with:
          node-version: "20"
          cache: "npm"
      - name: Install
        run: |
          cd frontend
          npm ci
      - name: Build
        run: |
          cd frontend
          npm run build
      - name: Lint
        run: |
          cd frontend
          npm run lint
```

## Environment Variables Reference

### Backend (.env)

```bash
# Application
APP_NAME=MediChain AI
APP_ENV=production  # development, staging, production
DEBUG=false
LOG_LEVEL=INFO
VERSION=1.0.0
API_V1_STR=/api/v1

# Database
DATABASE_URL=postgresql+asyncpg://user:pass@host:5432/medichain
DATABASE_POOL_SIZE=20
DATABASE_MAX_OVERFLOW=10
DATABASE_ECHO=false

# Redis
REDIS_URL=redis://:password@host:6379/0

# Auth (REQUIRED in production)
SECRET_KEY=your-256-bit-secret-key-min-32-chars
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=480
REFRESH_TOKEN_EXPIRE_DAYS=30

# CORS (Production: HTTPS only, no wildcards)
CORS_ORIGINS='["https://app.medichain.ai"]'

# AI Configuration
FORECAST_HORIZONS='[7, 14, 30, 60, 90]'
PROTECTED_DAYS_OF_SUPPLY=7
MAX_TRANSPORT_HOURS=72
STOCKOUT_RISK_THRESHOLDS='{"critical": 80, "high": 60, "medium": 40, "low": 20}'

# Simulation
SIMULATION_MAX_DURATION_DAYS=90
SIMULATION_CLEANUP_HOURS=24

# File Upload
MAX_CSV_SIZE_MB=10

# External Services (Optional)
SENTRY_DSN=https://xxx@sentry.io/xxx
DATADOG_API_KEY=
OPENAI_API_KEY=
ANTHROPIC_API_KEY=
```

### Frontend (.env)

```bash
# API
VITE_API_BASE_URL=https://api.medichain.ai/api/v1
VITE_WS_URL=wss://api.medichain.ai/ws

# Map
VITE_MAP_DEFAULT_CENTER='[40.7128,-74.0060]'
VITE_MAP_DEFAULT_ZOOM=10

# Features
VITE_ENABLE_SIMULATOR=true
VITE_ENABLE_MAP=true

# Analytics (Optional)
VITE_GA_ID=
VITE_SENTRY_DSN=
```

## Database Migrations

### Running Migrations

```bash
# Local
cd backend
alembic upgrade head

# Production (via CI/CD)
# Option 1: Init container
kubectl run migrate --image=medichain/backend:v1.0.0 --rm -i --restart=Never -- alembic upgrade head

# Option 2: Dedicated migration job (recommended)
# See k8s/migration-job.yaml
```

### Creating Migrations

```bash
# After model changes
alembic revision --autogenerate -m "Description of changes"

# Review generated file in alembic/versions/
# Apply
alembic upgrade head
```

## Monitoring & Observability

### Health Checks

```bash
# Basic (load balancer)
curl https://api.medichain.ai/health

# Detailed (operations)
curl https://api.medichain.ai/health/detailed

# Liveness (Kubernetes)
curl https://api.medichain.ai/health/live

# Readiness (Kubernetes)
curl https://api.medichain.ai/health/ready
```

**Response Example:**
```json
{
  "status": "healthy",
  "version": "1.0.0",
  "environment": "production",
  "timestamp": "2024-12-07T10:30:00.000Z",
  "checks": [
    {
      "name": "application",
      "status": "healthy",
      "message": "Application is running",
      "details": {"version": "1.0.0", "environment": "production"}
    },
    {
      "name": "database",
      "status": "healthy",
      "message": "Database connection successful. 10 hospitals registered.",
      "latency_ms": 2.34,
      "details": {"hospital_count": 10, "driver": "asyncpg"}
    },
    {
      "name": "redis",
      "status": "healthy",
      "message": "Redis connection successful. Memory used: 2.5M",
      "latency_ms": 1.12,
      "details": {"used_memory": "2.5M"}
    },
    {
      "name": "disk",
      "status": "healthy",
      "message": "Disk space OK: 45.2% free (120.5 GB)",
      "latency_ms": 0.45,
      "details": {"free_percent": 45.2, "free_gb": 120.5}
    }
  ]
}
```

### Structured Logging (Production)

Logs are JSON-formatted with correlation IDs:
```json
{
  "timestamp": "2024-12-07T10:30:00.123Z",
  "level": "INFO",
  "logger": "app.middleware.request",
  "message": "Request completed",
  "correlation_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
  "method": "GET",
  "path": "/api/v1/hospitals",
  "status_code": 200,
  "process_time_ms": 15.23
}
```

### Error Tracking (Sentry)

- Automatic exception capture with context
- Request/response breadcrumbs
- User context (ID, role, no PII)
- Release tracking
- Performance monitoring (10% sample rate)

### Key Metrics to Monitor
- **API**: Latency (p50, p95, p99), error rate, throughput
- **Database**: Connection pool usage, query latency, deadlocks
- **Redis**: Memory usage, hit rate, evictions
- **Business**: Active hospitals, transfers/day, forecast accuracy, stockout events
- **System**: CPU, memory, disk, network

## Backup & Disaster Recovery

### Database Backups

```bash
# Manual backup
docker-compose -f docker-compose.prod.yml exec backend \
  /app/scripts/backup.sh backup

# List backups
docker-compose -f docker-compose.prod.yml exec backend \
  /app/scripts/backup.sh list

# Restore
docker-compose -f docker-compose.prod.yml exec backend \
  /app/scripts/backup.sh restore --file /backups/medichain_20241207_020000.sql.gz
```

**Backup Strategy:**
- **Frequency**: Daily full (2 AM UTC) + Continuous WAL archiving
- **Retention**: 30 daily, 12 weekly, 12 monthly, 7 yearly
- **Storage**: Primary (local volume) + Secondary (S3/GCS)
- **Encryption**: GPG at rest
- **Testing**: Monthly restore test to staging

See `docs/DATABASE_BACKUP.md` for full procedures.

### Application State
- **Stateless**: Backend/frontend stateless (sessions in Redis)
- **Config**: GitOps (all config in repo, secrets external)
- **Secrets**: External secret manager (HashiCorp Vault, AWS Secrets Manager, etc.)

### DR Plan
1. Detect failure (monitoring alert)
2. Assess scope (single region vs multi-region)
3. Failover to standby (DNS switch, < 5 min)
4. Verify data integrity
5. Communicate status
6. Post-incident review

## Rollback Procedures

### Backend Rollback
```bash
# Kubernetes
kubectl rollout undo deployment/medichain-backend -n medichain

# Docker Compose
docker-compose -f docker-compose.prod.yml pull backend:v1.0.0
docker-compose -f docker-compose.prod.yml up -d backend

# Verify
curl -f https://api.medichain.ai/health
```

### Frontend Rollback
```bash
# Vercel/Netlify: Instant rollback via dashboard
# Kubernetes: Same as backend
# Docker Compose: Same as backend
```

### Database Rollback
```bash
# Alembic downgrade (if safe, no data loss)
alembic downgrade -1

# Point-in-time recovery (preferred for data safety)
# Use managed service PITR (RDS, Cloud SQL, etc.)
```

## Performance Tuning

### Database
```sql
-- Connection pooling (PgBouncer recommended)
-- Read replicas for analytics queries
-- Partitioning for large tables (stock_movements, consumption)
-- Indexes already defined in migrations
```

### Caching Strategy (Redis)
```python
CACHE_TTL = {
    "hospital_list": 300,           # 5 min
    "medicine_catalog": 3600,       # 1 hour
    "forecast_results": 1800,       # 30 min
    "expiry_analysis": 3600,        # 1 hour
    "network_map": 300,             # 5 min
    "dashboard_kpis": 60,           # 1 min
}
```

### API Optimization
- Pagination on all list endpoints
- Field selection (`?fields=id,name,status`)
- ETags for conditional requests
- Gzip/Brotli compression (Nginx)
- Connection pooling (SQLAlchemy, Redis)

### Frontend
- Code splitting (Vite manualChunks)
- Source maps for debugging
- CDN for static assets
- Service worker for offline support (optional)

## Security Checklist

### Pre-Deployment
- [ ] SECRET_KEY generated with `openssl rand -hex 32`
- [ ] Database passwords strong and unique per environment
- [ ] Redis password set
- [ ] CORS_ORIGINS restricted to production domains only
- [ ] SENTRY_DSN configured
- [ ] SSL certificates valid and auto-renewing
- [ ] Security headers configured in Nginx
- [ ] Rate limiting enabled (auth: 10/min, API: 100/sec)
- [ ] OpenAPI docs disabled in production

### Network
- [ ] Database not publicly accessible
- [ ] Redis not publicly accessible
- [ ] Backend only accessible via Nginx
- [ ] Internal Docker network isolated
- [ ] Firewall rules restrictive

### Monitoring
- [ ] Health checks configured in load balancer
- [ ] Alerting on error rates, latency, disk, memory
- [ ] Log aggregation (ELK/Loki/CloudWatch)
- [ ] Audit logging for sensitive operations

## Troubleshooting

### Common Issues

| Issue | Cause | Solution |
|-------|-------|----------|
| DB connection failed | Wrong URL, network, credentials | Check `.env`, security groups, SSL mode |
| Migration fails | Conflicting changes, locked table | Check alembic history, run during maintenance |
| CORS errors | Origin not in CORS_ORIGINS | Add frontend URL to backend CORS_ORIGINS |
| JWT invalid | Clock skew, secret mismatch | Sync NTP, verify SECRET_KEY |
| Forecast slow | Large history, no indexes | Add indexes, limit history window |
| Map not loading | Leaflet CSS missing, CSP | Import Leaflet CSS, check CSP headers |
| 502 Bad Gateway | Backend not healthy | Check backend logs, health endpoint |
| SSL certificate error | Expired or wrong domain | Renew cert, check certbot logs |

### Debug Commands

```bash
# Backend logs (K8s)
kubectl logs -n medichain -l app=medichain-backend --tail=100 -f

# Backend logs (Docker Compose)
docker-compose -f docker-compose.prod.yml logs -f backend --tail=100

# Database query
docker-compose -f docker-compose.prod.yml exec backend python -c "
from app.core.database import async_session_maker
from sqlalchemy import text
import asyncio
async def q():
    async with async_session_maker() as db:
        result = await db.execute(text('SELECT * FROM hospitals LIMIT 5'))
        print(result.fetchall())
asyncio.run(q())
"

# Redis keys
docker-compose -f docker-compose.prod.yml exec redis redis-cli -a \$REDIS_PASSWORD KEYS "medichain:*"

# Check migrations
docker-compose -f docker-compose.prod.yml exec backend alembic current
docker-compose -f docker-compose.prod.yml exec backend alembic history

# Nginx config test
docker-compose -f docker-compose.prod.yml exec nginx nginx -t

# Disk space
docker-compose -f docker-compose.prod.yml exec backend df -h /

# Memory usage
docker stats --no-stream
```

## Quick Start Commands

```bash
# Local development
docker-compose up -d
docker-compose exec backend alembic upgrade head
docker-compose exec backend python scripts/seed_data.py

# Production deployment
./scripts/generate_secrets.py  # Save outputs!
docker-compose -f docker-compose.prod.yml up -d --build
docker-compose -f docker-compose.prod.yml exec backend alembic upgrade head

# Verify deployment
curl -f https://api.medichain.ai/health
curl -f https://app.medichain.ai/

# View logs
docker-compose -f docker-compose.prod.yml logs -f

# Backup
docker-compose -f docker-compose.prod.yml exec backend /app/scripts/backup.sh backup

# Update
docker-compose -f docker-compose.prod.yml pull
docker-compose -f docker-compose.prod.yml up -d
docker-compose -f docker-compose.prod.yml exec backend alembic upgrade head
```