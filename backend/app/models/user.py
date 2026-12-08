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
    VIEWER = "VIEWER"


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
        lazy="selectin",
    )
    procurements_approved: Mapped[List["Procurement"]] = relationship(
        "Procurement",
        foreign_keys="Procurement.approved_by",
        back_populates="approved_by_user",
        lazy="selectin",
    )
    transfers_requested: Mapped[List["Transfer"]] = relationship(
        "Transfer",
        foreign_keys="Transfer.requested_by",
        back_populates="requested_by_user",
        lazy="selectin",
    )
    transfers_approved: Mapped[List["Transfer"]] = relationship(
        "Transfer",
        foreign_keys="Transfer.approved_by",
        back_populates="approved_by_user",
        lazy="selectin",
    )
    transfers_dispatched: Mapped[List["Transfer"]] = relationship(
        "Transfer",
        foreign_keys="Transfer.dispatched_by",
        back_populates="dispatched_by_user",
        lazy="selectin",
    )
    transfers_received: Mapped[List["Transfer"]] = relationship(
        "Transfer",
        foreign_keys="Transfer.received_by",
        back_populates="received_by_user",
        lazy="selectin",
    )
    stock_movements: Mapped[List["StockMovement"]] = relationship(
        "StockMovement",
        back_populates="performed_by_user",
        lazy="selectin",
    )
    reservations: Mapped[List["Reservation"]] = relationship(
        "Reservation",
        back_populates="created_by_user",
        lazy="selectin",
    )
    alerts_acknowledged: Mapped[List["Alert"]] = relationship(
        "Alert",
        foreign_keys="Alert.acknowledged_by",
        back_populates="acknowledged_by_user",
        lazy="selectin",
    )
    alerts_resolved: Mapped[List["Alert"]] = relationship(
        "Alert",
        foreign_keys="Alert.resolved_by",
        back_populates="resolved_by_user",
        lazy="selectin",
    )
    alerts_dismissed: Mapped[List["Alert"]] = relationship(
        "Alert",
        foreign_keys="Alert.dismissed_by",
        back_populates="dismissed_by_user",
        lazy="selectin",
    )
    simulations_created: Mapped[List["Simulation"]] = relationship(
        "Simulation",
        back_populates="created_by_user",
        lazy="selectin",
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

        # Check explicit permissions list
        if self.permissions and permission in self.permissions:
            return True

        # Check wildcard permission
        if self.permissions and "*" in self.permissions:
            return True

        return False

    def __repr__(self) -> str:
        return f"<User(id={self.id}, email={self.email}, role={self.role})>"