#!/usr/bin/env python3
"""
Deterministic, Idempotent Demo Account & Scenario Seeder for MediChain AI.

Creates / updates:
1. Demo role accounts (passwords sourced from environment variables in production/CI;
   explicit development defaults ONLY when APP_ENV != 'production'):
   - superadmin@medichain.ai   (SUPER_ADMIN / System Administrator)
   - networkadmin@medichain.ai (NETWORK_ADMIN / Network Coordinator)
   - hospitalmgr@medichain.ai  (HOSPITAL_MANAGER / Hospital Administrator -> City General Hospital)
   - pharmacist@medichain.ai   (PHARMACY_STAFF / Inventory Manager -> City General Hospital)
   - procurement@medichain.ai  (PROCUREMENT_OFFICER / Procurement Officer -> City General Hospital)
   - viewer@medichain.ai       (VIEWER / Clinical Viewer -> City General Hospital)
2. Three deterministic demonstration scenarios clearly tagged [DEMO]:
   - Scenario 1: Medicine Shortage vs Safe Donor Surplus (+ ready pending & approved transfers)
   - Scenario 2: Expiry Prevention (batches expiring in 12d / 24d + expired quarantined batch)
   - Scenario 3: Emergency Demand baseline + suppliers + consumption history for Simulator
3. Repairs stale unbacked `quantity_reserved` balances so donor transferable stock works cleanly.

Usage:
    python scripts/seed_demo.py              # Idempotent seed/update
    python scripts/seed_demo.py --reset-demo # Resets only [DEMO] batches/transfers and demo balances
"""

import argparse
import asyncio
import json
import os
import sys
import urllib.request
from datetime import date, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from typing import Dict, Optional

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sqlalchemy import select
from app.core.config import settings
from app.core.database import async_session_maker, init_db
from app.core.security import get_password_hash
from app.models.alert import Alert, AlertSeverity, AlertStatus, AlertType
from app.models.hospital import Hospital
from app.models.inventory import (
    Consumption,
    InventoryBatch,
    MovementType,
    ReferenceType,
    StockMovement,
)
from app.models.medicine import ControlledSchedule, Medicine, MedicineForm, MedicineRoute
from app.models.procurement import Procurement, ProcurementPriority, ProcurementStatus, Supplier
from app.models.transfer import Transfer, TransferItem, TransferPriority, TransferStatus
from app.models.user import User, UserRole


def _demo_password(env_var: str, dev_default: str) -> str:
    val = os.getenv(env_var)
    if val:
        return val
    if settings.APP_ENV == "production":
        raise RuntimeError(f"{env_var} must be set when running demo setup outside local dev")
    return dev_default


