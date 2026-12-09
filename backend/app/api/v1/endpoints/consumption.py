"""
Consumption API Endpoints

Consumption recording, history, summaries for forecasting,
and department-level tracking.
"""

from typing import Optional, List
from datetime import date
from uuid import UUID
from fastapi import APIRouter, Depends, Query, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.deps import (
    get_db, get_current_user, require_permission, enforce_hospital_access,
)
from app.schemas.common import PaginationMeta, SuccessMeta
from app.services.consumption_service import ConsumptionService
from app.schemas.consumption import (
    ConsumptionCreate, ConsumptionResponse, ConsumptionListResponse,
    ConsumptionSummary, ConsumptionSummaryResponse
)
from app.models.user import User


router = APIRouter()


# =========================================================================
# Record Consumption
# =========================================================================

@router.post(
    "",
    response_model=ConsumptionResponse,
    summary="Record consumption",
    description="Record medicine consumption. Uses FEFO batch selection if batch_id not provided.",
    status_code=status.HTTP_201_CREATED,
)
async def record_consumption(
    request: ConsumptionCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("consumption:write")),
) -> ConsumptionResponse:
    """POST /consumption - Record consumption"""
    enforce_hospital_access(current_user, request.hospital_id)
    service = ConsumptionService(db)
    try:
        result = await service.record_consumption(request, current_user.id)
        await db.commit()
        return result
    except (NotFoundError, ValidationError, InsufficientStockError) as e:
        await db.rollback()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except ConflictError as e:
        await db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))


# =========================================================================
# Consumption History
# =========================================================================

@router.get(
    "",
    response_model=ConsumptionListResponse,
    summary="List consumption records",
    description="Get consumption history with filtering and pagination"
)
async def get_consumption_history(
    hospital_id: Optional[UUID] = Query(None, description="Filter by hospital"),
    medicine_id: Optional[UUID] = Query(None, description="Filter by medicine"),
    department: Optional[str] = Query(None, description="Filter by department"),
    start_date: Optional[date] = Query(None, description="Filter by start date"),
    end_date: Optional[date] = Query(None, description="Filter by end date"),
    page: int = Query(1, ge=1, description="Page number"),
    size: int = Query(20, ge=1, le=100, description="Page size"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("consumption:read")),
) -> ConsumptionListResponse:
    """GET /consumption - List consumption records"""
    scoped_hospital_id = enforce_hospital_access(current_user, hospital_id)
    service = ConsumptionService(db)
    items, total = await service.get_consumption_history(
        hospital_id=scoped_hospital_id,
        medicine_id=medicine_id,
        department=department,
        start_date=start_date,
        end_date=end_date,
        page=page,
        size=size,
    )

    meta = PaginationMeta(
        page=page,
        size=size,
        total=total,
        pages=(total + size - 1) // size,
    )

    return ConsumptionListResponse(data=items, meta=meta)


# =========================================================================
# Consumption Summary (for forecasting)
# =========================================================================

@router.get(
    "/summary",
    response_model=ConsumptionSummaryResponse,
    summary="Get consumption summary for forecasting",
    description="Get consumption statistics, daily series, and department breakdown for forecasting"
)
async def get_consumption_summary(
    hospital_id: Optional[UUID] = Query(None, description="Hospital ID"),
    medicine_id: Optional[UUID] = Query(None, description="Medicine ID"),
    days: int = Query(90, ge=1, le=365, description="Number of days to analyze"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("consumption:read")),
) -> ConsumptionSummaryResponse:
    """GET /consumption/summary - Consumption summary for forecasting"""
    scoped_hospital_id = enforce_hospital_access(current_user, hospital_id)
    target_hospital_id = scoped_hospital_id or hospital_id or current_user.hospital_id
    if not target_hospital_id or not medicine_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Both hospital_id and medicine_id are required to compute a consumption summary",
        )
    service = ConsumptionService(db)
    try:
        summary = await service.get_consumption_summary(
            hospital_id=target_hospital_id,
            medicine_id=medicine_id,
            days=days,
        )
        return ConsumptionSummaryResponse(
            data=summary,
            meta=SuccessMeta()
        )
    except NotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except ValidationError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


# =========================================================================
# Consumption Trends
# =========================================================================

@router.get(
    "/trends",
    summary="Get consumption trends",
    description="Get consumption trends aggregated by day/week/month"
)
async def get_consumption_trends(
    hospital_id: Optional[UUID] = Query(None, description="Filter by hospital"),
    medicine_id: Optional[UUID] = Query(None, description="Filter by medicine"),
    days: int = Query(90, ge=1, le=365, description="Number of days"),
    interval: str = Query("day", pattern="^(day|week|month)$", description="Aggregation interval"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("consumption:read")),
) -> dict:
    """GET /consumption/trends - Consumption trends"""
    service = ConsumptionService(db)
    trends = await service.get_consumption_trends(
        hospital_id=hospital_id,
        medicine_id=medicine_id,
        days=days,
        interval=interval,
    )
    return {"data": trends, "meta": SuccessMeta()}


# =========================================================================
# Department Consumption
# =========================================================================

@router.get(
    "/by-department",
    summary="Get consumption by department",
    description="Get consumption breakdown by department for a hospital"
)
async def get_department_consumption(
    hospital_id: UUID = Query(..., description="Hospital ID"),
    start_date: date = Query(..., description="Start date"),
    end_date: date = Query(..., description="End date"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("consumption:read")),
) -> dict:
    """GET /consumption/by-department - Consumption by department"""
    service = ConsumptionService(db)
    try:
        dept_data = await service.get_department_consumption(
            hospital_id=hospital_id,
            start_date=start_date,
            end_date=end_date,
        )
        return {"data": dept_data, "meta": SuccessMeta()}
    except NotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except ValidationError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


# Need to import exceptions
from app.core.exceptions import NotFoundError, ValidationError, InsufficientStockError, ConflictError