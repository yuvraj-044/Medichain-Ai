#!/usr/bin/env python3
"""
Comprehensive seed data script for MediChain AI Phase 2.

Creates:
- 10 hospitals
- 30 medicines
- Multiple suppliers
- 500+ inventory batches
- 10,000+ consumption records
- Demo scenario: Hospital A & Hospital B with Medicine X for transfer simulation

All data is generated with a fixed random seed for reproducibility.
Demo simulation inventory is kept separate from real application inventory.
"""

import asyncio
import random
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from typing import List, Dict, Any
import uuid

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy import select, func, insert, text
from sqlalchemy.orm import selectinload

from app.models import (
    BaseModel,
    User, UserRole,
    Hospital,
    Medicine, MedicineForm, MedicineRoute, ControlledSchedule,
    InventoryBatch, Consumption, StockMovement, Reservation,
    MovementType, ReferenceType,
    Transfer, TransferItem, TransferStatus, TransferPriority,
    Procurement, Supplier, ProcurementStatus, ProcurementPriority,
    Simulation, SimInventory, SimulationStatus, ScenarioType,
    Alert, AlertType, AlertSeverity, AlertStatus,
    MedicineCompatibility, CompatibilityStatus, StorageCondition,
)
from app.core.config import settings
from app.core.security import get_password_hash


# Fixed random seed for reproducibility
RANDOM_SEED = 42
random.seed(RANDOM_SEED)

# Demo Medicine X ID (will be set after creation)
DEMO_MEDICINE_X_ID = None
DEMO_HOSPITAL_A_ID = None
DEMO_HOSPITAL_B_ID = None


async def create_engine_and_session():
    """Create database engine and session factory."""
    engine = create_async_engine(
        settings.DATABASE_URL,
        echo=settings.DATABASE_ECHO,
        pool_pre_ping=True,
    )
    async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    return engine, async_session


async def seed_users(session: AsyncSession) -> List[User]:
    """Create demo users with different roles."""
    print("Creating users...")

    # First create a hospital for hospital-scoped users
    demo_hospital = Hospital(
        name="Demo General Hospital",
        hospital_type="GENERAL",
        address="123 Demo St, Demo City, DC 12345",
        latitude=40.7128,
        longitude=-74.0060,
        contact_phone="+1-555-0100",
        contact_email="admin@demohospital.com",
        bed_capacity=300,
        departments=["ER", "ICU", "Pharmacy", "General Medicine", "Surgery"],
        is_active=True,
        safety_stock={},
        procurement_lead_times={},
    )
    session.add(demo_hospital)
    await session.flush()

    users_data = [
        {
            "email": "superadmin@medichain.ai",
            "full_name": "Super Admin",
            "role": UserRole.SUPER_ADMIN,
            "hospital_id": None,
            "password": "superadmin123",
        },
        {
            "email": "networkadmin@medichain.ai",
            "full_name": "Network Admin",
            "role": UserRole.NETWORK_ADMIN,
            "hospital_id": None,
            "password": "networkadmin123",
        },
        {
            "email": "hospitalmgr@medichain.ai",
            "full_name": "Hospital Manager",
            "role": UserRole.HOSPITAL_MANAGER,
            "hospital_id": demo_hospital.id,
            "password": "hospitalmgr123",
        },
        {
            "email": "pharmacist@medichain.ai",
            "full_name": "Pharmacy Staff",
            "role": UserRole.PHARMACY_STAFF,
            "hospital_id": demo_hospital.id,
            "password": "pharmacist123",
        },
        {
            "email": "viewer@medichain.ai",
            "full_name": "Viewer User",
            "role": UserRole.VIEWER,
            "hospital_id": demo_hospital.id,
            "password": "viewer123",
        },
    ]

    users = []
    for udata in users_data:
        password = udata.pop("password")
        user = User(
            hashed_password=get_password_hash(password),
            **udata,
        )
        session.add(user)
        users.append(user)

    await session.flush()
    print(f"Created {len(users)} users")
    return users


async def seed_hospitals(session: AsyncSession) -> List[Hospital]:
    """Create 10 hospitals including demo hospitals A and B."""
    print("Creating hospitals...")

    hospitals_data = [
        {
            "name": "City General Hospital",
            "hospital_type": "GENERAL",
            "address": "100 Main St, Springfield, IL 62701",
            "latitude": 39.7817,
            "longitude": -89.6501,
            "bed_capacity": 450,
            "departments": ["ER", "ICU", "Cardiology", "Oncology", "Pharmacy", "Surgery", "Pediatrics"],
        },
        {
            "name": "Metro Medical Center",
            "hospital_type": "GENERAL",
            "address": "200 Oak Ave, Metropolis, NY 10001",
            "latitude": 40.7128,
            "longitude": -74.0060,
            "bed_capacity": 600,
            "departments": ["ER", "ICU", "Trauma", "Neurology", "Pharmacy", "Surgery", "Radiology"],
        },
        {
            "name": "Riverside Community Hospital",
            "hospital_type": "COMMUNITY",
            "address": "300 River Rd, Riverside, CA 92501",
            "latitude": 33.9533,
            "longitude": -117.3962,
            "bed_capacity": 200,
            "departments": ["ER", "Family Medicine", "Pharmacy", "Maternity", "Pediatrics"],
        },
        {
            "name": "University Teaching Hospital",
            "hospital_type": "TEACHING",
            "address": "400 Campus Dr, College Town, MA 02138",
            "latitude": 42.3736,
            "longitude": -71.1097,
            "bed_capacity": 800,
            "departments": ["ER", "ICU", "Research", "Pharmacy", "All Specialties"],
        },
        {
            "name": "Children's Specialty Hospital",
            "hospital_type": "SPECIALTY",
            "address": "500 Kids Blvd, Pediatria, TX 77001",
            "latitude": 29.7604,
            "longitude": -95.3698,
            "bed_capacity": 300,
            "departments": ["Pediatric ER", "NICU", "Pediatric Oncology", "Pharmacy", "Surgery"],
        },
        {
            "name": "Veterans Medical Center",
            "hospital_type": "GOVERNMENT",
            "address": "600 Patriot Way, Capital City, DC 20001",
            "latitude": 38.9072,
            "longitude": -77.0369,
            "bed_capacity": 500,
            "departments": ["ER", "ICU", "Mental Health", "Pharmacy", "Rehabilitation"],
        },
        {
            "name": "Regional Medical Center",
            "hospital_type": "REGIONAL",
            "address": "700 Regional Pkwy, Hub City, GA 30301",
            "latitude": 33.7490,
            "longitude": -84.3880,
            "bed_capacity": 550,
            "departments": ["ER", "ICU", "Trauma", "Pharmacy", "Cardiology", "Surgery"],
        },
        # Demo Hospital A - Low stock, high demand
        {
            "name": "Demo Hospital A (Low Stock)",
            "hospital_type": "GENERAL",
            "address": "800 Demo Ave A, Transfer City, TC 10001",
            "latitude": 41.8781,
            "longitude": -87.6298,
            "bed_capacity": 250,
            "departments": ["ER", "ICU", "Pharmacy", "General Medicine"],
            "safety_stock": {},
            "procurement_lead_times": {},
        },
        # Demo Hospital B - High stock, low demand
        {
            "name": "Demo Hospital B (High Stock)",
            "hospital_type": "GENERAL",
            "address": "900 Demo Ave B, Transfer City, TC 10002",
            "latitude": 41.8800,
            "longitude": -87.6300,
            "bed_capacity": 300,
            "departments": ["ER", "ICU", "Pharmacy", "General Medicine"],
            "safety_stock": {},
            "procurement_lead_times": {},
        },
        {
            "name": "Coastal Health Hospital",
            "hospital_type": "GENERAL",
            "address": "1000 Shore Dr, Seaside, FL 33101",
            "latitude": 25.7617,
            "longitude": -80.1918,
            "bed_capacity": 350,
            "departments": ["ER", "ICU", "Pharmacy", "Geriatrics", "Surgery"],
        },
    ]

    hospitals = []
    for i, hdata in enumerate(hospitals_data):
        # Set safety stock and lead times for demo hospitals
        if "Demo Hospital A" in hdata["name"]:
            hdata["safety_stock"] = {}
            hdata["procurement_lead_times"] = {}
        elif "Demo Hospital B" in hdata["name"]:
            hdata["safety_stock"] = {}
            hdata["procurement_lead_times"] = {}
        else:
            hdata["safety_stock"] = {}
            hdata["procurement_lead_times"] = {}

        hospital = Hospital(
            contact_phone=f"+1-555-{1000 + i:04d}",
            contact_email=f"admin@hospital{i+1}.com",
            is_active=True,
            **hdata,
        )
        session.add(hospital)
        hospitals.append(hospital)

    await session.flush()

    # Find demo hospitals
    global DEMO_HOSPITAL_A_ID, DEMO_HOSPITAL_B_ID
    for h in hospitals:
        if "Demo Hospital A" in h.name:
            DEMO_HOSPITAL_A_ID = h.id
        elif "Demo Hospital B" in h.name:
            DEMO_HOSPITAL_B_ID = h.id

    print(f"Created {len(hospitals)} hospitals")
    print(f"  Demo Hospital A ID: {DEMO_HOSPITAL_A_ID}")
    print(f"  Demo Hospital B ID: {DEMO_HOSPITAL_B_ID}")
    return hospitals


