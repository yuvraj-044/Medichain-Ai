from typing import List, Optional, TYPE_CHECKING
from sqlalchemy import String, Boolean, Integer, Text, ForeignKey, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
import uuid

from app.models.base import BaseModel

if TYPE_CHECKING:
    from app.models.user import User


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

    # Relationships
    users: Mapped[List["User"]] = relationship("User", back_populates="hospital", lazy="selectin")

    def __repr__(self) -> str:
        return f"<Hospital(id={self.id}, name={self.name})>"