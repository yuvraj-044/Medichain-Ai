import enum
from typing import Optional, TYPE_CHECKING
from sqlalchemy import (
    String, Text, ForeignKey, Enum as SQLEnum,
    CheckConstraint, UniqueConstraint, Index
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
import uuid

from app.models.base import BaseModel

if TYPE_CHECKING:
    from app.models.medicine import Medicine


class CompatibilityStatus(str, enum.Enum):
    COMPATIBLE = "COMPATIBLE"
    INCOMPATIBLE = "INCOMPATIBLE"
    CAUTION = "CAUTION"
    UNKNOWN = "UNKNOWN"


class StorageCondition(str, enum.Enum):
    ROOM_TEMPERATURE = "ROOM_TEMPERATURE"
    REFRIGERATED = "REFRIGERATED"
    FROZEN = "FROZEN"
    CONTROLLED_ROOM = "CONTROLLED_ROOM"
    LIGHT_PROTECTED = "LIGHT_PROTECTED"
    HUMIDITY_CONTROLLED = "HUMIDITY_CONTROLLED"


class MedicineCompatibility(BaseModel):
    __tablename__ = "medicine_compatibility"

    medicine_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("medicines.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    compatible_with_medicine_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("medicines.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    compatibility_status: Mapped[CompatibilityStatus] = mapped_column(
        SQLEnum(CompatibilityStatus),
        nullable=False,
        default=CompatibilityStatus.UNKNOWN,
        index=True,
    )
    storage_condition: Mapped[Optional[StorageCondition]] = mapped_column(
        SQLEnum(StorageCondition),
        nullable=True,
    )
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_bidirectional: Mapped[bool] = mapped_column(default=True, nullable=False)

    # Relationships
    medicine: Mapped["Medicine"] = relationship(
        "Medicine",
        foreign_keys=[medicine_id],
        back_populates="compatibility_as_source",
        lazy="selectin",
    )
    compatible_with_medicine: Mapped["Medicine"] = relationship(
        "Medicine",
        foreign_keys=[compatible_with_medicine_id],
        back_populates="compatibility_as_target",
        lazy="selectin",
    )

    __table_args__ = (
        CheckConstraint("medicine_id != compatible_with_medicine_id", name="chk_medicine_not_self"),
        UniqueConstraint("medicine_id", "compatible_with_medicine_id", name="uq_medicine_compatibility_pair"),
        Index("idx_compatibility_status", "compatibility_status"),
        Index("idx_compatibility_source", "medicine_id"),
        Index("idx_compatibility_target", "compatible_with_medicine_id"),
    )

    def __repr__(self) -> str:
        return f"<MedicineCompatibility(medicine={self.medicine_id}, compatible_with={self.compatible_with_medicine_id}, status={self.compatibility_status})>"