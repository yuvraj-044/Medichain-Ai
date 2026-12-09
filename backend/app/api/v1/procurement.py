"""
Procurement API Endpoints

REST API for intelligent procurement planning.
"""

from typing import Optional, List
from datetime import date, datetime, timedelta
from decimal import Decimal
from uuid import UUID
from fastapi import APIRouter, Depends, Query, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User, UserRole
from app.models.procurement import Procurement, Supplier, ProcurementStatus, ProcurementPriority
from app.ai.procurement import ProcurementUrgency
from app.schemas.procurement import (
    ReorderPointRequest,
    ReorderPointResponse,
    SafetyStockRequest,
    SafetyStockResponse,
    EOQRequest,
    EOQResponse,
    LeadTimeDemandRequest,
    LeadTimeDemandResponse,
    ProcurementRecommendationResponse,
    ProcurementRecommendationListResponse,
    ProcurementComparisonResponse,
    ConsolidatedOrderResponse,
    OrderConsolidationResponse,
    BudgetAllocationRequest,
    BudgetAllocationResponse,
    MultiHospitalPlanResponse,
    GenerateRecommendationsRequest,
    GenerateRecommendationsResponse,
    ProcurementStatisticsResponse,
)
from app.services.procurement_service import ProcurementService

router = APIRouter(tags=["Procurement"])


# =========================================================================
# Basic Calculations
# =========================================================================

