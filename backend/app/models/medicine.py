from typing import List, Optional, TYPE_CHECKING
from datetime import datetime
from sqlalchemy import String, Boolean, Float, Text, ForeignKey, Enum as SQLEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
import uuid
import enum

from app.models.base import BaseModel


class MedicineForm(str, enum.Enum):
    TABLET = "TABLET"
    CAPSULE = "CAPSULE"
    INJECTION = "INJECTION"
    SYRUP = "SYRUP"
    CREAM = "CREAM"
    OINTMENT = "OINTMENT"
    DROPS = "DROPS"
    INHALER = "INHALER"
    PATCH = "PATCH"
    SUPPOSITORY = "SUPPOSITORY"


class MedicineRoute(str, enum.Enum):
    ORAL = "ORAL"
    INTRAVENOUS = "INTRAVENOUS"
    INTRAMUSCULAR = "INTRAMUSCULAR"
    SUBCUTANEOUS = "SUBCUTANEOUS"
    TOPICAL = "TOPICAL"
    INHALATION = "INHALATION"
    RECTAL = "RECTAL"
    OPHTHALMIC = "OPHTHALMIC"
    OTIC = "OTIC"
    NASAL = "NASAL"


class ControlledSchedule(str, enum.Enum):
    NONE = "NONE"
    SCHEDULE_I = "SCHEDULE_I"
    SCHEDULE_II = "SCHEDULE_II"
    SCHEDULE_III = "SCHEDULE_III"
    SCHEDULE_IV = "SCHEDULE_IV"
    SCHEDULE_V = "SCHEDULE_V"


class Medicine(BaseModel):
    __tablename__ = "medicines"

    generic_name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    brand_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    strength: Mapped[str] = mapped_column(String(100), nullable=False)
    form: Mapped[MedicineForm] = mapped_column(
        SQLEnum(MedicineForm),
        nullable=False,
        default=MedicineForm.TABLET,
    )
    route: Mapped[MedicineRoute] = mapped_column(
        SQLEnum(MedicineRoute),
        nullable=False,
        default=MedicineRoute.ORAL,
    )
    atc_code: Mapped[Optional[str]] = mapped_column(String(20), nullable=True, index=True)
    category: Mapped[str] = mapped_column(String(100), nullable=False, default="GENERAL", index=True)
    storage_temp_min: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    storage_temp_max: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    cold_chain: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    controlled_schedule: Mapped[ControlledSchedule] = mapped_column(
        SQLEnum(ControlledSchedule),
        default=ControlledSchedule.NONE,
        nullable=False,
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, index=True)
    deleted_at: Mapped[Optional[datetime]] = mapped_column(nullable=True, index=True)

    # Relationships
    inventory_batches: Mapped[List["InventoryBatch"]] = relationship("InventoryBatch", back_populates="medicine", lazy="selectin")
    consumptions: Mapped[List["Consumption"]] = relationship("Consumption", back_populates="medicine", lazy="selectin")
    stock_movements: Mapped[List["StockMovement"]] = relationship("StockMovement", back_populates="medicine", lazy="selectin")
    reservations: Mapped[List["Reservation"]] = relationship("Reservation", back_populates="medicine", lazy="selectin")
    transfer_items: Mapped[List["TransferItem"]] = relationship("TransferItem", back_populates="medicine", lazy="selectin")
    procurements: Mapped[List["Procurement"]] = relationship("Procurement", back_populates="medicine", lazy="selectin")
    alerts: Mapped[List["Alert"]] = relationship("Alert", back_populates="medicine", lazy="selectin")
    compatibility_as_source: Mapped[List["MedicineCompatibility"]] = relationship(
        "MedicineCompatibility",
        foreign_keys="MedicineCompatibility.medicine_id",
        back_populates="medicine",
        lazy="selectin",
    )
    compatibility_as_target: Mapped[List["MedicineCompatibility"]] = relationship(
        "MedicineCompatibility",
        foreign_keys="MedicineCompatibility.compatible_with_medicine_id",
        back_populates="compatible_with_medicine",
        lazy="selectin",
    )

    def __repr__(self) -> str:
        return f"<Medicine(id={self.id}, generic_name={self.generic_name}, strength={self.strength})>"