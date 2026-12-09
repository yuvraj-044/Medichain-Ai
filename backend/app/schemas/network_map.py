"""
Network Map Schemas

Pydantic models for network map API responses.
"""
from typing import List, Optional, Dict, Any
from uuid import UUID
from pydantic import BaseModel, Field
from datetime import datetime


# =========================================================================
# Hospital Map Schemas
# =========================================================================

class HospitalMapItem(BaseModel):
    """Hospital location with inventory summary for map display"""
    id: UUID
    name: str
    hospital_type: str
    address: str
    latitude: float
    longitude: float
    bed_capacity: Optional[int] = None
    contact_phone: Optional[str] = None
    contact_email: Optional[str] = None
    departments: Optional[List[str]] = None
    total_inventory_items: int = 0
    low_stock_count: int = 0
    expiring_count: int = 0
    status: str  # "healthy", "warning", "critical"
    status_color: str  # hex color code

    class Config:
        from_attributes = True


class HospitalMapResponse(BaseModel):
    """Response for hospital map endpoint"""
    data: List[HospitalMapItem]
    meta: Dict[str, Any]


# =========================================================================
# Transfer Map Schemas
# =========================================================================

class TransferMapItem(BaseModel):
    """Transfer with from/to coordinates for map route arcs"""
    id: UUID
    proposal_id: Optional[str] = None
    from_hospital_id: UUID
    from_hospital_name: str
    from_latitude: float
    from_longitude: float
    to_hospital_id: UUID
    to_hospital_name: str
    to_latitude: float
    to_longitude: float
    status: str
    priority: str
    medicines: List[str]
    total_quantity: int
    distance_km: float
    transport_hours: float
    progress: int  # 0-100 progress indicator
    requested_at: datetime
    dispatched_at: Optional[datetime] = None
    received_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class TransferMapResponse(BaseModel):
    """Response for transfer map endpoint"""
    data: List[TransferMapItem]
    meta: Dict[str, Any]


# =========================================================================
# Distance Matrix Schemas
# =========================================================================

class DistanceMatrixItem(BaseModel):
    """Single cell in distance matrix"""
    from_id: str
    to_id: str
    distance_km: float
    transport_hours: Optional[float] = None


class DistanceMatrixRequest(BaseModel):
    """Request for distance matrix"""
    hospital_ids: Optional[List[UUID]] = None
    include_transport_time: bool = True


class DistanceMatrixResponse(BaseModel):
    """Response for distance matrix endpoint"""
    hospitals: List[Dict[str, Any]]
    matrix: List[List[DistanceMatrixItem]]
    meta: Dict[str, Any]