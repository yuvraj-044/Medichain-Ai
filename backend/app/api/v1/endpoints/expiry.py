"""
Expiry API Endpoints

Endpoints for:
- Batch-level expiry analysis
- FEFO consumption guidance
- Expiry risk scoring and reporting
- Redistribution eligibility
- Expiry alerts generation
- Expiring/expired batches queries
"""

from typing import Optional, List, Dict
from datetime import date
from uuid import UUID
from fastapi import APIRouter, Depends, Query, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.deps import (
    get_db, get_current_user, require_role
)
from app.schemas.common import PaginationParams, PaginatedResponse, PaginationMeta
from app.models.user import User, UserRole
from app.ai.expiry import (
    ExpiryStatus,
    BatchRiskAssessment,
)
from app.schemas.expiry import (
    ExpiryAnalysisResultResponse,
    BatchExpiryInfoResponse,
    ExpiryDemandEstimateResponse,
    RedistributionEligibilityResponse,
    ExpiryRiskReportResponse,
    BatchRiskAssessmentResponse,
    ExpiryRiskBreakdownResponse,
    FefoConsumptionOrderResponse,
    ExpiringBatchesQuery,
    ExpiringBatchesResponse,
    RedistributionCandidatesResponse,
    RedistributionCandidateResponse,
    ExpiryAlertResponse,
    GenerateExpiryAlertsRequest,
    GenerateExpiryAlertsResponse,
    ExpiryStatisticsResponse,
    BatchRiskAssessmentRequest,
)
from app.models.inventory import InventoryBatch
from app.services.expiry_service import ExpiryService
from app.core.exceptions import NotFoundError

router = APIRouter()


def get_expiry_service(db: AsyncSession = Depends(get_db)) -> ExpiryService:
    return ExpiryService(db)


# =========================================================================
# Expiry Analysis
# =========================================================================

@router.get(
    "/analysis/hospital/{hospital_id}",
    response_model=ExpiryAnalysisResultResponse,
    summary="Get expiry analysis for a hospital",
)
async def get_hospital_expiry_analysis(
    hospital_id: UUID,
    current_date: Optional[date] = Query(None, description="Analysis date (defaults to today)"),
    include_demand: bool = Query(True, description="Include demand estimates"),
    current_user: User = Depends(get_current_user),
    service: ExpiryService = Depends(get_expiry_service),
):
    """
    Get comprehensive expiry analysis for a hospital.

    - Hospital managers can only view their own hospital
    - Network admins can view any hospital
    """
    # Check permissions
    if current_user.role == UserRole.HOSPITAL_MANAGER:
        if current_user.hospital_id != hospital_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Hospital managers can only view their own hospital's expiry analysis"
            )
    elif current_user.role not in [UserRole.NETWORK_ADMIN, UserRole.SUPER_ADMIN]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions"
        )

    analysis = await service.analyze_hospital_expiry(
        hospital_id=hospital_id,
        current_date=current_date,
        include_demand=include_demand,
    )

    return ExpiryAnalysisResultResponse(
        hospital_id=analysis.hospital_id,
        hospital_name=analysis.hospital_name,
        analysis_date=analysis.analysis_date,
        total_batches=analysis.total_batches,
        total_quantity=analysis.total_quantity,
        total_value=analysis.total_value,
        expired_batches=analysis.expired_batches,
        expired_quantity=analysis.expired_quantity,
        expired_value=analysis.expired_value,
        expiring_7_days=analysis.expiring_7_days,
        expiring_30_days=analysis.expiring_30_days,
        expiring_60_days=analysis.expiring_60_days,
        expiring_90_days=analysis.expiring_90_days,
        expiring_180_days=analysis.expiring_180_days,
        batches_at_risk=[
            BatchExpiryInfoResponse(
                batch_id=b.batch_id,
                batch_number=b.batch_number,
                medicine_id=b.medicine_id,
                medicine_name=b.medicine_name,
                hospital_id=b.hospital_id,
                hospital_name=b.hospital_name,
                quantity_on_hand=b.quantity_on_hand,
                quantity_reserved=b.quantity_reserved,
                available_quantity=b.available_quantity,
                expiry_date=b.expiry_date,
                manufacture_date=b.manufacture_date,
                days_to_expiry=b.days_to_expiry,
                unit_cost=b.unit_cost,
                expiry_value=b.expiry_value,
                expiry_status=b.expiry_status,
                risk_level=b.risk_level,
                fefo_position=b.fefo_position,
                is_recalled=b.is_recalled,
                is_quarantined=b.is_quarantined,
                storage_location=b.storage_location,
                supplier_id=b.supplier_id,
                received_date=b.received_date,
            )
            for b in analysis.batches_at_risk
        ],
        demand_estimates=[
            ExpiryDemandEstimateResponse(
                batch_id=d.batch_id,
                daily_demand=d.daily_demand,
                days_to_expiry=d.days_to_expiry,
                estimated_consumption_before_expiry=d.estimated_consumption_before_expiry,
                potential_wastage=d.potential_wastage,
                wastage_value=d.wastage_value,
                coverage_ratio=d.coverage_ratio,
            )
            for d in analysis.demand_estimates
        ],
        redistribution_candidates=[
            BatchExpiryInfoResponse(
                batch_id=b.batch_id,
                batch_number=b.batch_number,
                medicine_id=b.medicine_id,
                medicine_name=b.medicine_name,
                hospital_id=b.hospital_id,
                hospital_name=b.hospital_name,
                quantity_on_hand=b.quantity_on_hand,
                quantity_reserved=b.quantity_reserved,
                available_quantity=b.available_quantity,
                expiry_date=b.expiry_date,
                manufacture_date=b.manufacture_date,
                days_to_expiry=b.days_to_expiry,
                unit_cost=b.unit_cost,
                expiry_value=b.expiry_value,
                expiry_status=b.expiry_status,
                risk_level=b.risk_level,
                fefo_position=b.fefo_position,
                is_recalled=b.is_recalled,
                is_quarantined=b.is_quarantined,
                storage_location=b.storage_location,
                supplier_id=b.supplier_id,
                received_date=b.received_date,
            )
            for b in analysis.redistribution_candidates
        ],
        fefo_consumption_order=analysis.fefo_consumption_order,
        overall_risk_score=analysis.overall_risk_score,
        overall_risk_level=analysis.overall_risk_level,
    )


