import enum
from typing import List, Optional, TYPE_CHECKING
from datetime import datetime
from decimal import Decimal
from sqlalchemy import (
    String, Boolean, Integer, Text, ForeignKey, Enum as SQLEnum,
    CheckConstraint, UniqueConstraint, Index
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
import uuid

from app.models.base import BaseModel

if TYPE_CHECKING:
    from app.models.hospital import Hospital
    from app.models.medicine import Medicine
    from app.models.user import User
    from app.models.inventory import InventoryBatch


class TransferStatus(str, enum.Enum):
    DRAFT = "DRAFT"
    PENDING_APPROVAL = "PENDING_APPROVAL"
    APPROVED = "APPROVED"
    DISPATCHED = "DISPATCHED"
    IN_TRANSIT = "IN_TRANSIT"
    DELIVERED = "DELIVERED"
    RECEIVED = "RECEIVED"
    PARTIALLY_RECEIVED = "PARTIALLY_RECEIVED"
    REJECTED = "REJECTED"
    CANCELLED = "CANCELLED"
    EXPIRED = "EXPIRED"


class TransferPriority(str, enum.Enum):
    LOW = "LOW"
    NORMAL = "NORMAL"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"
    EMERGENCY = "EMERGENCY"


class Transfer(BaseModel):
    __tablename__ = "transfers"

    proposal_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        PG_UUID(as_uuid=True),
        nullable=True,
        index=True,
    )
    from_hospital_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("hospitals.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    to_hospital_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("hospitals.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    status: Mapped[TransferStatus] = mapped_column(
        SQLEnum(TransferStatus),
        nullable=False,
        default=TransferStatus.DRAFT,
        index=True,
    )
    priority: Mapped[TransferPriority] = mapped_column(
        SQLEnum(TransferPriority),
        nullable=False,
        default=TransferPriority.NORMAL,
    )
    requested_by: Mapped[Optional[uuid.UUID]] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    approved_by: Mapped[Optional[uuid.UUID]] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    dispatched_by: Mapped[Optional[uuid.UUID]] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    received_by: Mapped[Optional[uuid.UUID]] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    requested_at: Mapped[datetime] = mapped_column(nullable=False, default=datetime.utcnow, index=True)
    approved_at: Mapped[Optional[datetime]] = mapped_column(nullable=True)
    dispatched_at: Mapped[Optional[datetime]] = mapped_column(nullable=True)
    received_at: Mapped[Optional[datetime]] = mapped_column(nullable=True)
    transport_time_hours: Mapped[Optional[Decimal]] = mapped_column(nullable=True)
    estimated_arrival: Mapped[Optional[datetime]] = mapped_column(nullable=True)
    actual_arrival: Mapped[Optional[datetime]] = mapped_column(nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    rejection_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    deleted_at: Mapped[Optional[datetime]] = mapped_column(nullable=True, index=True)

    # Relationships
    from_hospital: Mapped["Hospital"] = relationship(
        "Hospital",
        foreign_keys=[from_hospital_id],
        back_populates="transfers_from",
        lazy="selectin",
    )
    to_hospital: Mapped["Hospital"] = relationship(
        "Hospital",
        foreign_keys=[to_hospital_id],
        back_populates="transfers_to",
        lazy="selectin",
    )
    requested_by_user: Mapped[Optional["User"]] = relationship(
        "User",
        foreign_keys=[requested_by],
        back_populates="transfers_requested",
        lazy="selectin",
    )
    approved_by_user: Mapped[Optional["User"]] = relationship(
        "User",
        foreign_keys=[approved_by],
        back_populates="transfers_approved",
        lazy="selectin",
    )
    dispatched_by_user: Mapped[Optional["User"]] = relationship(
        "User",
        foreign_keys=[dispatched_by],
        back_populates="transfers_dispatched",
        lazy="selectin",
    )
    received_by_user: Mapped[Optional["User"]] = relationship(
        "User",
        foreign_keys=[received_by],
        back_populates="transfers_received",
        lazy="selectin",
    )
    items: Mapped[List["TransferItem"]] = relationship(
        "TransferItem",
        back_populates="transfer",
        lazy="selectin",
        cascade="all, delete-orphan",
    )

    __table_args__ = (
        CheckConstraint("from_hospital_id != to_hospital_id", name="chk_different_hospitals"),
        Index("idx_transfers_from_hospital", "from_hospital_id"),
        Index("idx_transfers_to_hospital", "to_hospital_id"),
        Index("idx_transfers_status", "status"),
        Index("idx_transfers_proposal", "proposal_id"),
        Index("idx_transfers_dates", "requested_at"),
    )

    def __repr__(self) -> str:
        return f"<Transfer(id={self.id}, from={self.from_hospital_id}, to={self.to_hospital_id}, status={self.status})>"


class TransferItem(BaseModel):
    __tablename__ = "transfer_items"

    transfer_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("transfers.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    medicine_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("medicines.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    batch_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("inventory_batches.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    proposed_quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    dispatched_quantity: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    received_quantity: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Relationships
    transfer: Mapped["Transfer"] = relationship("Transfer", back_populates="items", lazy="selectin")
    medicine: Mapped["Medicine"] = relationship("Medicine", back_populates="transfer_items", lazy="selectin")
    batch: Mapped[Optional["InventoryBatch"]] = relationship("InventoryBatch", back_populates="transfer_items", lazy="selectin")

    __table_args__ = (
        CheckConstraint("proposed_quantity > 0", name="ck_proposed_quantity_positive"),
        CheckConstraint("dispatched_quantity >= 0", name="ck_dispatched_quantity_nonneg"),
        CheckConstraint("received_quantity >= 0", name="ck_received_quantity_nonneg"),
        CheckConstraint("dispatched_quantity <= proposed_quantity", name="chk_dispatched_not_exceed_proposed"),
        CheckConstraint("received_quantity <= dispatched_quantity", name="chk_received_not_exceed_dispatched"),
        Index("idx_transfer_items_transfer", "transfer_id"),
        Index("idx_transfer_items_medicine", "medicine_id"),
        Index("idx_transfer_items_batch", "batch_id"),
    )

    def __repr__(self) -> str:
        return f"<TransferItem(id={self.id}, transfer_id={self.transfer_id}, medicine_id={self.medicine_id}, proposed={self.proposed_quantity}, dispatched={self.dispatched_quantity}, received={self.received_quantity})>"

    @property
    def pending_quantity(self) -> int:
        return self.proposed_quantity - self.dispatched_quantity

    @property
    def in_transit_quantity(self) -> int:
        return self.dispatched_quantity - self.received_quantity

    @property
    def is_fully_received(self) -> bool:
        return self.received_quantity >= self.proposed_quantity

    @property
    def is_partially_received(self) -> bool:
        return self.received_quantity > 0 and not self.is_fully_received