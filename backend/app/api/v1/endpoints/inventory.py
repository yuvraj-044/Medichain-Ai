"""
Inventory API Endpoints

Network-wide inventory overview, hospital-specific inventory,
stock adjustments, reservations, batch management, and stock movements.
"""

from typing import Optional, List
from datetime import date
from uuid import UUID
from fastapi import APIRouter, Depends, Query, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.deps import (
    get_db, get_current_user, require_permission,
)
from app.schemas.common import PaginationParams, PaginationMeta
from app.services.inventory_service import InventoryService
from app.schemas.inventory import (
    InventorySummaryItem, InventorySummaryResponse,
    HospitalInventoryMedicine, HospitalInventoryResponse,
    InventoryAdjustRequest, InventoryAdjustResponse,
    InventoryBatchCreate, InventoryBatchUpdate, InventoryBatchResponse,
    ReservationCreate, ReservationResponse, ReservationDetail,
    LowStockItem, LowStockResponse,
    StockMovementResponse, StockMovementListResponse,
    BatchDetail,
)
from app.models.user import User, UserRole


router = APIRouter()


# =========================================================================
# Network-wide Inventory Overview
# =========================================================================

@router.get(
    "",
    response_model=InventorySummaryResponse,
    summary="Get network-wide inventory overview",
    description="Get aggregated inventory across all hospitals with filtering options"
)
async def get_network_inventory(
    hospital_id: Optional[UUID] = Query(None, description="Filter by hospital"),
    medicine_id: Optional[UUID] = Query(None, description="Filter by medicine"),
    low_stock: bool = Query(False, description="Show only low stock items"),
    expiring_days: Optional[int] = Query(None, ge=1, le=365, description="Filter by expiry within days"),
    page: int = Query(1, ge=1, description="Page number"),
    size: int = Query(20, ge=1, le=100, description="Page size"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("inventory:read")),
) -> InventorySummaryResponse:
    """GET /inventory - Network-wide inventory overview"""
    service = InventoryService(db)
    items, total = await service.get_network_inventory(
        hospital_id=hospital_id,
        medicine_id=medicine_id,
        low_stock=low_stock,
        expiring_days=expiring_days,
        page=page,
        size=size,
    )

    meta = PaginationMeta(
        page=page,
        size=size,
        total=total,
        pages=(total + size - 1) // size,
    )

    return InventorySummaryResponse(data=items, meta=meta)


# =========================================================================
# Hospital-Specific Inventory
# =========================================================================

@router.get(
    "/hospitals/{hospital_id}",
    response_model=HospitalInventoryResponse,
    summary="Get hospital-specific inventory",
    description="Get detailed inventory for a specific hospital with batch breakdown"
)
async def get_hospital_inventory(
    hospital_id: UUID,
    medicine_id: Optional[UUID] = Query(None, description="Filter by medicine"),
    page: int = Query(1, ge=1, description="Page number"),
    size: int = Query(20, ge=1, le=100, description="Page size"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("inventory:read")),
) -> HospitalInventoryResponse:
    """GET /inventory/hospitals/{hospital_id} - Hospital inventory detail"""
    service = InventoryService(db)
    items, total = await service.get_hospital_inventory(
        hospital_id=hospital_id,
        medicine_id=medicine_id,
        page=page,
        size=size,
    )

    meta = PaginationMeta(
        page=page,
        size=size,
        total=total,
        pages=(total + size - 1) // size,
    )

    return HospitalInventoryResponse(data=items, meta=meta)


# =========================================================================
# Batch Detail
# =========================================================================

@router.get(
    "/batches/{batch_id}",
    response_model=InventoryBatchResponse,
    summary="Get batch details",
    description="Get detailed information about a specific inventory batch"
)
async def get_batch_detail(
    batch_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("inventory:read")),
) -> InventoryBatchResponse:
    """GET /inventory/batches/{batch_id} - Batch detail"""
    service = InventoryService(db)
    batch = await service.get_batch_detail(batch_id)
    return InventoryBatchResponse.model_validate(batch)


