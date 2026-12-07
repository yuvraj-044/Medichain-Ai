# MediChain AI - Testing Strategy

## Testing Pyramid

```
                    ┌─────────────┐
                    │   E2E       │  ← Few, critical paths
                    │  (Playwright)│
               ┌────┴──────┬───────┐
               │           │       │
         ┌─────┴────┐ ┌────┴────┐ ┌─┴────────┐
         │Integration│ │Integration│ │Integration│
         │ (API)     │ │ (Services)│ │ (DB)      │
         │ (Pytest)  │ │ (Pytest)  │ │ (Pytest)  │
      ┌──┴───┬───────┴──┬────┬─────┴──┬───────┴──┐
      │      │          │    │         │          │
┌─────┴┐ ┌───┴──┐ ┌─────┴┐ ┌─┴────┐ ┌──┴───┐ ┌───┴────┐
│ Unit │ │ Unit │ │ Unit │ │ Unit │ │ Unit │ │ Unit   │
│ AI   │ │ Svc  │ │Util  │ │Schema│ │Hook  │ │Comp    │
│(Pytest)│(Pytest)│(Pytest)│(Pytest)│(Vitest)│(Vitest)│
└──────┘ └──────┘ └──────┘ └──────┘ └──────┘ └────────┘
```

## Backend Testing (Pytest)

### Test Structure
```
backend/tests/
├── conftest.py              # Fixtures, test config
├── unit/
│   ├── ai/
│   │   ├── test_forecasting.py
│   │   ├── test_stockout.py
│   │   ├── test_expiry.py
│   │   ├── test_redistribution.py
│   │   └── test_procurement.py
│   ├── services/
│   │   ├── test_inventory_service.py
│   │   ├── test_forecasting_service.py
│   │   └── test_redistribution_service.py
│   ├── utils/
│   │   ├── test_datetime.py
│   │   └── test_validators.py
│   └── schemas/
│       └── test_validation.py
├── integration/
│   ├── api/
│   │   ├── test_auth.py
│   │   ├── test_hospitals.py
│   │   ├── test_medicines.py
│   │   ├── test_inventory.py
│   │   ├── test_consumption.py
│   │   ├── test_forecasting.py
│   │   ├── test_expiry.py
│   │   ├── test_transfers.py
│   │   ├── test_procurement.py
│   │   └── test_simulator.py
│   └── database/
│       ├── test_models.py
│       └── test_migrations.py
├── fixtures/
│   ├── factories.py         # Factory Boy factories
│   ├── sample_data.py       # Realistic test data
│   └── mock_external.py     # Mock external services
└── e2e/
    └── test_critical_flows.py
```

### Conftest.py - Core Fixtures
```python
# backend/tests/conftest.py
import pytest
import pytest_asyncio
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker
from app.main import app
from app.db.session import get_db
from app.models.base import Base
from app.core.config import settings

# Test database
TEST_DATABASE_URL = "postgresql+asyncpg://test:test@localhost/medichain_test"
# Or SQLite for CI: "sqlite+aiosqlite:///./test.db"

engine = create_async_engine(TEST_DATABASE_URL, echo=False)
TestingSessionLocal = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

@pytest_asyncio.fixture(scope="session")
async def db_engine():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)

@pytest_asyncio.fixture
async def db_session(db_engine):
    async with TestingSessionLocal() as session:
        yield session
        await session.rollback()

@pytest_asyncio.fixture
async def client(db_session):
    def override_get_db():
        yield db_session
    app.dependency_overrides[get_db] = override_get_db
    async with AsyncClient(app=app, base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.clear()

# Auth fixtures
@pytest_asyncio.fixture
async def super_admin_token(client):
    # Create super admin, login, return token
    ...

@pytest_asyncio.fixture
async def hospital_manager_token(client, hospital):
    # Create hospital manager for specific hospital
    ...

# Data factories
@pytest.fixture
def hospital_factory(db_session):
    return HospitalFactory(db_session)

@pytest.fixture
def medicine_factory(db_session):
    return MedicineFactory(db_session)

@pytest.fixture
def inventory_factory(db_session):
    return InventoryFactory(db_session)
```

