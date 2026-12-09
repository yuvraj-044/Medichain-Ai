"""
Inventory API Endpoints

Network-wide inventory overview, hospital-specific inventory,
stock adjustments, reservations, batch management, and stock movements.
"""

import csv
import io
from typing import Optional, List
from datetime import date, datetime
from decimal import Decimal
from uuid import UUID
from fastapi import APIRouter, Depends, Query, HTTPException, status, UploadFile, File
from fastapi.responses import StreamingResponse
from sqlalchemy import select, func, or_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.v1.deps import (
    get_db, get_current_user, require_permission, enforce_hospital_access,
)
from app.core.exceptions import (
    NotFoundError, ValidationError, InsufficientStockError, ConflictError,
)
from app.models.inventory import InventoryBatch
from app.models.hospital import Hospital
from app.models.medicine import Medicine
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
    scoped_hospital_id = enforce_hospital_access(current_user, hospital_id)
    service = InventoryService(db)
    items, total = await service.get_network_inventory(
        hospital_id=scoped_hospital_id,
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
    scoped_hospital_id = enforce_hospital_access(current_user, hospital_id)
    service = InventoryService(db)
    items, total = await service.get_hospital_inventory(
        hospital_id=scoped_hospital_id,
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
# Batch Listing & Summary
# =========================================================================

@router.get(
    "/batches",
    summary="List inventory batches",
    description="Paginated list of inventory batches across the network with hospital and medicine metadata",
)
async def list_batches(
    hospital_id: Optional[UUID] = Query(None),
    medicine_id: Optional[UUID] = Query(None),
    search: Optional[str] = Query(None),
    expiring_days: Optional[int] = Query(None, ge=1, le=365),
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("inventory:read")),
):
    from datetime import timedelta

    scoped_hospital_id = enforce_hospital_access(current_user, hospital_id)
    query = (
        select(InventoryBatch)
        .join(Hospital, InventoryBatch.hospital_id == Hospital.id)
        .join(Medicine, InventoryBatch.medicine_id == Medicine.id)
        .where(InventoryBatch.deleted_at.is_(None))
        .options(selectinload(InventoryBatch.hospital), selectinload(InventoryBatch.medicine))
    )

    if scoped_hospital_id:
        query = query.where(InventoryBatch.hospital_id == scoped_hospital_id)
    if medicine_id:
        query = query.where(InventoryBatch.medicine_id == medicine_id)
    if search:
        query = query.where(
            or_(
                InventoryBatch.batch_number.ilike(f"%{search}%"),
                Medicine.generic_name.ilike(f"%{search}%"),
                Hospital.name.ilike(f"%{search}%"),
            )
        )
    if expiring_days is not None:
        cutoff = date.today() + timedelta(days=expiring_days)
        query = query.where(InventoryBatch.expiry_date <= cutoff)

    count_query = select(func.count()).select_from(query.subquery())
    total = await db.scalar(count_query) or 0

    query = query.order_by(InventoryBatch.expiry_date.asc()).offset((page - 1) * size).limit(size)
    result = await db.execute(query)
    batches = result.scalars().all()

    today = date.today()
    items = []
    for b in batches:
        days_left = (b.expiry_date - today).days
        avail = max(0, (b.quantity_on_hand or 0) - (b.quantity_reserved or 0))
        items.append({
            "id": str(b.id),
            "batch_number": b.batch_number,
            "hospital_id": str(b.hospital_id),
            "hospital_name": b.hospital.name if b.hospital else "Unknown",
            "medicine_id": str(b.medicine_id),
            "medicine_name": f"{b.medicine.generic_name} {b.medicine.strength}" if b.medicine else "Unknown",
            "quantity_on_hand": b.quantity_on_hand,
            "quantity_reserved": b.quantity_reserved,
            "available_quantity": avail,
            "expiry_date": b.expiry_date.isoformat(),
            "days_to_expiry": days_left,
            "manufacture_date": b.manufacture_date.isoformat() if b.manufacture_date else None,
            "unit_cost": float(b.unit_cost) if b.unit_cost is not None else 0.0,
            "storage_location": b.storage_location,
            "is_recalled": getattr(b, "is_recalled", False),
            "is_quarantined": getattr(b, "is_quarantined", False),
        })

    return {
        "data": items,
        "meta": {
            "page": page,
            "size": size,
            "total": total,
            "pages": (total + size - 1) // size if total > 0 else 0,
        },
    }


@router.get(
    "/summary",
    summary="Network inventory summary KPIs",
)
async def get_inventory_summary_kpis(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("inventory:read")),
):
    from datetime import timedelta

    scoped_hospital_id = enforce_hospital_access(current_user, None)
    stmt = select(InventoryBatch).where(InventoryBatch.deleted_at.is_(None))
    if scoped_hospital_id:
        stmt = stmt.where(InventoryBatch.hospital_id == scoped_hospital_id)
    result = await db.execute(stmt)
    batches = result.scalars().all()
    today = date.today()
    cutoff_30 = today + timedelta(days=30)

    total_batches = len(batches)
    total_units = sum(b.quantity_on_hand or 0 for b in batches)
    total_reserved = sum(b.quantity_reserved or 0 for b in batches)
    total_available = max(0, total_units - total_reserved)
    total_value = sum((b.quantity_on_hand or 0) * float(b.unit_cost or 0) for b in batches)
    expiring_30 = sum(1 for b in batches if b.expiry_date <= cutoff_30)
    expired = sum(1 for b in batches if b.expiry_date < today)

    return {
        "total_batches": total_batches,
        "total_units": total_units,
        "total_available": total_available,
        "total_reserved": total_reserved,
        "total_value": round(total_value, 2),
        "expiring_30_days": expiring_30,
        "expired_batches": expired,
    }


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
    enforce_hospital_access(current_user, batch.hospital_id)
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
    enforce_hospital_access(current_user, request.hospital_id)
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

    scoped_hospital_id = enforce_hospital_access(current_user, hospital_id)
    service = InventoryService(db)
    items, total = await service.get_stock_movements(
        hospital_id=scoped_hospital_id,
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
    enforce_hospital_access(current_user, batch_data.hospital_id)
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
    existing_batch = await service.get_batch_detail(batch_id)
    enforce_hospital_access(current_user, existing_batch.hospital_id)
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
    existing_batch = await service.get_batch_detail(batch_id)
    enforce_hospital_access(current_user, existing_batch.hospital_id)
    try:
        await service.delete_batch(batch_id)
        await db.commit()
        return {"message": "Batch deleted successfully"}
    except (NotFoundError, ConflictError) as e:
        await db.rollback()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


# =========================================================================
# CSV Import / Export
# =========================================================================

@router.post(
    "/import-csv",
    summary="Import inventory batches from CSV",
    description="Upload a CSV file with columns: hospital_name,medicine_generic_name,batch_number,quantity,expiry_date[,unit_cost,storage_location]",
)
async def import_inventory_csv(
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("inventory:write")),
) -> dict:
    """POST /inventory/import-csv - Bulk import batches cleanly in a transaction."""
    raw = await file.read()
    try:
        content = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise HTTPException(status_code=400, detail="CSV file must be UTF-8 encoded")

    reader = csv.DictReader(io.StringIO(content))
    if not reader.fieldnames:
        raise HTTPException(status_code=400, detail="CSV file is empty or missing header row")

    hospitals = {h.name.strip().lower(): h for h in (await db.execute(select(Hospital).where(Hospital.deleted_at.is_(None)))).scalars().all()}
    medicines = {m.generic_name.strip().lower(): m for m in (await db.execute(select(Medicine).where(Medicine.deleted_at.is_(None)))).scalars().all()}

    service = InventoryService(db)
    imported = 0
    errors = []

    for row_num, row in enumerate(reader, start=2):
        h_name = (row.get("hospital_name") or "").strip()
        m_name = (row.get("medicine_generic_name") or row.get("medicine_name") or "").strip()
        batch_no = (row.get("batch_number") or "").strip()
        qty_str = (row.get("quantity") or row.get("quantity_on_hand") or "").strip()
        exp_str = (row.get("expiry_date") or "").strip()

        hospital = hospitals.get(h_name.lower())
        if not hospital and current_user.hospital_id and not h_name:
            hospital = next((h for h in hospitals.values() if h.id == current_user.hospital_id), None)
        medicine = medicines.get(m_name.lower())

        if not hospital:
            errors.append({"row": row_num, "error": f"Unknown hospital '{h_name}'"})
            continue
        try:
            enforce_hospital_access(current_user, hospital.id)
        except HTTPException as exc:
            errors.append({"row": row_num, "error": exc.detail})
            continue

        if not medicine:
            errors.append({"row": row_num, "error": f"Unknown medicine '{m_name}'"})
            continue
        if not batch_no:
            errors.append({"row": row_num, "error": "Missing batch_number"})
            continue
        try:
            qty = int(qty_str)
            if qty <= 0:
                raise ValueError("Quantity must be positive")
            exp_date = date.fromisoformat(exp_str)
            unit_cost = Decimal(row["unit_cost"].strip()) if row.get("unit_cost") else None
        except Exception as exc:
            errors.append({"row": row_num, "error": f"Invalid numeric/date value: {exc}"})
            continue

        try:
            await service.create_batch(
                hospital_id=hospital.id,
                medicine_id=medicine.id,
                batch_number=batch_no,
                quantity_on_hand=qty,
                expiry_date=exp_date,
                unit_cost=unit_cost,
                storage_location=(row.get("storage_location") or "Central Pharmacy").strip(),
            )
            imported += 1
        except Exception as exc:
            errors.append({"row": row_num, "error": str(exc)})

    await db.commit()
    return {
        "imported": imported,
        "failed": len(errors),
        "errors": errors[:50],
    }


