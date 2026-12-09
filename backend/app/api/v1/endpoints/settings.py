"""
User Preferences & Settings API Endpoints.
"""

from typing import Any, Dict
from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.deps import get_current_user, get_db
from app.models.user import User

router = APIRouter()

# Per-user preference store backed safely in-process for dev/test sessions
_USER_SETTINGS: Dict[UUID, Dict[str, Any]] = {}
_DEFAULT_SETTINGS: Dict[str, Any] = {
    "appearance": {
        "theme": "warm_editorial",
        "density": "comfortable",
        "sidebar_collapsed": False,
        "animations_enabled": False,
    },
    "security": {
        "two_factor_enabled": False,
        "session_timeout": 480,
    },
    "notifications": {
        "email_enabled": True,
        "push_enabled": True,
        "stockout_alerts": True,
        "expiry_alerts": True,
        "transfer_updates": True,
        "procurement_updates": True,
        "simulation_complete": True,
        "weekly_digest": False,
        "alert_threshold_critical": True,
        "alert_threshold_high": True,
        "alert_threshold_medium": False,
        "alert_threshold_low": False,
    },
}


def _get_user_bucket(user_id: UUID) -> Dict[str, Any]:
    if user_id not in _USER_SETTINGS:
        _USER_SETTINGS[user_id] = {
            section: dict(vals) for section, vals in _DEFAULT_SETTINGS.items()
        }
    return _USER_SETTINGS[user_id]


@router.get("")
async def get_settings(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return _get_user_bucket(current_user.id)


@router.patch("")
async def update_settings(
    payload: Dict[str, Any],
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    bucket = _get_user_bucket(current_user.id)
    for key, val in payload.items():
        if isinstance(val, dict) and isinstance(bucket.get(key), dict):
            bucket[key].update(val)
        else:
            bucket[key] = val
    return bucket


@router.get("/notifications")
async def get_notification_preferences(
    current_user: User = Depends(get_current_user),
):
    return _get_user_bucket(current_user.id)["notifications"]


@router.patch("/notifications")
async def update_notification_preferences(
    payload: Dict[str, Any],
    current_user: User = Depends(get_current_user),
):
    bucket = _get_user_bucket(current_user.id)
    bucket["notifications"].update(payload)
    return bucket["notifications"]
