# MediChain AI - Backend Architecture

## Tech Stack
- **Framework**: FastAPI (Python 3.11+)
- **ORM**: SQLAlchemy 2.0 (async)
- **Validation**: Pydantic v2
- **Migrations**: Alembic
- **Database**: PostgreSQL (asyncpg), SQLite for local dev
- **Auth**: JWT (python-jose), bcrypt (passlib)
- **Background Tasks**: FastAPI BackgroundTasks / Celery (optional)
- **WebSockets**: FastAPI WebSocket support
- **Testing**: Pytest + pytest-asyncio + httpx

## Project Structure
```
backend/
├── app/
│   ├── api/
│   │   ├── v1/                    # API version 1 endpoints
│   │   │   ├── endpoints/         # Route handlers per resource
│   │   │   │   ├── auth.py
│   │   │   │   ├── hospitals.py
│   │   │   │   ├── medicines.py
│   │   │   │   ├── inventory.py
│   │   │   │   ├── consumption.py
│   │   │   │   ├── forecasting.py
│   │   │   │   ├── expiry.py
│   │   │   │   ├── redistribution.py
│   │   │   │   ├── procurement.py
│   │   │   │   ├── simulator.py
│   │   │   │   ├── network_map.py
│   │   │   │   ├── analytics.py
│   │   │   │   └── imports.py
│   │   │   ├── router.py          # API router aggregation
│   │   │   └── deps.py            # Dependency injection
│   │   ├── core/                  # Core configuration
│   │   │   ├── config.py          # Settings via Pydantic Settings
│   │   │   ├── security.py        # JWT, password hashing, permissions
│   │   │   ├── database.py        # DB session, engine
│   │   │   ├── exceptions.py      # Custom exceptions
│   │   │   └── middleware.py      # Request logging, CORS, error handling
│   │   └── models/                # SQLAlchemy models
│   │       ├── base.py            # Base model, mixins
│   │       ├── hospital.py
│   │       ├── medicine.py
│   │       ├── inventory.py
│   │       ├── consumption.py
│   │       ├── transfer.py
│   │       ├── procurement.py
│   │       ├── simulation.py
│   │       └── user.py
│   ├── schemas/                   # Pydantic schemas (request/response)
│   │   ├── auth.py
│   │   ├── hospital.py
│   │   ├── medicine.py
│   │   ├── inventory.py
│   │   ├── consumption.py
│   │   ├── forecasting.py
│   │   ├── expiry.py
│   │   ├── redistribution.py
│   │   ├── procurement.py
│   │   ├── simulator.py
│   │   ├── network_map.py
│   │   ├── analytics.py
│   │   └── common.py              # Pagination, error responses
│   ├── services/                  # Business logic layer
│   │   ├── auth_service.py
│   │   ├── hospital_service.py
│   │   ├── medicine_service.py
│   │   ├── inventory_service.py
│   │   ├── consumption_service.py
│   │   ├── forecasting_service.py
│   │   ├── expiry_service.py
│   │   ├── redistribution_service.py
│   │   ├── procurement_service.py
│   │   ├── simulator_service.py
│   │   ├── network_map_service.py
│   │   ├── analytics_service.py
│   │   └── import_export_service.py
│   ├── ai/                        # AI/ML algorithms (separate from services)
│   │   ├── forecasting/
│   │   │   ├── base.py            # Base forecaster interface
│   │   │   ├── moving_average.py
│   │   │   ├── exponential_smoothing.py
│   │   │   ├── arima_model.py
│   │   │   └── ensemble.py
│   │   ├── stockout/
│   │   │   ├── calculator.py
│   │   │   └── risk_scorer.py
│   │   ├── expiry/
│   │   │   ├── analyzer.py
│   │   │   └── risk_scorer.py
│   │   ├── redistribution/
│   │   │   ├── optimizer.py       # Transfer optimization
│   │   │   ├── matcher.py         # Donor-recipient matching
│   │   │   └── validator.py       # Transfer validation
│   │   ├── procurement/
│   │   │   ├── planner.py
│   │   │   └── optimizer.py
│   │   └── explanation/
│   │       └── generator.py       # Natural language explanations
│   ├── utils/                     # Utilities
│   │   ├── datetime.py
│   │   ├── pagination.py
│   │   ├── csv_parser.py
│   │   └── validators.py
│   ├── db/
│   │   ├── session.py             # Async session management
│   │   └── init_db.py             # Database initialization
│   └── main.py                    # FastAPI app factory
├── alembic/
│   ├── versions/
│   ├── env.py
│   └── script.py.mako
├── tests/
│   ├── unit/
│   ├── integration/
│   ├── fixtures/
│   └── conftest.py
├── scripts/
│   ├── seed_data.py
│   └── run_migrations.py
├── requirements.txt
├── requirements-dev.txt
├── pyproject.toml
├── .env.example
└── Dockerfile
```