### Unit Tests - AI Algorithms
```python
# backend/tests/unit/ai/test_forecasting.py
import pytest
import numpy as np
from app.ai.forecasting.ensemble import forecast_ensemble, evaluate_forecast
from app.ai.forecasting.moving_average import forecast_sma
from app.ai.forecasting.exponential_smoothing import forecast_holt_winters

class TestForecasting:
    """Test forecasting algorithms with known inputs/outputs."""
    
    # Constant demand
    CONSTANT_SERIES = [10] * 30
    # Linear trend
    TREND_SERIES = [10 + i * 0.5 for i in range(30)]
    # Seasonal (weekly)
    SEASONAL_SERIES = [20 + 5 * np.sin(2 * np.pi * i / 7) for i in range(30)]
    # Noisy
    NOISY_SERIES = [25 + np.random.normal(0, 3) for _ in range(30)]
    
    def test_sma_constant(self):
        result = forecast_sma(self.CONSTANT_SERIES, window=7, horizon=7)
        assert all(abs(r - 10) < 0.01 for r in result)
        assert len(result) == 7
    
    def test_sma_insufficient_data(self):
        result = forecast_sma([10, 20], window=7, horizon=3)
        assert len(result) == 3
        assert all(r == 15 for r in result)  # Average of available
    
    def test_holt_winters_trend(self):
        result = forecast_holt_winters(self.TREND_SERIES, horizon=7)
        assert len(result) == 7
        # Should capture upward trend
        assert result[-1] > result[0]
    
    def test_ensemble_weights_sum_to_one(self):
        result = forecast_ensemble(self.CONSTANT_SERIES, horizon=7)
        assert abs(sum(result.model_weights.values()) - 1.0) < 0.001
    
    def test_ensemble_predictions_positive(self):
        result = forecast_ensemble(self.NOISY_SERIES, horizon=7)
        assert all(p >= 0 for p in result.predictions)
    
    def test_evaluate_forecast_perfect(self):
        actual = [10, 20, 30, 40, 50]
        predicted = [10, 20, 30, 40, 50]
        metrics = evaluate_forecast(actual, predicted)
        assert metrics["mae"] == 0
        assert metrics["rmse"] == 0
        assert metrics["mape"] == 0
    
    def test_evaluate_forecast_known_error(self):
        actual = [100, 100, 100]
        predicted = [110, 110, 110]
        metrics = evaluate_forecast(actual, predicted)
        assert metrics["mae"] == 10
        assert metrics["rmse"] == 10
        assert abs(metrics["mape"] - 10.0) < 0.01
```

