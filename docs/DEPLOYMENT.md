# MediChain AI - Deployment Guide

## Environments

### Local Development
- **Frontend**: `http://localhost:5173` (Vite dev server)
- **Backend**: `http://localhost:8000` (FastAPI + Uvicorn)
- **Database**: SQLite (`medichain_dev.db`) or PostgreSQL (Docker)
- **Redis**: Optional (for caching, sessions)

### Staging
- **Frontend**: `https://staging.medichain.ai` (Vercel/Netlify/Cloudflare Pages)
- **Backend**: `https://staging-api.medichain.ai` (Fly.io/Render/Railway/K8s)
- **Database**: PostgreSQL (managed)
- **Redis**: Managed instance

### Production
- **Frontend**: `https://app.medichain.ai` (CDN + static hosting)
- **Backend**: `https://api.medichain.ai` (K8s/ECS/Cloud Run)
- **Database**: PostgreSQL (managed, HA, backups)
- **Redis**: Managed cluster
- **Monitoring**: Datadog/Grafana/Prometheus
- **Logging**: ELK/Loki/CloudWatch

## Prerequisites

### System Requirements
- **Python**: 3.11+
- **Node.js**: 20+ (LTS)
- **PostgreSQL**: 15+ (or 16+)
- **Redis**: 7+ (optional for local)
- **Docker**: 24+ (for containerized deployment)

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

# Start server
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
- Backend API: http://localhost:8000/docs
- Health check: http://localhost:8000/health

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

### Backend Dockerfile
```dockerfile
# backend/Dockerfile
FROM python:3.11-slim

WORKDIR /app

# System dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc libpq-dev curl && \
    rm -rf /var/lib/apt/lists/*

# Python dependencies
COPY requirements.txt requirements-dev.txt ./
RUN pip install --no-cache-dir -r requirements.txt

# Application code
COPY app/ ./app/
COPY alembic/ ./alembic/
COPY alembic.ini ./

# Non-root user
RUN useradd -m -u 1000 appuser && chown -R appuser:appuser /app
USER appuser

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### Frontend Dockerfile
```dockerfile
# frontend/Dockerfile
FROM node:20-alpine AS builder

WORKDIR /app
COPY package*.json ./
RUN npm ci

COPY . .
RUN npm run build

FROM nginx:alpine
COPY --from=builder /app/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf
EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
```

### Docker Compose (Local Full Stack)
```yaml
# docker-compose.yml
version: '3.8'

services:
  postgres:
    image: postgres:16
    environment:
      POSTGRES_USER: medichain
      POSTGRES_PASSWORD: medichain
      POSTGRES_DB: medichain_dev
    volumes:
      - postgres_data:/var/lib/postgresql/data
    ports:
      - "5432:5432"
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U medichain"]
      interval: 10s
      timeout: 5s
      retries: 5

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
    volumes:
      - redis_data:/data

  backend:
    build: ./backend
    environment:
      DATABASE_URL: postgresql+asyncpg://medichain:medichain@postgres:5432/medichain_dev
      REDIS_URL: redis://redis:6379/0
      SECRET_KEY: ${SECRET_KEY:-dev-secret-change-in-production}
      CORS_ORIGINS: '["http://localhost:5173", "http://localhost:3000"]'
    ports:
      - "8000:8000"
    depends_on:
      postgres:
        condition: service_healthy
      redis:
        condition: service_started
    volumes:
      - ./backend/app:/app/app  # Hot reload

  frontend:
    build: ./frontend
    ports:
      - "5173:80"
    depends_on:
      - backend
    environment:
      VITE_API_BASE_URL: http://localhost:8000/api/v1

volumes:
  postgres_data:
  redis_data:
```

## Production Deployment

### Option 1: Kubernetes (Recommended for Scale)

#### Namespace & Config
```yaml
# k8s/namespace.yaml
apiVersion: v1
kind: Namespace
metadata:
  name: medichain
---
# k8s/configmap.yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: medichain-config
  namespace: medichain
data:
  DATABASE_URL: "postgresql+asyncpg://$(DB_USER):$(DB_PASS)@postgres:5432/medichain"
  REDIS_URL: "redis://redis:6379/0"
  CORS_ORIGINS: '["https://app.medichain.ai"]'
  LOG_LEVEL: "INFO"
---
# k8s/secret.yaml (apply via sealed-secrets or external-secrets)
apiVersion: v1
kind: Secret
metadata:
  name: medichain-secrets
  namespace: medichain
type: Opaque
stringData:
  SECRET_KEY: "generate-with-openssl-rand-hex-32"
  DB_USER: "medichain"
  DB_PASS: "strong-random-password"
```

#### Backend Deployment
```yaml
# k8s/backend-deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: medichain-backend
  namespace: medichain