# =========================================================================
# Stock Adjustment
# =========================================================================

@router.post(
    "/adjust",
    response_model=InventoryAdjustResponse,
    summary="Adjust inventory stock",
    description="Adjust inventory quantity (positive for receipt, negative for consumption/adjustment). Creates stock movement record.",
    status_code=status.HTTP_200_OK,
)
async def adjust_inventory(
    request: InventoryAdjustRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("inventory:write")),
) -> InventoryAdjustResponse:
    """POST /inventory/adjust - Adjust inventory"""
    service = InventoryService(db)
    try:
        result = await service.adjust_stock(request, current_user.id)
        await db.commit()
        return result
    except (NotFoundError, ValidationError, InsufficientStockError) as e:
        await db.rollback()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except ConflictError as e:
        await db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))


# =========================================================================
# Reservations
# =========================================================================

@router.post(
    "/reserve",
    response_model=ReservationResponse,
    summary="Reserve stock",
    description="Reserve stock from a specific batch for future use",
    status_code=status.HTTP_200_OK,
)
async def reserve_stock(
    request: ReservationCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("inventory:write")),
) -> ReservationResponse:
    """POST /inventory/reserve - Reserve stock"""
    service = InventoryService(db)
    try:
        result = await service.reserve_stock(request, current_user.id)
        await db.commit()
        return result
    except (NotFoundError, ValidationError, InsufficientStockError) as e:
        await db.rollback()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except ConflictError as e:
        await db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))


@router.delete(
    "/reserve/{reservation_id}",
    summary="Release reservation",
    description="Release a previously created reservation",
    status_code=status.HTTP_200_OK,
)
async def release_reservation(
    reservation_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("inventory:write")),
) -> dict:
    """DELETE /inventory/reserve/{reservation_id} - Release reservation"""
    service = InventoryService(db)
    try:
        await service.release_reservation(reservation_id, current_user.id)
        await db.commit()
        return {"message": "Reservation released successfully"}
    except (NotFoundError, ValidationError) as e:
        await db.rollback()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except ConflictError as e:
        await db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))


@router.get(
    "/reservations",
    response_model=List[ReservationDetail],
    summary="List reservations",
    description="List all reservations with filtering options"
)
async def list_reservations(
    hospital_id: Optional[UUID] = Query(None, description="Filter by hospital"),
    medicine_id: Optional[UUID] = Query(None, description="Filter by medicine"),
    active_only: bool = Query(True, description="Show only active reservations"),
    page: int = Query(1, ge=1, description="Page number"),
    size: int = Query(20, ge=1, le=100, description="Page size"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("inventory:read")),
) -> dict:
    """GET /inventory/reservations - List reservations"""
    service = InventoryService(db)
    items, total = await service.get_reservations(
        hospital_id=hospital_id,
        medicine_id=medicine_id,
        active_only=active_only,
        page=page,
        size=size,
    )

    meta = PaginationMeta(
        page=page,
        size=size,
        total=total,
        pages=(total + size - 1) // size,
    )

    return {"data": items, "meta": meta}


# =========================================================================
# Stock Movements
# =========================================================================