```python
# backend/tests/unit/ai/test_stockout.py
import pytest
from app.ai.stockout.calculator import (
    calculate_days_of_supply,
    calculate_stockout_probability
)
from app.ai.stockout.risk_scorer import calculate_stockout_risk_score

class TestStockoutCalculator:
    def test_days_of_supply_exact(self):
        # 100 units, 10/day for 10 days = exactly 10 days
        forecast = [10] * 14
        result = calculate_days_of_supply(100, forecast, safety_stock=0)
        assert abs(result - 10.0) < 0.01
    
    def test_days_of_supply_with_safety(self):
        forecast = [10] * 14
        result = calculate_days_of_supply(100, forecast, safety_stock=20)
        assert abs(result - 8.0) < 0.01
    
    def test_days_of_supply_zero_stock(self):
        forecast = [10] * 14
        result = calculate_days_of_supply(0, forecast)
        assert result == 0
    
    def test_days_of_supply_stock_last_beyond_horizon(self):
        forecast = [10] * 7
        result = calculate_days_of_supply(200, forecast)
        assert result == 7  # Capped at horizon
    
    def test_stockout_probability_certain(self):
        # Demand far exceeds stock
        dist = [(50, 5)] * 7  # Mean 50, std 5 per day
        prob = calculate_stockout_probability(100, dist, safety_stock=0)
        assert prob > 0.99
    
    def test_stockout_probability_impossible(self):
        # Stock far exceeds demand
        dist = [(5, 1)] * 7
        prob = calculate_stockout_probability(500, dist, safety_stock=0)
        assert prob < 0.01

class TestRiskScorer:
    def test_critical_risk(self):
        score = calculate_stockout_risk_score(
            days_of_supply=1,
            stockout_probability=0.95,
            medicine_criticality="CRITICAL",
            forecast_confidence=0.9
        )
        assert score >= 80
    
    def test_minimal_risk(self):
        score = calculate_stockout_risk_score(
            days_of_supply=30,
            stockout_probability=0.01,
            medicine_criticality="LOW",
            forecast_confidence=0.9
        )
        assert score <= 20
    
    def test_criticality_multiplier(self):
        base = calculate_stockout_risk_score(5, 0.5, "MEDIUM", 0.9)
        critical = calculate_stockout_risk_score(5, 0.5, "CRITICAL", 0.9)
        assert critical > base
```

```python
# backend/tests/unit/ai/test_redistribution.py
import pytest
from app.ai.redistribution.optimizer import optimize_transfers
from app.ai.redistribution.matcher import find_eligible_donors, find_recipients_in_need
from app.ai.redistribution.validator import validate_transfer

class TestRedistribution:
    def test_donor_eligibility_protected_stock(self):
        """Donor must maintain protected days of supply."""
        donors = find_eligible_donors(
            medicine_id="med-1",
            recipient_hospital_id="hosp-b",
            required_qty=35,
            hospitals=[hosp_a, hosp_b],
            inventory={...},
            protected_days=7
        )
        # Hospital A has 100 units, daily demand 4, safety 20
        # Protected = 4*7 + 20 = 48
        # Transferable = 100 - 0 - 48 = 52
        assert any(d.hospital_id == "hosp-a" and d.transferable_qty == 52 for d in donors)
    
    def test_recipient_need_calculation(self):
        """Recipient need = lead_time_demand + safety - current."""
        recipients = find_recipients_in_need(...)
        # Hospital A: stock=10, demand=5, lead_time=7, safety=10
        # Need = 5*7 + 10 - 10 = 35
        assert any(r.hospital_id == "hosp-a" and r.required_qty == 35 for r in recipients)
    
    def test_transfer_optimization_matches_example(self):
        """Test the exact example from requirements."""
        proposals = optimize_transfers(donors, recipients, "med-x")
        # Should recommend 35 units from B to A
        assert len(proposals) == 1
        assert proposals[0].total_quantity == 35
        assert proposals[0].from_hospital_id == "hosp-b"
        assert proposals[0].to_hospital_id == "hosp-a"
    
    def test_validation_rejects_expired(self):
        proposal = create_proposal_with_expired_batch()
        result = validate_transfer(proposal)
        assert not result.is_valid
        assert any("expired" in e.lower() for e in result.errors)
    
    def test_validation_rejects_reserved_stock(self):
        proposal = create_proposal_with_reserved_batch()
        result = validate_transfer(proposal)
        assert not result.is_valid
        assert any("reserved" in e.lower() for e in result.errors)
    
    def test_validation_rejects_below_protected(self):
        proposal = create_proposal_donor_below_protected()
        result = validate_transfer(proposal)
        assert not result.is_valid
        assert any("protected" in e.lower() for e in result.errors)
```