@router.get(
    "/analysis/network",
    response_model=ExpiryAnalysisResultResponse,
    summary="Get expiry analysis for entire network",
)
async def get_network_expiry_analysis(
    current_date: Optional[date] = Query(None, description="Analysis date (defaults to today)"),
    include_demand: bool = Query(True, description="Include demand estimates"),
    hospital_ids: Optional[List[UUID]] = Query(None, description="Optional hospital IDs to include"),
    current_user: User = Depends(require_role([UserRole.NETWORK_ADMIN, UserRole.SUPER_ADMIN])),
    service: ExpiryService = Depends(get_expiry_service),
):
    """
    Get comprehensive expiry analysis for the entire network.

    - Network admins only
    """
    analysis = await service.analyze_network_expiry(
        current_date=current_date,
        include_demand=include_demand,
        hospital_ids=hospital_ids,
    )

    return ExpiryAnalysisResultResponse(
        hospital_id=analysis.hospital_id,
        hospital_name=analysis.hospital_name,
        analysis_date=analysis.analysis_date,
        total_batches=analysis.total_batches,
        total_quantity=analysis.total_quantity,
        total_value=analysis.total_value,
        expired_batches=analysis.expired_batches,
        expired_quantity=analysis.expired_quantity,
        expired_value=analysis.expired_value,
        expiring_7_days=analysis.expiring_7_days,
        expiring_30_days=analysis.expiring_30_days,
        expiring_60_days=analysis.expiring_60_days,
        expiring_90_days=analysis.expiring_90_days,
        expiring_180_days=analysis.expiring_180_days,
        batches_at_risk=[
            BatchExpiryInfoResponse(
                batch_id=b.batch_id,
                batch_number=b.batch_number,
                medicine_id=b.medicine_id,
                medicine_name=b.medicine_name,
                hospital_id=b.hospital_id,
                hospital_name=b.hospital_name,
                quantity_on_hand=b.quantity_on_hand,
                quantity_reserved=b.quantity_reserved,
                available_quantity=b.available_quantity,
                expiry_date=b.expiry_date,
                manufacture_date=b.manufacture_date,
                days_to_expiry=b.days_to_expiry,
                unit_cost=b.unit_cost,
                expiry_value=b.expiry_value,
                expiry_status=b.expiry_status,
                risk_level=b.risk_level,
                fefo_position=b.fefo_position,
                is_recalled=b.is_recalled,
                is_quarantined=b.is_quarantined,
                storage_location=b.storage_location,
                supplier_id=b.supplier_id,
                received_date=b.received_date,
            )
            for b in analysis.batches_at_risk
        ],
        demand_estimates=[
            ExpiryDemandEstimateResponse(
                batch_id=d.batch_id,
                daily_demand=d.daily_demand,
                days_to_expiry=d.days_to_expiry,
                estimated_consumption_before_expiry=d.estimated_consumption_before_expiry,
                potential_wastage=d.potential_wastage,
                wastage_value=d.wastage_value,
                coverage_ratio=d.coverage_ratio,
            )
            for d in analysis.demand_estimates
        ],
        redistribution_candidates=[
            BatchExpiryInfoResponse(
                batch_id=b.batch_id,
                batch_number=b.batch_number,
                medicine_id=b.medicine_id,
                medicine_name=b.medicine_name,
                hospital_id=b.hospital_id,
                hospital_name=b.hospital_name,
                quantity_on_hand=b.quantity_on_hand,
                quantity_reserved=b.quantity_reserved,
                available_quantity=b.available_quantity,
                expiry_date=b.expiry_date,
                manufacture_date=b.manufacture_date,
                days_to_expiry=b.days_to_expiry,
                unit_cost=b.unit_cost,
                expiry_value=b.expiry_value,
                expiry_status=b.expiry_status,
                risk_level=b.risk_level,
                fefo_position=b.fefo_position,
                is_recalled=b.is_recalled,
                is_quarantined=b.is_quarantined,
                storage_location=b.storage_location,
                supplier_id=b.supplier_id,
                received_date=b.received_date,
            )
            for b in analysis.redistribution_candidates
        ],
        fefo_consumption_order=analysis.fefo_consumption_order,
        overall_risk_score=analysis.overall_risk_score,
        overall_risk_level=analysis.overall_risk_level,
    )


