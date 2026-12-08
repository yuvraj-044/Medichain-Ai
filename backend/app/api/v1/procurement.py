"""
Procurement API Endpoints

REST API for intelligent procurement planning.
"""

from typing import Optional, List
from datetime import date, datetime
from uuid import UUID
from fastapi import APIRouter, Depends, Query, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User, UserRole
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
    if current_user.role not in [UserRole.ADMIN, UserRole.MANAGER, UserRole.PROCUREMENT_OFFICER]:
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
    if current_user.role not in [UserRole.ADMIN, UserRole.MANAGER, UserRole.PROCUREMENT_OFFICER]:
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
    if current_user.role not in [UserRole.ADMIN, UserRole.MANAGER, UserRole.PROCUREMENT_OFFICER]:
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


# =========================================================================
# History (Placeholder - would need procurement_recommendations table)
# =========================================================================

# @router.get("/history", response_model=ProcurementHistoryResponse)
# async def get_procurement_history(
#     hospital_id: Optional[UUID] = None,
#     medicine_id: Optional[UUID] = None,
#     start_date: Optional[date] = None,
#     end_date: Optional[date] = None,
#     status: Optional[str] = None,
#     page: int = Query(1, ge=1),
#     size: int = Query(20, ge=1, le=100),
#     db: AsyncSession = Depends(get_db),
#     current_user: User = Depends(get_current_user),
# ):
#     """Get procurement recommendation history"""
#     pass