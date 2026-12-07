from typing import Optional, List
from pydantic import BaseModel, Field
from datetime import datetime
from uuid import UUID

from app.models.medicine import MedicineForm, MedicineRoute, ControlledSchedule


class MedicineBase(BaseModel):
    generic_name: str = Field(..., min_length=1, max_length=255)
    brand_name: Optional[str] = Field(None, max_length=255)
    strength: str = Field(..., min_length=1, max_length=100)
    form: MedicineForm = MedicineForm.TABLET
    route: MedicineRoute = MedicineRoute.ORAL
    atc_code: Optional[str] = Field(None, max_length=20)
    category: str = Field("GENERAL", max_length=100)
    storage_temp_min: Optional[float] = None
    storage_temp_max: Optional[float] = None
    cold_chain: bool = False
    controlled_schedule: ControlledSchedule = ControlledSchedule.NONE


class MedicineCreate(MedicineBase):
    pass


class MedicineUpdate(BaseModel):
    generic_name: Optional[str] = Field(None, min_length=1, max_length=255)
    brand_name: Optional[str] = Field(None, max_length=255)
    strength: Optional[str] = Field(None, min_length=1, max_length=100)
    form: Optional[MedicineForm] = None
    route: Optional[MedicineRoute] = None
    atc_code: Optional[str] = Field(None, max_length=20)
    category: Optional[str] = Field(None, max_length=100)
    storage_temp_min: Optional[float] = None
    storage_temp_max: Optional[float] = None
    cold_chain: Optional[bool] = None
    controlled_schedule: Optional[ControlledSchedule] = None
    is_active: Optional[bool] = None


class MedicineResponse(MedicineBase):
    id: UUID
    is_active: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class MedicineListResponse(BaseModel):
    id: UUID
    generic_name: str
    brand_name: Optional[str]
    strength: str
    form: MedicineForm
    route: MedicineRoute
    category: str
    is_active: bool

    class Config:
        from_attributes = True