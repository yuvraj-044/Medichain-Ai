from fastapi import Depends, HTTPException, status

from app.core.database import get_db
from app.core.security import (
    oauth2_scheme,
    get_current_user,
    enforce_hospital_access,
    NETWORK_WIDE_ROLES,
)
from app.models.user import User


async def get_current_active_user(
    current_user: User = Depends(get_current_user),
) -> User:
    if not current_user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Inactive user",
        )
    return current_user


def require_permission(permission: str):
    async def permission_checker(
        current_user: User = Depends(get_current_active_user),
    ) -> User:
        if not current_user.has_permission(permission):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Permission denied: {permission} required",
            )
        return current_user

    return permission_checker


def require_role(*roles):
    # Support both require_role(UserRole.A, UserRole.B) and require_role([UserRole.A, UserRole.B])
    normalized_roles = []
    for r in roles:
        if isinstance(r, (list, tuple, set)):
            for item in r:
                normalized_roles.append(item.value if hasattr(item, "value") else item)
        else:
            normalized_roles.append(r.value if hasattr(r, "value") else r)

    async def role_checker(
        current_user: User = Depends(get_current_active_user),
    ) -> User:
        if current_user.role.value not in normalized_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role {current_user.role.value} not authorized",
            )
        return current_user

    return role_checker