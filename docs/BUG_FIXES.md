# MediChain AI — Bug Fixes & Engineering Changelog

This changelog records every defect identified during the end-to-end audit (`docs/FUNCTIONALITY_AUDIT.md`) and the verified fix applied.

## Critical (P0) Fixes

1. **Transfer Endpoints Never Persisted Changes Over HTTP**
   - **Files**: `backend/app/api/v1/endpoints/transfers.py`, `backend/app/services/redistribution_service.py`
   - **Cause**: `get_db()` does not auto-commit, and `create_transfer`, `approve_transfer`, `reject_transfer`, `dispatch_transfer`, `receive_transfer`, and `cancel_transfer` only called `flush()` without `await db.commit()`. Additionally, `get_transfer` returned expired ORM attributes after commit (`MissingGreenlet` on `transfers.updated_at`).
   - **Fix**: Added explicit `await service.db.commit()` / `rollback()` with domain exception mapping across all transfer mutations, added `populate_existing=True` + full `selectinload` in `RedistributionService.get_transfer()`, and added `involved_hospital_id` SQL filtering in `list_transfers()`.

2. **Transfer Approval Reservation & Recipient Stock Credit Bugs**
   - **File**: `backend/app/services/redistribution_service.py`
   - **Cause**: `approve_transfer()` never reserved donor batch stock; `cancel_transfer()` did not release reservations on approved transfers; `receive_transfer()` incremented `batch.quantity_on_hand += received_qty` on the *donor's* batch ID instead of creating/updating a batch at `transfer.to_hospital_id`; `dispatch_transfer()` failed when stock had been reserved or when optional empty payload was supplied.
   - **Fix**: Reserved donor batch stock inside `approve_transfer()`, released reservations on `cancel_transfer()`, deducted `quantity_on_hand` & released reserved stock on `dispatch_transfer()`, credited/created the recipient hospital's `InventoryBatch` on `receive_transfer()` with damaged/missing unit tracking, and enforced expired/quarantined/recalled batch blocks in `validate_transfer()`.

3. **Transfer Route Shadowing & Frontend Payload Mismatches**
   - **Files**: `backend/app/api/v1/endpoints/transfers.py`, `frontend/src/pages/Redistribution.jsx`, `frontend/src/pages/Transfers.jsx`, `frontend/src/hooks/useRedistribution.js`
   - **Cause**: `GET /{transfer_id}` was declared before `GET /recommendations`, producing HTTP `422`. Frontend sent `quantity` instead of `proposed_quantity`, `{}` on dispatch, `transfer_item_id` + `i.quantity` on receive, and `{ reason }` instead of `{ rejection_reason }` on reject.
   - **Fix**: Moved `/recommendations` and `/validate` before `/{transfer_id}`, aligned all frontend request payloads and UI labels (`proposed_quantity`, `transferable_stock`), added full/partial/damaged/missing delivery modal, and added confirmation modals before workflow state transitions.

4. **StockMovement Model & Batch Receipt Traceability Failures**
   - **Files**: `backend/app/models/inventory.py`, `backend/app/schemas/inventory.py`, `backend/app/services/inventory_service.py`, `backend/app/core/database.py`
   - **Cause**: `StockMovement` lacked `quantity_before`, `quantity_after`, `reason`, `CONSUMPTION`, `EXPIRY`, `RELEASE`, and `INITIAL` enum members; `get_stock_movements()` queried non-existent `StockMovement.deleted_at.is_(None)` (`500`); `create_batch()` created its `RECEIPT` `StockMovement` before `await self.db.flush()` so `batch_id` was `NULL`.
   - **Fix**: Updated `StockMovement` columns/enums + `ensure_schema_columns()` auto-migration, removed `.where(StockMovement.deleted_at.is_(None))`, flushed new batch before writing `RECEIPT` movement, and added row locking (`with_for_update()`) in `adjust_stock()` and `reserve_stock()`.

## High & Medium (P1) Fixes

