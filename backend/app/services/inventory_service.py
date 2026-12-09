"""
Inventory Service

Business logic for inventory management including:
- Stock level queries
- Stock adjustments (transactional)
- Reservations
- Batch management
- FEFO batch selection
- Stock movements tracking
"""

from typing import Optional, List, Dict, Tuple
from datetime import datetime, date, timedelta
from uuid import UUID
from decimal import Decimal
from sqlalchemy import select, func, and_, or_, desc, asc
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload, joinedload

from app.models.inventory import (
    InventoryBatch, StockMovement, Reservation, MovementType, ReferenceType
)
from app.models.hospital import Hospital
from app.models.medicine import Medicine
from app.models.user import User
from app.schemas.inventory import (
    InventoryAdjustRequest, InventoryAdjustResponse,
    ReservationCreate, ReservationResponse, ReservationDetail,
    LowStockItem, BatchDetail, HospitalInventoryMedicine,
    InventorySummaryItem, StockMovementResponse
)
from app.core.exceptions import (
    NotFoundError, ValidationError, ConflictError, InsufficientStockError
)


class InventoryService:
    """Service for inventory operations"""

    def __init__(self, db: AsyncSession):
        self.db = db

    # =========================================================================
    # Stock Level Queries
    # =========================================================================

    async def get_network_inventory(
        self,
        hospital_id: Optional[UUID] = None,
        medicine_id: Optional[UUID] = None,
        low_stock: bool = False,
        expiring_days: Optional[int] = None,
        page: int = 1,
        size: int = 20,
    ) -> Tuple[List[InventorySummaryItem], int]:
        """
        Get network-wide inventory overview with filtering and pagination.
        Returns aggregated stock per hospital-medicine combination.
        """
        # Base query: aggregate inventory by hospital and medicine
        query = select(
            InventoryBatch.hospital_id,
            Hospital.name.label("hospital_name"),
            InventoryBatch.medicine_id,
            Medicine.generic_name,
            Medicine.strength,
            Medicine.form,
            func.sum(InventoryBatch.quantity_on_hand).label("total_quantity"),
            func.sum(InventoryBatch.quantity_on_hand - InventoryBatch.quantity_reserved).label("available_quantity"),
            func.sum(InventoryBatch.quantity_reserved).label("reserved_quantity"),
            func.count(InventoryBatch.id).label("batch_count"),
            func.min(InventoryBatch.expiry_date).label("earliest_expiry"),
        ).join(
            Hospital, InventoryBatch.hospital_id == Hospital.id
        ).join(
            Medicine, InventoryBatch.medicine_id == Medicine.id
        ).where(
            InventoryBatch.deleted_at.is_(None),
            Hospital.deleted_at.is_(None),
            Medicine.deleted_at.is_(None),
        )

        # Apply filters
        if hospital_id:
            query = query.where(InventoryBatch.hospital_id == hospital_id)
        if medicine_id:
            query = query.where(InventoryBatch.medicine_id == medicine_id)
        if expiring_days:
            cutoff_date = date.today() + timedelta(days=expiring_days)
            query = query.where(InventoryBatch.expiry_date <= cutoff_date)

        # Group by hospital and medicine
        query = query.group_by(
            InventoryBatch.hospital_id,
            Hospital.name,
            InventoryBatch.medicine_id,
            Medicine.generic_name,
            Medicine.strength,
            Medicine.form,
        )

        # Apply low stock filter - need to compute safety stock
        if low_stock:
            # This is a simplified version; in production you'd join with hospital safety_stock
            query = query.having(
                func.sum(InventoryBatch.quantity_on_hand - InventoryBatch.quantity_reserved) <=
                func.sum(InventoryBatch.quantity_on_hand) * 0.2  # Less than 20% available
            )

        # Get total count for pagination
        count_query = select(func.count()).select_from(query.subquery())
        total = (await self.db.execute(count_query)).scalar() or 0

        # Apply pagination
        query = query.order_by(
            InventoryBatch.hospital_id,
            InventoryBatch.medicine_id
        ).offset((page - 1) * size).limit(size)

        result = await self.db.execute(query)
        rows = result.all()

        items = []
        for row in rows:
            # Compute days of supply and risk scores
            # This would need consumption data - simplified for now
            medicine_name = f"{row.generic_name} {row.strength} {row.form.value if hasattr(row.form, 'value') else row.form}"

            item = InventorySummaryItem(
                hospital_id=row.hospital_id,
                hospital_name=row.hospital_name,
                medicine_id=row.medicine_id,
                medicine_name=medicine_name,
                total_quantity=row.total_quantity or 0,
                available_quantity=row.available_quantity or 0,
                reserved_quantity=row.reserved_quantity or 0,
                batch_count=row.batch_count or 0,
                earliest_expiry=row.earliest_expiry,
                days_of_supply=None,  # Would need consumption service
                stockout_risk_score=None,
                expiry_risk_score=None,
            )
            items.append(item)

        return items, total

    async def get_hospital_inventory(
        self,
        hospital_id: UUID,
        medicine_id: Optional[UUID] = None,
        page: int = 1,
        size: int = 20,
    ) -> Tuple[List[HospitalInventoryMedicine], int]:
        """
        Get detailed inventory for a specific hospital with batch breakdown.
        """
        # Verify hospital exists
        hospital = await self.db.get(Hospital, hospital_id)
        if not hospital or hospital.deleted_at:
            raise NotFoundError("Hospital not found")

        # Query batches for this hospital
        query = select(InventoryBatch).options(
            selectinload(InventoryBatch.medicine)
        ).where(
            InventoryBatch.hospital_id == hospital_id,
            InventoryBatch.deleted_at.is_(None),
        )

        if medicine_id:
            query = query.where(InventoryBatch.medicine_id == medicine_id)

        # Get total count
        count_query = select(func.count()).select_from(query.subquery())
        total = (await self.db.execute(count_query)).scalar() or 0

        # Apply pagination
        query = query.order_by(
            InventoryBatch.medicine_id,
            InventoryBatch.expiry_date  # FEFO order
        ).offset((page - 1) * size).limit(size)

        result = await self.db.execute(query)
        batches = result.scalars().all()

        # Group by medicine
        medicine_batches: Dict[UUID, List[InventoryBatch]] = {}
        for batch in batches:
            if batch.medicine_id not in medicine_batches:
                medicine_batches[batch.medicine_id] = []
            medicine_batches[batch.medicine_id].append(batch)

        items = []
        for med_id, med_batches in medicine_batches.items():
            medicine = med_batches[0].medicine
            total_qty = sum(b.quantity_on_hand for b in med_batches)
            reserved_qty = sum(b.quantity_reserved for b in med_batches)
            available_qty = total_qty - reserved_qty

            # Get hospital safety stock for this medicine
            safety_stock = hospital.safety_stock.get(str(med_id), 0) if hospital.safety_stock else 0
            reorder_point = safety_stock * 2  # Simple heuristic

            batch_details = [
                BatchDetail(
                    id=b.id,
                    batch_number=b.batch_number,
                    quantity_on_hand=b.quantity_on_hand,
                    quantity_reserved=b.quantity_reserved,
                    expiry_date=b.expiry_date,
                    manufacture_date=b.manufacture_date,
                    unit_cost=b.unit_cost,
                    storage_location=b.storage_location,
                )
                for b in med_batches
            ]

            items.append(HospitalInventoryMedicine(
                medicine_id=med_id,
                medicine_name=f"{medicine.generic_name} {medicine.strength} {medicine.form.value if hasattr(medicine.form, 'value') else medicine.form}",
                batches=batch_details,
                total_quantity=total_qty,
                available_quantity=available_qty,
                reserved_quantity=reserved_qty,
                days_of_supply=None,  # Would need consumption service
                reorder_point=reorder_point,
                safety_stock=safety_stock,
            ))

        return items, total

    async def get_batch_detail(self, batch_id: UUID) -> InventoryBatch:
        """Get detailed batch information"""
        batch = await self.db.get(InventoryBatch, batch_id)
        if not batch or batch.deleted_at:
            raise NotFoundError("Batch not found")
        return batch

    # =========================================================================
    # Stock Adjustment (Transactional)
    # =========================================================================

    async def adjust_stock(
        self,
        request: InventoryAdjustRequest,
        user_id: UUID,
    ) -> InventoryAdjustResponse:
        """
        Adjust inventory stock transactionally.
        Creates stock movement record and updates batch quantity.
        """
        # Get batch with lock (PostgreSQL FOR UPDATE)
        lock_stmt = select(InventoryBatch).where(InventoryBatch.id == request.batch_id).with_for_update()
        batch = (await self.db.execute(lock_stmt)).scalar_one_or_none()
        if not batch or batch.deleted_at:
            raise NotFoundError("Batch not found")

        # Verify batch belongs to correct hospital and medicine
        if batch.hospital_id != request.hospital_id:
            raise ValidationError("Batch does not belong to specified hospital")
        if batch.medicine_id != request.medicine_id:
            raise ValidationError("Batch does not belong to specified medicine")

        # Determine quantity change based on movement type
        qty_change = request.quantity
        if request.movement_type in [
            MovementType.CONSUMPTION,
            MovementType.TRANSFER_OUT,
            MovementType.ADJUSTMENT_OUT,
            MovementType.RESERVATION,
            MovementType.EXPIRY,
            MovementType.DISPOSAL,
        ]:
            qty_change = -abs(request.quantity)
        else:
            qty_change = abs(request.quantity)

        new_quantity = batch.quantity_on_hand + qty_change

        # Validate
        if new_quantity < 0:
            raise InsufficientStockError(
                f"Insufficient stock. Available: {batch.quantity_on_hand}, "
                f"Requested change: {qty_change}"
            )

        if batch.quantity_on_hand - batch.quantity_reserved + qty_change < 0:
            raise InsufficientStockError(
                f"Adjustment would make available stock negative. "
                f"Available: {batch.quantity_on_hand - batch.quantity_reserved}"
            )

        # Update batch
        old_quantity = batch.quantity_on_hand
        batch.quantity_on_hand = new_quantity

        # Create stock movement record
        movement = StockMovement(
            hospital_id=request.hospital_id,
            medicine_id=request.medicine_id,
            batch_id=request.batch_id,
            movement_type=request.movement_type,
            quantity=abs(request.quantity),
            quantity_before=old_quantity,
            quantity_after=new_quantity,
            reference_type=request.reference_type,
            reference_id=request.reference_id,
            reason=request.reason,
            notes=request.notes,
            performed_by=user_id,
        )
        self.db.add(movement)
        await self.db.flush()

        return InventoryAdjustResponse(
            movement_id=movement.id,
            new_quantity_on_hand=new_quantity,
            new_available_quantity=new_quantity - batch.quantity_reserved,
        )

    # =========================================================================
    # Reservations
    # =========================================================================

    async def reserve_stock(
        self,
        request: ReservationCreate,
        user_id: UUID,
    ) -> ReservationResponse:
        """
        Reserve stock from a specific batch.
        Uses ADJUSTMENT_OUT movement type internally for tracking.
        """
        lock_stmt = select(InventoryBatch).where(InventoryBatch.id == request.batch_id).with_for_update()
        batch = (await self.db.execute(lock_stmt)).scalar_one_or_none()
        if not batch or batch.deleted_at:
            raise NotFoundError("Batch not found")

        if batch.hospital_id != request.hospital_id:
            raise ValidationError("Batch does not belong to specified hospital")
        if batch.medicine_id != request.medicine_id:
            raise ValidationError("Batch does not belong to specified medicine")

        available = batch.quantity_on_hand - batch.quantity_reserved
        if available < request.quantity:
            raise InsufficientStockError(
                f"Insufficient available stock. Available: {available}, "
                f"Requested: {request.quantity}"
            )

        # Create reservation
        reservation = Reservation(
            hospital_id=request.hospital_id,
            medicine_id=request.medicine_id,
            batch_id=request.batch_id,
            quantity=request.quantity,
            reason=request.reason,
            expires_at=request.expires_at,
            created_by=user_id,
        )
        self.db.add(reservation)

        # Update batch reserved quantity
        batch.quantity_reserved += request.quantity

        # Create stock movement for tracking
        movement = StockMovement(
            hospital_id=request.hospital_id,
            medicine_id=request.medicine_id,
            batch_id=request.batch_id,
            movement_type=MovementType.RESERVATION,
            quantity=request.quantity,
            quantity_before=batch.quantity_on_hand - request.quantity,
            quantity_after=batch.quantity_on_hand,
            reference_type=ReferenceType.MANUAL,
            reference_id=reservation.id,
            reason=f"Reservation: {request.reason}",
            performed_by=user_id,
        )
        self.db.add(movement)
        await self.db.flush()

        return ReservationResponse(
            reservation_id=reservation.id,
            expires_at=reservation.expires_at,
        )

    async def release_reservation(
        self,
        reservation_id: UUID,
        user_id: UUID,
    ) -> None:
        """Release a reservation and return stock to available"""
        reservation = await self.db.get(Reservation, reservation_id)
        if not reservation or reservation.deleted_at:
            raise NotFoundError("Reservation not found")

        if reservation.is_released:
            raise ValidationError("Reservation already released")

        if reservation.is_expired:
            raise ValidationError("Cannot release expired reservation")

        batch = await self.db.get(InventoryBatch, reservation.batch_id)
        if not batch or batch.deleted_at:
            raise NotFoundError("Batch not found")

        # Update batch
        batch.quantity_reserved -= reservation.quantity

        # Mark reservation as released
        reservation.is_released = True
        reservation.released_at = datetime.utcnow()

        # Create stock movement
        movement = StockMovement(
            hospital_id=reservation.hospital_id,
            medicine_id=reservation.medicine_id,
            batch_id=reservation.batch_id,
            movement_type=MovementType.RELEASE,
            quantity=reservation.quantity,
            quantity_before=batch.quantity_on_hand + reservation.quantity,
            quantity_after=batch.quantity_on_hand,
            reference_type=ReferenceType.MANUAL,
            reference_id=reservation.id,
            reason=f"Released reservation: {reservation.reason}",
            performed_by=user_id,
        )
        self.db.add(movement)
        await self.db.flush()

    async def get_reservations(
        self,
        hospital_id: Optional[UUID] = None,
        medicine_id: Optional[UUID] = None,
        active_only: bool = True,
        page: int = 1,
        size: int = 20,
    ) -> Tuple[List[ReservationDetail], int]:
        """Get reservations with filtering"""
        query = select(Reservation).options(
            joinedload(Reservation.hospital),
            joinedload(Reservation.medicine),
            joinedload(Reservation.batch),
            joinedload(Reservation.created_by_user),
        ).where(Reservation.deleted_at.is_(None))

        if hospital_id:
            query = query.where(Reservation.hospital_id == hospital_id)
        if medicine_id:
            query = query.where(Reservation.medicine_id == medicine_id)
        if active_only:
            query = query.where(
                Reservation.is_released == False,
                Reservation.expires_at > datetime.utcnow(),
            )

        # Count
        count_query = select(func.count()).select_from(query.subquery())
        total = (await self.db.execute(count_query)).scalar() or 0

        # Paginate
        query = query.order_by(desc(Reservation.created_at)).offset((page - 1) * size).limit(size)
        result = await self.db.execute(query)
        reservations = result.scalars().all()

        items = []
        for r in reservations:
            items.append(ReservationDetail(
                id=r.id,
                hospital_id=r.hospital_id,
                hospital_name=r.hospital.name if r.hospital else "Unknown",
                medicine_id=r.medicine_id,
                medicine_name=r.medicine.generic_name if r.medicine else "Unknown",
                batch_id=r.batch_id,
                batch_number=r.batch.batch_number if r.batch else "Unknown",
                quantity=r.quantity,
                reason=r.reason,
                expires_at=r.expires_at,
                is_expired=r.is_expired,
                is_released=r.is_released,
                created_by=r.created_by,
                created_by_name=r.created_by_user.full_name if r.created_by_user else None,
                created_at=r.created_at,
                released_at=r.released_at,
            ))

        return items, total

    # =========================================================================
    # Stock Movements
    # =========================================================================

    async def get_stock_movements(
        self,
        hospital_id: Optional[UUID] = None,
        medicine_id: Optional[UUID] = None,
        batch_id: Optional[UUID] = None,
        movement_type: Optional[MovementType] = None,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
        page: int = 1,
        size: int = 20,
    ) -> Tuple[List[StockMovementResponse], int]:
        """Get stock movement history with filters"""
        query = select(StockMovement).options(
            joinedload(StockMovement.hospital),
            joinedload(StockMovement.medicine),
            joinedload(StockMovement.batch),
            joinedload(StockMovement.performed_by_user),
        )

        if hospital_id:
            query = query.where(StockMovement.hospital_id == hospital_id)
        if medicine_id:
            query = query.where(StockMovement.medicine_id == medicine_id)
        if batch_id:
            query = query.where(StockMovement.batch_id == batch_id)
        if movement_type:
            query = query.where(StockMovement.movement_type == movement_type)
        if start_date:
            query = query.where(StockMovement.created_at >= start_date)
        if end_date:
            query = query.where(StockMovement.created_at <= end_date)

        # Count
        count_query = select(func.count()).select_from(query.subquery())
        total = (await self.db.execute(count_query)).scalar() or 0

        # Paginate
        query = query.order_by(desc(StockMovement.created_at)).offset((page - 1) * size).limit(size)
        result = await self.db.execute(query)
        movements = result.scalars().all()

        items = []
        for m in movements:
            items.append(StockMovementResponse(
                id=m.id,
                hospital_id=m.hospital_id,
                hospital_name=m.hospital.name if m.hospital else "Unknown",
                medicine_id=m.medicine_id,
                medicine_name=m.medicine.generic_name if m.medicine else "Unknown",
                batch_id=m.batch_id,
                batch_number=m.batch.batch_number if m.batch else "Unknown",
                movement_type=m.movement_type,
                quantity=m.quantity,
                quantity_before=m.quantity_before if m.quantity_before is not None else 0,
                quantity_after=m.quantity_after if m.quantity_after is not None else 0,
                reference_type=m.reference_type,
                reference_id=m.reference_id,
                reason=m.reason or m.notes or (m.movement_type.value if hasattr(m.movement_type, "value") else str(m.movement_type)),
                notes=m.notes,
                performed_by=m.performed_by,
                performed_by_name=m.performed_by_user.full_name if m.performed_by_user else None,
                created_at=m.created_at,
            ))

        return items, total

    # =========================================================================
    # Low Stock Filter
    # =========================================================================

    async def get_low_stock(
        self,
        hospital_id: Optional[UUID] = None,
        threshold_days: int = 7,
        page: int = 1,
        size: int = 20,
    ) -> Tuple[List[LowStockItem], int]:
        """
        Get items with low stock (below safety stock or days of supply threshold).
        """
        # This is a simplified implementation
        # In production, would join with consumption data to calculate days of supply
        query = select(
            InventoryBatch.hospital_id,
            Hospital.name.label("hospital_name"),
            InventoryBatch.medicine_id,
            Medicine.generic_name,
            Medicine.strength,
            Medicine.form,
            func.sum(InventoryBatch.quantity_on_hand).label("total_quantity"),
            func.sum(InventoryBatch.quantity_on_hand - InventoryBatch.quantity_reserved).label("available_quantity"),
            func.sum(InventoryBatch.quantity_reserved).label("reserved_quantity"),
        ).join(
            Hospital, InventoryBatch.hospital_id == Hospital.id
        ).join(
            Medicine, InventoryBatch.medicine_id == Medicine.id
        ).where(
            InventoryBatch.deleted_at.is_(None),
            Hospital.deleted_at.is_(None),
            Medicine.deleted_at.is_(None),
        ).group_by(
            InventoryBatch.hospital_id,
            Hospital.name,
            InventoryBatch.medicine_id,
            Medicine.generic_name,
            Medicine.strength,
            Medicine.form,
        )

        if hospital_id:
            query = query.where(InventoryBatch.hospital_id == hospital_id)

        # Having clause for low stock - available < safety stock
        # For simplicity, using a fixed threshold; in production join with hospital.safety_stock
        query = query.having(
            func.sum(InventoryBatch.quantity_on_hand - InventoryBatch.quantity_reserved) < 20
        )

        # Count
        count_query = select(func.count()).select_from(query.subquery())
        total = (await self.db.execute(count_query)).scalar() or 0

        # Paginate
        query = query.offset((page - 1) * size).limit(size)
        result = await self.db.execute(query)
        rows = result.all()

        items = []
        for row in rows:
            # Get hospital safety stock
            hospital = await self.db.get(Hospital, row.hospital_id)
            safety_stock = 0
            if hospital and hospital.safety_stock:
                safety_stock = hospital.safety_stock.get(str(row.medicine_id), 0)

            items.append(LowStockItem(
                hospital_id=row.hospital_id,
                hospital_name=row.hospital_name,
                medicine_id=row.medicine_id,
                medicine_name=f"{row.generic_name} {row.strength} {row.form.value if hasattr(row.form, 'value') else row.form}",
                total_quantity=row.total_quantity or 0,
                available_quantity=row.available_quantity or 0,
                reserved_quantity=row.reserved_quantity or 0,
                safety_stock=safety_stock,
                days_of_supply=None,
                reorder_point=safety_stock * 2,
            ))

        return items, total

    # =========================================================================
    # Batch CRUD
    # =========================================================================

    async def create_batch(
        self,
        hospital_id: UUID,
        medicine_id: UUID,
        batch_number: str,
        quantity_on_hand: int,
        expiry_date: date,
        manufacture_date: Optional[date] = None,
        unit_cost: Optional[Decimal] = None,
        storage_location: Optional[str] = None,
    ) -> InventoryBatch:
        """Create a new inventory batch"""
        # Verify hospital and medicine exist
        hospital = await self.db.get(Hospital, hospital_id)
        if not hospital or hospital.deleted_at:
            raise NotFoundError("Hospital not found")

        medicine = await self.db.get(Medicine, medicine_id)
        if not medicine or medicine.deleted_at:
            raise NotFoundError("Medicine not found")

        # Check for duplicate batch number at same hospital
        existing = await self.db.execute(
            select(InventoryBatch).where(
                InventoryBatch.hospital_id == hospital_id,
                InventoryBatch.batch_number == batch_number,
                InventoryBatch.deleted_at.is_(None),
            )
        )
        if existing.scalar_one_or_none():
            raise ConflictError(f"Batch number {batch_number} already exists at this hospital")

        batch = InventoryBatch(
            hospital_id=hospital_id,
            medicine_id=medicine_id,
            batch_number=batch_number,
            quantity_on_hand=quantity_on_hand,
            quantity_reserved=0,
            expiry_date=expiry_date,
            manufacture_date=manufacture_date,
            unit_cost=unit_cost,
            storage_location=storage_location,
        )
        self.db.add(batch)
        await self.db.flush()

        # Create initial stock movement
        movement = StockMovement(
            hospital_id=hospital_id,
            medicine_id=medicine_id,
            batch_id=batch.id,
            movement_type=MovementType.RECEIPT,
            quantity=quantity_on_hand,
            quantity_before=0,
            quantity_after=quantity_on_hand,
            reference_type=ReferenceType.INITIAL,
            reason="Initial stock receipt",
            performed_by=None,  # System
        )
        self.db.add(movement)
        await self.db.flush()

        return batch

    async def update_batch(
        self,
        batch_id: UUID,
        quantity_on_hand: Optional[int] = None,
        quantity_reserved: Optional[int] = None,
        expiry_date: Optional[date] = None,
        manufacture_date: Optional[date] = None,
        unit_cost: Optional[Decimal] = None,
        storage_location: Optional[str] = None,
    ) -> InventoryBatch:
        """Update batch details"""
        batch = await self.db.get(InventoryBatch, batch_id)
        if not batch or batch.deleted_at:
            raise NotFoundError("Batch not found")

        # Track changes for stock movement
        old_quantity = batch.quantity_on_hand
        old_reserved = batch.quantity_reserved

        if quantity_on_hand is not None:
            if quantity_on_hand < batch.quantity_reserved:
                raise ValidationError("Quantity on hand cannot be less than reserved quantity")
            batch.quantity_on_hand = quantity_on_hand

        if quantity_reserved is not None:
            if quantity_reserved > batch.quantity_on_hand:
                raise ValidationError("Reserved quantity cannot exceed quantity on hand")
            batch.quantity_reserved = quantity_reserved

        if expiry_date is not None:
            batch.expiry_date = expiry_date
        if manufacture_date is not None:
            batch.manufacture_date = manufacture_date
        if unit_cost is not None:
            batch.unit_cost = unit_cost
        if storage_location is not None:
            batch.storage_location = storage_location

        # Create stock movement if quantity changed
        if quantity_on_hand is not None and quantity_on_hand != old_quantity:
            movement = StockMovement(
                hospital_id=batch.hospital_id,
                medicine_id=batch.medicine_id,
                batch_id=batch.id,
                movement_type=MovementType.ADJUSTMENT_IN if quantity_on_hand > old_quantity else MovementType.ADJUSTMENT_OUT,
                quantity=abs(quantity_on_hand - old_quantity),
                quantity_before=old_quantity,
                quantity_after=quantity_on_hand,
                reference_type=ReferenceType.MANUAL,
                reason="Batch quantity updated",
            )
            self.db.add(movement)

        await self.db.flush()
        return batch

    async def delete_batch(self, batch_id: UUID) -> None:
        """Soft delete a batch (only if no stock on hand)"""
        batch = await self.db.get(InventoryBatch, batch_id)
        if not batch or batch.deleted_at:
            raise NotFoundError("Batch not found")

        if batch.quantity_on_hand > 0:
            raise ConflictError("Cannot delete batch with stock on hand. Adjust to zero first.")

        batch.deleted_at = datetime.utcnow()
        await self.db.flush()

    # =========================================================================
    # FEFO Batch Selection
    # =========================================================================

    async def get_fefo_batches(
        self,
        hospital_id: UUID,
        medicine_id: UUID,
        required_quantity: int,
        max_expiry_days: Optional[int] = None,
    ) -> List[Tuple[InventoryBatch, int]]:
        """
        Get batches in FEFO (First Expired, First Out) order for consumption/transfer.
        Returns list of (batch, available_quantity) tuples.
        """
        query = select(InventoryBatch).where(
            InventoryBatch.hospital_id == hospital_id,
            InventoryBatch.medicine_id == medicine_id,
            InventoryBatch.deleted_at.is_(None),
            InventoryBatch.quantity_on_hand > InventoryBatch.quantity_reserved,
        )

        if max_expiry_days:
            cutoff = date.today() + timedelta(days=max_expiry_days)
            query = query.where(InventoryBatch.expiry_date <= cutoff)

        # Order by expiry date (earliest first) - FEFO
        query = query.order_by(InventoryBatch.expiry_date.asc())

        result = await self.db.execute(query)
        batches = result.scalars().all()

        selected = []
        remaining = required_quantity

        for batch in batches:
            available = batch.quantity_on_hand - batch.quantity_reserved
            if available <= 0:
                continue

            take = min(available, remaining)
            selected.append((batch, take))
            remaining -= take

            if remaining <= 0:
                break

        if remaining > 0:
            raise InsufficientStockError(
                f"Insufficient stock for FEFO selection. "
                f"Required: {required_quantity}, Available: {required_quantity - remaining}"
            )

        return selected

    # =========================================================================
    # Consumption Recording (using FEFO)
    # =========================================================================

    async def record_consumption_fefo(
        self,
        hospital_id: UUID,
        medicine_id: UUID,
        quantity: int,
        consumption_date: date,
        department: str,
        patient_days: Optional[int] = None,
        notes: Optional[str] = None,
        user_id: Optional[UUID] = None,
    ) -> List[StockMovement]:
        """
        Record consumption using FEFO batch selection.
        Creates stock movements for each batch consumed.
        """
        # Get batches in FEFO order
        fefo_batches = await self.get_fefo_batches(hospital_id, medicine_id, quantity)

        movements = []
        for batch, take_qty in fefo_batches:
            old_qty = batch.quantity_on_hand
            new_qty = old_qty - take_qty
            batch.quantity_on_hand = new_qty

            movement = StockMovement(
                hospital_id=hospital_id,
                medicine_id=medicine_id,
                batch_id=batch.id,
                movement_type=MovementType.CONSUMPTION,
                quantity=take_qty,
                quantity_before=old_qty,
                quantity_after=new_qty,
                reference_type=ReferenceType.CONSUMPTION,
                reason=f"Consumption - {department}",
                notes=notes,
                performed_by=user_id,
            )
            self.db.add(movement)
            movements.append(movement)

        await self.db.flush()
        return movements