### Integration Tests - API
```python
# backend/tests/integration/api/test_transfers.py
import pytest
from httpx import AsyncClient

class TestTransfersAPI:
    @pytest.mark.asyncio
    async def test_create_transfer_proposal(self, client, hospital_manager_token, donor_hospital, recipient_hospital, medicine, batch):
        response = await client.post(
            "/api/v1/transfers",
            json={
                "from_hospital_id": str(donor_hospital.id),
                "to_hospital_id": str(recipient_hospital.id),
                "items": [{"medicine_id": str(medicine.id), "batch_id": str(batch.id), "proposed_quantity": 35}],
                "priority": "HIGH"
            },
            headers={"Authorization": f"Bearer {hospital_manager_token}"}
        )
        assert response.status_code == 201
        data = response.json()["data"]
        assert data["status"] == "PENDING_APPROVAL"
        assert data["validation"]["is_valid"] is True
    
    @pytest.mark.asyncio
    async def test_approve_transfer(self, client, network_admin_token, transfer):
        response = await client.post(
            f"/api/v1/transfers/{transfer.id}/approve",
            headers={"Authorization": f"Bearer {network_admin_token}"}
        )
        assert response.status_code == 200
        assert response.json()["data"]["status"] == "APPROVED"
    
    @pytest.mark.asyncio
    async def test_dispatch_transfer(self, client, pharmacy_staff_token, approved_transfer):
        response = await client.post(
            f"/api/v1/transfers/{approved_transfer.id}/dispatch",
            json={
                "dispatched_items": [{"item_id": str(approved_transfer.items[0].id), "dispatched_quantity": 35}],
                "transport_hours": 2.5
            },
            headers={"Authorization": f"Bearer {pharmacy_staff_token}"}
        )
        assert response.status_code == 200
        assert response.json()["data"]["status"] == "DISPATCHED"
    
    @pytest.mark.asyncio
    async def test_receive_transfer(self, client, pharmacy_staff_token_recipient, dispatched_transfer):
        response = await client.post(
            f"/api/v1/transfers/{dispatched_transfer.id}/receive",
            json={
                "received_items": [{"item_id": str(dispatched_transfer.items[0].id), "received_quantity": 35, "condition": "GOOD"}]
            },
            headers={"Authorization": f"Bearer {pharmacy_staff_token_recipient}"}
        )
        assert response.status_code == 200
        assert response.json()["data"]["status"] == "RECEIVED"
    
    @pytest.mark.asyncio
    async def test_partial_receive(self, client, pharmacy_staff_token_recipient, dispatched_transfer):
        response = await client.post(
            f"/api/v1/transfers/{dispatched_transfer.id}/receive",
            json={
                "received_items": [{"item_id": str(dispatched_transfer.items[0].id), "received_quantity": 30, "condition": "GOOD"}]
            },
            headers={"Authorization": f"Bearer {pharmacy_staff_token_recipient}"}
        )
        assert response.status_code == 200
        assert response.json()["data"]["status"] == "PARTIALLY_RECEIVED"
    
    @pytest.mark.asyncio
    async def test_reject_transfer(self, client, network_admin_token, transfer):
        response = await client.post(
            f"/api/v1/transfers/{transfer.id}/reject",
            json={"rejection_reason": "Donor stock insufficient"},
            headers={"Authorization": f"Bearer {network_admin_token}"}
        )
        assert response.status_code == 200
        assert response.json()["data"]["status"] == "REJECTED"
    
    @pytest.mark.asyncio
    async def test_cannot_approve_own_transfer(self, client, hospital_manager_token, transfer):
        # Hospital manager can't approve
        response = await client.post(
            f"/api/v1/transfers/{transfer.id}/approve",
            headers={"Authorization": f"Bearer {hospital_manager_token}"}
        )
        assert response.status_code == 403
    
    @pytest.mark.asyncio
    async def test_duplicate_approval_prevented(self, client, network_admin_token, approved_transfer):
        response = await client.post(
            f"/api/v1/transfers/{approved_transfer.id}/approve",
            headers={"Authorization": f"Bearer {network_admin_token}"}
        )
        assert response.status_code == 409  # Conflict
```

