from typing import Optional, List, Dict
from pydantic import BaseModel, Field
from datetime import datetime, date
from uuid import UUID
from decimal import Decimal

from app.models.inventory import MovementType, ReferenceType


# =============================================================================
# Batch Schemas
# =============================================================================

class InventoryBatchBase(BaseModel):
    batch_number: str = Field(..., min_length=1, max_length=100)
    quantity_on_hand: int = Field(..., ge=0)
    quantity_reserved: int = Field(0, ge=0)
    expiry_date: date
    manufacture_date: Optional[date] = None
    unit_cost: Optional[Decimal] = Field(None, ge=0, decimal_places=4)
    storage_location: Optional[str] = Field(None, max_length=255)


class InventoryBatchCreate(InventoryBatchBase):
    hospital_id: UUID
    medicine_id: UUID


class InventoryBatchUpdate(BaseModel):
    quantity_on_hand: Optional[int] = Field(None, ge=0)
    quantity_reserved: Optional[int] = Field(None, ge=0)
    expiry_date: Optional[date] = None
    manufacture_date: Optional[date] = None
    unit_cost: Optional[Decimal] = Field(None, ge=0, decimal_places=4)
    storage_location: Optional[str] = Field(None, max_length=255)


class InventoryBatchResponse(InventoryBatchBase):
    id: UUID
    hospital_id: UUID
    medicine_id: UUID
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# =============================================================================
# Inventory Summary Schemas (Network-wide overview)
# =============================================================================

class InventorySummaryItem(BaseModel):
    """Network-wide inventory overview item"""
    hospital_id: UUID
    hospital_name: str
    medicine_id: UUID
    medicine_name: str
    total_quantity: int
    available_quantity: int
    reserved_quantity: int
    batch_count: int
    earliest_expiry: Optional[date]
    days_of_supply: Optional[float] = None
    stockout_risk_score: Optional[int] = None
    expiry_risk_score: Optional[int] = None


class InventorySummaryResponse(BaseModel):
    """Response for GET /inventory"""
    data: List[InventorySummaryItem]
    meta: "PaginationMeta"


# =============================================================================
# Hospital Inventory Detail Schemas
# =============================================================================

class BatchDetail(BaseModel):
    """Batch detail within hospital inventory"""
    id: UUID
    batch_number: str
    quantity_on_hand: int
    quantity_reserved: int
    expiry_date: date
    manufacture_date: Optional[date]
    unit_cost: Optional[Decimal]
    storage_location: Optional[str]

    class Config:
        from_attributes = True


class HospitalInventoryMedicine(BaseModel):
    """Medicine inventory detail for a hospital"""
    medicine_id: UUID
    medicine_name: str
    batches: List[BatchDetail]
    total_quantity: int
    available_quantity: int
    reserved_quantity: int
    days_of_supply: Optional[float] = None
    reorder_point: Optional[int] = None
    safety_stock: Optional[int] = None


class HospitalInventoryResponse(BaseModel):
    """Response for GET /inventory/hospitals/{hospital_id}"""
    data: List[HospitalInventoryMedicine]
    meta: "PaginationMeta"


# =============================================================================
# Inventory Adjustment Schemas
# =============================================================================

class InventoryAdjustRequest(BaseModel):
    """Request for POST /inventory/adjust"""
    hospital_id: UUID
    medicine_id: UUID
    batch_id: UUID
    quantity: int = Field(..., description="Positive for IN, negative for OUT")
    movement_type: MovementType
    reason: str = Field(..., min_length=1, max_length=500)
    notes: Optional[str] = None
    reference_type: Optional[ReferenceType] = None
    reference_id: Optional[UUID] = None


class InventoryAdjustResponse(BaseModel):
    """Response for POST /inventory/adjust"""
    movement_id: UUID
    new_quantity_on_hand: int
    new_available_quantity: int


# =============================================================================
# Stock Movement Schemas
# =============================================================================

class StockMovementResponse(BaseModel):
    """Stock movement record"""
    id: UUID
    hospital_id: UUID
    hospital_name: str
    medicine_id: UUID
    medicine_name: str
    batch_id: UUID
    batch_number: str
    movement_type: MovementType
    quantity: int
    quantity_before: Optional[int] = 0
    quantity_after: Optional[int] = 0
    reference_type: Optional[ReferenceType] = None
    reference_id: Optional[UUID] = None
    reason: Optional[str] = None
    notes: Optional[str] = None
    performed_by: Optional[UUID] = None
    performed_by_name: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


class StockMovementListResponse(BaseModel):
    """Response for GET /inventory/movements"""
    data: List[StockMovementResponse]
    meta: "PaginationMeta"


# =============================================================================
# Reservation Schemas
# =============================================================================

class ReservationCreate(BaseModel):
    """Request for POST /inventory/reserve"""
    hospital_id: UUID
    medicine_id: UUID
    batch_id: UUID
    quantity: int = Field(..., gt=0)
    reason: str = Field(..., min_length=1, max_length=500)
    expires_at: datetime


class ReservationResponse(BaseModel):
    """Response for POST /inventory/reserve"""
    reservation_id: UUID
    expires_at: datetime


class ReservationDetail(BaseModel):
    """Reservation detail"""
    id: UUID
    hospital_id: UUID
    hospital_name: str
    medicine_id: UUID
    medicine_name: str
    batch_id: UUID
    batch_number: str
    quantity: int
    reason: str
    expires_at: datetime
    is_expired: bool
    is_released: bool
    created_by: Optional[UUID]
    created_by_name: Optional[str]
    created_at: datetime
    released_at: Optional[datetime]

    class Config:
        from_attributes = True


class ReservationListResponse(BaseModel):
    """Response for GET /inventory/reservations"""
    data: List[ReservationDetail]
    meta: "PaginationMeta"


# =============================================================================
# Low Stock Filter Schemas
# =============================================================================

class LowStockItem(BaseModel):
    """Low stock item"""
    hospital_id: UUID
    hospital_name: str
    medicine_id: UUID
    medicine_name: str
    total_quantity: int
    available_quantity: int
    reserved_quantity: int
    safety_stock: Optional[int]
    days_of_supply: Optional[float]
    reorder_point: Optional[int]


class LowStockResponse(BaseModel):
    """Response for GET /inventory/low-stock"""
    data: List[LowStockItem]
    meta: "PaginationMeta"


# =============================================================================
# CSV Import/Export Schemas
# =============================================================================

class InventoryImportRow(BaseModel):
    """CSV import row for inventory"""
    hospital_name: str
    medicine_generic_name: str
    strength: str
    form: str
    batch_number: str
    quantity: int
    expiry_date: date
    unit_cost: Optional[Decimal] = None
    storage_location: Optional[str] = None


class InventoryImportResponse(BaseModel):
    """Response for POST /imports/inventory"""
    import_id: UUID
    status: str
    message: str


class ImportStatusResponse(BaseModel):
    """Response for GET /imports/{import_id}"""
    id: UUID
    status: str
    total_rows: int
    successful: int
    failed: int
    errors: List[Dict]
    completed_at: Optional[datetime]


# Forward reference updates
from app.schemas.common import PaginationMeta
InventorySummaryResponse.model_rebuild()
HospitalInventoryResponse.model_rebuild()
StockMovementListResponse.model_rebuild()
ReservationListResponse.model_rebuild()
LowStockResponse.model_rebuild()