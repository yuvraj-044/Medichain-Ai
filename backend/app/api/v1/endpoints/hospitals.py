from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, or_
from sqlalchemy.orm import selectinload
from uuid import UUID

from app.core.database import get_db
from app.core.security import get_current_user, require_permission, enforce_hospital_access
from app.models.user import User
from app.models.hospital import Hospital
from app.schemas.hospital import (
    HospitalCreate,
    HospitalUpdate,
    HospitalResponse,
)
from app.schemas.common import (
    PaginationParams,
    PaginatedResponse,
    PaginationMeta,
)

router = APIRouter()


@router.get("", response_model=PaginatedResponse[HospitalResponse])
async def list_hospitals(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    search: Optional[str] = Query(None),
    hospital_type: Optional[str] = Query(None),
    is_active: Optional[bool] = Query(None),
    current_user: User = Depends(require_permission("hospitals:read")),
    db: AsyncSession = Depends(get_db),
):
    query = select(Hospital).options(selectinload(Hospital.users))

    if search:
        query = query.where(
            or_(
                Hospital.name.ilike(f"%{search}%"),
                Hospital.address.ilike(f"%{search}%"),
            )
        )
    if hospital_type:
        query = query.where(Hospital.hospital_type == hospital_type)
    if is_active is not None:
        query = query.where(Hospital.is_active == is_active)

    # Count total
    count_query = select(func.count()).select_from(query.subquery())
    total = await db.scalar(count_query) or 0

    # Apply pagination
    query = query.offset((page - 1) * size).limit(size).order_by(Hospital.name)
    result = await db.execute(query)
    hospitals = result.scalars().all()

    # Build response with inventory summary
    items = []
    for hospital in hospitals:
        items.append(HospitalResponse(
            id=hospital.id,
            name=hospital.name,
            hospital_type=hospital.hospital_type,
            address=hospital.address,
            latitude=hospital.latitude,
            longitude=hospital.longitude,
            contact_phone=hospital.contact_phone,
            contact_email=hospital.contact_email,
            bed_capacity=hospital.bed_capacity,
            departments=hospital.departments,
            is_active=hospital.is_active,
            safety_stock=hospital.safety_stock,
            procurement_lead_times=hospital.procurement_lead_times,
            inventory_summary=None,  # TODO: Add inventory summary
            created_at=hospital.created_at,
            updated_at=hospital.updated_at,
        ))

    return PaginatedResponse(
        data=items,
        meta=PaginationMeta(
            page=page,
            size=size,
            total=total,
            pages=(total + size - 1) // size,
        ),
    )


@router.post("", response_model=HospitalResponse, status_code=status.HTTP_201_CREATED)
async def create_hospital(
    hospital_data: HospitalCreate,
    current_user: User = Depends(require_permission("hospitals:create")),
    db: AsyncSession = Depends(get_db),
):
    # Check if hospital name already exists
    existing = await db.execute(select(Hospital).where(Hospital.name == hospital_data.name))
    if existing.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Hospital with this name already exists",
        )

    hospital = Hospital(**hospital_data.model_dump())
    db.add(hospital)
    await db.commit()
    await db.refresh(hospital)

    return HospitalResponse(
        id=hospital.id,
        name=hospital.name,
        hospital_type=hospital.hospital_type,
        address=hospital.address,
        latitude=hospital.latitude,
        longitude=hospital.longitude,
        contact_phone=hospital.contact_phone,
        contact_email=hospital.contact_email,
        bed_capacity=hospital.bed_capacity,
        departments=hospital.departments,
        is_active=hospital.is_active,
        safety_stock=hospital.safety_stock,
        procurement_lead_times=hospital.procurement_lead_times,
        inventory_summary=None,
        created_at=hospital.created_at,
        updated_at=hospital.updated_at,
    )


@router.get("/{hospital_id}", response_model=HospitalResponse)
async def get_hospital(
    hospital_id: UUID,
    current_user: User = Depends(require_permission("hospitals:read")),
    db: AsyncSession = Depends(get_db),
):
    enforce_hospital_access(current_user, hospital_id)
    result = await db.execute(
        select(Hospital).options(selectinload(Hospital.users)).where(Hospital.id == hospital_id)
    )
    hospital = result.scalar_one_or_none()

    if not hospital:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Hospital not found",
        )

    return HospitalResponse(
        id=hospital.id,
        name=hospital.name,
        hospital_type=hospital.hospital_type,
        address=hospital.address,
        latitude=hospital.latitude,
        longitude=hospital.longitude,
        contact_phone=hospital.contact_phone,
        contact_email=hospital.contact_email,
        bed_capacity=hospital.bed_capacity,
        departments=hospital.departments,
        is_active=hospital.is_active,
        safety_stock=hospital.safety_stock,
        procurement_lead_times=hospital.procurement_lead_times,
        inventory_summary=None,
        created_at=hospital.created_at,
        updated_at=hospital.updated_at,
    )


