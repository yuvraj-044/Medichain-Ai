"""
Transfer Schemas

Pydantic schemas for redistribution/transfer API endpoints.
"""

from typing import Optional, List, Dict, Any
from datetime import datetime, date
from uuid import UUID
from decimal import Decimal
from pydantic import BaseModel, Field, field_validator

from app.models.transfer import TransferStatus, TransferPriority


# =========================================================================
# Transfer Item Schemas
# =========================================================================

class TransferItemBase(BaseModel):
    medicine_id: UUID
    batch_id: Optional[UUID] = None
    proposed_quantity: int = Field(gt=0)


class TransferItemCreate(TransferItemBase):
    pass


class TransferItemUpdate(BaseModel):
    dispatched_quantity: Optional[int] = Field(default=None, ge=0)
    received_quantity: Optional[int] = Field(default=None, ge=0)


class TransferItemResponse(BaseModel):
    id: UUID
    transfer_id: UUID
    medicine_id: UUID
    medicine_name: Optional[str] = None
    batch_id: Optional[UUID] = None
    batch_number: Optional[str] = None
    proposed_quantity: int
    dispatched_quantity: int
    received_quantity: int
    pending_quantity: int
    in_transit_quantity: int
    is_fully_received: bool
    is_partially_received: bool

    class Config:
        from_attributes = True


class TransferItemDetail(BaseModel):
    """Detailed transfer item for responses"""
    id: UUID
    medicine_id: UUID
    medicine_name: str
    batch_id: Optional[UUID] = None
    batch_number: Optional[str] = None
    batch_expiry_date: Optional[date] = None
    proposed_quantity: int
    dispatched_quantity: int
    received_quantity: int

    class Config:
        from_attributes = True


# =========================================================================
# Transfer Schemas
# =========================================================================

class TransferCreate(BaseModel):
    from_hospital_id: UUID
    to_hospital_id: UUID
    items: List[TransferItemCreate]
    priority: TransferPriority = TransferPriority.NORMAL
    notes: Optional[str] = None

    @field_validator('items')
    @classmethod
    def validate_items(cls, v):
        if not v:
            raise ValueError("At least one item is required")
        return v

    @field_validator('to_hospital_id')
    @classmethod
    def validate_different_hospitals(cls, v, info):
        if 'from_hospital_id' in info.data and v == info.data['from_hospital_id']:
            raise ValueError("Donor and recipient hospitals must be different")
        return v


class TransferUpdate(BaseModel):
    priority: Optional[TransferPriority] = None
    notes: Optional[str] = None


class TransferApproveRequest(BaseModel):
    """Empty body for approval - user ID comes from auth"""


class TransferRejectRequest(BaseModel):
    rejection_reason: str = Field(min_length=10, max_length=500)


class TransferDispatchRequest(BaseModel):
    dispatched_items: List[Dict[str, Any]] = []  # [{"item_id": UUID, "batch_id": UUID, "dispatched_quantity": int}]
    transport_hours: Optional[float] = Field(default=None, gt=0)
    notes: Optional[str] = None


class TransferReceiveRequest(BaseModel):
    received_items: List[Dict[str, Any]] = []  # [{"item_id": UUID, "batch_id": UUID, "received_quantity": int, "condition": "GOOD"}]
    notes: Optional[str] = None


class TransferCancelRequest(BaseModel):
    reason: str = Field(min_length=10, max_length=500)


class TransferValidationResponse(BaseModel):
    is_valid: bool
    errors: List[str]
    warnings: List[str]
    donor_remaining_stock: int = 0
    donor_protected_requirement: int = 0
    recipient_days_of_supply_after: Optional[int] = None


class TransferCreateResponse(BaseModel):
    id: UUID
    status: TransferStatus
    validation: TransferValidationResponse
    message: str


class TransferResponse(BaseModel):
    id: UUID
    proposal_id: Optional[UUID] = None
    from_hospital_id: UUID
    from_hospital_name: str
    to_hospital_id: UUID
    to_hospital_name: str
    status: TransferStatus
    priority: TransferPriority
    items: List[TransferItemDetail]
    total_quantity: int
    total_dispatched: int
    total_received: int
    transport_hours: Optional[float] = None
    estimated_cost: Optional[float] = None
    requested_by: Optional[UUID] = None
    requested_by_name: Optional[str] = None
    approved_by: Optional[UUID] = None
    approved_by_name: Optional[str] = None
    dispatched_by: Optional[UUID] = None
    received_by: Optional[UUID] = None
    requested_at: datetime
    approved_at: Optional[datetime] = None
    dispatched_at: Optional[datetime] = None
    received_at: Optional[datetime] = None
    transport_time_hours: Optional[Decimal] = None
    estimated_arrival: Optional[datetime] = None
    actual_arrival: Optional[datetime] = None
    notes: Optional[str] = None
    rejection_reason: Optional[str] = None
    validation_result: Optional[TransferValidationResponse] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class TransferListItem(BaseModel):
    """Simplified transfer for list view"""
    id: UUID
    proposal_id: Optional[UUID] = None
    from_hospital_id: UUID
    from_hospital_name: str
    to_hospital_id: UUID
    to_hospital_name: str
    status: TransferStatus
    priority: TransferPriority
    items: List[TransferItemDetail]
    total_quantity: int
    transport_hours: Optional[float] = None
    estimated_cost: Optional[float] = None
    requested_by: Optional[UUID] = None
    requested_at: datetime
    approved_by: Optional[UUID] = None
    approved_at: Optional[datetime] = None

    class Config:
        from_attributes = True


# =========================================================================
# Redistribution Recommendations Schemas
# =========================================================================

class DonorInfo(BaseModel):
    hospital_id: UUID
    hospital_name: str
    available_stock: int
    transferable_stock: int
    daily_demand: float


class RecipientInfo(BaseModel):
    hospital_id: UUID
    hospital_name: str
    current_stock: int
    required_qty: int
    risk_score: int
    risk_level: str
    daily_demand: float


class BatchRecommendation(BaseModel):
    batch_id: UUID
    batch_number: str
    quantity: int
    expiry_date: date


class TransferRecommendation(BaseModel):
    medicine_id: UUID
    medicine_name: str
    donor: DonorInfo
    recipient: RecipientInfo
    proposed_transfer_qty: int
    batches: List[BatchRecommendation]
    transport_hours: float
    estimated_cost: float
    validation: TransferValidationResponse
    rationale: str
    priority: str


class NetworkRecommendationsResponse(BaseModel):
    recommendations: List[TransferRecommendation]
    total: int


# =========================================================================
# Transfer Validation Request
# =========================================================================

class TransferValidateRequest(BaseModel):
    from_hospital_id: UUID
    to_hospital_id: UUID
    items: List[TransferItemCreate]

    @field_validator('to_hospital_id')
    @classmethod
    def validate_different_hospitals(cls, v, info):
        if 'from_hospital_id' in info.data and v == info.data['from_hospital_id']:
            raise ValueError("Donor and recipient hospitals must be different")
        return v


class TransferValidateResponse(BaseModel):
    is_valid: bool
    errors: List[str]
    warnings: List[str]
    donor_remaining_stock: int
    donor_protected_requirement: int
    recipient_days_of_supply_after: Optional[int] = None


# =========================================================================
# Transfer Statistics
# =========================================================================

class TransferStats(BaseModel):
    total_transfers: int
    pending_approval: int
    in_transit: int
    completed_this_month: int
    completion_rate: float
    total_units_transferred: int
    avg_transfer_time_hours: float