# =========================================================================
# FEFO Consumption Order
# =========================================================================

@router.get(
    "/fefo/hospital/{hospital_id}/medicine/{medicine_id}",
    response_model=FefoConsumptionOrderResponse,
    summary="Get FEFO consumption order for a medicine at a hospital",
)
async def get_fefo_consumption_order(
    hospital_id: UUID,
    medicine_id: UUID,
    current_date: Optional[date] = Query(None, description="Analysis date (defaults to today)"),
    current_user: User = Depends(get_current_user),
    service: ExpiryService = Depends(get_expiry_service),
):
    """
    Get FEFO (First Expired First Out) consumption order.

    - Hospital managers can only view their own hospital
    - Network admins can view any hospital
    """
    # Check permissions
    if current_user.role == UserRole.HOSPITAL_MANAGER:
        if current_user.hospital_id != hospital_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Hospital managers can only view their own hospital's FEFO order"
            )
    elif current_user.role not in [UserRole.NETWORK_ADMIN, UserRole.SUPER_ADMIN]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions"
        )

    batches = await service.get_fefo_consumption_order(
        hospital_id=hospital_id,
        medicine_id=medicine_id,
        current_date=current_date,
    )

    hospital = await service._get_hospital(hospital_id)
    medicine = batches[0].medicine_id if batches else None
    # Get medicine name
    medicine_name = batches[0].medicine_name if batches else "Unknown"

    return FefoConsumptionOrderResponse(
        hospital_id=hospital_id,
        hospital_name=hospital.name if hospital else "Unknown",
        medicine_id=medicine_id,
        medicine_name=medicine_name,
        current_date=current_date or date.today(),
        batches=[
            BatchExpiryInfoResponse(
                batch_id=b.batch_id,
                batch_number=b.batch_number,
                medicine_id=b.medicine_id,
                medicine_name=b.medicine_name,
                hospital_id=b.hospital_id,
                hospital_name=b.hospital_name,
                quantity_on_hand=b.quantity_on_hand,
                quantity_reserved=b.quantity_reserved,
                available_quantity=b.available_quantity,
                expiry_date=b.expiry_date,
                manufacture_date=b.manufacture_date,
                days_to_expiry=b.days_to_expiry,
                unit_cost=b.unit_cost,
                expiry_value=b.expiry_value,
                expiry_status=b.expiry_status,
                risk_level=b.risk_level,
                fefo_position=b.fefo_position,
                is_recalled=b.is_recalled,
                is_quarantined=b.is_quarantined,
                storage_location=b.storage_location,
                supplier_id=b.supplier_id,
                received_date=b.received_date,
            )
            for b in batches
        ],
        total_available=sum(b.available_quantity for b in batches),
        total_value=sum(b.expiry_value for b in batches),
    )


# =========================================================================
# Expiring Batches
# =========================================================================

