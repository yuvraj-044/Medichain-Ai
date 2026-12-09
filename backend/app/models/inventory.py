import enum
from typing import List, Optional, TYPE_CHECKING
from datetime import datetime, date
from decimal import Decimal
from sqlalchemy import (
    String, Boolean, Integer, Text, ForeignKey, JSON, Date, Enum as SQLEnum,
    CheckConstraint, UniqueConstraint, Index, func
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
import uuid

from app.models.base import BaseModel

if TYPE_CHECKING:
    from app.models.hospital import Hospital
    from app.models.medicine import Medicine
    from app.models.user import User
    from app.models.transfer import Transfer, TransferItem
    from app.models.procurement import Procurement
    from app.models.simulation import SimInventory
    from app.models.alert import Alert


class MovementType(str, enum.Enum):
    RECEIPT = "RECEIPT"
    ISSUE = "ISSUE"
    CONSUMPTION = "CONSUMPTION"
    TRANSFER_OUT = "TRANSFER_OUT"
    TRANSFER_IN = "TRANSFER_IN"
    ADJUSTMENT_IN = "ADJUSTMENT_IN"
    ADJUSTMENT_OUT = "ADJUSTMENT_OUT"
    DISPOSAL = "DISPOSAL"
    EXPIRY = "EXPIRY"
    RETURN = "RETURN"
    RESERVATION = "RESERVATION"
    RESERVATION_RELEASE = "RESERVATION_RELEASE"
    RELEASE = "RELEASE"


class ReferenceType(str, enum.Enum):
    TRANSFER = "TRANSFER"
    PROCUREMENT = "PROCUREMENT"
    CONSUMPTION = "CONSUMPTION"
    MANUAL = "MANUAL"
    SIMULATION = "SIMULATION"
    INITIAL = "INITIAL"


class InventoryBatch(BaseModel):
    __tablename__ = "inventory_batches"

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
    batch_number: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    expiry_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    manufacture_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    quantity_on_hand: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    quantity_reserved: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    unit_cost: Mapped[Optional[Decimal]] = mapped_column(nullable=True)
    storage_location: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    supplier_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("suppliers.id", ondelete="SET NULL"),
        nullable=True,
    )
    received_date: Mapped[date] = mapped_column(Date, nullable=False, default=date.today)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    deleted_at: Mapped[Optional[datetime]] = mapped_column(nullable=True, index=True)

    # Relationships
    hospital: Mapped["Hospital"] = relationship("Hospital", back_populates="inventory_batches", lazy="selectin")
    medicine: Mapped["Medicine"] = relationship("Medicine", back_populates="inventory_batches", lazy="selectin")
    supplier: Mapped[Optional["Supplier"]] = relationship("Supplier", back_populates="inventory_batches", lazy="selectin")
    consumptions: Mapped[List["Consumption"]] = relationship("Consumption", back_populates="batch", lazy="select")
    stock_movements: Mapped[List["StockMovement"]] = relationship("StockMovement", back_populates="batch", lazy="select")
    reservations: Mapped[List["Reservation"]] = relationship("Reservation", back_populates="batch", lazy="select")
    transfer_items: Mapped[List["TransferItem"]] = relationship("TransferItem", back_populates="batch", lazy="select")
    sim_inventory: Mapped[List["SimInventory"]] = relationship("SimInventory", back_populates="batch", lazy="select")
    alerts: Mapped[List["Alert"]] = relationship("Alert", back_populates="batch", lazy="select")

    __table_args__ = (
        CheckConstraint("quantity_on_hand >= 0", name="ck_quantity_on_hand_nonneg"),
        CheckConstraint("quantity_reserved >= 0", name="ck_quantity_reserved_nonneg"),
        CheckConstraint("quantity_reserved <= quantity_on_hand", name="ck_reserved_not_exceed_on_hand"),
        UniqueConstraint("hospital_id", "medicine_id", "batch_number", name="uq_batch_per_hospital_medicine"),
        Index("idx_inventory_active", "hospital_id", "medicine_id", postgresql_where=is_active.is_(True) & deleted_at.is_(None)),
    )

    def __repr__(self) -> str:
        return f"<InventoryBatch(id={self.id}, batch_number={self.batch_number}, on_hand={self.quantity_on_hand}, reserved={self.quantity_reserved})>"

    @property
    def available_quantity(self) -> int:
        return self.quantity_on_hand - self.quantity_reserved

    @property
    def is_expired(self) -> bool:
        return self.expiry_date < date.today()

    @property
    def days_until_expiry(self) -> int:
        return (self.expiry_date - date.today()).days


