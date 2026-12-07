"""
Consumption Service

Business logic for consumption tracking including:
- Recording consumption (with FEFO batch selection)
- Consumption history queries
- Consumption summaries for forecasting
- Department-level tracking
"""

from typing import Optional, List, Dict, Tuple
from datetime import datetime, date, timedelta
from uuid import UUID
from decimal import Decimal
from collections import defaultdict
from sqlalchemy import select, func, and_, or_, desc, asc
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload, joinedload

from app.models.inventory import Consumption, InventoryBatch, MovementType, ReferenceType
from app.models.hospital import Hospital
from app.models.medicine import Medicine
from app.models.user import User
from app.services.inventory_service import InventoryService
from app.schemas.consumption import (
    ConsumptionCreate, ConsumptionResponse, ConsumptionSummary
)
from app.core.exceptions import NotFoundError, ValidationError, InsufficientStockError


class ConsumptionService:
    """Service for consumption operations"""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.inventory_service = InventoryService(db)

    # =========================================================================
    # Record Consumption
    # =========================================================================

    async def record_consumption(
        self,
        request: ConsumptionCreate,
        user_id: UUID,
    ) -> ConsumptionResponse:
        """
        Record consumption. If batch_id provided, use that batch.
        Otherwise, use FEFO batch selection.
        """
        # Verify hospital and medicine exist
        hospital = await self.db.get(Hospital, request.hospital_id)
        if not hospital or hospital.deleted_at:
            raise NotFoundError("Hospital not found")

        medicine = await self.db.get(Medicine, request.medicine_id)
        if not medicine or medicine.deleted_at:
            raise NotFoundError("Medicine not found")

        # If batch_id provided, validate it
        if request.batch_id:
            batch = await self.db.get(InventoryBatch, request.batch_id)
            if not batch or batch.deleted_at:
                raise NotFoundError("Batch not found")
            if batch.hospital_id != request.hospital_id:
                raise ValidationError("Batch does not belong to specified hospital")
            if batch.medicine_id != request.medicine_id:
                raise ValidationError("Batch does not belong to specified medicine")
            available = batch.quantity_on_hand - batch.quantity_reserved
            if available < request.quantity:
                raise InsufficientStockError(
                    f"Insufficient stock in batch. Available: {available}, "
                    f"Requested: {request.quantity}"
                )
        else:
            # Verify sufficient stock exists using FEFO
            fefo_batches = await self.inventory_service.get_fefo_batches(
                request.hospital_id,
                request.medicine_id,
                request.quantity,
            )
            # If we got here, sufficient stock exists

        # Create consumption record
        consumption = Consumption(
            hospital_id=request.hospital_id,
            medicine_id=request.medicine_id,
            batch_id=request.batch_id,
            quantity=request.quantity,
            consumption_date=request.consumption_date,
            department=request.department,
            patient_days=request.patient_days,
            notes=request.notes,
        )
        self.db.add(consumption)

        # Record stock movements (updates batch quantities)
        if request.batch_id:
            # Single batch consumption
            batch = await self.db.get(InventoryBatch, request.batch_id)
            old_qty = batch.quantity_on_hand
            new_qty = old_qty - request.quantity
            batch.quantity_on_hand = new_qty

            movement = StockMovement(
                hospital_id=request.hospital_id,
                medicine_id=request.medicine_id,
                batch_id=request.batch_id,
                movement_type=MovementType.CONSUMPTION,
                quantity=request.quantity,
                quantity_before=old_qty,
                quantity_after=new_qty,
                reference_type=ReferenceType.CONSUMPTION,
                reference_id=consumption.id,
                reason=f"Consumption - {request.department}",
                notes=request.notes,
                performed_by=user_id,
            )
            self.db.add(movement)
        else:
            # FEFO consumption across multiple batches
            fefo_batches = await self.inventory_service.get_fefo_batches(
                request.hospital_id,
                request.medicine_id,
                request.quantity,
            )
            for batch, take_qty in fefo_batches:
                old_qty = batch.quantity_on_hand
                new_qty = old_qty - take_qty
                batch.quantity_on_hand = new_qty

                movement = StockMovement(
                    hospital_id=request.hospital_id,
                    medicine_id=request.medicine_id,
                    batch_id=batch.id,
                    movement_type=MovementType.CONSUMPTION,
                    quantity=take_qty,
                    quantity_before=old_qty,
                    quantity_after=new_qty,
                    reference_type=ReferenceType.CONSUMPTION,
                    reference_id=consumption.id,
                    reason=f"Consumption (FEFO) - {request.department}",
                    notes=request.notes,
                    performed_by=user_id,
                )
                self.db.add(movement)

        await self.db.flush()

        # Build response
        batch_number = None
        if request.batch_id:
            batch = await self.db.get(InventoryBatch, request.batch_id)
            batch_number = batch.batch_number if batch else None

        return ConsumptionResponse(
            id=consumption.id,
            hospital_id=consumption.hospital_id,
            hospital_name=hospital.name,
            medicine_id=consumption.medicine_id,
            medicine_name=f"{medicine.generic_name} {medicine.strength} {medicine.form.value if hasattr(medicine.form, 'value') else medicine.form}",
            batch_id=consumption.batch_id,
            batch_number=batch_number,
            quantity=consumption.quantity,
            consumption_date=consumption.consumption_date,
            department=consumption.department,
            patient_days=consumption.patient_days,
            notes=consumption.notes,
            created_at=consumption.created_at,
            updated_at=consumption.updated_at,
        )

    # =========================================================================
    # Consumption History
    # =========================================================================

    async def get_consumption_history(
        self,
        hospital_id: Optional[UUID] = None,
        medicine_id: Optional[UUID] = None,
        department: Optional[str] = None,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
        page: int = 1,
        size: int = 20,
    ) -> Tuple[List[ConsumptionResponse], int]:
        """Get consumption records with filtering and pagination"""
        query = select(Consumption).options(
            joinedload(Consumption.hospital),
            joinedload(Consumption.medicine),
            joinedload(Consumption.batch),
        ).where(Consumption.deleted_at.is_(None))

        if hospital_id:
            query = query.where(Consumption.hospital_id == hospital_id)
        if medicine_id:
            query = query.where(Consumption.medicine_id == medicine_id)
        if department:
            query = query.where(Consumption.department == department)
        if start_date:
            query = query.where(Consumption.consumption_date >= start_date)
        if end_date:
            query = query.where(Consumption.consumption_date <= end_date)

        # Count
        count_query = select(func.count()).select_from(query.subquery())
        total = (await self.db.execute(count_query)).scalar() or 0

        # Paginate
        query = query.order_by(
            desc(Consumption.consumption_date),
            desc(Consumption.created_at)
        ).offset((page - 1) * size).limit(size)

        result = await self.db.execute(query)
        consumptions = result.scalars().all()

        items = []
        for c in consumptions:
            items.append(ConsumptionResponse(
                id=c.id,
                hospital_id=c.hospital_id,
                hospital_name=c.hospital.name if c.hospital else "Unknown",
                medicine_id=c.medicine_id,
                medicine_name=c.medicine.generic_name if c.medicine else "Unknown",
                batch_id=c.batch_id,
                batch_number=c.batch.batch_number if c.batch else None,
                quantity=c.quantity,
                consumption_date=c.consumption_date,
                department=c.department,
                patient_days=c.patient_days,
                notes=c.notes,
                created_at=c.created_at,
                updated_at=c.updated_at,
            ))

        return items, total

    # =========================================================================
    # Consumption Summary (for forecasting)
    # =========================================================================

    async def get_consumption_summary(
        self,
        hospital_id: UUID,
        medicine_id: UUID,
        days: int = 90,
    ) -> ConsumptionSummary:
        """
        Get consumption summary for forecasting.
        Returns daily series, statistics, and department breakdown.
        """
        # Verify hospital and medicine exist
        hospital = await self.db.get(Hospital, hospital_id)
        if not hospital or hospital.deleted_at:
            raise NotFoundError("Hospital not found")

        medicine = await self.db.get(Medicine, medicine_id)
        if not medicine or medicine.deleted_at:
            raise NotFoundError("Medicine not found")

        end_date = date.today()
        start_date = end_date - timedelta(days=days - 1)

        # Query consumption in date range
        query = select(
            Consumption.consumption_date,
            func.sum(Consumption.quantity).label("daily_total"),
        ).where(
            Consumption.hospital_id == hospital_id,
            Consumption.medicine_id == medicine_id,
            Consumption.consumption_date >= start_date,
            Consumption.consumption_date <= end_date,
            Consumption.deleted_at.is_(None),
        ).group_by(
            Consumption.consumption_date
        ).order_by(
            Consumption.consumption_date
        )

        result = await self.db.execute(query)
        daily_data = {row.consumption_date: row.daily_total for row in result.all()}

        # Build daily series (fill missing days with 0)
        daily_series = []
        current = start_date
        while current <= end_date:
            daily_series.append(daily_data.get(current, 0))
            current += timedelta(days=1)

        # Department breakdown
        dept_query = select(
            Consumption.department,
            func.sum(Consumption.quantity).label("total"),
        ).where(
            Consumption.hospital_id == hospital_id,
            Consumption.medicine_id == medicine_id,
            Consumption.consumption_date >= start_date,
            Consumption.consumption_date <= end_date,
            Consumption.deleted_at.is_(None),
        ).group_by(Consumption.department)

        dept_result = await self.db.execute(dept_query)
        department_breakdown = {row.department: row.total for row in dept_result.all()}

        # Statistics
        total_consumed = sum(daily_series)
        avg_daily = total_consumed / days if days > 0 else 0

        # Calculate standard deviation
        if daily_series:
            variance = sum((x - avg_daily) ** 2 for x in daily_series) / len(daily_series)
            std_daily = variance ** 0.5
            min_daily = min(daily_series)
            max_daily = max(daily_series)
        else:
            std_daily = 0
            min_daily = 0
            max_daily = 0

        return ConsumptionSummary(
            hospital_id=hospital_id,
            medicine_id=medicine_id,
            period_days=days,
            total_consumed=total_consumed,
            average_daily=avg_daily,
            std_daily=std_daily,
            min_daily=min_daily,
            max_daily=max_daily,
            daily_series=daily_series,
            department_breakdown=department_breakdown,
        )

    # =========================================================================
    # Consumption Trends
    # =========================================================================

    async def get_consumption_trends(
        self,
        hospital_id: Optional[UUID] = None,
        medicine_id: Optional[UUID] = None,
        days: int = 90,
        interval: str = "day",  # day, week, month
    ) -> List[Dict]:
        """
        Get consumption trends aggregated by interval.
        """
        end_date = date.today()
        start_date = end_date - timedelta(days=days - 1)

        query = select(
            Consumption.consumption_date,
            func.sum(Consumption.quantity).label("quantity"),
        ).where(
            Consumption.consumption_date >= start_date,
            Consumption.consumption_date <= end_date,
            Consumption.deleted_at.is_(None),
        )

        if hospital_id:
            query = query.where(Consumption.hospital_id == hospital_id)
        if medicine_id:
            query = query.where(Consumption.medicine_id == medicine_id)

        query = query.group_by(Consumption.consumption_date).order_by(Consumption.consumption_date)

        result = await self.db.execute(query)
        daily_data = {row.consumption_date: row.quantity for row in result.all()}

        # Aggregate by interval
        if interval == "day":
            return [
                {"date": d.isoformat(), "value": daily_data.get(d, 0)}
                for d in [start_date + timedelta(days=i) for i in range(days)]
            ]
        elif interval == "week":
            # Group by week
            weekly = defaultdict(int)
            for d, val in daily_data.items():
                week_start = d - timedelta(days=d.weekday())
                weekly[week_start] += val
            return [
                {"date": d.isoformat(), "value": weekly.get(d, 0)}
                for d in sorted(weekly.keys())
            ]
        elif interval == "month":
            # Group by month
            monthly = defaultdict(int)
            for d, val in daily_data.items():
                month_start = d.replace(day=1)
                monthly[month_start] += val
            return [
                {"date": d.isoformat(), "value": monthly.get(d, 0)}
                for d in sorted(monthly.keys())
            ]

        return []

    # =========================================================================
    # Department Consumption
    # =========================================================================

    async def get_department_consumption(
        self,
        hospital_id: UUID,
        start_date: date,
        end_date: date,
    ) -> List[Dict]:
        """Get consumption by department for a hospital"""
        query = select(
            Consumption.department,
            Consumption.medicine_id,
            Medicine.generic_name,
            Medicine.strength,
            Medicine.form,
            func.sum(Consumption.quantity).label("total_quantity"),
        ).join(
            Medicine, Consumption.medicine_id == Medicine.id
        ).where(
            Consumption.hospital_id == hospital_id,
            Consumption.consumption_date >= start_date,
            Consumption.consumption_date <= end_date,
            Consumption.deleted_at.is_(None),
            Medicine.deleted_at.is_(None),
        ).group_by(
            Consumption.department,
            Consumption.medicine_id,
            Medicine.generic_name,
            Medicine.strength,
            Medicine.form,
        ).order_by(
            Consumption.department,
            func.sum(Consumption.quantity).desc()
        )

        result = await self.db.execute(query)
        rows = result.all()

        return [
            {
                "department": row.department,
                "medicine_id": row.medicine_id,
                "medicine_name": f"{row.generic_name} {row.strength} {row.form.value if hasattr(row.form, 'value') else row.form}",
                "total_quantity": row.total_quantity,
            }
            for row in rows
        ]


# Need to import StockMovement here to avoid circular import
from app.models.inventory import StockMovement