# MediChain AI — Testing Guide

## 1. Automated Backend Tests (`pytest`)

Run the full backend unit, smoke, and end-to-end integration test suites (232 tests):

```bash
cd /Users/yuvii/MediChain-Ai/backend
pytest -W ignore -v --tb=short
```

### Targeted Suites
- **API Smoke Test**: `pytest tests/integration/test_api_smoke.py -v`
- **Role Workflows, Lifecycle & Isolation E2E Tests (Tests 1–11 + Supabase JWT hook)**:
  `pytest tests/integration/test_e2e_workflows.py -v`
- **Forecasting Algorithms**: `pytest tests/unit/test_forecasting_algorithms.py -v`
- **Expiry Intelligence**: `pytest tests/test_expiry.py -v`
- **Redistribution & Validation Rules**: `pytest tests/test_redistribution.py -v`
- **Procurement Optimization**: `pytest tests/test_procurement.py -v`
- **Scenario Simulation Isolation**: `pytest tests/test_simulation_scenarios.py -v`
- **AI Decision Assistant**: `pytest tests/test_ai_assistant.py -v`

---

## 2. Automated Frontend Tests (`Vitest` + React Testing Library & Build)

Run component & integration tests:
```bash
cd /Users/yuvii/MediChain-Ai/frontend
npx vitest run
```

Verify production Vite bundle compiles cleanly:
```bash
cd /Users/yuvii/MediChain-Ai/frontend
npm run build
```

---

## 3. Manual End-to-End Test Walkthrough (12 Core Journeys)

1. **System Administrator (`superadmin@medichain.ai`)**: Open Dashboard -> click **Hospitals**, **Medicine Inventory**, and **Medicines Running Out** KPI cards -> confirm filtered pages load live DB counts.
2. **Inventory Manager (`pharmacist@medichain.ai`)**: Open **Medicine Inventory** -> click **Add Batch** -> click **Record Usage** -> switch to **Stock Movement History** tab and verify `RECEIPT` & `CONSUMPTION` audit rows.
3. **Hospital Administrator (`hospitalmgr@medichain.ai`)**: Open **Transfers** -> locate pending transfer from City General Hospital -> click **Approve** and confirm reservation dialog.
4. **Dispatch & Partial/Full Delivery**: Open an **Approved** transfer -> click **Dispatch** -> sign in as receiving hospital user (or System Admin) -> click **Confirm Delivery** -> verify partial or full delivery updates recipient batch and does not credit donor.
5. **Expiry Watchlist (`Expiry`)**: Click **Expiring Within 30d** quick card -> inspect batch modal -> check **Already Expired** shows quarantine/non-transferable notice.
6. **Recommended Purchases (`Procurement`)**: Click **A vs B** on a recommendation to compare Full Purchase vs Redistribute First -> click **Draft PO** -> approve/cancel with confirmation prompt.
7. **What-If Simulator (`Simulator`)**: Run `Sustained Demand Increase (Pandemic Wave)` -> compare before/after shortages -> confirm **Medicine Inventory** quantities remain identical.
8. **Procurement Officer (`procurement@medichain.ai`)**: Verify **Recommended Purchases** and suppliers load cleanly while cross-hospital inventory mutation and foreign hospital inspection return `403`.
9. **Unauthorized Isolation**: Using `pharmacist@medichain.ai` or `hospitalmgr@medichain.ai`, request `/api/v1/inventory/hospitals/<other_hospital_id>` and verify HTTP `403 Forbidden`.
10. **Logout Protection**: Open user menu -> **Sign Out** -> navigate to `/inventory` -> verify immediate redirect to `/login`.
11. **Validation**: Submit `-5` quantity in **Record Usage** or `< 10` char reason when rejecting a transfer -> verify inline/server validation errors appear cleanly.
12. **How It Works & CSV Reports**: Click **How It Works** in top header, export **Inventory CSV**, and test **Reports** CSV downloads.