class Consumption(BaseModel):
    __tablename__ = "consumption"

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
    batch_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("inventory_batches.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    consumption_date: Mapped[date] = mapped_column(Date, nullable=False, default=date.today, index=True)
    department: Mapped[Optional[str]] = mapped_column(String(100), nullable=True, index=True)
    patient_days: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    deleted_at: Mapped[Optional[datetime]] = mapped_column(nullable=True, index=True)

    # Relationships
    hospital: Mapped["Hospital"] = relationship("Hospital", back_populates="consumptions", lazy="selectin")
    medicine: Mapped["Medicine"] = relationship("Medicine", back_populates="consumptions", lazy="selectin")
    batch: Mapped[Optional["InventoryBatch"]] = relationship("InventoryBatch", back_populates="consumptions", lazy="selectin")

    __table_args__ = (
        CheckConstraint("quantity > 0", name="ck_consumption_quantity_positive"),
        Index("idx_consumption_hospital_date", "hospital_id", "consumption_date"),
        Index("idx_consumption_medicine_date", "medicine_id", "consumption_date"),
        Index("idx_consumption_hospital_medicine_date", "hospital_id", "medicine_id", "consumption_date"),
    )

    def __repr__(self) -> str:
        return f"<Consumption(id={self.id}, hospital_id={self.hospital_id}, medicine_id={self.medicine_id}, qty={self.quantity}, date={self.consumption_date})>"


class StockMovement(BaseModel):
    __tablename__ = "stock_movements"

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
    batch_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("inventory_batches.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    quantity_before: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    quantity_after: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    movement_type: Mapped[MovementType] = mapped_column(
        SQLEnum(MovementType),
        nullable=False,
        index=True,
    )
    reference_type: Mapped[Optional[ReferenceType]] = mapped_column(
        SQLEnum(ReferenceType),
        nullable=True,
    )
    reference_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        PG_UUID(as_uuid=True),
        nullable=True,
        index=True,
    )
    performed_by: Mapped[Optional[uuid.UUID]] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    reason: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Relationships
    hospital: Mapped["Hospital"] = relationship("Hospital", back_populates="stock_movements", lazy="selectin")
    medicine: Mapped["Medicine"] = relationship("Medicine", back_populates="stock_movements", lazy="selectin")
    batch: Mapped[Optional["InventoryBatch"]] = relationship("InventoryBatch", back_populates="stock_movements", lazy="selectin")
    performed_by_user: Mapped[Optional["User"]] = relationship("User", back_populates="stock_movements", lazy="selectin")

    __table_args__ = (
        Index("idx_movements_hospital_date", "hospital_id", "created_at"),
        Index("idx_movements_medicine_date", "medicine_id", "created_at"),
        Index("idx_movements_batch", "batch_id"),
        Index("idx_movements_reference", "reference_type", "reference_id"),
        Index("idx_movements_type", "movement_type"),
    )

    def __repr__(self) -> str:
        return f"<StockMovement(id={self.id}, hospital_id={self.hospital_id}, medicine_id={self.medicine_id}, type={self.movement_type}, qty={self.quantity})>"


class Reservation(BaseModel):
    __tablename__ = "reservations"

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
    batch_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("inventory_batches.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    reason: Mapped[str] = mapped_column(String(255), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(nullable=False, index=True)
    released_at: Mapped[Optional[datetime]] = mapped_column(nullable=True)
    created_by: Mapped[Optional[uuid.UUID]] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    # Relationships
    hospital: Mapped["Hospital"] = relationship("Hospital", back_populates="reservations", lazy="selectin")
    medicine: Mapped["Medicine"] = relationship("Medicine", back_populates="reservations", lazy="selectin")
    batch: Mapped[Optional["InventoryBatch"]] = relationship("InventoryBatch", back_populates="reservations", lazy="selectin")
    created_by_user: Mapped[Optional["User"]] = relationship("User", back_populates="reservations", lazy="selectin")

    __table_args__ = (
        CheckConstraint("quantity > 0", name="ck_reservation_quantity_positive"),
        Index("idx_reservations_hospital_medicine", "hospital_id", "medicine_id"),
        Index("idx_reservations_batch", "batch_id"),
        Index("idx_reservations_expires", "expires_at", postgresql_where=released_at.is_(None)),
    )

    def __repr__(self) -> str:
        return f"<Reservation(id={self.id}, hospital_id={self.hospital_id}, medicine_id={self.medicine_id}, qty={self.quantity}, expires={self.expires_at})>"

    @property
    def is_active(self) -> bool:
        return self.released_at is None and self.expires_at > datetime.utcnow()

    @property
    def is_expired(self) -> bool:
        return self.expires_at <= datetime.utcnow()