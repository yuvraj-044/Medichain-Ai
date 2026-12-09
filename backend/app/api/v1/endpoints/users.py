"""
User Management API Endpoints (Admin-only).

Supports viewing users, creating accounts, updating roles/hospital assignments,
and activating/deactivating accounts with strict privilege-escalation protection.
"""

from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.deps import get_db, require_role
from app.core.security import get_password_hash
from app.models.hospital import Hospital
from app.models.user import User, UserRole
from app.schemas.auth import UserCreate, UserResponse, UserUpdate

router = APIRouter()


def _serialize_user(user: User) -> UserResponse:
    return UserResponse(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        role=user.role,
        hospital_id=user.hospital_id,
        hospital_name=user.hospital.name if user.hospital else None,
        permissions=user.permissions or [],
        is_active=user.is_active,
        created_at=user.created_at,
    )


@router.get("")
async def list_users(
    role: Optional[UserRole] = Query(None),
    hospital_id: Optional[UUID] = Query(None),
    page: int = Query(1, ge=1),
    size: int = Query(25, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role([UserRole.SUPER_ADMIN, UserRole.NETWORK_ADMIN])),
):
    query = select(User)
    if role:
        query = query.where(User.role == role)
    if hospital_id:
        query = query.where(User.hospital_id == hospital_id)

    total = await db.scalar(select(func.count()).select_from(query.subquery())) or 0
    rows = (
        await db.execute(query.order_by(User.created_at.desc()).offset((page - 1) * size).limit(size))
    ).scalars().all()

    return {
        "data": [_serialize_user(u) for u in rows],
        "meta": {
            "page": page,
            "size": size,
            "total": total,
            "pages": (total + size - 1) // size if total > 0 else 0,
        },
    }


@router.post("", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def create_user(
    payload: UserCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role([UserRole.SUPER_ADMIN, UserRole.NETWORK_ADMIN])),
):
    if payload.role == UserRole.SUPER_ADMIN and current_user.role != UserRole.SUPER_ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only System Administrators can create another System Administrator",
        )

    existing = (await db.execute(select(User).where(User.email == payload.email))).scalar_one_or_none()
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already registered")

    if payload.hospital_id:
        hosp = await db.get(Hospital, payload.hospital_id)
        if not hosp or hosp.deleted_at:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assigned hospital not found")

    user = User(
        email=payload.email,
        hashed_password=get_password_hash(payload.password),
        full_name=payload.full_name,
        role=payload.role,
        hospital_id=payload.hospital_id,
        is_active=True,
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return _serialize_user(user)


@router.patch("/{user_id}", response_model=UserResponse)
async def update_user(
    user_id: UUID,
    payload: UserUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role([UserRole.SUPER_ADMIN, UserRole.NETWORK_ADMIN])),
):
    user = await db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    # Never allow self-demotion or self-escalation through this endpoint
    if user.id == current_user.id and payload.role is not None and payload.role != current_user.role:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Users cannot modify their own privileged role",
        )

    if payload.role == UserRole.SUPER_ADMIN and current_user.role != UserRole.SUPER_ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only System Administrators can grant System Administrator role",
        )

    if payload.full_name is not None:
        user.full_name = payload.full_name
    if payload.role is not None:
        user.role = payload.role
    if payload.hospital_id is not None:
        hosp = await db.get(Hospital, payload.hospital_id)
        if not hosp or hosp.deleted_at:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assigned hospital not found")
        user.hospital_id = payload.hospital_id
    if payload.is_active is not None:
        if user.id == current_user.id and not payload.is_active:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot deactivate yourself")
        user.is_active = payload.is_active

    await db.commit()
    await db.refresh(user)
    return _serialize_user(user)
