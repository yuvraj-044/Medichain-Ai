import enum
from typing import List, Optional, TYPE_CHECKING
from datetime import datetime
from sqlalchemy import String, Boolean, ForeignKey, Text, JSON, Enum as SQLEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
import uuid

from app.models.base import BaseModel

if TYPE_CHECKING:
    from app.models.hospital import Hospital
    from app.models.procurement import Procurement
    from app.models.transfer import Transfer
    from app.models.inventory import StockMovement, Reservation
    from app.models.alert import Alert
    from app.models.simulation import Simulation


class UserRole(str, enum.Enum):
    SUPER_ADMIN = "SUPER_ADMIN"
    NETWORK_ADMIN = "NETWORK_ADMIN"
    HOSPITAL_MANAGER = "HOSPITAL_MANAGER"
    PHARMACY_STAFF = "PHARMACY_STAFF"
    PROCUREMENT_OFFICER = "PROCUREMENT_OFFICER"
    VIEWER = "VIEWER"


ROLE_DEFAULT_PERMISSIONS = {
    UserRole.SUPER_ADMIN: {"*"},
    UserRole.NETWORK_ADMIN: {
        "hospitals:read", "hospitals:create", "hospitals:update",
        "medicines:read", "medicines:create", "medicines:update",
        "inventory:read", "inventory:write",
        "consumption:read", "consumption:write",
        "transfers:read", "transfers:write", "transfers:approve",
        "procurement:read", "procurement:write",
        "analytics:read", "alerts:read", "alerts:write",
        "simulations:read", "simulations:write",
    },
    UserRole.HOSPITAL_MANAGER: {
        "hospitals:read",
        "medicines:read",
        "inventory:read", "inventory:write",
        "consumption:read", "consumption:write",
        "transfers:read", "transfers:write",
        "procurement:read",
        "analytics:read", "alerts:read", "alerts:write",
        "simulations:read",
    },
    UserRole.PHARMACY_STAFF: {
        "hospitals:read",
        "medicines:read",
        "inventory:read", "inventory:write",
        "consumption:read", "consumption:write",
        "transfers:read",
        "procurement:read",
        "alerts:read",
    },
    UserRole.PROCUREMENT_OFFICER: {
        "hospitals:read",
        "medicines:read",
        "inventory:read",
        "procurement:read", "procurement:write",
        "transfers:read",
        "analytics:read",
        "alerts:read",
    },
    UserRole.VIEWER: {
        "hospitals:read",
        "medicines:read",
        "inventory:read",
        "consumption:read",
        "transfers:read",
        "analytics:read",
        "alerts:read",
    },
}


class User(BaseModel):
    __tablename__ = "users"

    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[UserRole] = mapped_column(
        SQLEnum(UserRole),
        nullable=False,
        default=UserRole.VIEWER,
        index=True,
    )
    hospital_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("hospitals.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    permissions: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    last_login: Mapped[Optional[datetime]] = mapped_column(nullable=True)

    # Relationships
    hospital: Mapped[Optional["Hospital"]] = relationship("Hospital", back_populates="users", lazy="selectin")
    procurements_created: Mapped[List["Procurement"]] = relationship(
        "Procurement",
        foreign_keys="Procurement.created_by",
        back_populates="created_by_user",
        lazy="select",
    )
    procurements_approved: Mapped[List["Procurement"]] = relationship(
        "Procurement",
        foreign_keys="Procurement.approved_by",
        back_populates="approved_by_user",
        lazy="select",
    )
    transfers_requested: Mapped[List["Transfer"]] = relationship(
        "Transfer",
        foreign_keys="Transfer.requested_by",
        back_populates="requested_by_user",
        lazy="select",
    )
    transfers_approved: Mapped[List["Transfer"]] = relationship(
        "Transfer",
        foreign_keys="Transfer.approved_by",
        back_populates="approved_by_user",
        lazy="select",
    )
    transfers_dispatched: Mapped[List["Transfer"]] = relationship(
        "Transfer",
        foreign_keys="Transfer.dispatched_by",
        back_populates="dispatched_by_user",
        lazy="select",
    )
    transfers_received: Mapped[List["Transfer"]] = relationship(
        "Transfer",
        foreign_keys="Transfer.received_by",
        back_populates="received_by_user",
        lazy="select",
    )
    stock_movements: Mapped[List["StockMovement"]] = relationship(
        "StockMovement",
        back_populates="performed_by_user",
        lazy="select",
    )
    reservations: Mapped[List["Reservation"]] = relationship(
        "Reservation",
        back_populates="created_by_user",
        lazy="select",
    )
    alerts_acknowledged: Mapped[List["Alert"]] = relationship(
        "Alert",
        foreign_keys="Alert.acknowledged_by",
        back_populates="acknowledged_by_user",
        lazy="select",
    )
    alerts_resolved: Mapped[List["Alert"]] = relationship(
        "Alert",
        foreign_keys="Alert.resolved_by",
        back_populates="resolved_by_user",
        lazy="select",
    )
    alerts_dismissed: Mapped[List["Alert"]] = relationship(
        "Alert",
        foreign_keys="Alert.dismissed_by",
        back_populates="dismissed_by_user",
        lazy="select",
    )
    simulations_created: Mapped[List["Simulation"]] = relationship(
        "Simulation",
        back_populates="created_by_user",
        lazy="select",
    )

    def has_permission(self, permission: str) -> bool:
        """
        Check if user has a specific permission.

        SUPER_ADMIN has all permissions.
        Other roles check their permissions list.

        Args:
            permission: Permission string to check (e.g., "inventory:read")

        Returns:
            True if user has permission, False otherwise
        """
        # SUPER_ADMIN has all permissions
        if self.role == UserRole.SUPER_ADMIN:
            return True

        granted = set(self.permissions or []) | ROLE_DEFAULT_PERMISSIONS.get(self.role, set())
        if "*" in granted or permission in granted:
            return True

        prefix = permission.split(":", 1)[0]
        if f"{prefix}:*" in granted:
            return True

        return False

    def __repr__(self) -> str:
        return f"<User(id={self.id}, email={self.email}, role={self.role})>"