import enum
from typing import List, Optional, TYPE_CHECKING
from datetime import datetime, date
from decimal import Decimal
from sqlalchemy import (
    String, Boolean, Integer, Text, ForeignKey, Enum as SQLEnum,
    CheckConstraint, Index
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
import uuid

from app.models.base import BaseModel

if TYPE_CHECKING:
    from app.models.hospital import Hospital
    from app.models.medicine import Medicine
    from app.models.user import User
    from app.models.supplier import Supplier


class ProcurementStatus(str, enum.Enum):
    PLANNED = "PLANNED"
    APPROVED = "APPROVED"
    ORDERED = "ORDERED"
    PARTIALLY_RECEIVED = "PARTIALLY_RECEIVED"
    RECEIVED = "RECEIVED"
    CANCELLED = "CANCELLED"


class ProcurementPriority(str, enum.Enum):
    LOW = "LOW"
    NORMAL = "NORMAL"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class Procurement(BaseModel):
    __tablename__ = "procurement"

    hospital_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("hospitals.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    medicine_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("medicines.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    suggested_quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    approved_quantity: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    supplier_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("suppliers.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    unit_cost: Mapped[Optional[Decimal]] = mapped_column(nullable=True)
    total_cost: Mapped[Optional[Decimal]] = mapped_column(nullable=True)
    expected_delivery_date: Mapped[Optional[date]] = mapped_column(nullable=True, index=True)
    actual_delivery_date: Mapped[Optional[date]] = mapped_column(nullable=True)
    status: Mapped[ProcurementStatus] = mapped_column(
        SQLEnum(ProcurementStatus),
        nullable=False,
        default=ProcurementStatus.PLANNED,
        index=True,
    )
    priority: Mapped[ProcurementPriority] = mapped_column(
        SQLEnum(ProcurementPriority),
        nullable=False,
        default=ProcurementPriority.NORMAL,
    )
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_by: Mapped[Optional[uuid.UUID]] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    approved_by: Mapped[Optional[uuid.UUID]] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    deleted_at: Mapped[Optional[datetime]] = mapped_column(nullable=True, index=True)

    # Relationships
    hospital: Mapped["Hospital"] = relationship("Hospital", back_populates="procurements", lazy="selectin")
    medicine: Mapped["Medicine"] = relationship("Medicine", back_populates="procurements", lazy="selectin")
    supplier: Mapped[Optional["Supplier"]] = relationship("Supplier", back_populates="procurements", lazy="selectin")
    created_by_user: Mapped[Optional["User"]] = relationship(
        "User",
        foreign_keys=[created_by],
        back_populates="procurements_created",
        lazy="selectin",
    )
    approved_by_user: Mapped[Optional["User"]] = relationship(
        "User",
        foreign_keys=[approved_by],
        back_populates="procurements_approved",
        lazy="selectin",
    )

    __table_args__ = (
        CheckConstraint("suggested_quantity > 0", name="ck_suggested_quantity_positive"),
        CheckConstraint("approved_quantity IS NULL OR approved_quantity > 0", name="ck_approved_quantity_positive"),
        Index("idx_procurement_hospital", "hospital_id"),
        Index("idx_procurement_medicine", "medicine_id"),
        Index("idx_procurement_status", "status"),
        Index("idx_procurement_dates", "expected_delivery_date"),
    )

    def __repr__(self) -> str:
        return f"<Procurement(id={self.id}, hospital_id={self.hospital_id}, medicine_id={self.medicine_id}, suggested={self.suggested_quantity}, status={self.status})>"

    @property
    def pending_quantity(self) -> int:
        return (self.approved_quantity or self.suggested_quantity) - 0  # No received tracking at this level


class Supplier(BaseModel):
    __tablename__ = "suppliers"

    name: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    contact_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    contact_email: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    contact_phone: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    address: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    lead_time_days: Mapped[int] = mapped_column(Integer, nullable=False, default=7)
    minimum_order_value: Mapped[Optional[Decimal]] = mapped_column(nullable=True)
    payment_terms: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, index=True)
    is_preferred: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    deleted_at: Mapped[Optional[datetime]] = mapped_column(nullable=True, index=True)

    # Relationships
    inventory_batches: Mapped[List["InventoryBatch"]] = relationship(
        "InventoryBatch",
        back_populates="supplier",
        lazy="selectin",
    )
    procurements: Mapped[List["Procurement"]] = relationship(
        "Procurement",
        back_populates="supplier",
        lazy="selectin",
    )

    __table_args__ = (
        Index("idx_suppliers_active", "is_active", postgresql_where=deleted_at.is_(None)),
    )

    def __repr__(self) -> str:
        return f"<Supplier(id={self.id}, name={self.name}, lead_time={self.lead_time_days}d)>"