async def seed_medicines(session: AsyncSession) -> List[Medicine]:
    """Create 30 medicines including Medicine X for demo."""
    print("Creating medicines...")

    medicines_data = [
        # Demo Medicine X - Paracetamol 500mg
        {
            "generic_name": "Paracetamol",
            "brand_name": "Medicine X",
            "strength": "500mg",
            "form": MedicineForm.TABLET,
            "route": MedicineRoute.ORAL,
            "atc_code": "N02BE01",
            "category": "ANALGESIC",
            "storage_temp_min": 15.0,
            "storage_temp_max": 30.0,
            "cold_chain": False,
            "controlled_schedule": ControlledSchedule.NONE,
        },
        # Common medicines
        {
            "generic_name": "Ibuprofen",
            "brand_name": "Advil",
            "strength": "200mg",
            "form": MedicineForm.TABLET,
            "route": MedicineRoute.ORAL,
            "atc_code": "M01AE01",
            "category": "NSAID",
            "storage_temp_min": 15.0,
            "storage_temp_max": 30.0,
            "cold_chain": False,
            "controlled_schedule": ControlledSchedule.NONE,
        },
        {
            "generic_name": "Amoxicillin",
            "brand_name": "Amoxil",
            "strength": "500mg",
            "form": MedicineForm.CAPSULE,
            "route": MedicineRoute.ORAL,
            "atc_code": "J01CA04",
            "category": "ANTIBIOTIC",
            "storage_temp_min": 15.0,
            "storage_temp_max": 25.0,
            "cold_chain": False,
            "controlled_schedule": ControlledSchedule.NONE,
        },
        {
            "generic_name": "Ciprofloxacin",
            "brand_name": "Cipro",
            "strength": "500mg",
            "form": MedicineForm.TABLET,
            "route": MedicineRoute.ORAL,
            "atc_code": "J01MA02",
            "category": "ANTIBIOTIC",
            "storage_temp_min": 15.0,
            "storage_temp_max": 30.0,
            "cold_chain": False,
            "controlled_schedule": ControlledSchedule.NONE,
        },
        {
            "generic_name": "Metformin",
            "brand_name": "Glucophage",
            "strength": "500mg",
            "form": MedicineForm.TABLET,
            "route": MedicineRoute.ORAL,
            "atc_code": "A10BA02",
            "category": "ANTIDIABETIC",
            "storage_temp_min": 15.0,
            "storage_temp_max": 30.0,
            "cold_chain": False,
            "controlled_schedule": ControlledSchedule.NONE,
        },
        {
            "generic_name": "Lisinopril",
            "brand_name": "Prinivil",
            "strength": "10mg",
            "form": MedicineForm.TABLET,
            "route": MedicineRoute.ORAL,
            "atc_code": "C09AA03",
            "category": "ANTIHYPERTENSIVE",
            "storage_temp_min": 15.0,
            "storage_temp_max": 30.0,
            "cold_chain": False,
            "controlled_schedule": ControlledSchedule.NONE,
        },
        {
            "generic_name": "Atorvastatin",
            "brand_name": "Lipitor",
            "strength": "20mg",
            "form": MedicineForm.TABLET,
            "route": MedicineRoute.ORAL,
            "atc_code": "C10AA05",
            "category": "STATIN",
            "storage_temp_min": 15.0,
            "storage_temp_max": 30.0,
            "cold_chain": False,
            "controlled_schedule": ControlledSchedule.NONE,
        },
        {
            "generic_name": "Omeprazole",
            "brand_name": "Prilosec",
            "strength": "20mg",
            "form": MedicineForm.CAPSULE,
            "route": MedicineRoute.ORAL,
            "atc_code": "A02BC01",
            "category": "PPI",
            "storage_temp_min": 15.0,
            "storage_temp_max": 30.0,
            "cold_chain": False,
            "controlled_schedule": ControlledSchedule.NONE,
        },
        {
            "generic_name": "Salbutamol",
            "brand_name": "Ventolin",
            "strength": "100mcg/dose",
            "form": MedicineForm.INHALER,
            "route": MedicineRoute.INHALATION,
            "atc_code": "R03AC02",
            "category": "BRONCHODILATOR",
            "storage_temp_min": 15.0,
            "storage_temp_max": 30.0,
            "cold_chain": False,
            "controlled_schedule": ControlledSchedule.NONE,
        },
        {
            "generic_name": "Insulin Glargine",
            "brand_name": "Lantus",
            "strength": "100U/mL",
            "form": MedicineForm.INJECTION,
            "route": MedicineRoute.SUBCUTANEOUS,
            "atc_code": "A10AE04",
            "category": "INSULIN",
            "storage_temp_min": 2.0,
            "storage_temp_max": 8.0,
            "cold_chain": True,
            "controlled_schedule": ControlledSchedule.NONE,
        },
        # More medicines to reach 30
        {
            "generic_name": "Warfarin",
            "brand_name": "Coumadin",
            "strength": "5mg",
            "form": MedicineForm.TABLET,
            "route": MedicineRoute.ORAL,
            "atc_code": "B01AA03",
            "category": "ANTICOAGULANT",
            "storage_temp_min": 15.0,
            "storage_temp_max": 30.0,
            "cold_chain": False,
            "controlled_schedule": ControlledSchedule.NONE,
        },
        {
            "generic_name": "Furosemide",
            "brand_name": "Lasix",
            "strength": "40mg",
            "form": MedicineForm.TABLET,
            "route": MedicineRoute.ORAL,
            "atc_code": "C03CA01",
            "category": "DIURETIC",
            "storage_temp_min": 15.0,
            "storage_temp_max": 30.0,
            "cold_chain": False,
            "controlled_schedule": ControlledSchedule.NONE,
        },
        {
            "generic_name": "Prednisone",
            "brand_name": "Deltasone",
            "strength": "20mg",
            "form": MedicineForm.TABLET,
            "route": MedicineRoute.ORAL,
            "atc_code": "H02AB07",
            "category": "CORTICOSTEROID",
            "storage_temp_min": 15.0,
            "storage_temp_max": 30.0,
            "cold_chain": False,
            "controlled_schedule": ControlledSchedule.NONE,
        },
        {
            "generic_name": "Levothyroxine",
            "brand_name": "Synthroid",
            "strength": "100mcg",
            "form": MedicineForm.TABLET,
            "route": MedicineRoute.ORAL,
            "atc_code": "H03AA01",
            "category": "THYROID",
            "storage_temp_min": 15.0,
            "storage_temp_max": 30.0,
            "cold_chain": False,
            "controlled_schedule": ControlledSchedule.NONE,
        },
        {
            "generic_name": "Amlodipine",
            "brand_name": "Norvasc",
            "strength": "5mg",
            "form": MedicineForm.TABLET,
            "route": MedicineRoute.ORAL,
            "atc_code": "C08CA01",
            "category": "ANTIHYPERTENSIVE",
            "storage_temp_min": 15.0,
            "storage_temp_max": 30.0,
            "cold_chain": False,
            "controlled_schedule": ControlledSchedule.NONE,
        },
        {
            "generic_name": "Gabapentin",
            "brand_name": "Neurontin",
            "strength": "300mg",
            "form": MedicineForm.CAPSULE,
            "route": MedicineRoute.ORAL,
            "atc_code": "N03AX12",
            "category": "ANTIEPILEPTIC",
            "storage_temp_min": 15.0,
            "storage_temp_max": 30.0,
            "cold_chain": False,
            "controlled_schedule": ControlledSchedule.NONE,
        },
        {
            "generic_name": "Tramadol",
            "brand_name": "Ultram",
            "strength": "50mg",
            "form": MedicineForm.TABLET,
            "route": MedicineRoute.ORAL,
            "atc_code": "N02AX02",
            "category": "ANALGESIC",
            "storage_temp_min": 15.0,
            "storage_temp_max": 30.0,
            "cold_chain": False,
            "controlled_schedule": ControlledSchedule.SCHEDULE_IV,
        },
        {
            "generic_name": "Morphine",
            "brand_name": "MS Contin",
            "strength": "30mg",
            "form": MedicineForm.TABLET,
            "route": MedicineRoute.ORAL,
            "atc_code": "N02AA01",
            "category": "OPIOID",
            "storage_temp_min": 15.0,
            "storage_temp_max": 30.0,
            "cold_chain": False,
            "controlled_schedule": ControlledSchedule.SCHEDULE_II,
        },
        {
            "generic_name": "Ceftriaxone",
            "brand_name": "Rocephin",
            "strength": "1g",
            "form": MedicineForm.INJECTION,
            "route": MedicineRoute.INTRAVENOUS,
            "atc_code": "J01DD04",
            "category": "ANTIBIOTIC",
            "storage_temp_min": 15.0,
            "storage_temp_max": 25.0,
            "cold_chain": False,
            "controlled_schedule": ControlledSchedule.NONE,
        },
        {
            "generic_name": "Vancomycin",
            "brand_name": "Vancocin",
            "strength": "500mg",
            "form": MedicineForm.INJECTION,
            "route": MedicineRoute.INTRAVENOUS,
            "atc_code": "J01XA01",
            "category": "ANTIBIOTIC",
            "storage_temp_min": 2.0,
            "storage_temp_max": 8.0,
            "cold_chain": True,
            "controlled_schedule": ControlledSchedule.NONE,
        },
        {
            "generic_name": "Heparin",
            "brand_name": "Heparin Sodium",
            "strength": "5000U/mL",
            "form": MedicineForm.INJECTION,
            "route": MedicineRoute.INTRAVENOUS,
            "atc_code": "B01AB01",
            "category": "ANTICOAGULANT",
            "storage_temp_min": 15.0,
            "storage_temp_max": 30.0,
            "cold_chain": False,
            "controlled_schedule": ControlledSchedule.NONE,
        },
        {
            "generic_name": "Dopamine",
            "brand_name": "Intropin",
            "strength": "40mg/mL",
            "form": MedicineForm.INJECTION,
            "route": MedicineRoute.INTRAVENOUS,
            "atc_code": "C01CA04",
            "category": "VASOPRESSOR",
            "storage_temp_min": 15.0,
            "storage_temp_max": 30.0,
            "cold_chain": False,
            "controlled_schedule": ControlledSchedule.NONE,
        },
        {
            "generic_name": "Midazolam",
            "brand_name": "Versed",
            "strength": "5mg/mL",
            "form": MedicineForm.INJECTION,
            "route": MedicineRoute.INTRAVENOUS,
            "atc_code": "N05CD08",
            "category": "SEDATIVE",
            "storage_temp_min": 15.0,
            "storage_temp_max": 30.0,
            "cold_chain": False,
            "controlled_schedule": ControlledSchedule.SCHEDULE_IV,
        },
        {
            "generic_name": "Propofol",
            "brand_name": "Diprivan",
            "strength": "10mg/mL",
            "form": MedicineForm.INJECTION,
            "route": MedicineRoute.INTRAVENOUS,
            "atc_code": "N01AX10",
            "category": "ANESTHETIC",
            "storage_temp_min": 15.0,
            "storage_temp_max": 25.0,
            "cold_chain": False,
            "controlled_schedule": ControlledSchedule.NONE,
        },
        {
            "generic_name": "Epinephrine",
            "brand_name": "Adrenalin",
            "strength": "1mg/mL",
            "form": MedicineForm.INJECTION,
            "route": MedicineRoute.INTRAMUSCULAR,
            "atc_code": "C01AA03",
            "category": "VASOPRESSOR",
            "storage_temp_min": 15.0,
            "storage_temp_max": 30.0,
            "cold_chain": False,
            "controlled_schedule": ControlledSchedule.NONE,
        },
        {
            "generic_name": "Naloxone",
            "brand_name": "Narcan",
            "strength": "0.4mg/mL",
            "form": MedicineForm.INJECTION,
            "route": MedicineRoute.INTRAMUSCULAR,
            "atc_code": "V03AB15",
            "category": "ANTIDOTE",
            "storage_temp_min": 15.0,
            "storage_temp_max": 30.0,
            "cold_chain": False,
            "controlled_schedule": ControlledSchedule.NONE,
        },
        {
            "generic_name": "Diazepam",
            "brand_name": "Valium",
            "strength": "10mg",
            "form": MedicineForm.TABLET,
            "route": MedicineRoute.ORAL,
            "atc_code": "N05BA01",
            "category": "ANXIOLYTIC",
            "storage_temp_min": 15.0,
            "storage_temp_max": 30.0,
            "cold_chain": False,
            "controlled_schedule": ControlledSchedule.SCHEDULE_IV,
        },
        {
            "generic_name": "Lorazepam",
            "brand_name": "Ativan",
            "strength": "2mg",
            "form": MedicineForm.TABLET,
            "route": MedicineRoute.ORAL,
            "atc_code": "N05BA06",
            "category": "ANXIOLYTIC",
            "storage_temp_min": 15.0,
            "storage_temp_max": 30.0,
            "cold_chain": False,
            "controlled_schedule": ControlledSchedule.SCHEDULE_IV,
        },
        {
            "generic_name": "Pantoprazole",
            "brand_name": "Protonix",
            "strength": "40mg",
            "form": MedicineForm.TABLET,
            "route": MedicineRoute.ORAL,
            "atc_code": "A02BC02",
            "category": "PPI",
            "storage_temp_min": 15.0,
            "storage_temp_max": 30.0,
            "cold_chain": False,
            "controlled_schedule": ControlledSchedule.NONE,
        },
        {
            "generic_name": "Sertraline",
            "brand_name": "Zoloft",
            "strength": "50mg",
            "form": MedicineForm.TABLET,
            "route": MedicineRoute.ORAL,
            "atc_code": "N06AB06",
            "category": "ANTIDEPRESSANT",
            "storage_temp_min": 15.0,
            "storage_temp_max": 30.0,
            "cold_chain": False,
            "controlled_schedule": ControlledSchedule.NONE,
        },
        {
            "generic_name": "Metoprolol",
            "brand_name": "Lopressor",
            "strength": "50mg",
            "form": MedicineForm.TABLET,
            "route": MedicineRoute.ORAL,
            "atc_code": "C07AB02",
            "category": "BETA_BLOCKER",
            "storage_temp_min": 15.0,
            "storage_temp_max": 30.0,
            "cold_chain": False,
            "controlled_schedule": ControlledSchedule.NONE,
        },
    ]

    medicines = []
    for mdata in medicines_data:
        medicine = Medicine(is_active=True, **mdata)
        session.add(medicine)
        medicines.append(medicine)

    await session.flush()

    # Find Medicine X
    global DEMO_MEDICINE_X_ID
    for m in medicines:
        if m.brand_name == "Medicine X":
            DEMO_MEDICINE_X_ID = m.id
            break

    print(f"Created {len(medicines)} medicines")
    print(f"  Demo Medicine X ID: {DEMO_MEDICINE_X_ID}")
    return medicines


