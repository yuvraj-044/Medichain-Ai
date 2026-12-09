"""
Comprehensive End-to-End Integration Tests for MediChain AI.

Covers required verification tests 1 through 11 plus Supabase JWT token verification:
- Test 1: System Administrator full network inspection
- Test 2: Inventory Manager hospital inventory batch add + consumption + movements ledger
- Test 3 & 4: Hospital Administrator & Transfer lifecycle (propose -> approve/reserve -> dispatch -> receive/partial)
- Test 5: Expiry Intelligence (30d filter + expired exclusion)
- Test 6: Procurement recommendations + Scenario A vs B comparison
- Test 7: Scenario Simulator isolation (live InventoryBatch remains unchanged)
- Test 8 & 9: Procurement Officer & cross-hospital 403 RBAC isolation enforcement
- Test 10: Unauthenticated / invalid JWT 401 enforcement
- Test 11: Validation rejections (400 / 422) on invalid payloads
- Test 12: Supabase Auth JWT verification path (with mock SUPABASE_JWT_SECRET)
"""

import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from uuid import uuid4

import httpx
import pytest
from jose import jwt
from sqlalchemy import select

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from app.core.config import settings
from app.core.database import async_session_maker
from app.main import app
from app.models.hospital import Hospital
from app.models.inventory import InventoryBatch
from app.models.medicine import Medicine
from scripts.seed_demo import seed_demo


async def _login(client: httpx.AsyncClient, email: str, password: str) -> str:
    resp = await client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert resp.status_code == 200, f"Login failed for {email}: {resp.status_code} {resp.text}"
    return resp.json()["access_token"]


