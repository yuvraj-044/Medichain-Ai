import enum
from typing import Optional, TYPE_CHECKING
from datetime import datetime, date
from sqlalchemy import (
    String, Boolean, Integer, Text, ForeignKey, JSON, Enum as SQLEnum,
    CheckConstraint, Index, and_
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


class AlertType(str, enum.Enum):
    STOCKOUT_RISK = "STOCKOUT_RISK"
    LOW_STOCK = "LOW_STOCK"
    EXPIRY_WARNING = "EXPIRY_WARNING"
    EXPIRY_CRITICAL = "EXPIRY_CRITICAL"
    SURPLUS_INVENTORY = "SURPLUS_INVENTORY"
    TRANSFER_PROPOSED = "TRANSFER_PROPOSED"
    TRANSFER_APPROVED = "TRANSFER_APPROVED"
    TRANSFER_DISPATCHED = "TRANSFER_DISPATCHED"
    TRANSFER_DELAYED = "TRANSFER_DELAYED"
    TRANSFER_RECEIVED = "TRANSFER_RECEIVED"
    PROCUREMENT_NEEDED = "PROCUREMENT_NEEDED"
    PROCUREMENT_APPROVED = "PROCUREMENT_APPROVED"
    PROCUREMENT_ORDERED = "PROCUREMENT_ORDERED"
    PROCUREMENT_DELAYED = "PROCUREMENT_DELAYED"
    PROCUREMENT_RECEIVED = "PROCUREMENT_RECEIVED"
    DEMAND_ANOMALY = "DEMAND_ANOMALY"
    SIMULATION_COMPLETED = "SIMULATION_COMPLETED"
    SIMULATION_FAILED = "SIMULATION_FAILED"


class AlertSeverity(str, enum.Enum):
    INFO = "INFO"
    WARNING = "WARNING"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class AlertStatus(str, enum.Enum):
    ACTIVE = "ACTIVE"
    ACKNOWLEDGED = "ACKNOWLEDGED"
    RESOLVED = "RESOLVED"
    DISMISSED = "DISMISSED"


class Alert(BaseModel):
    __tablename__ = "alerts"

    hospital_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("hospitals.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    medicine_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("medicines.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    batch_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("inventory_batches.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    alert_type: Mapped[AlertType] = mapped_column(
        SQLEnum(AlertType),
        nullable=False,
        index=True,
    )
    severity: Mapped[AlertSeverity] = mapped_column(
        SQLEnum(AlertSeverity),
        nullable=False,
        index=True,
    )
    status: Mapped[AlertStatus] = mapped_column(
        SQLEnum(AlertStatus),
        nullable=False,
        default=AlertStatus.ACTIVE,
        index=True,
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    alert_metadata: Mapped[Optional[dict]] = mapped_column("metadata", JSON, nullable=True)
    acknowledged_by: Mapped[Optional[uuid.UUID]] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    acknowledged_at: Mapped[Optional[datetime]] = mapped_column(nullable=True)
    resolved_by: Mapped[Optional[uuid.UUID]] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    resolved_at: Mapped[Optional[datetime]] = mapped_column(nullable=True)
    dismissed_by: Mapped[Optional[uuid.UUID]] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    dismissed_at: Mapped[Optional[datetime]] = mapped_column(nullable=True)
    deleted_at: Mapped[Optional[datetime]] = mapped_column(nullable=True, index=True)

    # Relationships
    hospital: Mapped["Hospital"] = relationship("Hospital", back_populates="alerts", lazy="selectin")
    medicine: Mapped[Optional["Medicine"]] = relationship("Medicine", back_populates="alerts", lazy="selectin")
    batch: Mapped[Optional["InventoryBatch"]] = relationship("InventoryBatch", back_populates="alerts", lazy="selectin")
    acknowledged_by_user: Mapped[Optional["User"]] = relationship(
        "User",
        foreign_keys=[acknowledged_by],
        back_populates="alerts_acknowledged",
        lazy="selectin",
    )
    resolved_by_user: Mapped[Optional["User"]] = relationship(
        "User",
        foreign_keys=[resolved_by],
        back_populates="alerts_resolved",
        lazy="selectin",
    )
    dismissed_by_user: Mapped[Optional["User"]] = relationship(
        "User",
        foreign_keys=[dismissed_by],
        back_populates="alerts_dismissed",
        lazy="selectin",
    )

    __table_args__ = (
        Index("idx_alerts_hospital_status", "hospital_id", "status"),
        Index("idx_alerts_type_severity", "alert_type", "severity"),
        Index("idx_alerts_hospital_type", "hospital_id", "alert_type"),
        Index("idx_alerts_active", "status", postgresql_where=and_(status == "ACTIVE", deleted_at.is_(None))),
        Index("idx_alerts_created", "created_at"),
    )

    def __repr__(self) -> str:
        return f"<Alert(id={self.id}, hospital={self.hospital_id}, type={self.alert_type}, severity={self.severity}, status={self.status})>"

    @property
    def is_active(self) -> bool:
        return self.status == AlertStatus.ACTIVE and self.deleted_at is None