@router.get(
    "/movements",
    response_model=StockMovementListResponse,
    summary="Get stock movement history",
    description="Get stock movement history with filtering options"
)
async def get_stock_movements(
    hospital_id: Optional[UUID] = Query(None, description="Filter by hospital"),
    medicine_id: Optional[UUID] = Query(None, description="Filter by medicine"),
    batch_id: Optional[UUID] = Query(None, description="Filter by batch"),
    movement_type: Optional[str] = Query(None, description="Filter by movement type"),
    start_date: Optional[date] = Query(None, description="Filter by start date"),
    end_date: Optional[date] = Query(None, description="Filter by end date"),
    page: int = Query(1, ge=1, description="Page number"),
    size: int = Query(20, ge=1, le=100, description="Page size"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("inventory:read")),
) -> StockMovementListResponse:
    """GET /inventory/movements - Stock movement history"""
    from app.models.inventory import MovementType

    movement_type_enum = None
    if movement_type:
        try:
            movement_type_enum = MovementType(movement_type)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Invalid movement_type: {movement_type}"
            )

    service = InventoryService(db)
    items, total = await service.get_stock_movements(
        hospital_id=hospital_id,
        medicine_id=medicine_id,
        batch_id=batch_id,
        movement_type=movement_type_enum,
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

    return StockMovementListResponse(data=items, meta=meta)


# =========================================================================
# Low Stock
# =========================================================================

@router.get(
    "/low-stock",
    response_model=LowStockResponse,
    summary="Get low stock items",
    description="Get items with stock below safety levels or threshold"
)
async def get_low_stock(
    hospital_id: Optional[UUID] = Query(None, description="Filter by hospital"),
    threshold_days: int = Query(7, ge=1, le=365, description="Days of supply threshold"),
    page: int = Query(1, ge=1, description="Page number"),
    size: int = Query(20, ge=1, le=100, description="Page size"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("inventory:read")),
) -> LowStockResponse:
    """GET /inventory/low-stock - Low stock items"""
    service = InventoryService(db)
    items, total = await service.get_low_stock(
        hospital_id=hospital_id,
        threshold_days=threshold_days,
        page=page,
        size=size,
    )

    meta = PaginationMeta(
        page=page,
        size=size,
        total=total,
        pages=(total + size - 1) // size,
    )

    return LowStockResponse(data=items, meta=meta)


# =========================================================================
# Batch CRUD
# =========================================================================

@router.post(
    "/batches",
    response_model=InventoryBatchResponse,
    summary="Create inventory batch",
    description="Create a new inventory batch",
    status_code=status.HTTP_201_CREATED,
)
async def create_batch(
    batch_data: InventoryBatchCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("inventory:write")),
) -> InventoryBatchResponse:
    """POST /inventory/batches - Create batch"""
    service = InventoryService(db)
    try:
        batch = await service.create_batch(
            hospital_id=batch_data.hospital_id,
            medicine_id=batch_data.medicine_id,
            batch_number=batch_data.batch_number,
            quantity_on_hand=batch_data.quantity_on_hand,
            expiry_date=batch_data.expiry_date,
            manufacture_date=batch_data.manufacture_date,
            unit_cost=batch_data.unit_cost,
            storage_location=batch_data.storage_location,
        )
        await db.commit()
        return InventoryBatchResponse.model_validate(batch)
    except (NotFoundError, ValidationError) as e:
        await db.rollback()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except ConflictError as e:
        await db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))


@router.patch(
    "/batches/{batch_id}",
    response_model=InventoryBatchResponse,
    summary="Update inventory batch",
    description="Update batch details (quantity, expiry, etc.)"
)
async def update_batch(
    batch_id: UUID,
    batch_data: InventoryBatchUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("inventory:write")),
) -> InventoryBatchResponse:
    """PATCH /inventory/batches/{batch_id} - Update batch"""
    service = InventoryService(db)
    try:
        batch = await service.update_batch(
            batch_id=batch_id,
            quantity_on_hand=batch_data.quantity_on_hand,
            quantity_reserved=batch_data.quantity_reserved,
            expiry_date=batch_data.expiry_date,
            manufacture_date=batch_data.manufacture_date,
            unit_cost=batch_data.unit_cost,
            storage_location=batch_data.storage_location,
        )
        await db.commit()
        return InventoryBatchResponse.model_validate(batch)
    except (NotFoundError, ValidationError) as e:
        await db.rollback()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except ConflictError as e:
        await db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))


@router.delete(
    "/batches/{batch_id}",
    summary="Delete inventory batch",
    description="Soft delete a batch (only if no stock on hand)",
    status_code=status.HTTP_200_OK,
)
async def delete_batch(
    batch_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("inventory:write")),
) -> dict:
    """DELETE /inventory/batches/{batch_id} - Delete batch"""
    service = InventoryService(db)
    try:
        await service.delete_batch(batch_id)
        await db.commit()
        return {"message": "Batch deleted successfully"}
    except (NotFoundError, ConflictError) as e:
        await db.rollback()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))