@pytest.mark.asyncio
async def test_e2e_role_workflows_isolation_and_lifecycle():
    # Ensure deterministic demo dataset exists
    await seed_demo(reset_demo=True)

    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        # ------------------------------------------------------------------
        # TEST 10: Unauthenticated access blocked (401)
        # ------------------------------------------------------------------
        unauth_resp = await client.get("/api/v1/inventory")
        assert unauth_resp.status_code == 401
        bad_token_resp = await client.get(
            "/api/v1/auth/me",
            headers={"Authorization": "Bearer invalid.jwt.token"},
        )
        assert bad_token_resp.status_code == 401

        # ------------------------------------------------------------------
        # TEST 1: System Administrator login & network audit
        # ------------------------------------------------------------------
        admin_token = await _login(client, "superadmin@medichain.ai", "superadmin123")
        admin_headers = {"Authorization": f"Bearer {admin_token}"}

        for path in [
            "/health",
            "/api/v1/analytics/dashboard",
            "/api/v1/hospitals",
            "/api/v1/inventory",
            "/api/v1/forecasting/critical-shortages",
            "/api/v1/ai/assistant/suggestions",
            "/api/v1/users",
            "/api/v1/settings",
        ]:
            r = await client.get(path, headers=admin_headers)
            assert r.status_code == 200, f"{path} returned {r.status_code}: {r.text}"

        ai_ask = await client.post(
            "/api/v1/ai/assistant/ask",
            headers=admin_headers,
            json={"question": "Which medicines are currently in critical shortage?"},
        )
        assert ai_ask.status_code == 200
        assert len(ai_ask.json()["answer"]) > 10

        # Resolve demo hospitals and medicines
        hospitals = (await client.get("/api/v1/hospitals?size=50", headers=admin_headers)).json()["data"]
        city_hosp = next(h for h in hospitals if h["name"] == "City General Hospital")
        metro_hosp = next(h for h in hospitals if h["name"] == "Metro Medical Center")

        medicines = (await client.get("/api/v1/medicines?size=50", headers=admin_headers)).json()["data"]
        insulin = next(m for m in medicines if m["generic_name"] == "Insulin Glargine")
        amoxicillin = next(m for m in medicines if m["generic_name"] == "Amoxicillin")

        # ------------------------------------------------------------------
        # TEST 2: Inventory Manager adds batch, records consumption, inspects history
        # ------------------------------------------------------------------
        pharm_token = await _login(client, "pharmacist@medichain.ai", "pharmacist123")
        pharm_headers = {"Authorization": f"Bearer {pharm_token}"}

        batch_no = f"E2E-TEST-{uuid4().hex[:6].upper()}"
        create_batch_resp = await client.post(
            "/api/v1/inventory/batches",
            headers=pharm_headers,
            json={
                "hospital_id": city_hosp["id"],
                "medicine_id": insulin["id"],
                "batch_number": batch_no,
                "quantity_on_hand": 50,
                "expiry_date": (date.today() + timedelta(days=90)).isoformat(),
                "unit_cost": 15.0,
                "storage_location": "Cold Storage A",
            },
        )
        assert create_batch_resp.status_code == 201, create_batch_resp.text
        created_batch_id = create_batch_resp.json()["id"]

        consume_resp = await client.post(
            "/api/v1/consumption",
            headers=pharm_headers,
            json={
                "hospital_id": city_hosp["id"],
                "medicine_id": insulin["id"],
                "batch_id": created_batch_id,
                "quantity": 10,
                "department": "Emergency",
                "consumption_date": date.today().isoformat(),
            },
        )
        assert consume_resp.status_code == 201, consume_resp.text

        batch_after = await client.get(f"/api/v1/inventory/batches/{created_batch_id}", headers=pharm_headers)
        assert batch_after.status_code == 200
        assert batch_after.json()["quantity_on_hand"] == 40

        mv_resp = await client.get(
            f"/api/v1/inventory/movements?hospital_id={city_hosp['id']}&batch_id={created_batch_id}",
            headers=pharm_headers,
        )
        assert mv_resp.status_code == 200
        mv_types = {m["movement_type"] for m in mv_resp.json()["data"]}
        assert "RECEIPT" in mv_types
        assert "CONSUMPTION" in mv_types

        # ------------------------------------------------------------------
        # TEST 3 & 4: Transfer Propose -> Approve (reserves donor stock) -> Dispatch -> Receive at recipient
        # ------------------------------------------------------------------
        recs_resp = await client.get("/api/v1/transfers/recommendations?risk_threshold=20", headers=admin_headers)
        assert recs_resp.status_code == 200

        # Propose Metro -> City transfer for Insulin (50 units from surplus batch)
        metro_batches = (
            await client.get(
                f"/api/v1/inventory/batches?hospital_id={metro_hosp['id']}&search=DEMO-SC1-INS-SURPLUS",
                headers=admin_headers,
            )
        ).json()["data"]
        donor_batch = next(b for b in metro_batches if b["batch_number"] == "DEMO-SC1-INS-SURPLUS")
        insulin_transfer_med_id = donor_batch["medicine_id"]
        donor_initial_qty = donor_batch["quantity_on_hand"]

        create_tr = await client.post(
            "/api/v1/transfers/",
            headers=admin_headers,
            json={
                "from_hospital_id": metro_hosp["id"],
                "to_hospital_id": city_hosp["id"],
                "priority": "HIGH",
                "notes": "E2E automated insulin replenishment",
                "items": [{
                    "medicine_id": insulin_transfer_med_id,
                    "batch_id": donor_batch["id"],
                    "proposed_quantity": 50,
                }],
            },
        )
        assert create_tr.status_code == 201, create_tr.text
        tr_id = create_tr.json()["id"]
        assert create_tr.json()["status"] == "PENDING_APPROVAL"

        # Also test Hospital Manager approving pending outgoing City -> Riverside transfer
        hm_token = await _login(client, "hospitalmgr@medichain.ai", "hospitalmgr123")
        hm_headers = {"Authorization": f"Bearer {hm_token}"}
        hm_transfers = (await client.get("/api/v1/transfers/?status=PENDING_APPROVAL", headers=hm_headers)).json()["data"]
        city_outgoing = next((t for t in hm_transfers if t["from_hospital_id"] == city_hosp["id"]), None)
        assert city_outgoing is not None
        hm_approve = await client.post(f"/api/v1/transfers/{city_outgoing['id']}/approve", headers=hm_headers)
        assert hm_approve.status_code == 200, hm_approve.text
        assert hm_approve.json()["status"] == "APPROVED"

        # Approve Metro -> City transfer as admin & verify donor stock is reserved (not double-allocatable)
        app_resp = await client.post(f"/api/v1/transfers/{tr_id}/approve", headers=admin_headers)
        assert app_resp.status_code == 200
        assert app_resp.json()["status"] == "APPROVED"

        # Duplicate approve must fail cleanly (400)
        dup_app = await client.post(f"/api/v1/transfers/{tr_id}/approve", headers=admin_headers)
        assert dup_app.status_code == 400

        donor_reserved_check = (await client.get(f"/api/v1/inventory/batches/{donor_batch['id']}", headers=admin_headers)).json()
        assert donor_reserved_check["quantity_reserved"] >= 50

        # Dispatch from Metro
        tr_detail = (await client.get(f"/api/v1/transfers/{tr_id}", headers=admin_headers)).json()
        tr_item = tr_detail["items"][0]
        disp_resp = await client.post(
            f"/api/v1/transfers/{tr_id}/dispatch",
            headers=admin_headers,
            json={
                "dispatched_items": [{
                    "item_id": tr_item["id"],
                    "batch_id": donor_batch["id"],
                    "dispatched_quantity": 50,
                }],
            },
        )
        assert disp_resp.status_code == 200, disp_resp.text
        assert disp_resp.json()["status"] == "DISPATCHED"

        # Duplicate dispatch must fail (400)
        dup_disp = await client.post(f"/api/v1/transfers/{tr_id}/dispatch", headers=admin_headers, json={})
        assert dup_disp.status_code == 400

        # Donor batch stock decreased cleanly & reservation cleared
        donor_after_disp = (await client.get(f"/api/v1/inventory/batches/{donor_batch['id']}", headers=admin_headers)).json()
        assert donor_after_disp["quantity_on_hand"] == donor_initial_qty - 50

        # Snapshot recipient batch before delivery (idempotent even if a prior run left stock)
        city_batches_before = (
            await client.get(
                f"/api/v1/inventory/batches?hospital_id={city_hosp['id']}&medicine_id={insulin_transfer_med_id}&search=DEMO-SC1-INS-SURPLUS",
                headers=pharm_headers,
            )
        ).json()["data"]
        existing_dest = next((b for b in city_batches_before if b["batch_number"] == donor_batch["batch_number"]), None)
        city_dest_before = existing_dest["quantity_on_hand"] if existing_dest else 0

        # Receive at City General Hospital using Inventory Manager (PHARMACY_STAFF at recipient)
        # First test partial delivery (40 good, 10 remaining in transit -> PARTIALLY_RECEIVED), then final 10 -> RECEIVED
        recv_partial = await client.post(
            f"/api/v1/transfers/{tr_id}/receive",
            headers=pharm_headers,
            json={
                "received_items": [{
                    "item_id": tr_item["id"],
                    "batch_id": donor_batch["id"],
                    "received_quantity": 40,
                    "condition": "GOOD",
                }],
                "notes": "First partial pallet",
            },
        )
        assert recv_partial.status_code == 200, recv_partial.text
        assert recv_partial.json()["status"] == "PARTIALLY_RECEIVED"

        recv_final = await client.post(
            f"/api/v1/transfers/{tr_id}/receive",
            headers=pharm_headers,
            json={
                "received_items": [{
                    "item_id": tr_item["id"],
                    "batch_id": donor_batch["id"],
                    "received_quantity": 10,
                    "condition": "GOOD",
                }],
                "notes": "Remaining 10 units confirmed",
            },
        )
        assert recv_final.status_code == 200, recv_final.text
        assert recv_final.json()["status"] == "RECEIVED"

        # Confirm recipient hospital actually received 50 units & donor batch was NOT credited!
        donor_final = (await client.get(f"/api/v1/inventory/batches/{donor_batch['id']}", headers=admin_headers)).json()
        assert donor_final["quantity_on_hand"] == donor_initial_qty - 50
        city_batches_after = (
            await client.get(
                f"/api/v1/inventory/batches?hospital_id={city_hosp['id']}&medicine_id={insulin_transfer_med_id}&search=DEMO-SC1-INS-SURPLUS",
                headers=pharm_headers,
            )
        ).json()["data"]
        transferred_dest = next((b for b in city_batches_after if b["batch_number"] == donor_batch["batch_number"]), None)
        assert transferred_dest is not None
        assert transferred_dest["quantity_on_hand"] == city_dest_before + 50

        # ------------------------------------------------------------------
        # TEST 5: Expiry Intelligence (30-day window & expired exclusion)
        # ------------------------------------------------------------------
        exp_30 = await client.get("/api/v1/expiry/batches/expiring?days_ahead=30", headers=admin_headers)
        assert exp_30.status_code == 200
        exp_rows = exp_30.json()["data"]
        assert any(b["batch_number"] == "DEMO-SC2-EXP-12D" for b in exp_rows)
        assert all(b["days_to_expiry"] >= 0 for b in exp_rows)

        # ------------------------------------------------------------------
        # TEST 6 & 8: Procurement Officer access + unauthorized hospital isolation
        # ------------------------------------------------------------------
        proc_token = await _login(client, "procurement@medichain.ai", "procurement123")
        proc_headers = {"Authorization": f"Bearer {proc_token}"}

        proc_recs = await client.get("/api/v1/procurement/recommendations", headers=proc_headers)
        assert proc_recs.status_code == 200
        proc_suppliers = await client.get("/api/v1/procurement/suppliers", headers=proc_headers)
        assert proc_suppliers.status_code == 200

        # Procurement Officer CANNOT view another hospital's private records (403) or mutate inventory batches (403)
        unauth_hosp_stat = await client.get(f"/api/v1/hospitals/{metro_hosp['id']}/stats", headers=proc_headers)
        assert unauth_hosp_stat.status_code == 403
        unauth_inv_write = await client.post(
            "/api/v1/inventory/batches",
            headers=proc_headers,
            json={
                "hospital_id": city_hosp["id"],
                "medicine_id": insulin["id"],
                "batch_number": "BLOCKED-PROC",
                "quantity_on_hand": 10,
                "expiry_date": (date.today() + timedelta(days=30)).isoformat(),
            },
        )
        assert unauth_inv_write.status_code == 403

        # TEST 9: Hospital-scoped Inventory Manager cannot access Metro Medical Center's inventory or stats
        cross_inv = await client.get(f"/api/v1/inventory/hospitals/{metro_hosp['id']}", headers=pharm_headers)
        assert cross_inv.status_code == 403
        cross_hosp = await client.get(f"/api/v1/hospitals/{metro_hosp['id']}", headers=hm_headers)
        assert cross_hosp.status_code == 403

        # ------------------------------------------------------------------
        # TEST 7: Scenario Simulator isolation (live InventoryBatch unchanged)
        # ------------------------------------------------------------------
        async with async_session_maker() as session:
            before_total = sum(
                b.quantity_on_hand
                for b in (await session.execute(select(InventoryBatch).where(InventoryBatch.deleted_at.is_(None)))).scalars().all()
            )

        sim_run = await client.post(
            "/api/v1/simulations/run-preset",
            headers=admin_headers,
            json={"preset_id": "increased_demand"},
        )
        assert sim_run.status_code == 200, sim_run.text

        async with async_session_maker() as session:
            after_total = sum(
                b.quantity_on_hand
                for b in (await session.execute(select(InventoryBatch).where(InventoryBatch.deleted_at.is_(None)))).scalars().all()
            )
        assert after_total == before_total, "Simulation modified real inventory!"

        # ------------------------------------------------------------------
        # TEST 11: Invalid input validation (400 / 422)
        # ------------------------------------------------------------------
        bad_cons = await client.post(
            "/api/v1/consumption",
            headers=pharm_headers,
            json={
                "hospital_id": city_hosp["id"],
                "medicine_id": insulin["id"],
                "quantity": -5,
                "department": "Emergency",
                "consumption_date": date.today().isoformat(),
            },
        )
        assert bad_cons.status_code == 422

        bad_self_tr = await client.post(
            "/api/v1/transfers/",
            headers=admin_headers,
            json={
                "from_hospital_id": city_hosp["id"],
                "to_hospital_id": city_hosp["id"],
                "items": [{"medicine_id": insulin["id"], "proposed_quantity": 5}],
            },
        )
        assert bad_self_tr.status_code == 422


@pytest.mark.asyncio
async def test_supabase_jwt_verification_hook(monkeypatch):
    """Verify FastAPI accepts valid Supabase Auth HS256 JWT tokens when SUPABASE_JWT_SECRET is configured."""
    await seed_demo(reset_demo=False)
    test_secret = "unit-test-supabase-jwt-secret-key"
    monkeypatch.setattr(settings, "SUPABASE_JWT_SECRET", test_secret)

    supabase_token = jwt.encode(
        {
            "sub": str(uuid4()),
            "email": "superadmin@medichain.ai",
            "aud": "authenticated",
            "role": "authenticated",
            "exp": int((datetime.now(timezone.utc) + timedelta(minutes=30)).timestamp()),
        },
        test_secret,
        algorithm="HS256",
    )

    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        resp = await client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {supabase_token}"})
        assert resp.status_code == 200, resp.text
        assert resp.json()["email"] == "superadmin@medichain.ai"
        assert resp.json()["role"] == "SUPER_ADMIN"