@router.get(
    "/batches/expiring",
    response_model=ExpiringBatchesResponse,
    summary="Get batches expiring within specified days",
)
async def get_expiring_batches(
    hospital_id: Optional[UUID] = Query(None, description="Filter by hospital"),
    days_ahead: int = Query(90, ge=1, le=365, description="Days ahead to look"),
    min_quantity: int = Query(1, ge=1, description="Minimum available quantity"),
    expiry_status: Optional[str] = Query(None, description="Filter by expiry status"),
    medicine_id: Optional[UUID] = Query(None, description="Filter by medicine"),
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    service: ExpiryService = Depends(get_expiry_service),
):
    """
    Get paginated list of batches expiring within specified window.

    - Hospital managers see only their hospital
    - Network admins see all
    """
    # Apply hospital filter based on role
    if current_user.role == UserRole.HOSPITAL_MANAGER:
        if hospital_id and hospital_id != current_user.hospital_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Cannot view other hospital's batches"
            )
        if not hospital_id:
            hospital_id = current_user.hospital_id
    elif current_user.role not in [UserRole.NETWORK_ADMIN, UserRole.SUPER_ADMIN]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions"
        )

    batches = await service.get_expiring_batches(
        hospital_id=hospital_id,
        days_ahead=days_ahead,
        current_date=date.today(),
        min_quantity=min_quantity,
    )

    # Apply additional filters
    if expiry_status:
        try:
            status_enum = ExpiryStatus(expiry_status.upper())
            batches = [b for b in batches if b.expiry_status == status_enum]
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Invalid expiry status: {expiry_status}"
            )

    if medicine_id:
        batches = [b for b in batches if b.medicine_id == medicine_id]

    # Paginate
    total = len(batches)
    start = (page - 1) * size
    end = start + size
    paginated = batches[start:end]

    return ExpiringBatchesResponse(
        data=[
            BatchExpiryInfoResponse(
                batch_id=b.batch_id,
                batch_number=b.batch_number,
                medicine_id=b.medicine_id,
                medicine_name=b.medicine_name,
                hospital_id=b.hospital_id,
                hospital_name=b.hospital_name,
                quantity_on_hand=b.quantity_on_hand,
                quantity_reserved=b.quantity_reserved,
                available_quantity=b.available_quantity,
                expiry_date=b.expiry_date,
                manufacture_date=b.manufacture_date,
                days_to_expiry=b.days_to_expiry,
                unit_cost=b.unit_cost,
                expiry_value=b.expiry_value,
                expiry_status=b.expiry_status,
                risk_level=b.risk_level,
                fefo_position=b.fefo_position,
                is_recalled=b.is_recalled,
                is_quarantined=b.is_quarantined,
                storage_location=b.storage_location,
                supplier_id=b.supplier_id,
                received_date=b.received_date,
            )
            for b in paginated
        ],
        meta=PaginationMeta(
            page=page,
            size=size,
            total=total,
            pages=(total + size - 1) // size,
        ).model_dump(),
    )


@router.get(
    "/batches/expired",
    response_model=List[BatchExpiryInfoResponse],
    summary="Get all expired batches",
)
async def get_expired_batches(
    hospital_id: Optional[UUID] = Query(None, description="Filter by hospital"),
    current_user: User = Depends(get_current_user),
    service: ExpiryService = Depends(get_expiry_service),
):
    """
    Get all expired batches with available quantity.

    - Hospital managers see only their hospital
    - Network admins see all
    """
    # Apply hospital filter based on role
    if current_user.role == UserRole.HOSPITAL_MANAGER:
        if hospital_id and hospital_id != current_user.hospital_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Cannot view other hospital's batches"
            )
        if not hospital_id:
            hospital_id = current_user.hospital_id
    elif current_user.role not in [UserRole.NETWORK_ADMIN, UserRole.SUPER_ADMIN]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions"
        )

    batches = await service.get_expired_batches(
        hospital_id=hospital_id,
        current_date=date.today(),
    )

    return [
        BatchExpiryInfoResponse(
            batch_id=b.batch_id,
            batch_number=b.batch_number,
            medicine_id=b.medicine_id,
            medicine_name=b.medicine_name,
            hospital_id=b.hospital_id,
            hospital_name=b.hospital_name,
            quantity_on_hand=b.quantity_on_hand,
            quantity_reserved=b.quantity_reserved,
            available_quantity=b.available_quantity,
            expiry_date=b.expiry_date,
            manufacture_date=b.manufacture_date,
            days_to_expiry=b.days_to_expiry,
            unit_cost=b.unit_cost,
            expiry_value=b.expiry_value,
            expiry_status=b.expiry_status,
            risk_level=b.risk_level,
            fefo_position=b.fefo_position,
            is_recalled=b.is_recalled,
            is_quarantined=b.is_quarantined,
            storage_location=b.storage_location,
            supplier_id=b.supplier_id,
            received_date=b.received_date,
        )
        for b in batches
    ]