### Database Tests
```python
# backend/tests/integration/database/test_models.py
import pytest
from sqlalchemy.exc import IntegrityError
from app.models.inventory import InventoryBatch
from app.models.transfer import Transfer, TransferItem

class TestInventoryConstraints:
    @pytest.mark.asyncio
    async def test_reserved_not_exceed_on_hand(self, db_session, hospital, medicine):
        batch = InventoryBatch(
            hospital_id=hospital.id,
            medicine_id=medicine.id,
            batch_number="TEST-001",
            expiry_date=date(2027, 1, 1),
            quantity_on_hand=100,
            quantity_reserved=101  # Invalid!
        )
        db_session.add(batch)
        with pytest.raises(IntegrityError):
            await db_session.commit()
    
    @pytest.mark.asyncio
    async def test_unique_batch_per_hospital_medicine(self, db_session, hospital, medicine):
        batch1 = InventoryBatch(hospital_id=hospital.id, medicine_id=medicine.id, batch_number="BATCH-001", ...)
        batch2 = InventoryBatch(hospital_id=hospital.id, medicine_id=medicine.id, batch_number="BATCH-001", ...)
        db_session.add_all([batch1, batch2])
        with pytest.raises(IntegrityError):
            await db_session.commit()

class TestTransferConstraints:
    @pytest.mark.asyncio
    async def test_different_hospitals(self, db_session, hospital, medicine):
        transfer = Transfer(from_hospital_id=hospital.id, to_hospital_id=hospital.id, ...)
        db_session.add(transfer)
        with pytest.raises(IntegrityError):
            await db_session.commit()
    
    @pytest.mark.asyncio
    async def test_dispatched_not_exceed_proposed(self, db_session, transfer):
        item = TransferItem(transfer_id=transfer.id, medicine_id=medicine.id, proposed_quantity=10, dispatched_quantity=15)
        db_session.add(item)
        with pytest.raises(IntegrityError):
            await db_session.commit()
```

### Frontend Testing (Vitest + React Testing Library)

```javascript
// frontend/src/__tests__/components/StatCard.test.jsx
import { render, screen } from '@testing-library/react'
import { StatCard } from '../components/common/StatCard'

describe('StatCard', () => {
  it('renders value, label, and trend', () => {
    render(<StatCard value={1250} label="Total Medicines" trend={{ value: 5, direction: 'up' }} />)
    expect(screen.getByText('1,250')).toBeInTheDocument()
    expect(screen.getByText('Total Medicines')).toBeInTheDocument()
    expect(screen.getByText('+5%')).toBeInTheDocument()
  })
  
  it('shows negative trend in red', () => {
    render(<StatCard value={100} label="Stockouts" trend={{ value: 10, direction: 'down' }} />)
    const trend = screen.getByText('-10%')
    expect(trend).toHaveClass('text-danger-500')
  })
})

// frontend/src/__tests__/hooks/useHospitals.test.js
import { renderHook, waitFor } from '@testing-library/react'
import { useHospitals } from '../hooks/useHospitals'
import { server } from '../../mocks/server'
import { http, HttpResponse } from 'msw'

describe('useHospitals', () => {
  it('fetches hospitals on mount', async () => {
    const { result } = renderHook(() => useHospitals())
    await waitFor(() => expect(result.current.loading).toBe(false))
    expect(result.current.data).toHaveLength(10)
  })
  
  it('handles error', async () => {
    server.use(
      http.get('/api/v1/hospitals', () => HttpResponse.json({ error: 'SERVER_ERROR' }, { status: 500 }))
    )
    const { result } = renderHook(() => useHospitals())
    await waitFor(() => expect(result.current.error).toBeTruthy())
  })
})
```

### E2E Testing (Playwright)