## Architecture Principles

### 1. Layer Separation
```
API Routes (endpoints/) 
    → Dependencies (deps.py)
    → Services (services/) 
    → AI Algorithms (ai/)
    → Database Models (models/)
    → Schemas (schemas/)
```
- Routes: HTTP handling, serialization, validation delegation
- Services: Business logic, transactions, orchestration
- AI: Pure algorithms, deterministic, testable in isolation
- Models: Data persistence only
- Schemas: Request/response contracts

### 2. Dependency Injection
- `get_db`: Async database session
- `get_current_user`: Authenticated user
- `require_permission`: Role-based access control
- `get_forecasting_service`: Service instances

### 3. Async First
- All DB operations async (asyncpg)
- Background tasks for heavy operations
- WebSocket support for real-time updates

### 4. Error Handling
```python
# Custom exceptions
class NotFoundError(AppException): status_code = 404
class ValidationError(AppException): status_code = 422
class BusinessRuleError(AppException): status_code = 409
class UnauthorizedError(AppException): status_code = 401
class ForbiddenError(AppException): status_code = 403

# Global exception handler returns:
{
  "error": "ERROR_CODE",
  "message": "Human readable message",
  "details": {}  # Optional field-level errors
}
```

## API Design Conventions

### RESTful Endpoints
| Resource | List | Create | Get | Update | Delete |
|----------|------|--------|-----|--------|--------|
| Hospitals | GET /hospitals | POST /hospitals | GET /hospitals/{id} | PATCH /hospitals/{id} | DELETE /hospitals/{id} |
| Medicines | GET /medicines | POST /medicines | GET /medicines/{id} | PATCH /medicines/{id} | DELETE /medicines/{id} |
| Inventory | GET /inventory | - | GET /inventory/{id} | PATCH /inventory/{id} | - |
| Transfers | GET /transfers | POST /transfers | GET /transfers/{id} | PATCH /transfers/{id} | - |

### Query Parameters
- Pagination: `?page=1&size=20` (default size 20, max 100)
- Filtering: `?field=value&field__in=val1,val2&field__gte=10`
- Sorting: `?sort=field,-other_field`
- Search: `?search=query`

### Response Formats
```python
# Single resource
{ "data": {...}, "meta": {} }

# Collection
{ "data": [...], "meta": { "page": 1, "size": 20, "total": 100, "pages": 5 } }

# Error
{ "error": "VALIDATION_ERROR", "message": "Invalid input", "details": { "field": "error" } }
```

## Business Logic Services

### InventoryService
- `get_stock_level(hospital_id, medicine_id)` → available, reserved, total
- `reserve_stock(hospital_id, medicine_id, quantity, reason)` → reservation record
- `release_reservation(reservation_id)` → release reserved qty
- `adjust_stock(hospital_id, medicine_id, batch_id, quantity, movement_type)` → transactional
- `get_batches_for_transfer(hospital_id, medicine_id, qty, max_expiry_days)` → FEFO batches

### ForecastingService
- `generate_forecast(hospital_id, medicine_id, horizon_days, model)` → ForecastResult
- `evaluate_models(hospital_id, medicine_id)` → ModelComparison
- `get_stockout_risk(hospital_id, medicine_id, horizon_days)` → RiskAssessment

### RedistributionService
- `find_surplus_hospitals(medicine_id, exclude_hospital_ids)` → List[SurplusHospital]
- `find_deficit_hospitals(medicine_id, risk_threshold)` → List[DeficitHospital]
- `match_donor_recipient(donor, recipient, medicine_id)` → TransferProposal
- `validate_transfer(proposal)` → ValidationResult
- `create_transfer_proposal(proposal)` → Transfer
- `approve_transfer(transfer_id, user_id)` → Transfer
- `dispatch_transfer(transfer_id, user_id, dispatched_batches)` → Transfer
- `receive_transfer(transfer_id, user_id, received_batches)` → Transfer