# =========================================================================
# Expiry Risk Assessment
# =========================================================================

@router.get(
    "/risk-report/hospital/{hospital_id}",
    response_model=ExpiryRiskReportResponse,
    summary="Get detailed expiry risk report for a hospital",
)
async def get_hospital_expiry_risk_report(
    hospital_id: UUID,
    current_date: Optional[date] = Query(None, description="Analysis date (defaults to today)"),
    current_user: User = Depends(get_current_user),
    service: ExpiryService = Depends(get_expiry_service),
):
    """
    Get detailed expiry risk report with batch-level risk assessments.

    - Hospital managers can only view their own hospital
    - Network admins can view any hospital
    """
    # Check permissions
    if current_user.role == UserRole.HOSPITAL_MANAGER:
        if current_user.hospital_id != hospital_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Hospital managers can only view their own hospital's risk report"
            )
    elif current_user.role not in [UserRole.NETWORK_ADMIN, UserRole.SUPER_ADMIN]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions"
        )

    report = await service.get_expiry_risk_report(
        hospital_id=hospital_id,
        current_date=current_date,
    )

    return _convert_risk_report(report)


@router.get(
    "/risk-report/network",
    response_model=ExpiryRiskReportResponse,
    summary="Get detailed expiry risk report for entire network",
)
async def get_network_expiry_risk_report(
    current_date: Optional[date] = Query(None, description="Analysis date (defaults to today)"),
    current_user: User = Depends(require_role([UserRole.NETWORK_ADMIN, UserRole.SUPER_ADMIN])),
    service: ExpiryService = Depends(get_expiry_service),
):
    """
    Get detailed expiry risk report for the entire network.

    - Network admins only
    """
    report = await service.get_expiry_risk_report(
        hospital_id=None,
        current_date=current_date,
    )

    return _convert_risk_report(report)


@router.post(
    "/risk-assessment/batch",
    response_model=BatchRiskAssessmentResponse,
    summary="Get risk assessment for a single batch",
)
async def get_batch_risk_assessment(
    request: BatchRiskAssessmentRequest,
    current_user: User = Depends(get_current_user),
    service: ExpiryService = Depends(get_expiry_service),
):
    """
    Get detailed risk assessment for a single batch.

    - Hospital managers can only assess batches in their hospital
    - Network admins can assess any batch
    """
    assessment = await service.get_batch_risk_assessment(
        batch_id=request.batch_id,
        current_date=request.current_date,
    )

    if not assessment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Batch not found"
        )

    # Check permissions
    batch = await service.db.get(InventoryBatch, request.batch_id)
    if current_user.role == UserRole.HOSPITAL_MANAGER:
        if batch and batch.hospital_id != current_user.hospital_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Cannot assess batch from other hospital"
            )
    elif current_user.role not in [UserRole.NETWORK_ADMIN, UserRole.SUPER_ADMIN]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions"
        )

    return _convert_batch_risk_assessment(assessment)


# =========================================================================
# Redistribution Eligibility
# =========================================================================

@router.get(
    "/redistribution/eligibility/batch/{batch_id}",
    response_model=RedistributionEligibilityResponse,
    summary="Check if batch is eligible for redistribution",
)
async def check_batch_redistribution_eligibility(
    batch_id: UUID,
    recipient_hospital_id: UUID = Query(..., description="Recipient hospital ID"),
    transport_hours: float = Query(24.0, gt=0, description="Estimated transport hours"),
    current_user: User = Depends(get_current_user),
    service: ExpiryService = Depends(get_expiry_service),
):
    """
    Check if a batch is eligible for redistribution to a specific hospital.

    Validates:
    - Not expired
    - Sufficient shelf life for transport + buffers
    - Not recalled/quarantined
    - Available quantity > 0
    - Meaningful transfer quantity
    """
    # Check permissions
    if current_user.role not in [UserRole.NETWORK_ADMIN, UserRole.SUPER_ADMIN, UserRole.HOSPITAL_MANAGER, UserRole.PHARMACY_STAFF]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions"
        )

    eligibility = await service.check_redistribution_eligibility(
        batch_id=batch_id,
        recipient_hospital_id=recipient_hospital_id,
        transport_hours=transport_hours,
    )

    return RedistributionEligibilityResponse(
        batch_id=eligibility.batch_id,
        is_eligible=eligibility.is_eligible,
        reasons=eligibility.reasons,
        transport_hours_limit=eligibility.transport_hours_limit,
        max_expiry_days_for_transfer=eligibility.max_expiry_days_for_transfer,
        receiving_buffer_days=eligibility.receiving_buffer_days,
        consumption_buffer_days=eligibility.consumption_buffer_days,
    )


