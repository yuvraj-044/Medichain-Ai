from typing import List, Optional, TYPE_CHECKING
from datetime import datetime
from sqlalchemy import String, Boolean, Integer, Text, ForeignKey, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
import uuid

from app.models.base import BaseModel

if TYPE_CHECKING:
    from app.models.user import User
    from app.models.inventory import InventoryBatch, Consumption, StockMovement, Reservation
    from app.models.transfer import Transfer, TransferItem
    from app.models.procurement import Procurement
    from app.models.alert import Alert
    from app.models.simulation import SimInventory


class Hospital(BaseModel):
    __tablename__ = "hospitals"

    name: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    hospital_type: Mapped[str] = mapped_column(String(50), nullable=False, default="GENERAL")
    address: Mapped[str] = mapped_column(Text, nullable=False)
    latitude: Mapped[float] = mapped_column(nullable=False)
    longitude: Mapped[float] = mapped_column(nullable=False)
    contact_phone: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    contact_email: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    bed_capacity: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    departments: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, index=True)
    safety_stock: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    procurement_lead_times: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    deleted_at: Mapped[Optional[datetime]] = mapped_column(nullable=True, index=True)

    # Relationships (non-eager collections prevent cascading graph loads)
    users: Mapped[List["User"]] = relationship("User", back_populates="hospital", lazy="select")
    inventory_batches: Mapped[List["InventoryBatch"]] = relationship("InventoryBatch", back_populates="hospital", lazy="select")
    consumptions: Mapped[List["Consumption"]] = relationship("Consumption", back_populates="hospital", lazy="select")
    stock_movements: Mapped[List["StockMovement"]] = relationship("StockMovement", back_populates="hospital", lazy="select")
    reservations: Mapped[List["Reservation"]] = relationship("Reservation", back_populates="hospital", lazy="select")
    transfers_from: Mapped[List["Transfer"]] = relationship("Transfer", foreign_keys="Transfer.from_hospital_id", back_populates="from_hospital", lazy="select")
    transfers_to: Mapped[List["Transfer"]] = relationship("Transfer", foreign_keys="Transfer.to_hospital_id", back_populates="to_hospital", lazy="select")
    procurements: Mapped[List["Procurement"]] = relationship("Procurement", back_populates="hospital", lazy="select")
    alerts: Mapped[List["Alert"]] = relationship("Alert", back_populates="hospital", lazy="select")
    sim_inventory: Mapped[List["SimInventory"]] = relationship("SimInventory", back_populates="hospital", lazy="select")

    def __repr__(self) -> str:
        return f"<Hospital(id={self.id}, name={self.name})>"