async def seed_suppliers(session: AsyncSession) -> List[Supplier]:
    """Create multiple suppliers."""
    print("Creating suppliers...")

    suppliers_data = [
        {
            "name": "MediSupply Global",
            "contact_name": "John Smith",
            "contact_email": "john@medisupply.com",
            "contact_phone": "+1-800-555-0100",
            "address": "1000 Pharma Blvd, Pharma City, PC 10001",
            "lead_time_days": 7,
            "minimum_order_value": Decimal("5000.00"),
            "payment_terms": "Net 30",
            "is_active": True,
            "is_preferred": True,
        },
        {
            "name": "HealthCare Distributors Inc",
            "contact_name": "Jane Doe",
            "contact_email": "jane@healthcaredist.com",
            "contact_phone": "+1-800-555-0200",
            "address": "2000 Medical Way, Health Town, HT 20002",
            "lead_time_days": 5,
            "minimum_order_value": Decimal("3000.00"),
            "payment_terms": "Net 45",
            "is_active": True,
            "is_preferred": True,
        },
        {
            "name": "PharmaLink Supplies",
            "contact_name": "Bob Wilson",
            "contact_email": "bob@pharmalink.com",
            "contact_phone": "+1-800-555-0300",
            "address": "3000 Drug Dr, Medicine Valley, MV 30003",
            "lead_time_days": 10,
            "minimum_order_value": Decimal("2000.00"),
            "payment_terms": "Net 30",
            "is_active": True,
            "is_preferred": False,
        },
        {
            "name": "Global Med Logistics",
            "contact_name": "Alice Brown",
            "contact_email": "alice@globalmedlog.com",
            "contact_phone": "+1-800-555-0400",
            "address": "4000 Logistics Ln, Supply City, SC 40004",
            "lead_time_days": 14,
            "minimum_order_value": Decimal("10000.00"),
            "payment_terms": "Net 60",
            "is_active": True,
            "is_preferred": False,
        },
        {
            "name": "QuickMeds Express",
            "contact_name": "Charlie Davis",
            "contact_email": "charlie@quickmeds.com",
            "contact_phone": "+1-800-555-0500",
            "address": "5000 Express Rd, Fast Town, FT 50005",
            "lead_time_days": 3,
            "minimum_order_value": Decimal("1000.00"),
            "payment_terms": "Net 15",
            "is_active": True,
            "is_preferred": True,
        },
        {
            "name": "Specialty Pharma Co",
            "contact_name": "Diana Evans",
            "contact_email": "diana@specialtypharma.com",
            "contact_phone": "+1-800-555-0600",
            "address": "6000 Specialty St, Niche City, NC 60006",
            "lead_time_days": 21,
            "minimum_order_value": Decimal("5000.00"),
            "payment_terms": "Net 30",
            "is_active": True,
            "is_preferred": False,
        },
    ]

    suppliers = []
    for sdata in suppliers_data:
        supplier = Supplier(**sdata)
        session.add(supplier)
        suppliers.append(supplier)

    await session.flush()
    print(f"Created {len(suppliers)} suppliers")
    return suppliers


async def seed_inventory_batches(
    session: AsyncSession,
    hospitals: List[Hospital],
    medicines: List[Medicine],
    suppliers: List[Supplier],
) -> List[InventoryBatch]:
    """Create 500+ inventory batches across hospitals and medicines."""
    print("Creating inventory batches...")

    batches = []
    batch_number_counter = 1
    batch_objects = []

    # Create batches for each hospital-medicine combination
    # Target: ~500+ batches = ~10 hospitals * 30 medicines * ~2 batches each

    for hospital in hospitals:
        for medicine in medicines:
            # Determine number of batches for this hospital-medicine (1-3)
            num_batches = random.randint(1, 3)

            for _ in range(num_batches):
                # Generate batch number
                batch_number = f"BATCH-{batch_number_counter:06d}"
                batch_number_counter += 1

                # Expiry date: 30 days to 2 years from now
                days_to_expiry = random.randint(30, 730)
                expiry_date = date.today() + timedelta(days=days_to_expiry)

                # Manufacture date: 6-24 months before expiry
                days_since_manufacture = random.randint(180, 540)
                manufacture_date = expiry_date - timedelta(days=days_since_manufacture)

                # Quantity on hand: varies by hospital and medicine
                # Demo hospitals get specific quantities for Medicine X
                if hospital.id == DEMO_HOSPITAL_A_ID and medicine.id == DEMO_MEDICINE_X_ID:
                    quantity_on_hand = 10  # Demo scenario: Hospital A has 10 units
                elif hospital.id == DEMO_HOSPITAL_B_ID and medicine.id == DEMO_MEDICINE_X_ID:
                    quantity_on_hand = 100  # Demo scenario: Hospital B has 100 units
                else:
                    # Normal distribution for other medicines/hospitals
                    base_qty = random.randint(20, 200)
                    quantity_on_hand = base_qty

                # Reserved quantity: 0-20% of on hand
                max_reserved = quantity_on_hand // 5
                quantity_reserved = random.randint(0, max_reserved) if max_reserved > 0 else 0

                # Unit cost
                unit_cost = Decimal(str(round(random.uniform(0.50, 50.00), 2)))

                # Received date: within last 180 days
                days_ago = random.randint(1, 180)
                received_date = date.today() - timedelta(days=days_ago)

                # Storage location
                storage_locations = ["Pharmacy Main", "Pharmacy Cold", "ER Stock", "ICU Stock", "Ward A", "Ward B"]
                storage_location = random.choice(storage_locations)

                # Supplier
                supplier = random.choice(suppliers)

                batch_objects.append({
                    "id": uuid.uuid4(),
                    "hospital_id": hospital.id,
                    "medicine_id": medicine.id,
                    "batch_number": batch_number,
                    "expiry_date": expiry_date,
                    "manufacture_date": manufacture_date,
                    "quantity_on_hand": quantity_on_hand,
                    "quantity_reserved": quantity_reserved,
                    "unit_cost": unit_cost,
                    "storage_location": storage_location,
                    "supplier_id": supplier.id,
                    "received_date": received_date,
                    "is_active": True,
                    "created_at": datetime.now(timezone.utc),
                    "updated_at": datetime.now(timezone.utc),
                    "deleted_at": None,
                })

    # Bulk insert batches
    if batch_objects:
        await session.execute(insert(InventoryBatch), batch_objects)
        await session.flush()

    # Fetch the created batches to return them with IDs
    result = await session.execute(select(InventoryBatch).where(InventoryBatch.batch_number.like("BATCH-%")))
    batches = list(result.scalars().all())

    print(f"Created {len(batches)} inventory batches")
    return batches