@router.get(
    "/redistribution/candidates/hospital/{hospital_id}",
    response_model=RedistributionCandidatesResponse,
    summary="Get redistribution candidates for a hospital",
)
async def get_redistribution_candidates(
    hospital_id: UUID,
    current_date: Optional[date] = Query(None, description="Analysis date (defaults to today)"),
    max_days_to_expiry: int = Query(60, ge=1, le=180, description="Max days to expiry for transfer"),
    current_user: User = Depends(get_current_user),
    service: ExpiryService = Depends(get_expiry_service),
):
    """
    Get batches eligible for redistribution from a hospital.

    - Hospital managers can only view their own hospital
    - Network admins can view any hospital
    """
    # Check permissions
    if current_user.role == UserRole.HOSPITAL_MANAGER:
        if current_user.hospital_id != hospital_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Hospital managers can only view their own hospital's candidates"
            )
    elif current_user.role not in [UserRole.NETWORK_ADMIN, UserRole.SUPER_ADMIN]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions"
        )

    candidates = await service.get_redistribution_candidates(
        hospital_id=hospital_id,
        current_date=current_date,
        max_days_to_expiry=max_days_to_expiry,
    )

    hospital = await service._get_hospital(hospital_id)
    total_wastage = 0.0

    candidate_responses = []
    for batch in candidates:
        # Get demand estimate
        daily_demand_map = await service._get_daily_demand_map(hospital_id)
        daily_demand = daily_demand_map.get(batch.medicine_id, 0.0)

        demand_est = None
        if batch.days_to_expiry > 0 and daily_demand > 0:
            demand_est = service.analyzer._estimate_demand_before_expiry(
                batch_id=batch.batch_id,
                daily_demand=daily_demand,
                days_to_expiry=batch.days_to_expiry,
                available_quantity=batch.available_quantity,
                unit_cost=batch.unit_cost
            )
            total_wastage += demand_est.wastage_value

        candidate_responses.append(RedistributionCandidateResponse(
            batch=BatchExpiryInfoResponse(
                batch_id=batch.batch_id,
                batch_number=batch.batch_number,
                medicine_id=batch.medicine_id,
                medicine_name=batch.medicine_name,
                hospital_id=batch.hospital_id,
                hospital_name=batch.hospital_name,
                quantity_on_hand=batch.quantity_on_hand,
                quantity_reserved=batch.quantity_reserved,
                available_quantity=batch.available_quantity,
                expiry_date=batch.expiry_date,
                manufacture_date=batch.manufacture_date,
                days_to_expiry=batch.days_to_expiry,
                unit_cost=batch.unit_cost,
                expiry_value=batch.expiry_value,
                expiry_status=batch.expiry_status,
                risk_level=batch.risk_level,
                fefo_position=batch.fefo_position,
                is_recalled=batch.is_recalled,
                is_quarantined=batch.is_quarantined,
                storage_location=batch.storage_location,
                supplier_id=batch.supplier_id,
                received_date=batch.received_date,
            ),
            estimated_wastage=demand_est.potential_wastage if demand_est else 0.0,
            wastage_value=demand_est.wastage_value if demand_est else 0.0,
            demand_estimate=ExpiryDemandEstimateResponse(
                batch_id=demand_est.batch_id,
                daily_demand=demand_est.daily_demand,
                days_to_expiry=demand_est.days_to_expiry,
                estimated_consumption_before_expiry=demand_est.estimated_consumption_before_expiry,
                potential_wastage=demand_est.potential_wastage,
                wastage_value=demand_est.wastage_value,
                coverage_ratio=demand_est.coverage_ratio,
            ) if demand_est else None,
        ))

    return RedistributionCandidatesResponse(
        hospital_id=hospital_id,
        hospital_name=hospital.name if hospital else "Unknown",
        analysis_date=current_date or date.today(),
        candidates=candidate_responses,
        total_candidates=len(candidate_responses),
        total_wastage_value=total_wastage,
    )


# =========================================================================
# Expiry Alerts
# =========================================================================