```typescript
// frontend/tests/e2e/critical-flows.spec.ts
import { test, expect } from '@playwright/test'

test.describe('Critical User Flows', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/login')
    await page.fill('[name="email"]', 'manager@hospital.com')
    await page.fill('[name="password"]', 'password123')
    await page.click('button[type="submit"]')
    await expect(page).toHaveURL('/')
  })

  test('Create and approve transfer', async ({ page }) => {
    // Navigate to redistribution
    await page.click('nav >> text=Redistribution')
    
    // View recommendations
    await expect(page.locator('[data-testid="recommendation-card"]')).toBeVisible()
    
    // Create transfer from recommendation
    await page.click('[data-testid="recommendation-card"]:first-child >> button:has-text("Create Transfer")')
    
    // Fill transfer form
    await page.selectOption('[name="from_hospital_id"]', 'donor-hospital-id')
    await page.selectOption('[name="to_hospital_id"]', 'recipient-hospital-id')
    await page.fill('[name="items.0.proposed_quantity"]', '35')
    await page.click('button:has-text("Create Proposal")')
    
    // Verify proposal created
    await expect(page.locator('text=Transfer proposal created')).toBeVisible()
    
    // Switch to admin user and approve
    await page.click('[data-testid="user-menu"]')
    await page.click('text=Logout')
    
    await page.fill('[name="email"]', 'admin@network.com')
    await page.fill('[name="password"]', 'admin123')
    await page.click('button[type="submit"]')
    
    await page.click('nav >> text=Transfers')
    await page.click('text=PENDING_APPROVAL')
    await page.click('button:has-text("Approve")')
    
    await expect(page.locator('text=Transfer approved')).toBeVisible()
  })

  test('Record consumption and see forecast update', async ({ page }) => {
    await page.click('nav >> text=Consumption')
    await page.click('button:has-text("Record Consumption")')
    
    await page.selectOption('[name="medicine_id"]', 'paracetamol-id')
    await page.fill('[name="quantity"]', '50')
    await page.selectOption('[name="department"]', 'Emergency')
    await page.click('button:has-text("Save")')
    
    await expect(page.locator('text=Consumption recorded')).toBeVisible()
    
    // Check forecasting updated
    await page.click('nav >> text=Forecasting')
    await expect(page.locator('[data-testid="risk-score"]')).toContainText(/\d+/)
  })

  test('Run emergency simulation', async ({ page }) => {
    await page.click('nav >> text=Simulator')
    await page.click('button:has-text("New Scenario")')
    
    await page.fill('[name="name"]', 'Test Pandemic')
    await page.selectOption('[name="config.type"]', 'DEMAND_SURGE')
    await page.fill('[name="config.parameters.demand_multiplier"]', '3')
    await page.fill('[name="config.parameters.duration_days"]', '14')
    await page.click('button:has-text("Create Scenario")')
    
    await page.click('button:has-text("Run Simulation")')
    
    // Wait for completion
    await expect(page.locator('[data-testid="simulation-status"]')).toContainText('COMPLETED', { timeout: 60000 })
    
    // Verify results
    await expect(page.locator('[data-testid="projected-stockouts"]')).toBeVisible()
    await expect(page.locator('[data-testid="recommended-transfers"]')).toBeVisible()
  })
})
```

### Test Data Management