async def seed_consumption_records(
    session: AsyncSession,
    hospitals: List[Hospital],
    medicines: List[Medicine],
    batches: List[InventoryBatch],
) -> List[Consumption]:
    """Create 10,000+ consumption records over the past 180 days."""
    print("Creating consumption records...")

    # Group batches by hospital and medicine for FEFO consumption
    batches_by_hospital_medicine: Dict[tuple, List[InventoryBatch]] = {}
    for batch in batches:
        key = (batch.hospital_id, batch.medicine_id)
        if key not in batches_by_hospital_medicine:
            batches_by_hospital_medicine[key] = []
        batches_by_hospital_medicine[key].append(batch)

    # Sort batches by expiry date (FEFO)
    for key in batches_by_hospital_medicine:
        batches_by_hospital_medicine[key].sort(key=lambda b: b.expiry_date)

    departments = ["ER", "ICU", "General Medicine", "Surgery", "Pediatrics", "Oncology", "Cardiology"]
    consumption_objects = []

    # Generate consumption for past 180 days
    for day_offset in range(180):
        consumption_date = date.today() - timedelta(days=day_offset)

        # Weekend effect: lower consumption on weekends
        is_weekend = consumption_date.weekday() >= 5
        weekend_factor = 0.6 if is_weekend else 1.0

        for hospital in hospitals:
            for medicine in medicines:
                key = (hospital.id, medicine.id)
                available_batches = batches_by_hospital_medicine.get(key, [])

                if not available_batches:
                    continue

                # Base daily demand varies by hospital and medicine
                # Demo hospitals have specific demands for Medicine X
                if hospital.id == DEMO_HOSPITAL_A_ID and medicine.id == DEMO_MEDICINE_X_ID:
                    base_demand = 5  # Demo: Hospital A daily demand = 5
                elif hospital.id == DEMO_HOSPITAL_B_ID and medicine.id == DEMO_MEDICINE_X_ID:
                    base_demand = 4  # Demo: Hospital B daily demand = 4
                else:
                    # Normal demand: 1-20 units per day
                    base_demand = random.randint(1, 20)

                # Apply weekend factor and random variation
                daily_demand = max(0, int(base_demand * weekend_factor * random.uniform(0.5, 1.5)))

                if daily_demand == 0:
                    continue

                # Consume from batches using FEFO (First Expired First Out)
                remaining_demand = daily_demand
                for batch in available_batches:
                    if remaining_demand <= 0:
                        break

                    available = batch.quantity_on_hand - batch.quantity_reserved
                    if available <= 0:
                        continue

                    consume_qty = min(available, remaining_demand)

                    # Create consumption record for bulk insert
                    consumption_objects.append({
                        "id": uuid.uuid4(),
                        "hospital_id": hospital.id,
                        "medicine_id": medicine.id,
                        "batch_id": batch.id,
                        "quantity": consume_qty,
                        "consumption_date": consumption_date,
                        "department": random.choice(departments),
                        "patient_days": random.randint(1, 50) if random.random() > 0.5 else None,
                        "created_at": datetime.now(timezone.utc),
                        "updated_at": datetime.now(timezone.utc),
                        "deleted_at": None,
                    })

                    # Update batch quantity
                    batch.quantity_on_hand -= consume_qty
                    remaining_demand -= consume_qty

                # If we couldn't fulfill all demand, that's a stockout (record it)
                # For demo purposes, we don't create records for unfulfilled demand

    # Bulk insert consumptions
    if consumption_objects:
        await session.execute(insert(Consumption), consumption_objects)

    await session.flush()

    # Fetch count
    result = await session.execute(select(func.count(Consumption.id)).where(Consumption.consumption_date >= date.today() - timedelta(days=180)))
    count = result.scalar() or 0

    print(f"Created {count} consumption records")
    return []


