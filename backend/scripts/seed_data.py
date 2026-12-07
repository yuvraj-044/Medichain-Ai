#!/usr/bin/env python3
"""
Seed script for initial development data.
Run with: python -m scripts.seed_data
"""
import asyncio
import sys
import os
from uuid import uuid4
from datetime import date, timedelta
from decimal import Decimal

# Add parent directory to path
sys.path.append(os.path.join(os.path.dirname(__file__), ".."))

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.database import async_session_maker as AsyncSessionLocal, init_db
from app.core.security import get_password_hash
from app.models.user import User, UserRole
from app.models.hospital import Hospital
from app.models.medicine import Medicine, MedicineForm, MedicineRoute, ControlledSchedule


async def seed_data():
    # Initialize database tables
    await init_db()

    async with AsyncSessionLocal() as db:
        # Check if data already exists
        result = await db.execute(select(User))
        if result.scalars().first():
            print("Data already exists, skipping seed")
            return

        print("Creating seed data...")

        # Create hospitals
        hospitals = [
            Hospital(
                id=uuid4(),
                name="City General Hospital",
                hospital_type="GENERAL",
                address="123 Main Street, Metropolis",
                latitude=40.7128,
                longitude=-74.0060,
                contact_phone="+1-555-0101",
                contact_email="admin@citygeneral.com",
                bed_capacity=500,
                departments=["Emergency", "Cardiology", "Neurology", "Oncology", "Pediatrics"],
                is_active=True,
                safety_stock={"critical": 30, "essential": 14, "routine": 7},
                procurement_lead_times={"standard": 7, "urgent": 2, "emergency": 1},
            ),
            Hospital(
                id=uuid4(),
                name="St. Mary's Medical Center",
                hospital_type="TEACHING",
                address="456 Oak Avenue, Springfield",
                latitude=40.7589,
                longitude=-73.9851,
                contact_phone="+1-555-0102",
                contact_email="admin@stmarys.com",
                bed_capacity=350,
                departments=["Emergency", "Internal Medicine", "Surgery", "OB/GYN", "Psychiatry"],
                is_active=True,
                safety_stock={"critical": 25, "essential": 10, "routine": 5},
                procurement_lead_times={"standard": 5, "urgent": 1, "emergency": 1},
            ),
            Hospital(
                id=uuid4(),
                name="County Regional Hospital",
                hospital_type="RURAL",
                address="789 Pine Road, Greenfield",
                latitude=40.8176,
                longitude=-73.9492,
                contact_phone="+1-555-0103",
                contact_email="admin@countyregional.com",
                bed_capacity=150,
                departments=["Emergency", "Family Medicine", "Pediatrics", "Geriatrics"],
                is_active=True,
                safety_stock={"critical": 20, "essential": 7, "routine": 3},
                procurement_lead_times={"standard": 10, "urgent": 3, "emergency": 2},
            ),
            Hospital(
                id=uuid4(),
                name="Central University Hospital",
                hospital_type="TEACHING",
                address="321 University Drive, College Town",
                latitude=40.7831,
                longitude=-73.9712,
                contact_phone="+1-555-0104",
                contact_email="admin@centraluni.com",
                bed_capacity=600,
                departments=["Emergency", "Cardiology", "Neurology", "Oncology", "Transplant", "Research"],
                is_active=True,
                safety_stock={"critical": 45, "essential": 21, "routine": 10},
                procurement_lead_times={"standard": 7, "urgent": 2, "emergency": 1},
            ),
            Hospital(
                id=uuid4(),
                name="Community Health Center",
                hospital_type="CLINIC",
                address="555 Wellness Way, Suburbia",
                latitude=40.7484,
                longitude=-73.9857,
                contact_phone="+1-555-0105",
                contact_email="admin@communityhealth.com",
                bed_capacity=50,
                departments=["Primary Care", "Pediatrics", "Women's Health", "Vaccination"],
                is_active=True,
                safety_stock={"critical": 10, "essential": 5, "routine": 3},
                procurement_lead_times={"standard": 14, "urgent": 5, "emergency": 3},
            ),
        ]

        for hospital in hospitals:
            db.add(hospital)

        await db.commit()

        # Get hospital IDs for users
        city_general = hospitals[0]
        st_marys = hospitals[1]
        county_regional = hospitals[2]
        central_uni = hospitals[3]
        community_health = hospitals[4]

        # Create users
        users = [
            # Super Admin
            User(
                id=uuid4(),
                email="superadmin@medichain.ai",
                hashed_password=get_password_hash("admin123"),
                full_name="Super Admin",
                role=UserRole.SUPER_ADMIN,
                hospital_id=None,
                is_active=True,
                permissions=[
                    "users:create", "users:read", "users:update", "users:delete",
                    "hospitals:create", "hospitals:read", "hospitals:update", "hospitals:delete",
                    "medicines:create", "medicines:read", "medicines:update", "medicines:delete",
                    "inventory:create", "inventory:read", "inventory:update", "inventory:delete",
                    "consumption:create", "consumption:read", "consumption:update", "consumption:delete",
                    "forecasts:read", "forecasts:create",
                    "expiry:read", "expiry:create",
                    "redistribution:read", "redistribution:create", "redistribution:approve",
                    "procurement:read", "procurement:create", "procurement:approve",
                    "simulation:run", "reports:read", "reports:export",
                    "settings:read", "settings:update",
                    "audit:read",
                ],
            ),
            # Hospital Admins
            User(
                id=uuid4(),
                email="admin@citygeneral.com",
                hashed_password=get_password_hash("HospitalAdmin123!"),
                full_name="Dr. Sarah Mitchell",
                role=UserRole.HOSPITAL_MANAGER,
                hospital_id=city_general.id,
                is_active=True,
                permissions=[
                    "hospitals:read", "hospitals:update",
                    "medicines:read",
                    "inventory:create", "inventory:read", "inventory:update",
                    "consumption:create", "consumption:read", "consumption:update",
                    "forecasts:read", "forecasts:create",
                    "expiry:read", "expiry:create",
                    "redistribution:read", "redistribution:create", "redistribution:approve",
                    "procurement:read", "procurement:create", "procurement:approve",
                    "reports:read", "reports:export",
                ],
            ),
            User(
                id=uuid4(),
                email="admin@stmarys.com",
                hashed_password=get_password_hash("HospitalAdmin123!"),
                full_name="Dr. James Chen",
                role=UserRole.HOSPITAL_MANAGER,
                hospital_id=st_marys.id,
                is_active=True,
                permissions=[
                    "hospitals:read", "hospitals:update",
                    "medicines:read",
                    "inventory:create", "inventory:read", "inventory:update",
                    "consumption:create", "consumption:read", "consumption:update",
                    "forecasts:read", "forecasts:create",
                    "expiry:read", "expiry:create",
                    "redistribution:read", "redistribution:create", "redistribution:approve",
                    "procurement:read", "procurement:create", "procurement:approve",
                    "reports:read", "reports:export",
                ],
            ),
            # Inventory Managers
            User(
                id=uuid4(),
                email="inventory@citygeneral.com",
                hashed_password=get_password_hash("InventoryMgr123!"),
                full_name="Maria Rodriguez",
                role=UserRole.PHARMACY_STAFF,
                hospital_id=city_general.id,
                is_active=True,
                permissions=[
                    "medicines:read",
                    "inventory:create", "inventory:read", "inventory:update",
                    "consumption:create", "consumption:read", "consumption:update",
                    "forecasts:read",
                    "expiry:read", "expiry:create",
                    "redistribution:read", "redistribution:create",
                    "procurement:read", "procurement:create",
                    "reports:read",
                ],
            ),
            User(
                id=uuid4(),
                email="inventory@stmarys.com",
                hashed_password=get_password_hash("InventoryMgr123!"),
                full_name="David Kim",
                role=UserRole.PHARMACY_STAFF,
                hospital_id=st_marys.id,
                is_active=True,
                permissions=[
                    "medicines:read",
                    "inventory:create", "inventory:read", "inventory:update",
                    "consumption:create", "consumption:read", "consumption:update",
                    "forecasts:read",
                    "expiry:read", "expiry:create",
                    "redistribution:read", "redistribution:create",
                    "procurement:read", "procurement:create",
                    "reports:read",
                ],
            ),
            # Pharmacists
            User(
                id=uuid4(),
                email="pharmacist@citygeneral.com",
                hashed_password=get_password_hash("Pharmacist123!"),
                full_name="Dr. Emily Watson",
                role=UserRole.PHARMACY_STAFF,
                hospital_id=city_general.id,
                is_active=True,
                permissions=[
                    "medicines:read",
                    "inventory:read", "inventory:update",
                    "consumption:create", "consumption:read",
                    "forecasts:read",
                    "expiry:read", "expiry:create",
                    "redistribution:read",
                    "procurement:read",
                    "reports:read",
                ],
            ),
            # Viewers
            User(
                id=uuid4(),
                email="viewer@citygeneral.com",
                hashed_password=get_password_hash("Viewer123!"),
                full_name="John Thompson",
                role=UserRole.VIEWER,
                hospital_id=city_general.id,
                is_active=True,
                permissions=[
                    "medicines:read",
                    "inventory:read",
                    "consumption:read",
                    "forecasts:read",
                    "expiry:read",
                    "redistribution:read",
                    "procurement:read",
                    "reports:read",
                ],
            ),
        ]

        for user in users:
            db.add(user)

        await db.commit()

        # Create medicines
        medicines = [
            # Critical medicines
            Medicine(
                id=uuid4(),
                generic_name="Paracetamol",
                brand_name="Tylenol",
                strength="500mg",
                form=MedicineForm.TABLET,
                route=MedicineRoute.ORAL,
                atc_code="N02BE01",
                category="CRITICAL",
                storage_temp_min=15.0,
                storage_temp_max=30.0,
                cold_chain=False,
                controlled_schedule=ControlledSchedule.NONE,
                is_active=True,
            ),
            Medicine(
                id=uuid4(),
                generic_name="Amoxicillin",
                brand_name="Amoxil",
                strength="500mg",
                form=MedicineForm.CAPSULE,
                route=MedicineRoute.ORAL,
                atc_code="J01CA04",
                category="CRITICAL",
                storage_temp_min=15.0,
                storage_temp_max=30.0,
                cold_chain=False,
                controlled_schedule=ControlledSchedule.NONE,
                is_active=True,
            ),
            Medicine(
                id=uuid4(),
                generic_name="Insulin Glargine",
                brand_name="Lantus",
                strength="100 IU/mL",
                form=MedicineForm.INJECTION,
                route=MedicineRoute.SUBCUTANEOUS,
                atc_code="A10AE04",
                category="CRITICAL",
                storage_temp_min=2.0,
                storage_temp_max=8.0,
                cold_chain=True,
                controlled_schedule=ControlledSchedule.NONE,
                is_active=True,
            ),
            Medicine(
                id=uuid4(),
                generic_name="Morphine Sulfate",
                brand_name="MS Contin",
                strength="30mg",
                form=MedicineForm.TABLET,
                route=MedicineRoute.ORAL,
                atc_code="N02AA01",
                category="CRITICAL",
                storage_temp_min=15.0,
                storage_temp_max=30.0,
                cold_chain=False,
                controlled_schedule=ControlledSchedule.SCHEDULE_II,
                is_active=True,
            ),
            Medicine(
                id=uuid4(),
                generic_name="Heparin Sodium",
                brand_name="Heparin",
                strength="5000 IU/mL",
                form=MedicineForm.INJECTION,
                route=MedicineRoute.INTRAVENOUS,
                atc_code="B01AB01",
                category="CRITICAL",
                storage_temp_min=15.0,
                storage_temp_max=30.0,
                cold_chain=False,
                controlled_schedule=ControlledSchedule.NONE,
                is_active=True,
            ),
            # Essential medicines
            Medicine(
                id=uuid4(),
                generic_name="Ibuprofen",
                brand_name="Advil",
                strength="400mg",
                form=MedicineForm.TABLET,
                route=MedicineRoute.ORAL,
                atc_code="M01AE01",
                category="ESSENTIAL",
                storage_temp_min=15.0,
                storage_temp_max=30.0,
                cold_chain=False,
                controlled_schedule=ControlledSchedule.NONE,
                is_active=True,
            ),
            Medicine(
                id=uuid4(),
                generic_name="Metformin",
                brand_name="Glucophage",
                strength="500mg",
                form=MedicineForm.TABLET,
                route=MedicineRoute.ORAL,
                atc_code="A10BA02",
                category="ESSENTIAL",
                storage_temp_min=15.0,
                storage_temp_max=30.0,
                cold_chain=False,
                controlled_schedule=ControlledSchedule.NONE,
                is_active=True,
            ),
            Medicine(
                id=uuid4(),
                generic_name="Lisinopril",
                brand_name="Prinivil",
                strength="10mg",
                form=MedicineForm.TABLET,
                route=MedicineRoute.ORAL,
                atc_code="C09AA03",
                category="ESSENTIAL",
                storage_temp_min=15.0,
                storage_temp_max=30.0,
                cold_chain=False,
                controlled_schedule=ControlledSchedule.NONE,
                is_active=True,
            ),
            Medicine(
                id=uuid4(),
                generic_name="Atorvastatin",
                brand_name="Lipitor",
                strength="20mg",
                form=MedicineForm.TABLET,
                route=MedicineRoute.ORAL,
                atc_code="C10AA05",
                category="ESSENTIAL",
                storage_temp_min=15.0,
                storage_temp_max=30.0,
                cold_chain=False,
                controlled_schedule=ControlledSchedule.NONE,
                is_active=True,
            ),
            Medicine(
                id=uuid4(),
                generic_name="Omeprazole",
                brand_name="Prilosec",
                strength="20mg",
                form=MedicineForm.CAPSULE,
                route=MedicineRoute.ORAL,
                atc_code="A02BC01",
                category="ESSENTIAL",
                storage_temp_min=15.0,
                storage_temp_max=30.0,
                cold_chain=False,
                controlled_schedule=ControlledSchedule.NONE,
                is_active=True,
            ),
            # Routine medicines
            Medicine(
                id=uuid4(),
                generic_name="Vitamin D3",
                brand_name="D-Vita",
                strength="1000 IU",
                form=MedicineForm.CAPSULE,
                route=MedicineRoute.ORAL,
                atc_code="A11CC05",
                category="ROUTINE",
                storage_temp_min=15.0,
                storage_temp_max=30.0,
                cold_chain=False,
                controlled_schedule=ControlledSchedule.NONE,
                is_active=True,
            ),
            Medicine(
                id=uuid4(),
                generic_name="Cetirizine",
                brand_name="Zyrtec",
                strength="10mg",
                form=MedicineForm.TABLET,
                route=MedicineRoute.ORAL,
                atc_code="R06AE07",
                category="ROUTINE",
                storage_temp_min=15.0,
                storage_temp_max=30.0,
                cold_chain=False,
                controlled_schedule=ControlledSchedule.NONE,
                is_active=True,
            ),
            Medicine(
                id=uuid4(),
                generic_name="Loratadine",
                brand_name="Claritin",
                strength="10mg",
                form=MedicineForm.TABLET,
                route=MedicineRoute.ORAL,
                atc_code="R06AX13",
                category="ROUTINE",
                storage_temp_min=15.0,
                storage_temp_max=30.0,
                cold_chain=False,
                controlled_schedule=ControlledSchedule.NONE,
                is_active=True,
            ),
            Medicine(
                id=uuid4(),
                generic_name="Multivitamin",
                brand_name="Centrum",
                strength="Standard",
                form=MedicineForm.TABLET,
                route=MedicineRoute.ORAL,
                atc_code="A11AA03",
                category="ROUTINE",
                storage_temp_min=15.0,
                storage_temp_max=30.0,
                cold_chain=False,
                controlled_schedule=ControlledSchedule.NONE,
                is_active=True,
            ),
        ]

        for medicine in medicines:
            db.add(medicine)

        await db.commit()

        print(f"Created {len(hospitals)} hospitals")
        print(f"Created {len(users)} users")
        print(f"Created {len(medicines)} medicines")
        print("\nDemo credentials:")
        print("  Super Admin: superadmin@medichain.ai / admin123")
        print("  Hospital Manager (City General): admin@citygeneral.com / HospitalAdmin123!")
        print("  Hospital Manager (St. Mary's): admin@stmarys.com / HospitalAdmin123!")
        print("  Pharmacy Staff (City General): inventory@citygeneral.com / InventoryMgr123!")
        print("  Pharmacy Staff (St. Mary's): inventory@stmarys.com / InventoryMgr123!")
        print("  Pharmacy Staff (City General): pharmacist@citygeneral.com / Pharmacist123!")
        print("  Viewer (City General): viewer@citygeneral.com / Viewer123!")


if __name__ == "__main__":
    asyncio.run(seed_data())