@router.patch("/{hospital_id}", response_model=HospitalResponse)
async def update_hospital(
    hospital_id: UUID,
    hospital_data: HospitalUpdate,
    current_user: User = Depends(require_permission("hospitals:update")),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Hospital).where(Hospital.id == hospital_id))
    hospital = result.scalar_one_or_none()

    if not hospital:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Hospital not found",
        )

    update_data = hospital_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(hospital, field, value)

    await db.commit()
    await db.refresh(hospital)

    return HospitalResponse(
        id=hospital.id,
        name=hospital.name,
        hospital_type=hospital.hospital_type,
        address=hospital.address,
        latitude=hospital.latitude,
        longitude=hospital.longitude,
        contact_phone=hospital.contact_phone,
        contact_email=hospital.contact_email,
        bed_capacity=hospital.bed_capacity,
        departments=hospital.departments,
        is_active=hospital.is_active,
        safety_stock=hospital.safety_stock,
        procurement_lead_times=hospital.procurement_lead_times,
        inventory_summary=None,
        created_at=hospital.created_at,
        updated_at=hospital.updated_at,
    )


@router.delete("/{hospital_id}", status_code=status.HTTP_200_OK)
async def delete_hospital(
    hospital_id: UUID,
    current_user: User = Depends(require_permission("hospitals:delete")),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Hospital).where(Hospital.id == hospital_id))
    hospital = result.scalar_one_or_none()

    if not hospital:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Hospital not found",
        )

    # Soft delete - just mark as inactive
    hospital.is_active = False
    await db.commit()

    return {"data": {"message": "Hospital deactivated"}}


@router.get("/{hospital_id}/stats")
async def get_hospital_stats(
    hospital_id: UUID,
    current_user: User = Depends(require_permission("hospitals:read")),
    db: AsyncSession = Depends(get_db),
):
    enforce_hospital_access(current_user, hospital_id)
    from datetime import date, timedelta
    from app.models.inventory import InventoryBatch, Consumption
    from app.models.alert import Alert, AlertStatus

    res = await db.execute(select(Hospital).where(Hospital.id == hospital_id))
    hospital = res.scalar_one_or_none()
    if not hospital:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Hospital not found")

    batch_res = await db.execute(
        select(InventoryBatch).where(
            InventoryBatch.hospital_id == hospital_id,
            InventoryBatch.deleted_at.is_(None),
        )
    )
    batches = batch_res.scalars().all()
    today = date.today()
    cutoff_30 = today + timedelta(days=30)

    total_batches = len(batches)
    total_quantity = sum(b.quantity_on_hand or 0 for b in batches)
    available_quantity = sum(max(0, (b.quantity_on_hand or 0) - (b.quantity_reserved or 0)) for b in batches)
    total_value = sum((b.quantity_on_hand or 0) * float(b.unit_cost or 0) for b in batches)
    expiring_soon = sum(1 for b in batches if b.expiry_date <= cutoff_30)
    unique_medicines = len({b.medicine_id for b in batches})

    alert_count = await db.scalar(
        select(func.count()).where(
            Alert.hospital_id == hospital_id,
            Alert.status == AlertStatus.ACTIVE,
            Alert.deleted_at.is_(None),
        )
    ) or 0

    since = today - timedelta(days=30)
    consumed_30d = await db.scalar(
        select(func.coalesce(func.sum(Consumption.quantity), 0)).where(
            Consumption.hospital_id == hospital_id,
            Consumption.consumption_date >= since,
        )
    ) or 0

    return {
        "hospital_id": str(hospital_id),
        "total_medicines": unique_medicines,
        "total_batches": total_batches,
        "total_quantity": total_quantity,
        "available_quantity": available_quantity,
        "total_value": round(total_value, 2),
        "expiring_30_days": expiring_soon,
        "active_alerts": alert_count,
        "consumed_last_30_days": int(consumed_30d),
    }


@router.get("/{hospital_id}/inventory-summary")
async def get_hospital_inventory_summary(
    hospital_id: UUID,
    current_user: User = Depends(require_permission("hospitals:read")),
    db: AsyncSession = Depends(get_db),
):
    return await get_hospital_stats(hospital_id=hospital_id, current_user=current_user, db=db)