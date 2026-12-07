from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, or_
from sqlalchemy.orm import selectinload
from uuid import UUID

from app.core.database import get_db
from app.core.security import get_current_user, require_permission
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