@router.post(
    "/alerts/generate",
    response_model=GenerateExpiryAlertsResponse,
    summary="Generate expiry alerts",
)
async def generate_expiry_alerts(
    request: GenerateExpiryAlertsRequest,
    current_user: User = Depends(require_role([UserRole.NETWORK_ADMIN, UserRole.SUPER_ADMIN])),
    service: ExpiryService = Depends(get_expiry_service),
):
    """
    Generate expiry alerts for batches nearing expiry.

    Creates alerts for:
    - Expired batches (CRITICAL)
    - Expiring within 7 days (CRITICAL)
    - Expiring within 30 days (HIGH)
    - Expiring within 90 days (WARNING)

    - Network admins only
    """
    alerts = await service.generate_expiry_alerts(
        hospital_id=request.hospital_id,
        current_date=request.current_date,
    )

    # Get hospital names for response
    from app.models.hospital import Hospital
    hospital_ids = list(set(a.hospital_id for a in alerts))
    hospitals = await service._get_hospitals(hospital_ids)
    hospital_map = {h.id: h.name for h in hospitals}

    alert_responses = []
    for alert in alerts:
        # Extract batch info from related entity
        batch = await service.db.get(InventoryBatch, alert.related_entity_id)
        alert_responses.append(ExpiryAlertResponse(
            id=alert.id,
            hospital_id=alert.hospital_id,
            hospital_name=hospital_map.get(alert.hospital_id, "Unknown"),
            alert_type=alert.alert_type.value,
            severity=alert.severity.value,
            title=alert.title,
            message=alert.message,
            batch_id=alert.related_entity_id,
            batch_number=batch.batch_number if batch else "Unknown",
            medicine_name=batch.medicine.generic_name if batch and batch.medicine else "Unknown",
            days_to_expiry=(batch.expiry_date - date.today()).days if batch else 0,
            quantity_at_risk=batch.available_quantity if batch else 0,
            created_at=alert.created_at,
            status=alert.status.value,
        ))

    return GenerateExpiryAlertsResponse(
        alerts_created=len(alerts),
        alerts=alert_responses,
    )


# =========================================================================
# Expiry Statistics
# =========================================================================

@router.get(
    "/statistics",
    response_model=ExpiryStatisticsResponse,
    summary="Get network-wide expiry statistics",
)
async def get_expiry_statistics(
    current_date: Optional[date] = Query(None, description="Analysis date (defaults to today)"),
    current_user: User = Depends(require_role([UserRole.NETWORK_ADMIN, UserRole.SUPER_ADMIN])),
    service: ExpiryService = Depends(get_expiry_service),
):
    """
    Get comprehensive expiry statistics for the network.

    - Network admins only
    """
    analysis = await service.analyze_network_expiry(
        current_date=current_date,
        include_demand=True,
    )

    # By hospital
    by_hospital: Dict[UUID, Dict] = {}
    for batch in analysis.batches_at_risk:
        if batch.hospital_id not in by_hospital:
            by_hospital[batch.hospital_id] = {
                "hospital_id": batch.hospital_id,
                "hospital_name": batch.hospital_name,
                "total_batches": 0,
                "total_quantity": 0,
                "total_value": 0.0,
                "expired": 0,
                "expiring_7": 0,
                "expiring_30": 0,
                "expiring_90": 0,
            }
        h = by_hospital[batch.hospital_id]
        h["total_batches"] += 1
        h["total_quantity"] += batch.available_quantity
        h["total_value"] += batch.expiry_value
        if batch.expiry_status == ExpiryStatus.EXPIRED:
            h["expired"] += 1
        elif batch.expiry_status == ExpiryStatus.EXPIRING_SOON:
            h["expiring_7"] += 1
        elif batch.expiry_status in [ExpiryStatus.EXPIRING_30_DAYS, ExpiryStatus.EXPIRING_60_DAYS]:
            h["expiring_30"] += 1
        elif batch.expiry_status in [ExpiryStatus.EXPIRING_90_DAYS, ExpiryStatus.EXPIRING_180_DAYS]:
            h["expiring_90"] += 1

    # By medicine
    by_medicine: Dict[UUID, Dict] = {}
    for batch in analysis.batches_at_risk:
        if batch.medicine_id not in by_medicine:
            by_medicine[batch.medicine_id] = {
                "medicine_id": batch.medicine_id,
                "medicine_name": batch.medicine_name,
                "total_batches": 0,
                "total_quantity": 0,
                "total_value": 0.0,
                "expired": 0,
                "expiring_90": 0,
            }
        m = by_medicine[batch.medicine_id]
        m["total_batches"] += 1
        m["total_quantity"] += batch.available_quantity
        m["total_value"] += batch.expiry_value
        if batch.expiry_status == ExpiryStatus.EXPIRED:
            m["expired"] += 1
        elif batch.days_to_expiry <= 90 and batch.days_to_expiry >= 0:
            m["expiring_90"] += 1

    # By status
    by_status = {
        "expired": analysis.expired_batches,
        "expiring_7_days": analysis.expiring_7_days,
        "expiring_30_days": analysis.expiring_30_days,
        "expiring_60_days": analysis.expiring_60_days,
        "expiring_90_days": analysis.expiring_90_days,
        "expiring_180_days": analysis.expiring_180_days,
        "normal": analysis.total_batches - analysis.expired_batches - analysis.expiring_7_days
        - analysis.expiring_30_days - analysis.expiring_60_days - analysis.expiring_90_days
        - analysis.expiring_180_days,
    }

    # Top risk batches
    top_risk = sorted(
        analysis.batches_at_risk,
        key=lambda b: (b.risk_level.value, -b.days_to_expiry, -b.expiry_value),
        reverse=True
    )[:10]

    return ExpiryStatisticsResponse(
        analysis_date=analysis.analysis_date,
        total_batches=analysis.total_batches,
        total_quantity=analysis.total_quantity,
        total_value=analysis.total_value,
        expired_batches=analysis.expired_batches,
        expired_quantity=analysis.expired_quantity,
        expired_value=analysis.expired_value,
        expiring_7_days=analysis.expiring_7_days,
        expiring_30_days=analysis.expiring_30_days,
        expiring_60_days=analysis.expiring_60_days,
        expiring_90_days=analysis.expiring_90_days,
        expiring_180_days=analysis.expiring_180_days,
        normal_batches=by_status["normal"],
        by_hospital=list(by_hospital.values()),
        by_medicine=list(by_medicine.values()),
        by_status=by_status,
        top_risk_batches=[
            BatchExpiryInfoResponse(
                batch_id=b.batch_id,
                batch_number=b.batch_number,
                medicine_id=b.medicine_id,
                medicine_name=b.medicine_name,
                hospital_id=b.hospital_id,
                hospital_name=b.hospital_name,
                quantity_on_hand=b.quantity_on_hand,
                quantity_reserved=b.quantity_reserved,
                available_quantity=b.available_quantity,
                expiry_date=b.expiry_date,
                manufacture_date=b.manufacture_date,
                days_to_expiry=b.days_to_expiry,
                unit_cost=b.unit_cost,
                expiry_value=b.expiry_value,
                expiry_status=b.expiry_status,
                risk_level=b.risk_level,
                fefo_position=b.fefo_position,
                is_recalled=b.is_recalled,
                is_quarantined=b.is_quarantined,
                storage_location=b.storage_location,
                supplier_id=b.supplier_id,
                received_date=b.received_date,
            )
            for b in top_risk
        ],
    )