```python
# backend/tests/fixtures/factories.py
import factory
from factory.alchemy import SQLAlchemyModelFactory
from app.models import Hospital, Medicine, InventoryBatch, User

class HospitalFactory(SQLAlchemyModelFactory):
    class Meta:
        model = Hospital
        sqlalchemy_session_persistence = "flush"
    
    name = factory.Sequence(lambda n: f"Hospital {n}")
    hospital_type = factory.Iterator(["GENERAL", "SPECIALTY", "CLINIC"])
    address = factory.Faker("address")
    latitude = factory.Faker("latitude")
    longitude = factory.Faker("longitude")
    bed_capacity = factory.Faker("random_int", min=50, max=1000)
    is_active = True

class MedicineFactory(SQLAlchemyModelFactory):
    class Meta:
        model = Medicine
        sqlalchemy_session_persistence = "flush"
    
    generic_name = factory.Sequence(lambda n: f"Medicine {n}")
    brand_name = factory.Sequence(lambda n: f"Brand {n}")
    strength = "500mg"
    form = "TABLET"
    route = "ORAL"
    category = "GENERAL"
    is_active = True

class InventoryBatchFactory(SQLAlchemyModelFactory):
    class Meta:
        model = InventoryBatch
        sqlalchemy_session_persistence = "flush"
    
    hospital = factory.SubFactory(HospitalFactory)
    medicine = factory.SubFactory(MedicineFactory)
    batch_number = factory.Sequence(lambda n: f"BATCH-{n:06d}")
    expiry_date = factory.Faker("future_date", end_date="+2y")
    quantity_on_hand = factory.Faker("random_int", min=10, max=500)
    quantity_reserved = 0
    unit_cost = factory.Faker("pydecimal", left_digits=3, right_digits=2, positive=True)
```

### CI/CD Test Pipeline

```yaml
# .github/workflows/test.yml
name: Test Suite

on: [push, pull_request]

jobs:
  backend-tests:
    runs-on: ubuntu-latest
    services:
      postgres:
        image: postgres:16
        env:
          POSTGRES_USER: test
          POSTGRES_PASSWORD: test
          POSTGRES_DB: medichain_test
        ports: ["5432:5432"]
        options: >-
          --health-cmd pg_isready
          --health-interval 10s
          --health-timeout 5s
          --health-retries 5
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: { python-version: '3.11' }
      - name: Install dependencies
        run: |
          cd backend
          pip install -r requirements.txt -r requirements-dev.txt
      - name: Run migrations
        run: cd backend && alembic upgrade head
      - name: Run unit tests
        run: cd backend && pytest tests/unit -v --cov=app --cov-report=xml
      - name: Run integration tests
        run: cd backend && pytest tests/integration -v
      - name: Upload coverage
        uses: codecov/codecov-action@v3

  frontend-tests:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with: { node-version: '20', cache: 'npm' }
      - name: Install dependencies
        run: cd frontend && npm ci
      - name: Run unit tests
        run: cd frontend && npm run test:unit -- --coverage
      - name: Run E2E tests
        run: |
          cd frontend
          npm run build
          npm run preview &
          npx playwright install --with-deps
          npx playwright test

  ai-evaluation:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
      - name: Evaluate forecasting models
        run: |
          cd backend
          python scripts/evaluate_models.py --holdout-days 30 --output evaluation_report.json
      - name: Check thresholds
        run: |
          python -c "
          import json
          with open('evaluation_report.json') as f:
              r = json.load(f)
          assert r['ensemble']['mape'] < 25, f'MAPE too high: {r[\"ensemble\"][\"mape\"]}%'
          assert r['ensemble']['mae'] < 0.15 * r['mean_demand'], 'MAE too high'
          "
```

### Coverage Targets
| Layer | Target | Critical Paths |
|-------|--------|----------------|
| Unit (AI) | 95% | All forecasting, stockout, expiry, redistribution functions |
| Unit (Services) | 90% | Business logic, validation, transactions |
| Integration (API) | 85% | All endpoints, auth, permissions |
| Integration (DB) | 80% | Constraints, migrations, queries |
| E2E | 100% | Login, transfer workflow, consumption, simulation |

### Test Commands
```bash
# Backend
cd backend
pytest tests/unit -v                    # Unit only
pytest tests/integration -v             # Integration only
pytest tests/ -v --cov=app              # All with coverage
pytest tests/unit/ai -v                 # AI algorithms only

# Frontend
cd frontend
npm run test:unit                       # Vitest unit tests
npm run test:unit -- --coverage         # With coverage
npm run test:e2e                        # Playwright E2E
npm run test:e2e -- --headed            # Headed mode for debugging

# AI Evaluation
cd backend
python scripts/evaluate_models.py --holdout-days 30
```