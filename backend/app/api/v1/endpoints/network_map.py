"""
Network Map API Endpoints

Provides hospital locations, transfer routes, and distance matrices for map visualization.
"""
from typing import List, Optional, Dict, Any
from uuid import UUID
from datetime import datetime
from fastapi import APIRouter, Depends, Query, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, or_
import math

from app.api.v1.deps import get_db, get_current_user, require_permission
from app.models.hospital import Hospital
from app.models.transfer import Transfer, TransferStatus, TransferItem
from app.models.inventory import InventoryBatch
from app.models.medicine import Medicine
from app.schemas.network_map import (
    HospitalMapItem,
    HospitalMapResponse,
    TransferMapItem,
    TransferMapResponse,
    DistanceMatrixRequest,
    DistanceMatrixResponse,
    DistanceMatrixItem,
)
from sqlalchemy.orm import selectinload

router = APIRouter(prefix="", tags=["Network Map"])


# =========================================================================
# Haversine Distance Calculation
# =========================================================================

def haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """
    Calculate the great circle distance between two points on Earth.

    Args:
        lat1, lon1: Latitude and longitude of point 1 (degrees)
        lat2, lon2: Latitude and longitude of point 2 (degrees)

    Returns:
        Distance in kilometers
    """
    R = 6371.0  # Earth radius in km

    lat1_rad = math.radians(lat1)
    lon1_rad = math.radians(lon1)
    lat2_rad = math.radians(lat2)
    lon2_rad = math.radians(lon2)

    dlat = lat2_rad - lat1_rad
    dlon = lon2_rad - lon1_rad

    a = math.sin(dlat / 2) ** 2 + math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(dlon / 2) ** 2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

    return R * c


def calculate_transport_time_km(distance_km: float, avg_speed_kmh: float = 60.0) -> float:
    """Calculate transport time in hours based on distance."""
    return distance_km / avg_speed_kmh


# =========================================================================
# Hospital Map Endpoint
# =========================================================================

@router.get(
    "/hospitals",
    response_model=HospitalMapResponse,
    summary="Get all hospitals for map display",
    description="Returns hospital locations with inventory summary for map markers"
)
async def get_hospitals_map(
    include_inventory: bool = Query(True, description="Include inventory summary"),
    include_alerts: bool = Query(False, description="Include active alert counts"),
    db: AsyncSession = Depends(get_db),
    current_user = Depends(require_permission("hospitals:read")),
) -> HospitalMapResponse:
    """GET /network-map/hospitals - Hospital locations for map"""

    query = select(Hospital).where(
        Hospital.deleted_at.is_(None),
        Hospital.is_active == True
    )

    result = await db.execute(query)
    hospitals = result.scalars().all()

    items = []
    for hospital in hospitals:
        # Get inventory summary for this hospital
        total_items = 0
        low_stock_count = 0
        expiring_count = 0

        if include_inventory:
            # Count batches and check for low stock/expiring
            # Use simpler query compatible with SQLite
            from datetime import date, timedelta

            # Get all batches for this hospital
            batch_query = select(InventoryBatch).where(
                InventoryBatch.hospital_id == hospital.id,
                InventoryBatch.deleted_at.is_(None)
            )

            batch_result = await db.execute(batch_query)
            batches = batch_result.scalars().all()

            total_items = len(batches)

            # Calculate low stock and expiring in Python (database-agnostic)
            threshold_date = date.today() + timedelta(days=30)
            for batch in batches:
                available = batch.quantity_on_hand - batch.quantity_reserved
                # Check if below safety stock (use 10 as default if not configured)
                safety_stock = 10  # Default safety stock
                if available <= safety_stock:
                    low_stock_count += 1
                # Check if expiring within 30 days
                if batch.expiry_date and batch.expiry_date <= threshold_date:
                    expiring_count += 1

        # Determine status color based on inventory health
        if expiring_count > 0:
            status = "critical"
            status_color = "#ef4444"  # red
        elif low_stock_count > 0:
            status = "warning"
            status_color = "#f59e0b"  # amber
        else:
            status = "healthy"
            status_color = "#22c55e"  # green

        items.append(HospitalMapItem(
            id=hospital.id,
            name=hospital.name,
            hospital_type=hospital.hospital_type,
            address=hospital.address,
            latitude=hospital.latitude,
            longitude=hospital.longitude,
            bed_capacity=hospital.bed_capacity,
            contact_phone=hospital.contact_phone,
            contact_email=hospital.contact_email,
            departments=hospital.departments,
            total_inventory_items=total_items,
            low_stock_count=low_stock_count,
            expiring_count=expiring_count,
            status=status,
            status_color=status_color,
        ))

    return HospitalMapResponse(
        data=items,
        meta={
            "total": len(items),
            "timestamp": datetime.utcnow().isoformat(),
        }
    )


# =========================================================================
# Transfer Map Endpoint
# =========================================================================