async def seed_stock_movements(
    session: AsyncSession,
    hospitals: List[Hospital],
    medicines: List[Medicine],
    batches: List[InventoryBatch],
    users: List[User],
) -> List[StockMovement]:
    """Create stock movement records for receipts and adjustments."""
    print("Creating stock movements...")

    movement_objects = []

    # Create receipt movements for each batch (when they were received)
    for batch in batches:
        movement_objects.append({
            "id": uuid.uuid4(),
            "hospital_id": batch.hospital_id,
            "medicine_id": batch.medicine_id,
            "batch_id": batch.id,
            "quantity": batch.quantity_on_hand + batch.quantity_reserved,  # Original received qty
            "movement_type": MovementType.RECEIPT,
            "reference_type": ReferenceType.PROCUREMENT,
            "reference_id": None,
            "performed_by": users[0].id if users else None,
            "notes": f"Initial receipt of batch {batch.batch_number}",
            "created_at": datetime.now(timezone.utc),
            "updated_at": datetime.now(timezone.utc),
            "deleted_at": None,
        })

    # Add some random adjustments
    for _ in range(100):
        batch = random.choice(batches)
        adj_type = random.choice([MovementType.ADJUSTMENT_IN, MovementType.ADJUSTMENT_OUT])
        qty = random.randint(1, 10)

        if adj_type == MovementType.ADJUSTMENT_OUT:
            # Can't adjust out more than available
            available = batch.quantity_on_hand - batch.quantity_reserved
            qty = min(qty, available)
            if qty <= 0:
                continue
            batch.quantity_on_hand -= qty
        else:
            batch.quantity_on_hand += qty

        movement_objects.append({
            "id": uuid.uuid4(),
            "hospital_id": batch.hospital_id,
            "medicine_id": batch.medicine_id,
            "batch_id": batch.id,
            "quantity": qty,
            "movement_type": adj_type,
            "reference_type": ReferenceType.MANUAL,
            "reference_id": None,
            "performed_by": users[2].id if len(users) > 2 else users[0].id,
            "notes": f"Manual adjustment: {adj_type.value}",
            "created_at": datetime.now(timezone.utc),
            "updated_at": datetime.now(timezone.utc),
            "deleted_at": None,
        })

    # Bulk insert movements
    if movement_objects:
        await session.execute(insert(StockMovement), movement_objects)

    await session.flush()

    result = await session.execute(select(func.count(StockMovement.id)))
    count = result.scalar() or 0

    print(f"Created {count} stock movements")
    return []


async def seed_reservations(
    session: AsyncSession,
    hospitals: List[Hospital],
    medicines: List[Medicine],
    batches: List[InventoryBatch],
    users: List[User],
) -> List[Reservation]:
    """Create some reservations."""
    print("Creating reservations...")

    reservation_objects = []
    reasons = ["Surgery scheduled", "Patient allocation", "Emergency hold", "Transfer preparation", "Clinical trial"]
    now = datetime.now(timezone.utc)

    for _ in range(50):
        batch = random.choice(batches)
        available = batch.quantity_on_hand - batch.quantity_reserved

        if available <= 0:
            continue

        qty = random.randint(1, min(available, 20))
        batch.quantity_reserved += qty

        # Expires in 1-7 days
        expires_at = now + timedelta(days=random.randint(1, 7))

        reservation_objects.append({
            "id": uuid.uuid4(),
            "hospital_id": batch.hospital_id,
            "medicine_id": batch.medicine_id,
            "batch_id": batch.id,
            "quantity": qty,
            "reason": random.choice(reasons),
            "expires_at": expires_at,
            "created_by": users[3].id if len(users) > 3 else users[0].id,
            "created_at": now,
            "updated_at": now,
            "deleted_at": None,
        })

    # Bulk insert reservations
    if reservation_objects:
        await session.execute(insert(Reservation), reservation_objects)

    await session.flush()

    result = await session.execute(select(func.count(Reservation.id)))
    count = result.scalar() or 0

    print(f"Created {count} reservations")
    return []