spec:
  replicas: 3
  selector:
    matchLabels:
      app: medichain-backend
  template:
    metadata:
      labels:
        app: medichain-backend
    spec:
      containers:
      - name: backend
        image: medichain/backend:latest
        ports:
        - containerPort: 8000
        envFrom:
        - configMapRef:
            name: medichain-config
        - secretRef:
            name: medichain-secrets
        resources:
          requests:
            memory: "256Mi"
            cpu: "250m"
          limits:
            memory: "512Mi"
            cpu: "500m"
        livenessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 10
          periodSeconds: 30
        readinessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 5
          periodSeconds: 10
---
apiVersion: v1
kind: Service
metadata:
  name: medichain-backend
  namespace: medichain
spec:
  selector:
    app: medichain-backend
  ports:
  - port: 8000
    targetPort: 8000
```

#### Frontend Deployment
```yaml
# k8s/frontend-deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: medichain-frontend
  namespace: medichain
spec:
  replicas: 3
  selector:
    matchLabels:
      app: medichain-frontend
  template:
    metadata:
      labels:
        app: medichain-frontend
    spec:
      containers:
      - name: frontend
        image: medichain/frontend:latest
        ports:
        - containerPort: 80
        resources:
          requests:
            memory: "64Mi"
            cpu: "50m"
          limits:
            memory: "128Mi"
            cpu: "100m"
---
apiVersion: v1
kind: Service
metadata:
  name: medichain-frontend
  namespace: medichain
spec:
  selector:
    app: medichain-frontend
  ports:
  - port: 80
    targetPort: 80
```

#### Ingress
```yaml
# k8s/ingress.yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: medichain-ingress
  namespace: medichain
  annotations:
    cert-manager.io/cluster-issuer: "letsencrypt-prod"
    nginx.ingress.kubernetes.io/rate-limit: "1000"
    nginx.ingress.kubernetes.io/proxy-body-size: "10m"
spec:
  ingressClassName: nginx
  tls:
  - hosts:
    - api.medichain.ai
    - app.medichain.ai
    secretName: medichain-tls
  rules:
  - host: api.medichain.ai
    http:
      paths:
      - path: /
        pathType: Prefix
        backend:
          service:
            name: medichain-backend
            port:
              number: 8000
  - host: app.medichain.ai
    http:
      paths:
      - path: /
        pathType: Prefix
        backend:
          service:
            name: medichain-frontend
            port:
              number: 80
```

#### Database (Managed Service)
```yaml
# Use managed PostgreSQL (Cloud SQL, RDS, Neon, Supabase, etc.)
# Example: Cloud SQL Proxy sidecar for private connection
```

### Option 2: Platform-as-a-Service (Fly.io, Render, Railway)

#### Fly.io (Backend)
```toml
# fly.toml (backend)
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

#### Render (Backend)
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
```

#### Vercel (Frontend)
```json
// vercel.json
{
  "buildCommand": "npm run build",
  "outputDirectory": "dist",
  "framework": "vite",
  "rewrites": [
    { "source": "/(.*)", "destination": "/index.html" }
  ],
  "headers": [
    {
      "source": "/(.*)",
      "headers": [
        { "key": "X-Content-Type-Options", "value": "nosniff" },
        { "key": "X-Frame-Options", "value": "DENY" },
        { "key": "Referrer-Policy", "value": "strict-origin-when-cross-origin" }
      ]
    }
  ]
}
```

### Option 3: Docker Compose (Single VM)
```bash
# Production docker-compose
docker-compose -f docker-compose.yml -f docker-compose.prod.yml up -d

# docker-compose.prod.yml
version: '3.8'
services:
  backend:
    image: medichain/backend:v1.0.0
    environment:
      - DATABASE_URL=postgresql+asyncpg://user:pass@db:5432/medichain
      - SECRET_KEY=${SECRET_KEY}
    deploy:
      resources:
        limits:
          memory: 1G
    restart: unless-stopped

  frontend:
    image: medichain/frontend:v1.0.0
    restart: unless-stopped

  nginx:
    image: nginx:alpine
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx.prod.conf:/etc/nginx/nginx.conf
      - ./certs:/etc/nginx/certs
    restart: unless-stopped

  db:
    image: postgres:16
    environment:
      POSTGRES_DB: medichain
      POSTGRES_USER: medichain
      POSTGRES_PASSWORD_FILE: /run/secrets/db_password
    volumes:
      - pgdata:/var/lib/postgresql/data
    secrets:
      - db_password
    restart: unless-stopped

secrets:
  db_password:
    file: ./secrets/db_password.txt

volumes:
  pgdata:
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
      - name: Login to Registry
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
          tags: ghcr.io/${{ github.repository }}/frontend:${{ github.sha }}

  deploy-staging:
    needs: [build-backend, build-frontend]
    runs-on: ubuntu-latest
    environment: staging
    steps:
      - name: Deploy to staging
        run: |
          # Update staging deployment with new images
          kubectl set image deployment/medichain-backend \
            backend=ghcr.io/${{ github.repository }}/backend:${{ github.sha }} \
            -n medichain-staging
          kubectl set image deployment/medichain-frontend \
            frontend=ghcr.io/${{ github.repository }}/frontend:${{ github.sha }} \
            -n medichain-staging
          kubectl rollout status deployment/medichain-backend -n medichain-staging
          kubectl rollout status deployment/medichain-frontend -n medichain-staging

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
          kubectl set image deployment/medichain-frontend \
            frontend=ghcr.io/${{ github.repository }}/frontend:${{ github.sha }} \
            -n medichain
          kubectl rollout status deployment/medichain-backend -n medichain
          kubectl rollout status deployment/medichain-frontend -n medichain