### ProcurementService
- `generate_procurement_plan(hospital_ids, horizon_days)` → ProcurementPlan
- `optimize_order_quantities(plan, budget_constraint)` → OptimizedPlan
- `create_purchase_orders(plan)` → List[PurchaseOrder]

### SimulatorService
- `create_scenario(config)` → Scenario
- `run_simulation(scenario_id)` → SimulationResult
- `get_simulation_state(scenario_id)` → SimulationState
- `reset_simulation(scenario_id)` → void

## Authentication & Authorization

### Roles
- `SUPER_ADMIN`: Full system access, user management
- `NETWORK_ADMIN`: All hospitals, transfers, procurement, settings
- `HOSPITAL_MANAGER`: Own hospital inventory, transfers, consumption
- `PHARMACY_STAFF`: Inventory operations, consumption recording
- `VIEWER`: Read-only dashboard access

### Permissions Matrix
| Action | Super Admin | Network Admin | Hospital Manager | Pharmacy Staff | Viewer |
|--------|-------------|---------------|------------------|----------------|--------|
| Manage Users | ✓ | ✗ | ✗ | ✗ | ✗ |
| Manage Hospitals | ✓ | ✓ | ✗ | ✗ | ✗ |
| Manage Medicines | ✓ | ✓ | ✗ | ✗ | ✗ |
| View All Inventory | ✓ | ✓ | Own | Own | ✓ |
| Record Consumption | ✓ | ✓ | Own | Own | ✗ |
| Create Transfers | ✓ | ✓ | Own (as donor) | ✗ | ✗ |
| Approve Transfers | ✓ | ✓ | ✗ | ✗ | ✗ |
| Dispatch/Receive | ✓ | ✓ | Own | Own | ✗ |
| Procurement Planning | ✓ | ✓ | Own | ✗ | ✗ |
| Run Simulations | ✓ | ✓ | ✗ | ✗ | ✗ |
| View Analytics | ✓ | ✓ | Own | Own | ✓ |
| Import/Export | ✓ | ✓ | Own | ✗ | ✗ |

### JWT Token Structure
```json
{
  "sub": "user_id",
  "email": "user@hospital.com",
  "role": "HOSPITAL_MANAGER",
  "hospital_id": "hospital_uuid",
  "permissions": ["inventory:read", "inventory:write"],
  "exp": 1234567890,
  "iat": 1234567890,
  "type": "access"
}
```

## Background Tasks
- Forecast model retraining (daily)
- Expiry alert generation (daily)
- Procurement plan generation (weekly)
- Simulation cleanup (expired scenarios)
- CSV import processing (async)

## WebSocket Events
- `inventory.updated` → { hospital_id, medicine_id, new_levels }
- `transfer.status_changed` → { transfer_id, status, timestamp }
- `forecast.generated` → { hospital_id, medicine_id, forecast }
- `alert.created` → { alert_type, severity, message }

## Configuration (Pydantic Settings)
```python
class Settings(BaseSettings):
    # Database
    DATABASE_URL: str = "postgresql+asyncpg://user:pass@localhost/medichain"
    DATABASE_ECHO: bool = False
    
    # Auth
    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 480  # 8 hours
    REFRESH_TOKEN_EXPIRE_DAYS: int = 30
    
    # CORS
    CORS_ORIGINS: List[str] = ["http://localhost:5173"]
    
    # AI
    FORECAST_HORIZON_DAYS: List[int] = [7, 14, 30, 60, 90]
    STOCKOUT_RISK_THRESHOLDS: Dict[str, float] = {"critical": 0.8, "high": 0.6, "medium": 0.4, "low": 0.2}
    PROTECTED_DAYS_OF_SUPPLY: int = 7
    
    # Simulation
    SIMULATION_MAX_DURATION_DAYS: int = 90
    SIMULATION_CLEANUP_HOURS: int = 24
    
    # File Upload
    MAX_CSV_SIZE_MB: int = 10
    ALLOWED_CSV_COLUMNS: List[str] = [...]
    
    class Config:
        env_file = ".env"
        case_sensitive = True
```

## Testing Strategy
- **Unit**: Services, AI algorithms (mock DB)
- **Integration**: API endpoints (test DB)
- **Fixtures**: Factories for all models
- **Async**: pytest-asyncio for async tests