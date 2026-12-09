from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, or_
from uuid import UUID

from app.core.database import get_db
from app.core.security import get_current_user, require_permission
from app.models.user import User
from app.models.medicine import Medicine
from app.schemas.medicine import (
    MedicineCreate,
    MedicineUpdate,
    MedicineResponse,
    MedicineListResponse,
)
from app.schemas.common import PaginationMeta, PaginatedResponse

router = APIRouter()


@router.get("", response_model=PaginatedResponse[MedicineListResponse])
async def list_medicines(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    search: Optional[str] = Query(None),
    category: Optional[str] = Query(None),
    form: Optional[str] = Query(None),
    is_active: Optional[bool] = Query(None),
    current_user: User = Depends(require_permission("medicines:read")),
    db: AsyncSession = Depends(get_db),
):
    query = select(Medicine)

    if search:
        query = query.where(
            or_(
                Medicine.generic_name.ilike(f"%{search}%"),
                Medicine.brand_name.ilike(f"%{search}%"),
            )
        )
    if category:
        query = query.where(Medicine.category == category)
    if form:
        query = query.where(Medicine.form == form)
    if is_active is not None:
        query = query.where(Medicine.is_active == is_active)

    # Count total
    count_query = select(func.count()).select_from(query.subquery())
    total = await db.scalar(count_query) or 0

    # Apply pagination
    query = query.offset((page - 1) * size).limit(size).order_by(Medicine.generic_name)
    result = await db.execute(query)
    medicines = result.scalars().all()

    return PaginatedResponse(
        data=medicines,
        meta=PaginationMeta(
            page=page,
            size=size,
            total=total,
            pages=(total + size - 1) // size,
        ),
    )


@router.post("", response_model=MedicineResponse, status_code=status.HTTP_201_CREATED)
async def create_medicine(
    medicine_data: MedicineCreate,
    current_user: User = Depends(require_permission("medicines:create")),
    db: AsyncSession = Depends(get_db),
):
    medicine = Medicine(**medicine_data.model_dump())
    db.add(medicine)
    await db.commit()
    await db.refresh(medicine)

    return MedicineResponse.model_validate(medicine)


@router.get("/categories")
async def list_medicine_categories(
    current_user: User = Depends(require_permission("medicines:read")),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Medicine.category).distinct().order_by(Medicine.category))
    categories = [r[0] for r in result.all() if r[0]]
    return {"data": categories}


@router.get("/{medicine_id}", response_model=MedicineResponse)
async def get_medicine(
    medicine_id: UUID,
    current_user: User = Depends(require_permission("medicines:read")),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Medicine).where(Medicine.id == medicine_id))
    medicine = result.scalar_one_or_none()

    if not medicine:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Medicine not found",
        )

    return MedicineResponse.model_validate(medicine)


@router.patch("/{medicine_id}", response_model=MedicineResponse)
async def update_medicine(
    medicine_id: UUID,
    medicine_data: MedicineUpdate,
    current_user: User = Depends(require_permission("medicines:update")),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Medicine).where(Medicine.id == medicine_id))
    medicine = result.scalar_one_or_none()

    if not medicine:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Medicine not found",
        )

    update_data = medicine_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(medicine, field, value)

    await db.commit()
    await db.refresh(medicine)

    return MedicineResponse.model_validate(medicine)


@router.delete("/{medicine_id}", status_code=status.HTTP_200_OK)
async def delete_medicine(
    medicine_id: UUID,
    current_user: User = Depends(require_permission("medicines:delete")),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Medicine).where(Medicine.id == medicine_id))
    medicine = result.scalar_one_or_none()

    if not medicine:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Medicine not found",
        )

    # Soft delete - just mark as inactive
    medicine.is_active = False
    await db.commit()

    return {"data": {"message": "Medicine deactivated"}}


@router.get("/{medicine_id}/network-stats")
async def get_medicine_network_stats(
    medicine_id: UUID,
    current_user: User = Depends(require_permission("medicines:read")),
    db: AsyncSession = Depends(get_db),
):
    from datetime import date, timedelta
    from app.models.inventory import InventoryBatch, Consumption
    from app.models.hospital import Hospital

    res = await db.execute(select(Medicine).where(Medicine.id == medicine_id))
    medicine = res.scalar_one_or_none()
    if not medicine:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Medicine not found")

    batch_res = await db.execute(
        select(InventoryBatch)
        .where(InventoryBatch.medicine_id == medicine_id, InventoryBatch.deleted_at.is_(None))
    )
    batches = batch_res.scalars().all()
    hosp_res = await db.execute(select(Hospital).where(Hospital.deleted_at.is_(None)))
    hosp_map = {h.id: h.name for h in hosp_res.scalars().all()}

    by_hospital = {}
    today = date.today()
    for b in batches:
        hid = str(b.hospital_id)
        if hid not in by_hospital:
            by_hospital[hid] = {
                "hospital_id": hid,
                "hospital_name": hosp_map.get(b.hospital_id, "Unknown"),
                "quantity_on_hand": 0,
                "available_quantity": 0,
                "batch_count": 0,
                "earliest_expiry": b.expiry_date.isoformat(),
            }
        by_hospital[hid]["quantity_on_hand"] += b.quantity_on_hand or 0
        by_hospital[hid]["available_quantity"] += max(0, (b.quantity_on_hand or 0) - (b.quantity_reserved or 0))
        by_hospital[hid]["batch_count"] += 1
        if b.expiry_date.isoformat() < by_hospital[hid]["earliest_expiry"]:
            by_hospital[hid]["earliest_expiry"] = b.expiry_date.isoformat()

    since = today - timedelta(days=30)
    consumed_30d = await db.scalar(
        select(func.coalesce(func.sum(Consumption.quantity), 0)).where(
            Consumption.medicine_id == medicine_id,
            Consumption.consumption_date >= since,
        )
    ) or 0

    return {
        "medicine_id": str(medicine_id),
        "total_stock": sum(b.quantity_on_hand or 0 for b in batches),
        "total_available": sum(max(0, (b.quantity_on_hand or 0) - (b.quantity_reserved or 0)) for b in batches),
        "total_batches": len(batches),
        "hospitals_stocking": len(by_hospital),
        "consumed_last_30_days": int(consumed_30d),
        "by_hospital": list(by_hospital.values()),
    }