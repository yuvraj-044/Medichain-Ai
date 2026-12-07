import enum
from typing import List, Optional, TYPE_CHECKING
from datetime import datetime, date
from decimal import Decimal
from sqlalchemy import (
    String, Boolean, Integer, Text, ForeignKey, JSON, Enum as SQLEnum,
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
    from app.models.inventory import InventoryBatch


class SimulationStatus(str, enum.Enum):
    CREATED = "CREATED"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


class ScenarioType(str, enum.Enum):
    DEMAND_SURGE = "DEMAND_SURGE"
    SUPPLY_DISRUPTION = "SUPPLY_DISRUPTION"
    FACILITY_OUTAGE = "FACILITY_OUTAGE"
    COMBINED = "COMBINED"


class Simulation(BaseModel):
    __tablename__ = "simulations"

    name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    scenario_type: Mapped[ScenarioType] = mapped_column(
        SQLEnum(ScenarioType),
        nullable=False,
        index=True,
    )
    config: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    status: Mapped[SimulationStatus] = mapped_column(
        SQLEnum(SimulationStatus),
        nullable=False,
        default=SimulationStatus.CREATED,
        index=True,
    )
    started_at: Mapped[Optional[datetime]] = mapped_column(nullable=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(nullable=True)
    duration_seconds: Mapped[Optional[float]] = mapped_column(nullable=True)
    created_by: Mapped[Optional[uuid.UUID]] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    results: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    deleted_at: Mapped[Optional[datetime]] = mapped_column(nullable=True, index=True)

    # Relationships
    created_by_user: Mapped[Optional["User"]] = relationship(
        "User",
        back_populates="simulations_created",
        lazy="selectin",
    )
    sim_inventory: Mapped[List["SimInventory"]] = relationship(
        "SimInventory",
        back_populates="simulation",
        lazy="selectin",
        cascade="all, delete-orphan",
    )

    __table_args__ = (
        Index("idx_simulations_status", "status"),
        Index("idx_simulations_type", "scenario_type"),
        Index("idx_simulations_created", "created_at"),
    )

    def __repr__(self) -> str:
        return f"<Simulation(id={self.id}, name={self.name}, type={self.scenario_type}, status={self.status})>"


class SimInventory(BaseModel):
    __tablename__ = "sim_inventory"

    simulation_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("simulations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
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
    quantity_on_hand: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    quantity_reserved: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    expiry_date: Mapped[date] = mapped_column(nullable=False, index=True)

    # Relationships
    simulation: Mapped["Simulation"] = relationship("Simulation", back_populates="sim_inventory", lazy="selectin")
    hospital: Mapped["Hospital"] = relationship("Hospital", lazy="selectin")
    medicine: Mapped["Medicine"] = relationship("Medicine", lazy="selectin")
    batch: Mapped[Optional["InventoryBatch"]] = relationship("InventoryBatch", back_populates="sim_inventory", lazy="selectin")

    __table_args__ = (
        CheckConstraint("quantity_on_hand >= 0", name="ck_sim_qty_on_hand_nonneg"),
        CheckConstraint("quantity_reserved >= 0", name="ck_sim_qty_reserved_nonneg"),
        CheckConstraint("quantity_reserved <= quantity_on_hand", name="ck_sim_reserved_not_exceed_on_hand"),
        Index("idx_sim_inventory_sim_hospital", "simulation_id", "hospital_id"),
        Index("idx_sim_inventory_sim_medicine", "simulation_id", "medicine_id"),
    )

    def __repr__(self) -> str:
        return f"<SimInventory(sim={self.simulation_id}, hospital={self.hospital_id}, med={self.medicine_id}, qty={self.quantity_on_hand})>"

    @property
    def available_quantity(self) -> int:
        return self.quantity_on_hand - self.quantity_reserved