5. **Forecasting `.dates` & `history_days` Parameter Crashes**
   - **Files**: `backend/app/api/v1/endpoints/forecasting.py`, `backend/app/services/forecasting_service.py`
   - **Fix**: Added `_build_forecast_points()` computing `date.today() + timedelta(days=i+1)` when `dates` is absent, and accepted optional `history_days` in `ForecastingService.assess_stockout_risk()`.

6. **AI Assistant Crash on Network Expiry & Inventory Context**
   - **Files**: `backend/app/services/expiry_service.py`, `backend/app/ai/assistant/fallback.py`
   - **Fix**: Implemented `ExpiryService.get_network_expiry_risks()`, updated `build_expiry_context()` to serialize `ExpiryAnalysisResult` dataclass fields safely, and fixed `build_inventory_context()` to avoid calling `.batches` on `InventorySummaryItem`.

7. **Redistribution Recommendations Crash on New Pairs**
   - **File**: `backend/app/services/redistribution_service.py`
   - **Fix**: Wrapped per-pair `assess_stockout_risk()` in `find_recipients_in_need()` with graceful `ValidationError` fallback so one hospital-medicine pair with `< 30` days of consumption history never breaks the entire recommendations response.

8. **Network Map & Scenario Simulator Crashes**
   - **Files**: `backend/app/schemas/network_map.py`, `backend/app/ai/simulation/runner.py`, `backend/app/schemas/simulation.py`
   - **Fix**: Changed `TransferMapItem.proposal_id` from `str` to `Optional[str] = None`, fixed `_generate_key_findings()` in `runner.py:1097` to iterate `state.hospitals.values()` instead of `hospital_results.values()`, and enabled `ConfigDict(from_attributes=True)` + `RoundedInt` validators on `SimulationResultResponse` models so fractional daily demand projections serialize cleanly.

9. **Global Exception Handlers AttributeError**
   - **File**: `backend/app/main.py`
   - **Fix**: Safely resolved `getattr(exc, "detail", None) or getattr(exc, "message", str(exc))` across all `AppException` handlers instead of assuming `.detail`.

10. **Role & Hospital-Level Isolation Enforcement (`RBAC` + Optional Supabase Auth JWT)**
    - **Files**: `backend/app/models/user.py`, `backend/app/core/security.py`, `backend/app/core/config.py`, `backend/app/api/v1/deps.py`, `backend/app/api/v1/endpoints/hospitals.py`, `inventory.py`, `consumption.py`, `expiry.py`, `forecasting.py`, `analytics.py`, `backend/app/api/v1/procurement.py`, `supabase/migrations/0001_rls_and_schema_sync.sql`
    - **Fix**: Added `UserRole.PROCUREMENT_OFFICER` + default role permission matrix, unified JWT verification supporting both local HS256 and `SUPABASE_JWT_SECRET` tokens, enforced `enforce_hospital_access()` across hospital-bound endpoints, and wrote Supabase Postgres RLS policies.

11. **Missing Settings, User Admin, CSV Import/Export & Frontend Mock Masking**
    - **Files**: `backend/app/api/v1/endpoints/users.py`, `settings.py`, `auth.py`, `inventory.py`, `analytics.py`, `frontend/src/services/api.js`, `frontend/src/hooks/useSettings.js`, `frontend/src/pages/Settings.jsx`, `Inventory.jsx`, `Expiry.jsx`, `Procurement.jsx`, `Analytics.jsx`, `Dashboard.jsx`, `AppLayout.jsx`, `Login.jsx`
    - **Fix**: Added `/users`, `/settings`, `/auth/change-password`, `PATCH /auth/me`, `/inventory/import-csv`, `/inventory/export-csv`, 6 report CSV types, fixed `updateProfileMutation` ReferenceError, gated standalone mock fallback strictly to `VITE_STANDALONE_MODE=true`, simplified all copy to plain English, added clickable Dashboard KPIs, and added the in-app "How It Works" onboarding guide.