async def seed_demo_scenario(
    session: AsyncSession,
    hospitals: List[Hospital],
    medicines: List[Medicine],
    batches: List[InventoryBatch],
    users: List[User],
) -> Dict[str, Any]:
    """Set up the specific demo scenario from requirements:

    Hospital A: Medicine X stock=10, daily demand=5, safety stock=10
    Hospital B: Medicine X stock=100, daily demand=4, safety stock=20, reserved=0
    Transport time = 1 day
    """
    print("Setting up demo scenario...")

    # The inventory batches for demo hospitals and Medicine X were already created
    # with the correct quantities. Let me verify and update if needed.

    demo_batches = [
        b for b in batches
        if b.medicine_id == DEMO_MEDICINE_X_ID
        and (b.hospital_id == DEMO_HOSPITAL_A_ID or b.hospital_id == DEMO_HOSPITAL_B_ID)
    ]

    for batch in demo_batches:
        if batch.hospital_id == DEMO_HOSPITAL_A_ID:
            # Hospital A: stock=10, safety=10, demand=5/day
            batch.quantity_on_hand = 10
            batch.quantity_reserved = 0
        elif batch.hospital_id == DEMO_HOSPITAL_B_ID:
            # Hospital B: stock=100, safety=20, demand=4/day, reserved=0
            batch.quantity_on_hand = 100
            batch.quantity_reserved = 0

    # Update hospital safety stock settings
    for hospital in hospitals:
        if hospital.id == DEMO_HOSPITAL_A_ID:
            hospital.safety_stock = {str(DEMO_MEDICINE_X_ID): 10}
            hospital.procurement_lead_times = {str(DEMO_MEDICINE_X_ID): 7}
        elif hospital.id == DEMO_HOSPITAL_B_ID:
            hospital.safety_stock = {str(DEMO_MEDICINE_X_ID): 20}
            hospital.procurement_lead_times = {str(DEMO_MEDICINE_X_ID): 7}

    # Create a transfer proposal for the demo scenario
    # Hospital A needs: lead_time_demand (5*7=35) + safety_stock (10) - current_stock (10) = 35
    # Hospital B can transfer: current_stock (100) - reserved (0) - planning_horizon_demand (4*5=20) - safety_stock (20) = 60
    # Recommended transfer: MIN(35, 60) = 35 units

    transfer_id = uuid.uuid4()
    transfer = Transfer(
        id=transfer_id,
        from_hospital_id=DEMO_HOSPITAL_B_ID,
        to_hospital_id=DEMO_HOSPITAL_A_ID,
        status=TransferStatus.DRAFT,
        priority=TransferPriority.HIGH,
        requested_by=users[2].id if len(users) > 2 else users[0].id,
        notes="Demo scenario: Emergency transfer of Medicine X from Hospital B to Hospital A",
        transport_time_hours=Decimal("24.0"),  # 1 day
        estimated_arrival=datetime.now(timezone.utc) + timedelta(hours=24),
    )
    session.add(transfer)
    await session.flush()

    transfer_item_id = uuid.uuid4()
    transfer_item = TransferItem(
        id=transfer_item_id,
        transfer_id=transfer.id,
        medicine_id=DEMO_MEDICINE_X_ID,
        batch_id=demo_batches[1].id if len(demo_batches) > 1 else demo_batches[0].id,  # Hospital B's batch
        proposed_quantity=35,
        dispatched_quantity=0,
        received_quantity=0,
        notes="Calculated transfer: Hospital A needs 35 units (7-day lead time demand + safety stock - current stock)",
    )
    session.add(transfer_item)

    # Create procurement for Hospital A as backup
    procurement_id = uuid.uuid4()
    procurement = Procurement(
        id=procurement_id,
        hospital_id=DEMO_HOSPITAL_A_ID,
        medicine_id=DEMO_MEDICINE_X_ID,
        suggested_quantity=50,
        approved_quantity=None,
        supplier_id=None,
        unit_cost=Decimal("1.50"),
        total_cost=Decimal("75.00"),
        expected_delivery_date=date.today() + timedelta(days=7),
        status=ProcurementStatus.PLANNED,
        priority=ProcurementPriority.HIGH,
        notes="Backup procurement if transfer insufficient",
        created_by=users[2].id if len(users) > 2 else users[0].id,
    )
    session.add(procurement)

    # Create alerts for the demo scenario
    alert_a_id = uuid.uuid4()
    alert_a = Alert(
        id=alert_a_id,
        hospital_id=DEMO_HOSPITAL_A_ID,
        medicine_id=DEMO_MEDICINE_X_ID,
        alert_type=AlertType.STOCKOUT_RISK,
        severity=AlertSeverity.CRITICAL,
        status=AlertStatus.ACTIVE,
        title="Critical Stockout Risk - Medicine X",
        message="Hospital A has only 10 units of Medicine X with daily demand of 5. Stockout expected in 2 days without transfer or procurement.",
        alert_metadata={"days_until_stockout": 2, "current_stock": 10, "daily_demand": 5},
    )
    session.add(alert_a)

    alert_b_id = uuid.uuid4()
    alert_b = Alert(
        id=alert_b_id,
        hospital_id=DEMO_HOSPITAL_B_ID,
        medicine_id=DEMO_MEDICINE_X_ID,
        alert_type=AlertType.SURPLUS_INVENTORY,
        severity=AlertSeverity.INFO,
        status=AlertStatus.ACTIVE,
        title="Surplus Inventory Available - Medicine X",
        message="Hospital B has 100 units of Medicine X with daily demand of 4. Up to 60 units available for transfer.",
        alert_metadata={"transferable_quantity": 60, "current_stock": 100, "daily_demand": 4},
    )
    session.add(alert_b)

    await session.flush()

    print("Demo scenario configured:")
    print(f"  Hospital A: Medicine X stock=10, daily demand=5, safety stock=10")
    print(f"  Hospital B: Medicine X stock=100, daily demand=4, safety stock=20, reserved=0")
    print(f"  Recommended transfer: 35 units from B to A")
    print(f"  Transport time: 1 day (24 hours)")

    return {
        "transfer_id": transfer.id,
        "procurement_id": procurement.id,
        "alert_ids": [alert_a.id, alert_b.id],
    }


async def seed_simulation_data(
    session: AsyncSession,
    hospitals: List[Hospital],
    medicines: List[Medicine],
    users: List[User],
) -> Simulation:
    """Create a demo simulation with isolated sim_inventory."""
    print("Creating simulation data...")

    # Create simulation scenario
    simulation = Simulation(
        name="Demo Emergency Transfer Simulation",
        description="Simulates the Medicine X transfer scenario from Hospital B to Hospital A over 14 days",
        scenario_type=ScenarioType.COMBINED,
        config={
            "type": "COMBINED",
            "parameters": {
                "sub_scenarios": [
                    {
                        "type": "DEMAND_SURGE",
                        "parameters": {
                            "demand_multiplier": 2.0,
                            "duration_days": 14,
                            "affected_hospitals": [str(DEMO_HOSPITAL_A_ID)],
                            "affected_medicine_ids": [str(DEMO_MEDICINE_X_ID)],
                        },
                        "weight": 1.0
                    }
                ],
                "interaction_model": "MULTIPLICATIVE"
            }
        },
        status=SimulationStatus.CREATED,
        created_by=users[0].id,
    )
    session.add(simulation)
    await session.flush()

    # Copy inventory for affected hospitals to sim_inventory (isolated from real inventory)
    for hospital in hospitals:
        for medicine in medicines:
            # Get real inventory batches for this hospital-medicine
            real_batches_result = await session.execute(
                select(InventoryBatch).where(
                    InventoryBatch.hospital_id == hospital.id,
                    InventoryBatch.medicine_id == medicine.id,
                    InventoryBatch.is_active == True,
                    InventoryBatch.deleted_at.is_(None)
                )
            )
            real_batches = list(real_batches_result.scalars().all())

            for batch in real_batches:
                # Create sim_inventory record (copy-on-write)
                sim_inv = SimInventory(
                    simulation_id=simulation.id,
                    hospital_id=hospital.id,
                    medicine_id=medicine.id,
                    batch_id=batch.id,
                    quantity_on_hand=batch.quantity_on_hand,
                    quantity_reserved=batch.quantity_reserved,
                    expiry_date=batch.expiry_date,
                )
                session.add(sim_inv)

    await session.flush()
    print(f"Created simulation {simulation.id} with isolated sim_inventory")
    return simulation


