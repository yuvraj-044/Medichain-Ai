"""
Notifications & Alerts API Endpoints

Backed by the Alert model in the database.
"""

from datetime import datetime
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.deps import get_current_user, get_db
from app.models.alert import Alert, AlertStatus
from app.models.user import User

router = APIRouter()


@router.get("")
async def list_notifications(
    unread_only: bool = Query(False),
    limit: int = Query(25, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = select(Alert).where(Alert.deleted_at.is_(None))
    if unread_only:
        query = query.where(Alert.status == AlertStatus.ACTIVE)

    query = query.order_by(Alert.created_at.desc()).limit(limit)
    alerts = (await db.execute(query)).scalars().all()

    unread_count = await db.scalar(
        select(func.count()).where(Alert.deleted_at.is_(None), Alert.status == AlertStatus.ACTIVE)
    ) or 0

    return {
        "data": [
            {
                "id": str(a.id),
                "title": a.title,
                "message": a.message,
                "severity": a.severity.value,
                "alert_type": a.alert_type.value,
                "status": a.status.value,
                "read": a.status != AlertStatus.ACTIVE,
                "hospital_id": str(a.hospital_id),
                "hospital_name": a.hospital.name if a.hospital else None,
                "created_at": a.created_at.isoformat() if a.created_at else None,
            }
            for a in alerts
        ],
        "unread_count": unread_count,
    }


@router.put("/{alert_id}/read")
async def mark_notification_read(
    alert_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    res = await db.execute(select(Alert).where(Alert.id == alert_id, Alert.deleted_at.is_(None)))
    alert = res.scalar_one_or_none()
    if not alert:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Notification not found")

    alert.status = AlertStatus.ACKNOWLEDGED
    alert.acknowledged_by = current_user.id
    alert.acknowledged_at = datetime.utcnow()
    await db.commit()
    return {"message": "Notification marked as read"}


@router.put("/read-all")
async def mark_all_notifications_read(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    res = await db.execute(
        select(Alert).where(Alert.deleted_at.is_(None), Alert.status == AlertStatus.ACTIVE)
    )
    alerts = res.scalars().all()
    now = datetime.utcnow()
    for a in alerts:
        a.status = AlertStatus.ACKNOWLEDGED
        a.acknowledged_by = current_user.id
        a.acknowledged_at = now
    await db.commit()
    return {"message": f"Marked {len(alerts)} notifications as read"}


@router.delete("/{alert_id}")
async def dismiss_notification(
    alert_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    res = await db.execute(select(Alert).where(Alert.id == alert_id, Alert.deleted_at.is_(None)))
    alert = res.scalar_one_or_none()
    if not alert:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Notification not found")

    alert.status = AlertStatus.DISMISSED
    alert.dismissed_by = current_user.id
    alert.dismissed_at = datetime.utcnow()
    alert.deleted_at = datetime.utcnow()
    await db.commit()
    return {"message": "Notification dismissed"}