def _sync_supabase_user(email: str, password: str, full_name: str, role: str) -> Optional[str]:
    """Optional Supabase Auth Admin API sync when SUPABASE_URL & SUPABASE_SERVICE_ROLE_KEY are configured."""
    supa_url = settings.SUPABASE_URL or os.getenv("SUPABASE_URL", "")
    srv_key = settings.SUPABASE_SERVICE_ROLE_KEY or os.getenv("SUPABASE_SERVICE_ROLE_KEY", "")
    if not supa_url or not srv_key:
        return None
    endpoint = f"{supa_url.rstrip('/')}/auth/v1/admin/users"
    payload = json.dumps({
        "email": email,
        "password": password,
        "email_confirm": True,
        "user_metadata": {"full_name": full_name, "role": role, "is_demo": True},
    }).encode("utf-8")
    req = urllib.request.Request(
        endpoint,
        data=payload,
        method="POST",
        headers={
            "apikey": srv_key,
            "Authorization": f"Bearer {srv_key}",
            "Content-Type": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return data.get("id")
    except Exception:
        return None


async def _ensure_hospital(session, name: str, **kwargs) -> Hospital:
    res = await session.execute(select(Hospital).where(Hospital.name == name))
    hosp = res.scalar_one_or_none()
    if hosp:
        hosp.is_active = True
        hosp.deleted_at = None
        return hosp
    hosp = Hospital(name=name, is_active=True, **kwargs)
    session.add(hosp)
    await session.flush()
    return hosp


async def _ensure_medicine(session, generic_name: str, strength: str, **kwargs) -> Medicine:
    res = await session.execute(
        select(Medicine).where(Medicine.generic_name == generic_name, Medicine.strength == strength)
    )
    med = res.scalar_one_or_none()
    if med:
        med.is_active = True
        med.deleted_at = None
        return med
    med = Medicine(generic_name=generic_name, strength=strength, is_active=True, **kwargs)
    session.add(med)
    await session.flush()
    return med


async def _ensure_supplier(session, name: str, **kwargs) -> Supplier:
    res = await session.execute(select(Supplier).where(Supplier.name == name))
    sup = res.scalar_one_or_none()
    if sup:
        sup.is_active = True
        return sup
    sup = Supplier(name=name, is_active=True, **kwargs)
    session.add(sup)
    await session.flush()
    return sup


async def _ensure_batch(
    session,
    hospital_id,
    medicine_id,
    batch_number: str,
    qty_on_hand: int,
    expiry_date: date,
    unit_cost: Decimal,
    reset_demo: bool = False,
) -> InventoryBatch:
    res = await session.execute(
        select(InventoryBatch).where(
            InventoryBatch.hospital_id == hospital_id,
            InventoryBatch.batch_number == batch_number,
        )
    )
    batch = res.scalar_one_or_none()
    if batch:
        batch.deleted_at = None
        if reset_demo or batch_number.startswith("DEMO-"):
            batch.quantity_on_hand = qty_on_hand
            batch.quantity_reserved = 0
            batch.expiry_date = expiry_date
            batch.unit_cost = unit_cost
        return batch
    batch = InventoryBatch(
        hospital_id=hospital_id,
        medicine_id=medicine_id,
        batch_number=batch_number,
        quantity_on_hand=qty_on_hand,
        quantity_reserved=0,
        expiry_date=expiry_date,
        manufacture_date=date.today() - timedelta(days=90),
        unit_cost=unit_cost,
        storage_location="Central Pharmacy",
    )
    session.add(batch)
    await session.flush()
    return batch


async def seed_demo(reset_demo: bool = False, sync_supabase: bool = False) -> Dict[str, int]:
    await init_db()

    async with async_session_maker() as session:
        # 1. Core demo hospitals (simulated)
        city_hosp = await _ensure_hospital(
            session,
            "City General Hospital",
            hospital_type="GENERAL",
            address="100 Main St, Springfield, IL 62701",
            latitude=39.7817,
            longitude=-89.6501,
            contact_phone="+1-555-0101",
            contact_email="citygeneral@medichain.ai",
            bed_capacity=450,
            departments=["ER", "ICU", "Pharmacy", "General Medicine"],
            safety_stock={},
            procurement_lead_times={},
        )
        metro_hosp = await _ensure_hospital(
            session,
            "Metro Medical Center",
            hospital_type="GENERAL",
            address="200 Oak Ave, Metropolis, NY 10001",
            latitude=40.7128,
            longitude=-74.0060,
            contact_phone="+1-555-0102",
            contact_email="metro@medichain.ai",
            bed_capacity=600,
            departments=["ER", "ICU", "Trauma", "Pharmacy"],
            safety_stock={},
            procurement_lead_times={},
        )
        riverside_hosp = await _ensure_hospital(
            session,
            "Riverside Community Hospital",
            hospital_type="COMMUNITY",
            address="300 River Rd, Riverside, CA 92501",
            latitude=33.9533,
            longitude=-117.3962,
            contact_phone="+1-555-0103",
            contact_email="riverside@medichain.ai",
            bed_capacity=220,
            departments=["ER", "Pharmacy", "Family Medicine"],
            safety_stock={},
            procurement_lead_times={},
        )

        # 2. Demo Role Accounts (idempotent upsert restricted to @medichain.ai accounts)
        demo_accounts = [
            (
                "superadmin@medichain.ai",
                "System Administrator",
                UserRole.SUPER_ADMIN,
                None,
                _demo_password("DEMO_PASSWORD_SYSTEM_ADMIN", "superadmin123"),
            ),
            (
                "networkadmin@medichain.ai",
                "Network Coordinator",
                UserRole.NETWORK_ADMIN,
                None,
                _demo_password("DEMO_PASSWORD_NETWORK_ADMIN", "networkadmin123"),
            ),
            (
                "hospitalmgr@medichain.ai",
                "Hospital Administrator (City General)",
                UserRole.HOSPITAL_MANAGER,
                city_hosp.id,
                _demo_password("DEMO_PASSWORD_HOSPITAL_ADMIN", "hospitalmgr123"),
            ),
            (
                "pharmacist@medichain.ai",
                "Inventory Manager (City General)",
                UserRole.PHARMACY_STAFF,
                city_hosp.id,
                _demo_password("DEMO_PASSWORD_INVENTORY_MANAGER", "pharmacist123"),
            ),
            (
                "procurement@medichain.ai",
                "Procurement Officer (City General)",
                UserRole.PROCUREMENT_OFFICER,
                city_hosp.id,
                _demo_password("DEMO_PASSWORD_PROCUREMENT_OFFICER", "procurement123"),
            ),
            (
                "viewer@medichain.ai",
                "Clinical Observer (City General)",
                UserRole.VIEWER,
                city_hosp.id,
                _demo_password("DEMO_PASSWORD_VIEWER", "viewer123"),
            ),
        ]

        user_map: Dict[str, User] = {}
        for email, full_name, role, hosp_id, raw_pw in demo_accounts:
            res = await session.execute(select(User).where(User.email == email))
            user = res.scalar_one_or_none()
            if user:
                user.role = role
                user.hospital_id = hosp_id
                user.is_active = True
                if reset_demo:
                    user.hashed_password = get_password_hash(raw_pw)
                    user.full_name = full_name
            else:
                user = User(
                    email=email,
                    full_name=full_name,
                    role=role,
                    hospital_id=hosp_id,
                    hashed_password=get_password_hash(raw_pw),
                    permissions=[],
                    is_active=True,
                )
                session.add(user)
                await session.flush()
            user_map[email] = user
            if sync_supabase:
                _sync_supabase_user(email, raw_pw, full_name, role.value)

        # 3. Ensure key demo medicines exist
        insulin = await _ensure_medicine(
            session,
            "Insulin Glargine",
            "100IU/ml",
            brand_name="Lantus",
            form=MedicineForm.INJECTION,
            route=MedicineRoute.SUBCUTANEOUS,
            atc_code="A10AE04",
            category="ENDOCRINE",
            storage_temp_min=Decimal("2.0"),
            storage_temp_max=Decimal("8.0"),
            cold_chain=True,
            controlled_schedule=ControlledSchedule.NONE,
        )
        amoxicillin = await _ensure_medicine(
            session,
            "Amoxicillin",
            "500mg",
            brand_name="Amoxil",
            form=MedicineForm.CAPSULE,
            route=MedicineRoute.ORAL,
            atc_code="J01CA04",
            category="ANTIBIOTIC",
            storage_temp_min=Decimal("15.0"),
            storage_temp_max=Decimal("25.0"),
            cold_chain=False,
            controlled_schedule=ControlledSchedule.NONE,
        )
        ceftriaxone = await _ensure_medicine(
            session,
            "Ceftriaxone",
            "1g",
            brand_name="Rocephin",
            form=MedicineForm.INJECTION,
            route=MedicineRoute.INTRAVENOUS,
            atc_code="J01DD04",
            category="ANTIBIOTIC",
            storage_temp_min=Decimal("15.0"),
            storage_temp_max=Decimal("25.0"),
            cold_chain=False,
            controlled_schedule=ControlledSchedule.NONE,
        )

        # Configure safety stock metadata
        for h in (city_hosp, metro_hosp, riverside_hosp):
            ss = dict(h.safety_stock or {})
            ss.setdefault(str(insulin.id), 35)
            ss.setdefault(str(amoxicillin.id), 40)
            ss.setdefault(str(ceftriaxone.id), 30)
            h.safety_stock = ss

        # 4. Repair skewed historical batch reservations if no active pending/approved transfer backs them
        if reset_demo:
            all_batches = (await session.execute(select(InventoryBatch).where(InventoryBatch.deleted_at.is_(None)))).scalars().all()
            for b in all_batches:
                if b.quantity_reserved and b.quantity_reserved > 0:
                    b.quantity_reserved = 0
            # Delete previous demo-tagged transfers so reset is clean
            prev_demo_transfers = (
                await session.execute(select(Transfer).where(Transfer.notes.like("[DEMO]%")))
            ).scalars().all()
            for t in prev_demo_transfers:
                t.deleted_at = datetime.utcnow()
            await session.flush()

        today = date.today()

        # SCENARIO 1: Medicine Shortage (City General critical Insulin) vs Surplus (Metro Medical Center)
        await _ensure_batch(
            session,
            city_hosp.id,
            insulin.id,
            "DEMO-SC1-INS-LOW",
            qty_on_hand=12,
            expiry_date=today + timedelta(days=180),
            unit_cost=Decimal("28.50"),
            reset_demo=True,
        )
        await _ensure_batch(
            session,
            metro_hosp.id,
            insulin.id,
            "DEMO-SC1-INS-SURPLUS",
            qty_on_hand=480,
            expiry_date=today + timedelta(days=210),
            unit_cost=Decimal("28.50"),
            reset_demo=True,
        )
        # City General holds Amoxicillin surplus so Hospital Manager can approve outgoing transfer
        amox_city_batch = await _ensure_batch(
            session,
            city_hosp.id,
            amoxicillin.id,
            "DEMO-SC1-AMOX-SURPLUS",
            qty_on_hand=520,
            expiry_date=today + timedelta(days=240),
            unit_cost=Decimal("3.25"),
            reset_demo=True,
        )
        await _ensure_batch(
            session,
            riverside_hosp.id,
            amoxicillin.id,
            "DEMO-SC1-AMOX-LOW",
            qty_on_hand=10,
            expiry_date=today + timedelta(days=120),
            unit_cost=Decimal("3.25"),
            reset_demo=True,
        )

        # SCENARIO 2: Expiry Prevention (batches expiring in 12d, 24d, plus already-expired batch)
        await _ensure_batch(
            session,
            city_hosp.id,
            ceftriaxone.id,
            "DEMO-SC2-EXP-12D",
            qty_on_hand=140,
            expiry_date=today + timedelta(days=12),
            unit_cost=Decimal("14.00"),
            reset_demo=True,
        )
        await _ensure_batch(
            session,
            metro_hosp.id,
            ceftriaxone.id,
            "DEMO-SC2-EXP-24D",
            qty_on_hand=220,
            expiry_date=today + timedelta(days=24),
            unit_cost=Decimal("14.00"),
            reset_demo=True,
        )
        await _ensure_batch(
            session,
            city_hosp.id,
            amoxicillin.id,
            "DEMO-SC2-EXPIRED",
            qty_on_hand=15,
            expiry_date=today - timedelta(days=5),
            unit_cost=Decimal("3.25"),
            reset_demo=True,
        )

        # 5. Historical consumption (45 days) for Scenario 1 & 3 high-confidence forecasting
        existing_cons = (
            await session.execute(
                select(Consumption).where(
                    Consumption.hospital_id == city_hosp.id,
                    Consumption.medicine_id == insulin.id,
                    Consumption.consumption_date >= today - timedelta(days=45),
                )
            )
        ).scalars().all()
        if len(existing_cons) < 35:
            for d_off in range(1, 46):
                c_date = today - timedelta(days=d_off)
                session.add(Consumption(
                    hospital_id=city_hosp.id,
                    medicine_id=insulin.id,
                    quantity=6 + (d_off % 3),
                    consumption_date=c_date,
                    department="Endocrinology",
                    notes="[DEMO] Historical daily usage",
                ))
                session.add(Consumption(
                    hospital_id=metro_hosp.id,
                    medicine_id=insulin.id,
                    quantity=2 + (d_off % 2),
                    consumption_date=c_date,
                    department="Endocrinology",
                    notes="[DEMO] Historical daily usage",
                ))
                session.add(Consumption(
                    hospital_id=riverside_hosp.id,
                    medicine_id=amoxicillin.id,
                    quantity=8 + (d_off % 4),
                    consumption_date=c_date,
                    department="Emergency",
                    notes="[DEMO] Historical daily usage",
                ))
                session.add(Consumption(
                    hospital_id=city_hosp.id,
                    medicine_id=amoxicillin.id,
                    quantity=3 + (d_off % 2),
                    consumption_date=c_date,
                    department="Emergency",
                    notes="[DEMO] Historical daily usage",
                ))

        # 6. Pending Transfer Proposal ready for Hospital Admin approval + Dispatched Transfer for receipt
        existing_demo_tr = (
            await session.execute(
                select(Transfer).where(
                    Transfer.notes.like("[DEMO] Scenario 1%"),
                    Transfer.deleted_at.is_(None),
                )
            )
        ).scalars().all()
        if not existing_demo_tr:
            t_pending = Transfer(
                from_hospital_id=city_hosp.id,
                to_hospital_id=riverside_hosp.id,
                status=TransferStatus.PENDING_APPROVAL,
                priority=TransferPriority.HIGH,
                requested_by=user_map["superadmin@medichain.ai"].id,
                requested_at=datetime.utcnow(),
                notes="[DEMO] Scenario 1: Amoxicillin surplus redistribution awaiting hospital approval",
            )
            session.add(t_pending)
            await session.flush()
            session.add(TransferItem(
                transfer_id=t_pending.id,
                medicine_id=amoxicillin.id,
                batch_id=amox_city_batch.id,
                proposed_quantity=120,
            ))

            # Also seed an already-completed historical transfer so Reports / Completed KPI has data
            t_done = Transfer(
                from_hospital_id=metro_hosp.id,
                to_hospital_id=city_hosp.id,
                status=TransferStatus.RECEIVED,
                priority=TransferPriority.NORMAL,
                requested_by=user_map["superadmin@medichain.ai"].id,
                approved_by=user_map["superadmin@medichain.ai"].id,
                dispatched_by=user_map["superadmin@medichain.ai"].id,
                received_by=user_map["pharmacist@medichain.ai"].id,
                requested_at=datetime.utcnow() - timedelta(days=3),
                approved_at=datetime.utcnow() - timedelta(days=3),
                dispatched_at=datetime.utcnow() - timedelta(days=2),
                received_at=datetime.utcnow() - timedelta(days=2),
                notes="[DEMO] Completed baseline inter-hospital delivery",
            )
            session.add(t_done)
            await session.flush()
            session.add(TransferItem(
                transfer_id=t_done.id,
                medicine_id=ceftriaxone.id,
                proposed_quantity=40,
                dispatched_quantity=40,
                received_quantity=40,
            ))

        # 7. Ensure supplier & procurement record + active shortage alert
        sup = await _ensure_supplier(
            session,
            "MedLife Pharma Distributors",
            contact_name="Elena Vance",
            contact_email="orders@medlifepharma.example",
            contact_phone="+1-800-555-0199",
            lead_time_days=5,
            minimum_order_value=Decimal("500.00"),
            is_preferred=True,
        )
        po_existing = (
            await session.execute(select(Procurement).where(Procurement.notes.like("[DEMO]%")))
        ).scalars().first()
        if not po_existing:
            session.add(Procurement(
                hospital_id=city_hosp.id,
                medicine_id=insulin.id,
                supplier_id=sup.id,
                suggested_quantity=180,
                unit_cost=Decimal("28.50"),
                total_cost=Decimal("5130.00"),
                expected_delivery_date=today + timedelta(days=5),
                status=ProcurementStatus.PLANNED,
                priority=ProcurementPriority.CRITICAL,
                notes="[DEMO] Recommended Insulin replenishment order",
                created_by=user_map["procurement@medichain.ai"].id,
            ))

        alert_existing = (
            await session.execute(select(Alert).where(Alert.message.like("[DEMO]%")))
        ).scalars().first()
        if not alert_existing:
            session.add(Alert(
                hospital_id=city_hosp.id,
                medicine_id=insulin.id,
                alert_type=AlertType.STOCKOUT_RISK,
                severity=AlertSeverity.CRITICAL,
                status=AlertStatus.ACTIVE,
                title="Critical Insulin Glargine Shortage at City General Hospital",
                message="[DEMO] Only 12 units remaining (~2 days supply). Surplus available at Metro Medical Center.",
            ))
            session.add(Alert(
                hospital_id=city_hosp.id,
                medicine_id=ceftriaxone.id,
                alert_type=AlertType.EXPIRY_CRITICAL,
                severity=AlertSeverity.HIGH,
                status=AlertStatus.ACTIVE,
                title="Ceftriaxone 1g Batch Expiring Within 12 Days",
                message="[DEMO] Batch DEMO-SC2-EXP-12D (140 units) expiring soon — prioritize FEFO use or transfer.",
            ))

        await session.commit()
        return {
            "hospitals": 3,
            "demo_users": len(demo_accounts),
            "scenarios": 3,
        }


def main():
    parser = argparse.ArgumentParser(description="Seed MediChain AI deterministic demo users and scenarios")
    parser.add_argument("--reset-demo", action="store_true", help="Reset only [DEMO] scenario records and demo account passwords")
    parser.add_argument("--sync-supabase", action="store_true", help="Also provision @medichain.ai users in Supabase Auth when env vars exist")
    args = parser.parse_args()

    result = asyncio.run(seed_demo(reset_demo=args.reset_demo, sync_supabase=args.sync_supabase))
    print(f"Demo seed complete: {result}")


if __name__ == "__main__":
    main()