async def seed_medicine_compatibility(
    session: AsyncSession,
    medicines: List[Medicine],
) -> List[MedicineCompatibility]:
    """Create medicine compatibility records."""
    print("Creating medicine compatibility...")

    compatibilities = []

    # Some known incompatibilities
    incompatibility_pairs = [
        # (medicine1_generic, medicine2_generic, status, notes)
        ("Warfarin", "Amoxicillin", CompatibilityStatus.INCOMPATIBLE, "Increased bleeding risk"),
        ("Warfarin", "Ciprofloxacin", CompatibilityStatus.INCOMPATIBLE, "Increased INR"),
        ("Lisinopril", "Potassium supplements", CompatibilityStatus.CAUTION, "Hyperkalemia risk"),
        ("Digoxin", "Furosemide", CompatibilityStatus.CAUTION, "Hypokalemia increases digoxin toxicity"),
        ("Simvastatin", "Ciprofloxacin", CompatibilityStatus.CAUTION, "Increased statin levels"),
    ]

    # Find medicine IDs by generic name
    med_by_name = {m.generic_name: m.id for m in medicines}

    for med1_name, med2_name, status, notes in incompatibility_pairs:
        if med1_name in med_by_name and med2_name in med_by_name:
            # Add bidirectional compatibility
            for med1_id, med2_id in [(med_by_name[med1_name], med_by_name[med2_name]),
                                      (med_by_name[med2_name], med_by_name[med1_name])]:
                compat = MedicineCompatibility(
                    medicine_id=med1_id,
                    compatible_with_medicine_id=med2_id,
                    compatibility_status=status,
                    storage_condition=StorageCondition.ROOM_TEMPERATURE,
                    notes=notes,
                    is_bidirectional=True,
                )
                session.add(compat)
                compatibilities.append(compat)

    # Add some compatible pairs
    compatible_pairs = [
        ("Paracetamol", "Ibuprofen", CompatibilityStatus.COMPATIBLE, "Can be used together for pain"),
        ("Amoxicillin", "Omeprazole", CompatibilityStatus.COMPATIBLE, "No significant interaction"),
        ("Metformin", "Lisinopril", CompatibilityStatus.COMPATIBLE, "Common combination for diabetes/HTN"),
    ]

    for med1_name, med2_name, status, notes in compatible_pairs:
        if med1_name in med_by_name and med2_name in med_by_name:
            for med1_id, med2_id in [(med_by_name[med1_name], med_by_name[med2_name]),
                                      (med_by_name[med2_name], med_by_name[med1_name])]:
                compat = MedicineCompatibility(
                    medicine_id=med1_id,
                    compatible_with_medicine_id=med2_id,
                    compatibility_status=status,
                    storage_condition=StorageCondition.ROOM_TEMPERATURE,
                    notes=notes,
                    is_bidirectional=True,
                )
                session.add(compat)
                compatibilities.append(compat)

    await session.flush()
    print(f"Created {len(compatibilities)} medicine compatibility records")
    return compatibilities


async def main():
    """Main seeding function."""
    print("=" * 60)
    print("MediChain AI - Phase 2 Database Seeding")
    print(f"Random seed: {RANDOM_SEED}")
    print("=" * 60)

    engine, async_session = await create_engine_and_session()

    async with async_session() as session:
        try:
            # Create all tables
            async with engine.begin() as conn:
                await conn.run_sync(BaseModel.metadata.create_all)

            # Check if data already exists (idempotent)
            result = await session.execute(select(func.count(User.id)))
            user_count = result.scalar() or 0
            if user_count > 0:
                print("Database already seeded. Clearing existing data...")
                # Clear in reverse dependency order
                await session.execute(text("DELETE FROM sim_inventory"))
                await session.execute(text("DELETE FROM simulations"))
                await session.execute(text("DELETE FROM transfer_items"))
                await session.execute(text("DELETE FROM transfers"))
                await session.execute(text("DELETE FROM reservations"))
                await session.execute(text("DELETE FROM procurement"))
                await session.execute(text("DELETE FROM stock_movements"))
                await session.execute(text("DELETE FROM consumption"))
                await session.execute(text("DELETE FROM inventory_batches"))
                await session.execute(text("DELETE FROM suppliers"))
                await session.execute(text("DELETE FROM medicine_compatibility"))
                await session.execute(text("DELETE FROM alerts"))
                await session.execute(text("DELETE FROM users"))
                await session.execute(text("DELETE FROM hospitals"))
                await session.execute(text("DELETE FROM medicines"))
                await session.commit()
                print("Existing data cleared.")

            # Seed in order of dependencies
            users = await seed_users(session)
            hospitals = await seed_hospitals(session)
            medicines = await seed_medicines(session)
            suppliers = await seed_suppliers(session)
            batches = await seed_inventory_batches(session, hospitals, medicines, suppliers)
            consumptions = await seed_consumption_records(session, hospitals, medicines, batches)
            movements = await seed_stock_movements(session, hospitals, medicines, batches, users)
            reservations = await seed_reservations(session, hospitals, medicines, batches, users)
            demo_result = await seed_demo_scenario(session, hospitals, medicines, batches, users)
            simulation = await seed_simulation_data(session, hospitals, medicines, users)
            compatibilities = await seed_medicine_compatibility(session, medicines)

            # Commit all changes
            await session.commit()

            print("=" * 60)
            print("SEEDING COMPLETED SUCCESSFULLY")
            print("=" * 60)
            print(f"Users: {len(users)}")
            print(f"Hospitals: {len(hospitals)}")
            print(f"Medicines: {len(medicines)}")
            print(f"Suppliers: {len(suppliers)}")
            print(f"Inventory Batches: {len(batches)}")
            # Get consumption count
            result = await session.execute(select(func.count(Consumption.id)))
            consumption_count = result.scalar() or 0
            print(f"Consumption Records: {consumption_count}")
            # Get stock movement count
            result = await session.execute(select(func.count(StockMovement.id)))
            movement_count = result.scalar() or 0
            print(f"Stock Movements: {movement_count}")
            # Get reservation count
            result = await session.execute(select(func.count(Reservation.id)))
            reservation_count = result.scalar() or 0
            print(f"Reservations: {reservation_count}")
            print(f"Simulations: 1 (with isolated sim_inventory)")
            print(f"Medicine Compatibilities: {len(compatibilities)}")
            print("=" * 60)
            print("Demo Credentials:")
            print("  Super Admin: superadmin@medichain.ai / superadmin123")
            print("  Network Admin: networkadmin@medichain.ai / networkadmin123")
            print("  Hospital Manager: hospitalmgr@medichain.ai / hospitalmgr123")
            print("  Pharmacy Staff: pharmacist@medichain.ai / pharmacist123")
            print("  Viewer: viewer@medichain.ai / viewer123")
            print("=" * 60)

        except Exception as e:
            await session.rollback()
            print(f"ERROR: {e}")
            import traceback
            traceback.print_exc()
            raise
        finally:
            await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())