```

## Environment Variables Reference

### Backend (.env)
```bash
# Application
APP_NAME=MediChain AI
APP_ENV=production  # development, staging, production
DEBUG=false
LOG_LEVEL=INFO

# Database
DATABASE_URL=postgresql+asyncpg://user:pass@host:5432/medichain
DATABASE_POOL_SIZE=20
DATABASE_MAX_OVERFLOW=10

# Redis
REDIS_URL=redis://host:6379/0

# Auth
SECRET_KEY=your-256-bit-secret-key-here
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=480
REFRESH_TOKEN_EXPIRE_DAYS=30

# CORS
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

# External Services (optional)
SENTRY_DSN=
DATADOG_API_KEY=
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

# Analytics (optional)
VITE_GA_ID=
VITE_SENTRY_DSN=
```

## Database Migrations

### Running Migrations
```bash
# Local
cd backend
alembic upgrade head

# Production (via CI/CD or manual)
# Option 1: Init container
kubectl run migrate --image=medichain/backend:v1.0.0 --rm -i --restart=Never -- alembic upgrade head

# Option 2: Sidecar pattern in deployment
# Option 3: Separate migration job
```

### Creating Migrations
```bash
# After model changes
alembic revision --autogenerate -m "Add expiry_alert_threshold column"

# Review generated file in alembic/versions/
# Apply
alembic upgrade head
```

## Monitoring & Observability

### Health Checks
```python
# Backend: /health
{
  "status": "healthy",
  "version": "1.0.0",
  "checks": {
    "database": "healthy",
    "redis": "healthy",
    "disk_space": "healthy"
  }
}
```

### Key Metrics
- **API**: Latency (p50, p95, p99), error rate, throughput
- **Database**: Connection pool, query latency, deadlocks
- **Business**: Active hospitals, transfers/day, forecast accuracy, stockout events
- **System**: CPU, memory, disk, network

### Alerting Rules
```yaml
# Critical alerts
- alert: APIHighErrorRate
  expr: rate(http_requests_total{status=~"5.."}[5m]) > 0.05
  for: 2m

- alert: DatabaseConnectionsHigh
  expr: pg_stat_database_numbackends / pg_settings_max_connections > 0.8
  for: 5m

- alert: StockoutRiskCritical
  expr: count(stockout_risk_score > 80) > 0
  for: 1m
```

## Backup & Disaster Recovery

### Database Backups
- **Frequency**: Continuous (WAL-G) + Daily full
- **Retention**: 30 days daily, 12 months monthly, 7 years yearly
- **Testing**: Monthly restore test to staging
- **RPO**: < 1 minute (WAL-G)
- **RTO**: < 30 minutes

### Application State
- **Stateless**: Backend/frontend stateless (sessions in Redis)
- **Config**: GitOps (all config in repo)
- **Secrets**: External secret manager

### DR Plan
1. Detect failure (monitoring alert)
2. Assess scope (single region vs multi-region)
3. Failover to standby (DNS switch, 5 min)
4. Verify data integrity
5. Communicate status
6. Post-incident review

## Rollback Procedures

### Backend Rollback
```bash
# Kubernetes
kubectl rollout undo deployment/medichain-backend -n medichain

# Docker Compose
docker-compose pull backend:v1.0.0  # Previous tag
docker-compose up -d backend

# Verify
curl https://api.medichain.ai/health
```

### Frontend Rollback
```bash
# Vercel/Netlify: Instant rollback via dashboard
# Kubernetes: Same as backend
# Docker: Same as backend
```

### Database Rollback
```bash
# Alembic downgrade (if safe)
alembic downgrade -1

# Point-in-time recovery (preferred)
# Use managed service PITR
```

## Performance Tuning

### Database
```sql
-- Indexes (already in schema)
-- Connection pooling
-- Read replicas for analytics queries
-- Partitioning for large tables (stock_movements, consumption)
```

### Caching Strategy
```python
# Redis caching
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
- Compression (gzip/brotli)
- Connection pooling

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

### Debug Commands
```bash
# Backend logs
kubectl logs -n medichain -l app=medichain-backend --tail=100 -f

# Database query
kubectl exec -n medichain deploy/medichain-backend -- python -c "
from app.db.session import get_db
from sqlalchemy import text
async for db in get_db():
    result = await db.execute(text('SELECT * FROM hospitals LIMIT 5'))
    print(result.fetchall())
"

# Redis keys
kubectl exec -n medichain deploy/redis -- redis-cli KEYS "medichain:*"

# Check migrations
alembic current
alembic history
```