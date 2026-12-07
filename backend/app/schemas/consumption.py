from typing import Optional, List, Dict
from pydantic import BaseModel, Field
from datetime import datetime, date
from uuid import UUID
from decimal import Decimal


# =============================================================================
# Consumption Schemas
# =============================================================================

class ConsumptionBase(BaseModel):
    hospital_id: UUID
    medicine_id: UUID
    batch_id: Optional[UUID] = None
    quantity: int = Field(..., gt=0)
    consumption_date: date
    department: str = Field(..., min_length=1, max_length=100)
    patient_days: Optional[int] = Field(None, ge=0)
    notes: Optional[str] = None


class ConsumptionCreate(ConsumptionBase):
    pass


class ConsumptionUpdate(BaseModel):
    quantity: Optional[int] = Field(None, gt=0)
    consumption_date: Optional[date] = None
    department: Optional[str] = Field(None, min_length=1, max_length=100)
    patient_days: Optional[int] = Field(None, ge=0)
    notes: Optional[str] = None


class ConsumptionResponse(ConsumptionBase):
    id: UUID
    hospital_name: Optional[str] = None
    medicine_name: Optional[str] = None
    batch_number: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class ConsumptionListResponse(BaseModel):
    """Response for GET /consumption"""
    data: List[ConsumptionResponse]
    meta: "PaginationMeta"


# =============================================================================
# Consumption Summary Schemas (for forecasting)
# =============================================================================

class ConsumptionSummary(BaseModel):
    """Consumption summary for forecasting"""
    hospital_id: UUID
    medicine_id: UUID
    period_days: int
    total_consumed: int
    average_daily: float
    std_daily: float
    min_daily: int
    max_daily: int
    daily_series: List[int]
    department_breakdown: Dict[str, int]


class ConsumptionSummaryResponse(BaseModel):
    """Response for GET /consumption/summary"""
    data: ConsumptionSummary
    meta: "SuccessMeta"


# Forward reference updates
from app.schemas.common import PaginationMeta, SuccessMeta
ConsumptionListResponse.model_rebuild()
ConsumptionSummaryResponse.model_rebuild()