@router.get(
    "/export-csv",
    summary="Export inventory batches as CSV",
)
async def export_inventory_csv(
    hospital_id: Optional[UUID] = Query(None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("inventory:read")),
):
    scoped_hospital_id = enforce_hospital_access(current_user, hospital_id)
    query = (
        select(InventoryBatch)
        .where(InventoryBatch.deleted_at.is_(None))
        .options(selectinload(InventoryBatch.hospital), selectinload(InventoryBatch.medicine))
        .order_by(InventoryBatch.expiry_date.asc())
    )
    if scoped_hospital_id:
        query = query.where(InventoryBatch.hospital_id == scoped_hospital_id)
    batches = (await db.execute(query)).scalars().all()

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow([
        "batch_number", "hospital_name", "medicine_generic_name", "strength",
        "quantity_on_hand", "quantity_reserved", "available_quantity",
        "expiry_date", "unit_cost", "storage_location",
    ])
    for b in batches:
        avail = max(0, (b.quantity_on_hand or 0) - (b.quantity_reserved or 0))
        writer.writerow([
            b.batch_number,
            b.hospital.name if b.hospital else str(b.hospital_id),
            b.medicine.generic_name if b.medicine else str(b.medicine_id),
            b.medicine.strength if b.medicine else "",
            b.quantity_on_hand,
            b.quantity_reserved,
            avail,
            b.expiry_date.isoformat(),
            float(b.unit_cost or 0),
            b.storage_location or "",
        ])
    buf.seek(0)
    filename = f"medichain_inventory_{date.today().isoformat()}.csv"
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )