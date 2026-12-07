from typing import Optional, List, Dict
from pydantic import BaseModel, Field, EmailStr
from datetime import datetime
from uuid import UUID


class HospitalBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    hospital_type: str = Field("GENERAL", max_length=50)
    address: str = Field(..., min_length=1)
    latitude: float
    longitude: float
    contact_phone: Optional[str] = Field(None, max_length=50)
    contact_email: Optional[EmailStr] = None
    bed_capacity: int = Field(0, ge=0)
    departments: List[str] = Field(default_factory=list)


class HospitalCreate(HospitalBase):
    pass


class HospitalUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    hospital_type: Optional[str] = Field(None, max_length=50)
    address: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    contact_phone: Optional[str] = Field(None, max_length=50)
    contact_email: Optional[EmailStr] = None
    bed_capacity: Optional[int] = Field(None, ge=0)
    departments: Optional[List[str]] = None
    is_active: Optional[bool] = None
    safety_stock: Optional[Dict[str, int]] = None
    procurement_lead_times: Optional[Dict[str, int]] = None


class HospitalResponse(HospitalBase):
    id: UUID
    is_active: bool
    safety_stock: Dict[str, int]
    procurement_lead_times: Dict[str, int]
    inventory_summary: Optional["InventorySummary"] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class InventorySummary(BaseModel):
    total_medicines: int
    total_batches: int
    stockout_risk_count: int
    expiry_risk_count: int


# Update forward references
HospitalResponse.model_rebuild()