@router.post("/reorder-point", response_model=ReorderPointResponse)
async def calculate_reorder_point(
    request: ReorderPointRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Calculate reorder point with safety stock and service level adjustment.

    Formula: ROP = Lead Time Demand + Safety Stock + Service Level Adjustment
    Where Service Level Adjustment = z * σ_d * √L
    """
    service = ProcurementService(db)
    return service.calculate_reorder_point(request)


@router.post("/safety-stock", response_model=SafetyStockResponse)
async def calculate_safety_stock(
    request: SafetyStockRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Calculate safety stock based on demand variability and service level.

    Formula: SS = z * σ_d * √L
    Where:
    - z = z-score for desired service level
    - σ_d = standard deviation of daily demand
    - L = lead time in days
    """
    service = ProcurementService(db)
    return service.calculate_safety_stock(request)


@router.post("/eoq", response_model=EOQResponse)
async def calculate_eoq(
    request: EOQRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Calculate Economic Order Quantity.

    Formula: EOQ = √(2 * D * S / H)
    Where:
    - D = Annual demand
    - S = Ordering cost per order
    - H = Holding cost per unit per year = unit_cost * holding_cost_rate
    """
    service = ProcurementService(db)
    return service.calculate_eoq(request)


@router.post("/lead-time-demand", response_model=LeadTimeDemandResponse)
async def predict_lead_time_demand(
    request: LeadTimeDemandRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Predict total demand during lead time with confidence intervals.

    Uses historical demand distribution to estimate variability.
    Returns 95% confidence interval for total lead time demand.
    """
    service = ProcurementService(db)
    return service.predict_lead_time_demand(request)


# =========================================================================
# Procurement Recommendations
# =========================================================================

@router.post("/recommendations", response_model=GenerateRecommendationsResponse)
async def generate_recommendations(
    request: GenerateRecommendationsRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Generate procurement recommendations for a hospital or network.

    For each hospital-medicine pair:
    - Calculates reorder point and safety stock
    - Predicts lead time demand
    - Determines optimal order quantity (EOQ vs deficit)
    - Classifies urgency (EMERGENCY, URGENT, EXPEDITED, STANDARD, ROUTINE)
    - Compares Scenario A (Full Purchase) vs Scenario B (Redistribute + Purchase)
    - Generates rationale for each recommendation

    Does NOT automatically create purchase orders - generates recommendations for authorized personnel.
    """
    # Check permissions: only admins, managers, and pharmacy staff can generate
    if current_user.role not in [UserRole.SUPER_ADMIN, UserRole.NETWORK_ADMIN, UserRole.HOSPITAL_MANAGER, UserRole.PHARMACY_STAFF]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions to generate procurement recommendations"
        )

    service = ProcurementService(db)
    return await service.generate_recommendations(request)


@router.get("/recommendations/{hospital_id}", response_model=ProcurementRecommendationListResponse)
async def get_recommendations(
    hospital_id: UUID,
    medicine_id: Optional[UUID] = Query(None, description="Filter by medicine"),
    min_urgency: Optional[str] = Query(None, description="Minimum urgency level"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Get existing procurement recommendations for a hospital.

    Filters:
    - medicine_id: Filter by specific medicine
    - min_urgency: Filter by minimum urgency (ROUTINE, STANDARD, EXPEDITED, URGENT, EMERGENCY)
    """
    service = ProcurementService(db)

    request = GenerateRecommendationsRequest(
        hospital_id=hospital_id,
        medicine_id=medicine_id,
        min_urgency=ProcurementUrgency(min_urgency) if min_urgency else None,
        include_adequate_stock=False,
    )

    result = await service.generate_recommendations(request)

    return ProcurementRecommendationListResponse(
        hospital_id=result.hospital_id,
        hospital_name=result.hospital_name,
        total_recommendations=result.total_recommendations,
        by_urgency=result.by_urgency,
        total_estimated_cost=result.total_estimated_cost,
        recommendations=result.recommendations,
    )


@router.get("/comparisons/{hospital_id}/{medicine_id}", response_model=ProcurementComparisonResponse)
async def get_procurement_comparison(
    hospital_id: UUID,
    medicine_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Get Scenario A vs Scenario B comparison for a specific hospital-medicine pair.

    Scenario A: Full Purchase - Buy the complete shortage requirement
    Scenario B: Redistribute First - Transfer from network, buy only remainder

    Shows cost difference, recommended strategy, and reasoning.
    """
    service = ProcurementService(db)

    request = GenerateRecommendationsRequest(
        hospital_id=hospital_id,
        medicine_id=medicine_id,
        include_adequate_stock=True,
    )

    result = await service.generate_recommendations(request)

    if not result.comparisons:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No comparison available - redistribution not possible or no shortage"
        )

    return result.comparisons[0]


# =========================================================================
# Order Consolidation
# =========================================================================

@router.post("/consolidate", response_model=OrderConsolidationResponse)
async def consolidate_orders(
    recommendations: List[ProcurementRecommendationResponse],
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Consolidate procurement recommendations by supplier.

    Groups items by supplier to:
    - Enable volume discounts
    - Reduce ordering overhead
    - Check minimum order quantities
    - Identify suppliers with minimum order issues
    """
    # Check permissions
    if current_user.role not in [UserRole.SUPER_ADMIN, UserRole.NETWORK_ADMIN, UserRole.HOSPITAL_MANAGER]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions"
        )

    service = ProcurementService(db)
    return await service.consolidate_orders(recommendations)


# =========================================================================
# Budget Allocation
# =========================================================================

@router.post("/budget/allocate", response_model=BudgetAllocationResponse)
async def allocate_budget(
    request: BudgetAllocationRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Allocate limited budget to procurement recommendations.

    Prioritizes by:
    1. Urgency (EMERGENCY > URGENT > EXPEDITED > STANDARD > ROUTINE)
    2. Priority score within urgency
    3. Cost-effectiveness

    Supports partial allocation when budget is insufficient for full recommendation.
    """
    # Check permissions
    if current_user.role not in [UserRole.SUPER_ADMIN, UserRole.NETWORK_ADMIN, UserRole.HOSPITAL_MANAGER]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions"
        )

    service = ProcurementService(db)
    return await service.allocate_budget(request)


# =========================================================================
# Multi-Hospital Planning
# =========================================================================

@router.get("/plan/multi-hospital", response_model=MultiHospitalPlanResponse)
async def get_multi_hospital_plan(
    hospital_ids: Optional[List[UUID]] = Query(None, description="Specific hospitals (None = all)"),
    medicine_ids: Optional[List[UUID]] = Query(None, description="Specific medicines (None = all)"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Generate consolidated procurement plan for multiple hospitals.

    Returns:
    - Per-hospital recommendations
    - Consolidated orders by supplier
    - Total estimated cost
    - Breakdown by priority and supplier
    """
    # Check permissions
    if current_user.role not in [UserRole.SUPER_ADMIN, UserRole.NETWORK_ADMIN, UserRole.HOSPITAL_MANAGER]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions"
        )

    service = ProcurementService(db)
    return await service.generate_multi_hospital_plan(hospital_ids, medicine_ids)


# =========================================================================
# Statistics
# =========================================================================

@router.get("/statistics", response_model=ProcurementStatisticsResponse)
async def get_procurement_statistics(
    hospital_id: Optional[UUID] = Query(None, description="Filter by hospital"),
    start_date: Optional[date] = Query(None, description="Start date"),
    end_date: Optional[date] = Query(None, description="End date"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Get network-wide procurement statistics.

    Includes:
    - Total recommendations and estimated cost
    - Breakdown by urgency level
    - Breakdown by hospital, medicine, supplier
    - Budget utilization
    - Average delivery days
    """
    service = ProcurementService(db)
    return await service.get_statistics(hospital_id, start_date, end_date)


@router.get("/recommendations", response_model=GenerateRecommendationsResponse)
async def get_network_recommendations(
    hospital_id: Optional[UUID] = Query(None),
    medicine_id: Optional[UUID] = Query(None),
    min_urgency: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get procurement recommendations across the network or for a hospital."""
    service = ProcurementService(db)
    req = GenerateRecommendationsRequest(
        hospital_id=hospital_id,
        medicine_id=medicine_id,
        min_urgency=ProcurementUrgency(min_urgency) if min_urgency else None,
        include_adequate_stock=False,
    )
    return await service.generate_recommendations(req)


# =========================================================================
# Purchase Orders (Procurement CRUD)
# =========================================================================

class PurchaseOrderCreate(BaseModel):
    hospital_id: UUID
    medicine_id: UUID
    supplier_id: Optional[UUID] = None
    suggested_quantity: int = Field(..., ge=1)
    unit_cost: Optional[float] = Field(None, ge=0)
    priority: ProcurementPriority = ProcurementPriority.NORMAL
    expected_delivery_date: Optional[date] = None
    notes: Optional[str] = None


class SupplierCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=255)
    contact_name: Optional[str] = None
    contact_email: Optional[str] = None
    contact_phone: Optional[str] = None
    address: Optional[str] = None
    lead_time_days: int = Field(7, ge=1, le=180)
    minimum_order_value: Optional[float] = Field(None, ge=0)
    payment_terms: Optional[str] = None
    is_preferred: bool = False


class SupplierUpdate(BaseModel):
    contact_name: Optional[str] = None
    contact_email: Optional[str] = None
    contact_phone: Optional[str] = None
    address: Optional[str] = None
    lead_time_days: Optional[int] = Field(None, ge=1, le=180)
    minimum_order_value: Optional[float] = Field(None, ge=0)
    payment_terms: Optional[str] = None
    is_preferred: Optional[bool] = None
    is_active: Optional[bool] = None


def _serialize_order(po: Procurement) -> dict:
    qty = po.approved_quantity or po.suggested_quantity
    return {
        "id": str(po.id),
        "hospital_id": str(po.hospital_id),
        "hospital_name": po.hospital.name if po.hospital else "Unknown",
        "medicine_id": str(po.medicine_id),
        "medicine_name": f"{po.medicine.generic_name} {po.medicine.strength}" if po.medicine else "Unknown",
        "supplier_id": str(po.supplier_id) if po.supplier_id else None,
        "supplier_name": po.supplier.name if po.supplier else "Unassigned",
        "suggested_quantity": po.suggested_quantity,
        "approved_quantity": po.approved_quantity,
        "quantity": qty,
        "unit_cost": float(po.unit_cost) if po.unit_cost is not None else 0.0,
        "total_cost": float(po.total_cost) if po.total_cost is not None else 0.0,
        "expected_delivery_date": po.expected_delivery_date.isoformat() if po.expected_delivery_date else None,
        "actual_delivery_date": po.actual_delivery_date.isoformat() if po.actual_delivery_date else None,
        "status": po.status.value,
        "priority": po.priority.value,
        "notes": po.notes,
        "created_at": po.created_at.isoformat() if po.created_at else None,
    }


@router.get("/orders")
async def list_purchase_orders(
    hospital_id: Optional[UUID] = Query(None),
    status_filter: Optional[ProcurementStatus] = Query(None, alias="status"),
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = (
        select(Procurement)
        .where(Procurement.deleted_at.is_(None))
        .options(
            selectinload(Procurement.hospital),
            selectinload(Procurement.medicine),
            selectinload(Procurement.supplier),
        )
    )
    if hospital_id:
        query = query.where(Procurement.hospital_id == hospital_id)
    if status_filter:
        query = query.where(Procurement.status == status_filter)

    total = await db.scalar(select(func.count()).select_from(query.subquery())) or 0
    query = query.order_by(Procurement.created_at.desc()).offset((page - 1) * size).limit(size)
    res = await db.execute(query)
    orders = res.scalars().all()
    return {
        "data": [_serialize_order(o) for o in orders],
        "meta": {
            "page": page,
            "size": size,
            "total": total,
            "pages": (total + size - 1) // size if total > 0 else 0,
        },
    }


@router.post("/orders", status_code=status.HTTP_201_CREATED)
async def create_purchase_order(
    payload: PurchaseOrderCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role not in [UserRole.SUPER_ADMIN, UserRole.NETWORK_ADMIN, UserRole.HOSPITAL_MANAGER, UserRole.PHARMACY_STAFF, UserRole.PROCUREMENT_OFFICER]:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permissions")

    unit_cost_dec = Decimal(str(payload.unit_cost)) if payload.unit_cost is not None else Decimal("10.00")
    total_cost_dec = unit_cost_dec * payload.suggested_quantity
    po = Procurement(
        hospital_id=payload.hospital_id,
        medicine_id=payload.medicine_id,
        supplier_id=payload.supplier_id,
        suggested_quantity=payload.suggested_quantity,
        unit_cost=unit_cost_dec,
        total_cost=total_cost_dec,
        expected_delivery_date=payload.expected_delivery_date or (date.today() + timedelta(days=7)),
        status=ProcurementStatus.PLANNED,
        priority=payload.priority,
        notes=payload.notes,
        created_by=current_user.id,
    )
    db.add(po)
    await db.commit()
    await db.refresh(po)
    res = await db.execute(
        select(Procurement)
        .where(Procurement.id == po.id)
        .options(selectinload(Procurement.hospital), selectinload(Procurement.medicine), selectinload(Procurement.supplier))
    )
    return _serialize_order(res.scalar_one())


@router.patch("/orders/{order_id}/approve")
async def approve_purchase_order(
    order_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role not in [UserRole.SUPER_ADMIN, UserRole.NETWORK_ADMIN, UserRole.HOSPITAL_MANAGER, UserRole.PROCUREMENT_OFFICER]:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permissions")

    res = await db.execute(
        select(Procurement)
        .where(Procurement.id == order_id, Procurement.deleted_at.is_(None))
        .options(selectinload(Procurement.hospital), selectinload(Procurement.medicine), selectinload(Procurement.supplier))
    )
    po = res.scalar_one_or_none()
    if not po:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Purchase order not found")

    po.status = ProcurementStatus.APPROVED
    po.approved_quantity = po.approved_quantity or po.suggested_quantity
    po.approved_by = current_user.id
    await db.commit()
    await db.refresh(po)
    return _serialize_order(po)


@router.patch("/orders/{order_id}/cancel")
async def cancel_purchase_order(
    order_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role not in [UserRole.SUPER_ADMIN, UserRole.NETWORK_ADMIN, UserRole.HOSPITAL_MANAGER, UserRole.PROCUREMENT_OFFICER]:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permissions")

    res = await db.execute(
        select(Procurement)
        .where(Procurement.id == order_id, Procurement.deleted_at.is_(None))
        .options(selectinload(Procurement.hospital), selectinload(Procurement.medicine), selectinload(Procurement.supplier))
    )
    po = res.scalar_one_or_none()
    if not po:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Purchase order not found")

    po.status = ProcurementStatus.CANCELLED
    await db.commit()
    await db.refresh(po)
    return _serialize_order(po)


# =========================================================================
# Suppliers Directory
# =========================================================================

@router.get("/suppliers")
async def list_suppliers(
    search: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = select(Supplier).where(Supplier.deleted_at.is_(None))
    if search:
        query = query.where(Supplier.name.ilike(f"%{search}%"))
    total = await db.scalar(select(func.count()).select_from(query.subquery())) or 0
    res = await db.execute(query.order_by(Supplier.is_preferred.desc(), Supplier.name).offset((page - 1) * size).limit(size))
    suppliers = res.scalars().all()
    return {
        "data": [
            {
                "id": str(s.id),
                "name": s.name,
                "contact_name": s.contact_name,
                "contact_email": s.contact_email,
                "contact_phone": s.contact_phone,
                "address": s.address,
                "lead_time_days": s.lead_time_days,
                "minimum_order_value": float(s.minimum_order_value) if s.minimum_order_value is not None else None,
                "payment_terms": s.payment_terms,
                "is_active": s.is_active,
                "is_preferred": s.is_preferred,
            }
            for s in suppliers
        ],
        "meta": {
            "page": page,
            "size": size,
            "total": total,
            "pages": (total + size - 1) // size if total > 0 else 0,
        },
    }


@router.post("/suppliers", status_code=status.HTTP_201_CREATED)
async def create_supplier(
    payload: SupplierCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role not in [UserRole.SUPER_ADMIN, UserRole.NETWORK_ADMIN, UserRole.PROCUREMENT_OFFICER]:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permissions")

    supplier = Supplier(
        name=payload.name,
        contact_name=payload.contact_name,
        contact_email=payload.contact_email,
        contact_phone=payload.contact_phone,
        address=payload.address,
        lead_time_days=payload.lead_time_days,
        minimum_order_value=Decimal(str(payload.minimum_order_value)) if payload.minimum_order_value is not None else None,
        payment_terms=payload.payment_terms,
        is_preferred=payload.is_preferred,
        is_active=True,
    )
    db.add(supplier)
    await db.commit()
    await db.refresh(supplier)
    return {
        "id": str(supplier.id),
        "name": supplier.name,
        "contact_name": supplier.contact_name,
        "contact_email": supplier.contact_email,
        "contact_phone": supplier.contact_phone,
        "lead_time_days": supplier.lead_time_days,
        "is_preferred": supplier.is_preferred,
        "is_active": supplier.is_active,
    }