@router.get(
    "/transfers",
    response_model=TransferMapResponse,
    summary="Get active transfers for map visualization",
    description="Returns transfers with from/to hospital coordinates for route arcs"
)
async def get_transfers_map(
    status_filter: Optional[str] = Query(None, description="Filter by transfer status"),
    db: AsyncSession = Depends(get_db),
    current_user = Depends(require_permission("transfers:read")),
) -> TransferMapResponse:
    """GET /network-map/transfers - Active transfers for map routes"""

    query = select(Transfer).options(
        selectinload(Transfer.from_hospital),
        selectinload(Transfer.to_hospital),
        selectinload(Transfer.items).selectinload(TransferItem.medicine),
    ).where(
        Transfer.deleted_at.is_(None)
    )

    if status_filter:
        try:
            query = query.where(Transfer.status == TransferStatus(status_filter))
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Invalid status: {status_filter}"
            )
    else:
        # Default: show active transfers (not DRAFT, not CANCELLED, not RECEIVED)
        query = query.where(
            Transfer.status.in_([
                TransferStatus.PENDING_APPROVAL,
                TransferStatus.APPROVED,
                TransferStatus.DISPATCHED,
                TransferStatus.IN_TRANSIT,
                TransferStatus.PARTIALLY_RECEIVED,
            ])
        )

    result = await db.execute(query)
    transfers = result.scalars().all()

    items = []
    for transfer in transfers:
        from_hosp = transfer.from_hospital
        to_hosp = transfer.to_hospital

        if not from_hosp or not to_hosp:
            continue

        # Calculate distance and transport time
        distance_km = haversine_distance(
            from_hosp.latitude, from_hosp.longitude,
            to_hosp.latitude, to_hosp.longitude
        )
        transport_hours = calculate_transport_time_km(distance_km)

        # Calculate progress based on status
        status_progress = {
            TransferStatus.DRAFT: 0,
            TransferStatus.PENDING_APPROVAL: 10,
            TransferStatus.APPROVED: 25,
            TransferStatus.DISPATCHED: 50,
            TransferStatus.IN_TRANSIT: 75,
            TransferStatus.PARTIALLY_RECEIVED: 90,
            TransferStatus.RECEIVED: 100,
            TransferStatus.REJECTED: 0,
            TransferStatus.CANCELLED: 0,
            TransferStatus.EXPIRED: 0,
        }.get(transfer.status, 0)

        # Get medicine names for display
        medicine_names = [item.medicine.generic_name if item.medicine else "Unknown" for item in transfer.items]
        total_quantity = sum(item.proposed_quantity for item in transfer.items)

        items.append(TransferMapItem(
            id=transfer.id,
            proposal_id=transfer.proposal_id,
            from_hospital_id=from_hosp.id,
            from_hospital_name=from_hosp.name,
            from_latitude=from_hosp.latitude,
            from_longitude=from_hosp.longitude,
            to_hospital_id=to_hosp.id,
            to_hospital_name=to_hosp.name,
            to_latitude=to_hosp.latitude,
            to_longitude=to_hosp.longitude,
            status=transfer.status.value,
            priority=transfer.priority.value,
            medicines=medicine_names,
            total_quantity=total_quantity,
            distance_km=round(distance_km, 2),
            transport_hours=round(transport_hours, 1),
            progress=status_progress,
            requested_at=transfer.requested_at,
            dispatched_at=transfer.dispatched_at,
            received_at=transfer.received_at,
        ))

    return TransferMapResponse(
        data=items,
        meta={
            "total": len(items),
            "timestamp": datetime.utcnow().isoformat(),
        }
    )


# =========================================================================
# Distance Matrix Endpoint
# =========================================================================

@router.get(
    "/distance-matrix",
    response_model=DistanceMatrixResponse,
    summary="Get distance matrix between hospitals",
    description="Returns pairwise distances and transport times between all hospitals"
)
async def get_distance_matrix(
    hospital_ids: Optional[List[UUID]] = Query(None, description="Specific hospitals (default: all)"),
    include_transport_time: bool = Query(True, description="Include transport time estimates"),
    db: AsyncSession = Depends(get_db),
    current_user = Depends(require_permission("hospitals:read")),
) -> DistanceMatrixResponse:
    """GET /network-map/distance-matrix - Distance matrix for all hospitals"""

    query = select(Hospital).where(
        Hospital.deleted_at.is_(None),
        Hospital.is_active == True
    )

    if hospital_ids:
        query = query.where(Hospital.id.in_(hospital_ids))

    result = await db.execute(query)
    hospitals = result.scalars().all()

    # Build distance matrix
    hospital_list = []
    matrix = []

    for i, hosp in enumerate(hospitals):
        hospital_list.append({
            "id": str(hosp.id),
            "name": hosp.name,
            "latitude": hosp.latitude,
            "longitude": hosp.longitude,
        })

        row = []
        for j, other_hosp in enumerate(hospitals):
            if i == j:
                row.append(DistanceMatrixItem(
                    from_id=str(hosp.id),
                    to_id=str(other_hosp.id),
                    distance_km=0.0,
                    transport_hours=0.0 if include_transport_time else None,
                ))
            else:
                distance = haversine_distance(
                    hosp.latitude, hosp.longitude,
                    other_hosp.latitude, other_hosp.longitude
                )
                transport = calculate_transport_time_km(distance) if include_transport_time else None
                row.append(DistanceMatrixItem(
                    from_id=str(hosp.id),
                    to_id=str(other_hosp.id),
                    distance_km=round(distance, 2),
                    transport_hours=round(transport, 1) if transport else None,
                ))
        matrix.append(row)

    return DistanceMatrixResponse(
        hospitals=hospital_list,
        matrix=matrix,
        meta={
            "count": len(hospitals),
            "timestamp": datetime.utcnow().isoformat(),
        }
    )