# =========================================================================
# Helper Functions
# =========================================================================

def _convert_risk_report(report) -> ExpiryRiskReportResponse:
    """Convert ExpiryRiskReport to response model."""
    return ExpiryRiskReportResponse(
        hospital_id=report.hospital_id,
        hospital_name=report.hospital_name,
        analysis_date=report.analysis_date,
        total_batches_analyzed=report.total_batches_analyzed,
        total_quantity_at_risk=report.total_quantity_at_risk,
        total_wastage_value=report.total_wastage_value,
        average_risk_score=report.average_risk_score,
        overall_risk_level=report.overall_risk_level,
        batch_assessments=[
            _convert_batch_risk_assessment(a) for a in report.batch_assessments
        ],
        high_risk_batches=[
            _convert_batch_risk_assessment(a) for a in report.high_risk_batches
        ],
        critical_batches=[
            _convert_batch_risk_assessment(a) for a in report.critical_batches
        ],
        recommended_actions=report.recommended_actions,
    )


def _convert_batch_risk_assessment(assessment: BatchRiskAssessment) -> BatchRiskAssessmentResponse:
    """Convert BatchRiskAssessment to response model."""
    return BatchRiskAssessmentResponse(
        batch_id=assessment.batch_id,
        batch_number=assessment.batch_number,
        medicine_name=assessment.medicine_name,
        expiry_date=assessment.expiry_date,
        days_to_expiry=assessment.days_to_expiry,
        available_quantity=assessment.available_quantity,
        expiry_value=assessment.expiry_value,
        estimated_wastage=assessment.estimated_wastage,
        wastage_value=assessment.wastage_value,
        coverage_ratio=assessment.coverage_ratio,
        risk_score=assessment.risk_score,
        risk_level=assessment.risk_level,
        risk_breakdown=ExpiryRiskBreakdownResponse(
            total_score=assessment.risk_breakdown.total_score,
            factor_scores=assessment.risk_breakdown.factor_scores,
            factor_weights=assessment.risk_breakdown.factor_weights,
            factor_details=assessment.risk_breakdown.factor_details,
            risk_level=assessment.risk_breakdown.risk_level,
            risk_category=assessment.risk_breakdown.risk_category,
        ),
        recommended_action=assessment.recommended_action,
        urgency_days=assessment.urgency_days,
    )