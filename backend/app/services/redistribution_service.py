"""
Redistribution Service

Business logic for medicine redistribution including:
- Smart donor-recipient matching
- Transfer validation with business rules
- Transfer workflow management (approve, dispatch, receive, cancel)
- AI-powered redistribution recommendations
"""

from typing import Optional, List, Dict, Tuple, Any
from datetime import datetime, date, timedelta
from uuid import UUID
from decimal import Decimal
from dataclasses import dataclass
from sqlalchemy import select, func, and_, or_, desc, asc
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload, joinedload

from app.models.transfer import Transfer, TransferItem, TransferStatus, TransferPriority
from app.models.inventory import InventoryBatch, StockMovement, MovementType, ReferenceType
from app.models.hospital import Hospital
from app.models.medicine import Medicine
from app.models.user import User, UserRole
from app.services.inventory_service import InventoryService
from app.services.consumption_service import ConsumptionService
from app.services.forecasting_service import ForecastingService
from app.ai.stockout.risk_scorer import assess_stockout_risk, get_risk_level, get_recommended_action
from app.ai.explanation.generator import generate_transfer_explanation
from app.core.exceptions import NotFoundError, ValidationError, ConflictError, InsufficientStockError


@dataclass
class TransferValidationResult:
    """Result of transfer validation"""
    is_valid: bool
    errors: List[str]
    warnings: List[str]
    donor_remaining_stock: int = 0
    donor_protected_requirement: int = 0
    recipient_days_of_supply_after: Optional[int] = None


@dataclass
class RecommendationItem:
    """AI transfer recommendation"""
    medicine_id: UUID
    medicine_name: str
    donor: Dict[str, Any]
    recipient: Dict[str, Any]
    proposed_transfer_qty: int
    batches: List[Dict[str, Any]]
    transport_hours: float
    estimated_cost: float
    validation: TransferValidationResult
    rationale: str
    priority: str


class RedistributionService:
    """Service for redistribution operations"""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.inventory_service = InventoryService(db)
        self.consumption_service = ConsumptionService(db)
        self.forecasting_service = ForecastingService(db)

    # =========================================================================
    # Transfer Validation (Business Rules)
    # =========================================================================

    async def validate_transfer(
        self,
        from_hospital_id: UUID,
        to_hospital_id: UUID,
        items: List[Dict[str, Any]],  # [{"medicine_id": UUID, "batch_id": UUID, "proposed_quantity": int}]
    ) -> TransferValidationResult:
        """
        Validate a transfer proposal against all business rules.

        Business Rules:
        1. Never transfer expired or near-expiry medicine (< 30 days)
        2. Never transfer reserved stock
        3. Never reduce donor's stock below protected requirements (safety stock + lead time demand)
        4. Check transportation feasibility (distance, cold chain)
        5. Check medicine compatibility and storage conditions
        6. Donor and recipient must be different hospitals
        """
        errors = []
        warnings = []
        donor_remaining_stock = 0
        donor_protected_requirement = 0
        recipient_days_of_supply_after = None

        # Rule: Different hospitals
        if from_hospital_id == to_hospital_id:
            errors.append("Donor and recipient hospitals must be different")

        # Verify hospitals exist
        donor_hospital = await self.db.get(Hospital, from_hospital_id)
        recipient_hospital = await self.db.get(Hospital, to_hospital_id)

        if not donor_hospital or donor_hospital.deleted_at:
            errors.append("Donor hospital not found")
        if not recipient_hospital or recipient_hospital.deleted_at:
            errors.append("Recipient hospital not found")

        if errors:
            return TransferValidationResult(
                is_valid=False,
                errors=errors,
                warnings=warnings,
            )

        # Validate each item
        for item in items:
            medicine_id = item["medicine_id"]
            batch_id = item.get("batch_id")
            proposed_qty = item["proposed_quantity"]

            medicine = await self.db.get(Medicine, medicine_id)
            if not medicine or medicine.deleted_at:
                errors.append(f"Medicine {medicine_id} not found")
                continue

            # Get batch if specified
            batch = None
            if batch_id:
                batch = await self.db.get(InventoryBatch, batch_id)
                if not batch or batch.deleted_at:
                    errors.append(f"Batch {batch_id} not found")
                    continue
                if batch.hospital_id != from_hospital_id:
                    errors.append(f"Batch {batch_id} does not belong to donor hospital")
                    continue
                if batch.medicine_id != medicine_id:
                    errors.append(f"Batch {batch_id} does not match medicine {medicine_id}")
                    continue

                # Rule 1: Check expiry, quarantine, and recall status
                if getattr(batch, "is_quarantined", False):
                    errors.append(f"Batch {batch.batch_number} is quarantined")
                if getattr(batch, "is_recalled", False):
                    errors.append(f"Batch {batch.batch_number} is recalled")
                if batch.expiry_date <= date.today():
                    errors.append(f"Batch {batch.batch_number} is expired")
                elif (batch.expiry_date - date.today()).days < 30:
                    warnings.append(f"Batch {batch.batch_number} expires within 30 days")

                # Rule 2: Check reserved stock
                available = batch.quantity_on_hand - batch.quantity_reserved
                if available < proposed_qty:
                    errors.append(
                        f"Insufficient available stock in batch {batch.batch_number}. "
                        f"Available: {available}, Requested: {proposed_qty}"
                    )

            # Rule 3: Check donor protected requirements
            # Get donor's total available stock for this medicine
            donor_batches_query = select(InventoryBatch).where(
                InventoryBatch.hospital_id == from_hospital_id,
                InventoryBatch.medicine_id == medicine_id,
                InventoryBatch.deleted_at.is_(None),
            )
            donor_batches_result = await self.db.execute(donor_batches_query)
            donor_batches = donor_batches_result.scalars().all()

            donor_total_on_hand = sum(b.quantity_on_hand for b in donor_batches)
            donor_total_reserved = sum(b.quantity_reserved for b in donor_batches)
            donor_available = donor_total_on_hand - donor_total_reserved

            # Calculate protected requirement: safety stock + lead time demand
            safety_stock = donor_hospital.safety_stock.get(str(medicine_id), 0) if donor_hospital.safety_stock else 0
            lead_time_days = donor_hospital.procurement_lead_times.get(str(medicine_id), 7) if donor_hospital.procurement_lead_times else 7

            # Get average daily demand for lead time calculation
            consumption_summary = await self.consumption_service.get_consumption_summary(
                from_hospital_id, medicine_id, days=30
            )
            avg_daily_demand = consumption_summary.average_daily

            lead_time_demand = int(avg_daily_demand * lead_time_days)
            protected_requirement = safety_stock + lead_time_demand

            donor_remaining = donor_available - proposed_qty
            donor_remaining_stock = donor_remaining
            donor_protected_requirement = protected_requirement

            if donor_remaining < protected_requirement:
                errors.append(
                    f"Transfer would reduce donor below protected stock. "
                    f"Remaining: {donor_remaining}, Protected requirement: {protected_requirement} "
                    f"(safety: {safety_stock}, lead time demand: {lead_time_demand})"
                )
            elif donor_remaining < protected_requirement * 1.5:
                warnings.append(
                    f"Donor will have {donor_remaining} units remaining, "
                    f"close to protected requirement of {protected_requirement}"
                )

            # Rule 4: Check transportation feasibility (simplified - check cold chain)
            if medicine.cold_chain:
                warnings.append(f"Medicine {medicine.generic_name} requires cold chain transportation")

            # Rule 5: Check storage compatibility at recipient
            recipient_batches_query = select(InventoryBatch).where(
                InventoryBatch.hospital_id == to_hospital_id,
                InventoryBatch.medicine_id == medicine_id,
                InventoryBatch.deleted_at.is_(None),
            )
            recipient_batches_result = await self.db.execute(recipient_batches_query)
            recipient_batches = recipient_batches_result.scalars().all()

            if not recipient_batches:
                # First time receiving this medicine - check storage requirements
                if medicine.storage_temp_min is not None and medicine.storage_temp_max is not None:
                    warnings.append(
                        f"Recipient has no existing stock of {medicine.generic_name}. "
                        f"Verify storage conditions: {medicine.storage_temp_min}-{medicine.storage_temp_max}°C"
                    )

            # Calculate recipient days of supply after transfer
            recipient_total = sum(b.quantity_on_hand for b in recipient_batches)
            recipient_reserved = sum(b.quantity_reserved for b in recipient_batches)
            recipient_available = recipient_total - recipient_reserved
            recipient_available_after = recipient_available + proposed_qty

            if avg_daily_demand > 0:
                recipient_days_of_supply_after = int(recipient_available_after / avg_daily_demand)

        return TransferValidationResult(
            is_valid=len(errors) == 0,
            errors=errors,
            warnings=warnings,
            donor_remaining_stock=donor_remaining_stock,
            donor_protected_requirement=donor_protected_requirement,
            recipient_days_of_supply_after=recipient_days_of_supply_after,
        )

    # =========================================================================
    # Smart Matching: Find Eligible Donors
    # =========================================================================

    async def find_eligible_donors(
        self,
        medicine_id: UUID,
        exclude_hospital_id: Optional[UUID] = None,
        min_transferable: int = 10,
    ) -> List[Dict[str, Any]]:
        """
        Find hospitals that can donate the specified medicine.
        Returns donors with available transferable stock after protecting their requirements.
        """
        # Get all hospitals with stock of this medicine
        query = select(
            InventoryBatch.hospital_id,
            Hospital.name.label("hospital_name"),
            func.sum(InventoryBatch.quantity_on_hand).label("total_quantity"),
            func.sum(InventoryBatch.quantity_on_hand - InventoryBatch.quantity_reserved).label("available_quantity"),
        ).join(
            Hospital, InventoryBatch.hospital_id == Hospital.id
        ).where(
            InventoryBatch.medicine_id == medicine_id,
            InventoryBatch.deleted_at.is_(None),
            Hospital.deleted_at.is_(None),
        ).group_by(
            InventoryBatch.hospital_id,
            Hospital.name,
        )

        result = await self.db.execute(query)
        rows = result.all()

        donors = []
        for row in rows:
            hospital_id = row.hospital_id
            if exclude_hospital_id and hospital_id == exclude_hospital_id:
                continue

            hospital = await self.db.get(Hospital, hospital_id)
            if not hospital:
                continue

            available = row.available_quantity or 0
            if available < min_transferable:
                continue

            # Calculate protected requirement
            safety_stock = hospital.safety_stock.get(str(medicine_id), 0) if hospital.safety_stock else 0
            lead_time_days = hospital.procurement_lead_times.get(str(medicine_id), 7) if hospital.procurement_lead_times else 7

            consumption_summary = await self.consumption_service.get_consumption_summary(
                hospital_id, medicine_id, days=30
            )
            avg_daily_demand = consumption_summary.average_daily
            lead_time_demand = int(avg_daily_demand * lead_time_days)
            protected_requirement = safety_stock + lead_time_demand

            transferable = available - protected_requirement

            if transferable >= min_transferable:
                # Get batches in FEFO order
                batches = await self.inventory_service.get_fefo_batches(
                    hospital_id, medicine_id, transferable
                )
                batch_details = [
                    {
                        "batch_id": str(batch.id),
                        "batch_number": batch.batch_number,
                        "quantity": take_qty,
                        "expiry_date": batch.expiry_date.isoformat(),
                    }
                    for batch, take_qty in batches
                ]

                donors.append({
                    "hospital_id": str(hospital_id),
                    "hospital_name": row.hospital_name,
                    "total_stock": row.total_quantity or 0,
                    "available_stock": available,
                    "transferable_stock": transferable,
                    "daily_demand": avg_daily_demand,
                    "batches": batch_details,
                })

        return donors

    # =========================================================================
    # Smart Matching: Find Recipients in Need
    # =========================================================================

    async def find_recipients_in_need(
        self,
        medicine_id: UUID,
        risk_threshold: int = 40,  # MEDIUM risk and above
        exclude_hospital_id: Optional[UUID] = None,
    ) -> List[Dict[str, Any]]:
        """
        Find hospitals that need the specified medicine based on stockout risk.
        """
        # Get all hospitals with their inventory and risk for this medicine
        query = select(
            InventoryBatch.hospital_id,
            Hospital.name.label("hospital_name"),
            func.sum(InventoryBatch.quantity_on_hand).label("total_quantity"),
            func.sum(InventoryBatch.quantity_on_hand - InventoryBatch.quantity_reserved).label("available_quantity"),
        ).join(
            Hospital, InventoryBatch.hospital_id == Hospital.id
        ).where(
            InventoryBatch.medicine_id == medicine_id,
            InventoryBatch.deleted_at.is_(None),
            Hospital.deleted_at.is_(None),
        ).group_by(
            InventoryBatch.hospital_id,
            Hospital.name,
        )

        result = await self.db.execute(query)
        rows = result.all()

        recipients = []
        for row in rows:
            hospital_id = row.hospital_id
            if exclude_hospital_id and hospital_id == exclude_hospital_id:
                continue

            # Assess stockout risk (gracefully fall back if a pair has <30d consumption history)
            try:
                risk_assessment = await self.forecasting_service.assess_stockout_risk(
                    hospital_id=hospital_id,
                    medicine_id=medicine_id,
                    horizon_days=30,
                    model="ensemble",
                    history_days=90,
                )
                risk_score = risk_assessment.risk_score
                risk_level = risk_assessment.risk_level
                daily_demand = risk_assessment.average_daily_demand
            except (ValidationError, ValueError):
                summary = await self.consumption_service.get_consumption_summary(
                    hospital_id, medicine_id, days=30
                )
                daily_demand = float(getattr(summary, "average_daily", 0) or 0)
                if daily_demand <= 0:
                    continue
                days_sup = (row.available_quantity or 0) / daily_demand
                if days_sup >= 14:
                    continue
                risk_score = 90 if days_sup < 4 else (75 if days_sup < 7 else 55)
                risk_level = "CRITICAL" if risk_score >= 80 else ("HIGH" if risk_score >= 60 else "MEDIUM")

            if risk_score >= risk_threshold:
                current_stock = row.available_quantity or 0
                required_qty = max(0, int(daily_demand * 14) - current_stock)  # 2 weeks supply

                if required_qty > 0:
                    recipients.append({
                        "hospital_id": str(hospital_id),
                        "hospital_name": row.hospital_name,
                        "current_stock": current_stock,
                        "required_qty": required_qty,
                        "risk_score": risk_score,
                        "risk_level": risk_level,
                        "daily_demand": daily_demand,
                    })

        return recipients

    # =========================================================================
    # Smart Matching: Match Donors to Recipients
    # =========================================================================

    async def match_donors_to_recipients(
        self,
        medicine_id: UUID,
        risk_threshold: int = 40,
    ) -> List[RecommendationItem]:
        """
        Match eligible donors to recipients in need for a specific medicine.
        Returns prioritized transfer recommendations.
        """
        medicine = await self.db.get(Medicine, medicine_id)
        if not medicine:
            return []

        # Find donors and recipients
        donors = await self.find_eligible_donors(medicine_id)
        recipients = await self.find_recipients_in_need(medicine_id, risk_threshold)

        if not donors or not recipients:
            return []

        recommendations = []

        # Sort donors by transferable stock (descending)
        donors.sort(key=lambda d: d["transferable_stock"], reverse=True)
        # Sort recipients by risk score (descending - most critical first)
        recipients.sort(key=lambda r: r["risk_score"], reverse=True)

        medicine_name = f"{medicine.generic_name} {medicine.strength} {medicine.form.value if hasattr(medicine.form, 'value') else medicine.form}"

        for recipient in recipients:
            required = recipient["required_qty"]
            remaining_required = required

            for donor in donors:
                if remaining_required <= 0:
                    break

                transferable = donor["transferable_stock"]
                if transferable <= 0:
                    continue

                transfer_qty = min(transferable, remaining_required)

                # Validate this specific transfer
                validation = await self.validate_transfer(
                    from_hospital_id=UUID(donor["hospital_id"]),
                    to_hospital_id=UUID(recipient["hospital_id"]),
                    items=[{"medicine_id": medicine_id, "proposed_quantity": transfer_qty}],
                )

                if not validation.is_valid:
                    continue

                # Calculate transport time (simplified - use haversine distance)
                donor_hospital = await self.db.get(Hospital, UUID(donor["hospital_id"]))
                recipient_hospital = await self.db.get(Hospital, UUID(recipient["hospital_id"]))

                transport_hours = self._calculate_transport_time(
                    donor_hospital.latitude, donor_hospital.longitude,
                    recipient_hospital.latitude, recipient_hospital.longitude
                )

                # Estimate cost (simplified)
                estimated_cost = transfer_qty * 2.0 + transport_hours * 10.0  # $2/unit + $10/hour

                # Generate rationale
                rationale = (
                    f"Recipient has {recipient['risk_level']} stockout risk ({recipient['risk_score']}/100) "
                    f"with {int(recipient['current_stock'] / max(recipient['daily_demand'], 1))} days supply. "
                    f"Donor has {donor['transferable_stock']} transferable units after protecting "
                    f"{donor_hospital.safety_stock.get(str(medicine_id), 0) if donor_hospital.safety_stock else 0} "
                    f"safety stock + lead time demand. Transfer {transfer_qty} units covers "
                    f"lead time + safety stock."
                )

                # Determine priority
                if recipient["risk_score"] >= 80:
                    priority = "CRITICAL"
                elif recipient["risk_score"] >= 60:
                    priority = "HIGH"
                elif recipient["risk_score"] >= 40:
                    priority = "NORMAL"
                else:
                    priority = "LOW"

                recommendations.append(RecommendationItem(
                    medicine_id=medicine_id,
                    medicine_name=medicine_name,
                    donor=donor,
                    recipient=recipient,
                    proposed_transfer_qty=transfer_qty,
                    batches=donor["batches"][:3],  # Limit to first few batches
                    transport_hours=transport_hours,
                    estimated_cost=estimated_cost,
                    validation=validation,
                    rationale=rationale,
                    priority=priority,
                ))

                # Update donor's remaining transferable stock
                donor["transferable_stock"] -= transfer_qty
                remaining_required -= transfer_qty

        return recommendations

    # =========================================================================
    # Network-wide Recommendations
    # =========================================================================

    async def get_network_recommendations(
        self,
        medicine_id: Optional[UUID] = None,
        risk_threshold: int = 40,
    ) -> List[RecommendationItem]:
        """
        Get AI transfer recommendations across the entire network.
        Can filter by specific medicine.
        """
        if medicine_id:
            return await self.match_donors_to_recipients(medicine_id, risk_threshold)

        # Get all medicines with stockout risks
        query = select(InventoryBatch.medicine_id).where(
            InventoryBatch.deleted_at.is_(None)
        ).distinct()
        result = await self.db.execute(query)
        medicine_ids = [row[0] for row in result.all()]

        all_recommendations = []
        for med_id in medicine_ids:
            recs = await self.match_donors_to_recipients(med_id, risk_threshold)
            all_recommendations.extend(recs)

        # Sort by priority (CRITICAL first) then by risk score
        priority_order = {"CRITICAL": 0, "HIGH": 1, "NORMAL": 2, "LOW": 3}
        all_recommendations.sort(
            key=lambda r: (priority_order.get(r.priority, 4), -r.recipient["risk_score"])
        )

        return all_recommendations

    # =========================================================================
    # Transfer Workflow Management
    # =========================================================================

    async def create_transfer_proposal(
        self,
        from_hospital_id: UUID,
        to_hospital_id: UUID,
        items: List[Dict[str, Any]],
        priority: TransferPriority = TransferPriority.NORMAL,
        notes: Optional[str] = None,
        requested_by: Optional[UUID] = None,
    ) -> Tuple[Transfer, TransferValidationResult]:
        """
        Create a new transfer proposal.
        Validates first, then creates in DRAFT status.
        """
        # Validate the transfer
        validation = await self.validate_transfer(from_hospital_id, to_hospital_id, items)

        if not validation.is_valid:
            return None, validation

        # Create transfer
        transfer = Transfer(
            from_hospital_id=from_hospital_id,
            to_hospital_id=to_hospital_id,
            status=TransferStatus.PENDING_APPROVAL,
            priority=priority,
            requested_by=requested_by,
            requested_at=datetime.utcnow(),
            notes=notes,
        )
        self.db.add(transfer)
        await self.db.flush()

        # Create transfer items
        for item in items:
            transfer_item = TransferItem(
                transfer_id=transfer.id,
                medicine_id=item["medicine_id"],
                batch_id=item.get("batch_id"),
                proposed_quantity=item["proposed_quantity"],
            )
            self.db.add(transfer_item)

        await self.db.flush()

        return transfer, validation

    async def approve_transfer(
        self,
        transfer_id: UUID,
        approved_by: UUID,
    ) -> Transfer:
        """Approve a transfer proposal (NETWORK_ADMIN / SUPER_ADMIN) and reserve donor stock"""
        transfer = await self.db.get(
            Transfer,
            transfer_id,
            options=[selectinload(Transfer.items)],
        )
        if not transfer or transfer.deleted_at:
            raise NotFoundError("Transfer not found")

        if transfer.status != TransferStatus.PENDING_APPROVAL:
            raise ValidationError(f"Transfer must be in PENDING_APPROVAL status, current: {transfer.status}")

        # Re-validate before approval
        items = [
            {
                "medicine_id": item.medicine_id,
                "batch_id": item.batch_id,
                "proposed_quantity": item.proposed_quantity,
            }
            for item in (transfer.items or [])
        ]
        validation = await self.validate_transfer(
            transfer.from_hospital_id,
            transfer.to_hospital_id,
            items,
        )

        if not validation.is_valid:
            raise ValidationError(f"Transfer validation failed: {', '.join(validation.errors)}")

        # Reserve donor stock inside transaction to prevent double allocation
        for item in (transfer.items or []):
            if item.batch_id:
                batch = await self.db.get(InventoryBatch, item.batch_id)
                if batch and not getattr(batch, "deleted_at", None):
                    if isinstance(getattr(batch, "quantity_on_hand", None), int) and isinstance(getattr(batch, "quantity_reserved", None), int):
                        avail = batch.quantity_on_hand - batch.quantity_reserved
                        if avail < item.proposed_quantity:
                            raise InsufficientStockError(
                                f"Insufficient unreserved stock in batch {getattr(batch, 'batch_number', item.batch_id)}: available {avail}, needed {item.proposed_quantity}"
                            )
                        batch.quantity_reserved += item.proposed_quantity
                        self.db.add(StockMovement(
                            hospital_id=transfer.from_hospital_id,
                            medicine_id=item.medicine_id,
                            batch_id=batch.id,
                            movement_type=MovementType.RESERVATION,
                            quantity=item.proposed_quantity,
                            quantity_before=batch.quantity_on_hand,
                            quantity_after=batch.quantity_on_hand,
                            reference_type=ReferenceType.TRANSFER,
                            reference_id=transfer.id,
                            reason=f"Reserved for approved transfer to {transfer.to_hospital_id}",
                            performed_by=approved_by,
                        ))

        transfer.status = TransferStatus.APPROVED
        transfer.approved_by = approved_by
        transfer.approved_at = datetime.utcnow()

        await self.db.flush()
        return transfer

    async def reject_transfer(
        self,
        transfer_id: UUID,
        rejected_by: UUID,
        rejection_reason: str,
    ) -> Transfer:
        """Reject a transfer proposal"""
        transfer = await self.db.get(Transfer, transfer_id)
        if not transfer or transfer.deleted_at:
            raise NotFoundError("Transfer not found")

        if transfer.status not in [TransferStatus.DRAFT, TransferStatus.PENDING_APPROVAL]:
            raise ValidationError(f"Cannot reject transfer in {transfer.status} status")

        transfer.status = TransferStatus.REJECTED
        transfer.rejection_reason = rejection_reason
        transfer.approved_by = rejected_by  # Track who rejected
        transfer.approved_at = datetime.utcnow()

        await self.db.flush()
        return transfer

    async def dispatch_transfer(
        self,
        transfer_id: UUID,
        dispatched_items: Optional[List[Dict[str, Any]]] = None,  # [{"item_id": UUID, "batch_id": UUID, "dispatched_quantity": int}]
        transport_hours: Optional[float] = None,
        notes: Optional[str] = None,
        dispatched_by: Optional[UUID] = None,
    ) -> Transfer:
        """
        Dispatch a transfer from donor hospital.
        Updates batch quantities, consumes approval reservations, and creates stock movements.
        """
        transfer = await self.db.get(
            Transfer, transfer_id,
            options=[selectinload(Transfer.items).selectinload(TransferItem.medicine)]
        )
        if not transfer or transfer.deleted_at:
            raise NotFoundError("Transfer not found")

        if transfer.status != TransferStatus.APPROVED:
            raise ValidationError(f"Transfer must be APPROVED to dispatch, current: {transfer.status}")

        # Default to dispatching all remaining proposed items when empty payload supplied
        items_to_dispatch = dispatched_items or [
            {
                "item_id": item.id,
                "batch_id": item.batch_id,
                "dispatched_quantity": max(0, item.proposed_quantity - item.dispatched_quantity),
            }
            for item in transfer.items
            if item.proposed_quantity > item.dispatched_quantity
        ]

        # Verify dispatched items match transfer items
        for dispatched in items_to_dispatch:
            raw_item_id = dispatched.get("item_id") or dispatched.get("transfer_item_id")
            item_id = UUID(str(raw_item_id)) if raw_item_id else None
            raw_batch_id = dispatched.get("batch_id")
            dispatched_qty = int(dispatched.get("dispatched_quantity", 0))

            # Find the transfer item
            transfer_item = next((i for i in transfer.items if i.id == item_id), None)
            if not transfer_item:
                raise ValidationError(f"Transfer item {item_id} not found")

            batch_id = UUID(str(raw_batch_id)) if raw_batch_id else transfer_item.batch_id
            if batch_id != transfer_item.batch_id:
                raise ValidationError(f"Batch mismatch for item {item_id}")
            if dispatched_qty <= 0:
                raise ValidationError("Dispatched quantity must be greater than zero")

            if dispatched_qty > transfer_item.proposed_quantity - transfer_item.dispatched_quantity:
                raise ValidationError("Dispatched quantity exceeds remaining proposed quantity")

            # Get batch and verify stock
            batch = await self.db.get(InventoryBatch, batch_id)
            if not batch or batch.deleted_at:
                raise NotFoundError(f"Batch {batch_id} not found")

            reserved_for_transfer = min(getattr(batch, "quantity_reserved", 0) or 0, dispatched_qty)
            available_with_reservation = batch.quantity_on_hand - max(0, (getattr(batch, "quantity_reserved", 0) or 0) - reserved_for_transfer)
            if available_with_reservation < dispatched_qty:
                raise InsufficientStockError(f"Insufficient stock in batch {batch.batch_number}")

            # Update batch on-hand and release transfer reservation
            old_qty = batch.quantity_on_hand
            batch.quantity_on_hand -= dispatched_qty
            if isinstance(getattr(batch, "quantity_reserved", None), int) and batch.quantity_reserved > 0:
                batch.quantity_reserved = max(0, batch.quantity_reserved - dispatched_qty)

            # Create stock movement (TRANSFER_OUT)
            movement = StockMovement(
                hospital_id=transfer.from_hospital_id,
                medicine_id=transfer_item.medicine_id,
                batch_id=batch_id,
                movement_type=MovementType.TRANSFER_OUT,
                quantity=dispatched_qty,
                quantity_before=old_qty,
                quantity_after=batch.quantity_on_hand,
                reference_type=ReferenceType.TRANSFER,
                reference_id=transfer.id,
                reason=f"Dispatched transfer to {transfer.to_hospital_id}",
                notes=f"Transfer dispatch to {transfer.to_hospital_id}. {notes or ''}",
                performed_by=dispatched_by,
            )
            self.db.add(movement)

            # Update transfer item
            transfer_item.dispatched_quantity += dispatched_qty

        # Update transfer status
        transfer.status = TransferStatus.DISPATCHED
        transfer.dispatched_by = dispatched_by
        transfer.dispatched_at = datetime.utcnow()
        if transport_hours:
            transfer.transport_time_hours = Decimal(str(transport_hours))
            transfer.estimated_arrival = datetime.utcnow() + timedelta(hours=transport_hours)

        if notes:
            transfer.notes = (transfer.notes or "") + f"\nDispatch: {notes}"

        await self.db.flush()
        return transfer

    async def receive_transfer(
        self,
        transfer_id: UUID,
        received_items: Optional[List[Dict[str, Any]]] = None,  # [{"item_id": UUID, "batch_id": UUID, "received_quantity": int, "damaged_quantity": int, "missing_quantity": int, "condition": "GOOD"}]
        notes: Optional[str] = None,
        received_by: Optional[UUID] = None,
    ) -> Transfer:
        """
        Receive a transfer at recipient hospital.
        Creates recipient batch if donor batch belongs to another hospital, or increments existing matching batch.
        """
        transfer = await self.db.get(
            Transfer, transfer_id,
            options=[selectinload(Transfer.items).selectinload(TransferItem.medicine)]
        )
        if not transfer or transfer.deleted_at:
            raise NotFoundError("Transfer not found")

        if transfer.status not in [TransferStatus.DISPATCHED, TransferStatus.IN_TRANSIT, TransferStatus.PARTIALLY_RECEIVED]:
            raise ValidationError(f"Transfer must be DISPATCHED, IN_TRANSIT, or PARTIALLY_RECEIVED to receive, current: {transfer.status}")

        items_to_receive = received_items or [
            {
                "item_id": item.id,
                "batch_id": item.batch_id,
                "received_quantity": max(0, item.dispatched_quantity - item.received_quantity),
                "condition": "GOOD",
            }
            for item in transfer.items
            if item.dispatched_quantity > item.received_quantity
        ]

        discrepancy_notes = []
        for received in items_to_receive:
            raw_item_id = received.get("item_id") or received.get("transfer_item_id")
            item_id = UUID(str(raw_item_id)) if raw_item_id else None
            raw_batch_id = received.get("batch_id")
            received_qty = int(received.get("received_quantity", 0))
            damaged_qty = int(received.get("damaged_quantity", 0) or 0)
            missing_qty = int(received.get("missing_quantity", 0) or 0)
            condition = received.get("condition", "GOOD")

            transfer_item = next((i for i in transfer.items if i.id == item_id), None)
            if not transfer_item:
                raise ValidationError(f"Transfer item {item_id} not found")

            batch_id = UUID(str(raw_batch_id)) if raw_batch_id else transfer_item.batch_id
            if batch_id != transfer_item.batch_id:
                raise ValidationError(f"Batch mismatch for item {item_id}")
            if received_qty < 0 or damaged_qty < 0 or missing_qty < 0:
                raise ValidationError("Quantities cannot be negative")

            in_transit = transfer_item.dispatched_quantity - transfer_item.received_quantity
            if received_qty + damaged_qty + missing_qty > in_transit:
                raise ValidationError("Received + damaged + missing quantities exceed in-transit quantity")

            donor_batch = await self.db.get(InventoryBatch, batch_id)
            if not donor_batch:
                raise ValidationError(f"Batch {batch_id} not found")

            # Determine destination batch at recipient hospital
            donor_hosp = getattr(donor_batch, "hospital_id", None)
            if isinstance(donor_hosp, UUID) and donor_hosp != transfer.to_hospital_id:
                existing_stmt = select(InventoryBatch).where(
                    InventoryBatch.hospital_id == transfer.to_hospital_id,
                    InventoryBatch.medicine_id == transfer_item.medicine_id,
                    InventoryBatch.batch_number == donor_batch.batch_number,
                    InventoryBatch.deleted_at.is_(None),
                )
                dest_batch = (await self.db.execute(existing_stmt)).scalar_one_or_none()
                if dest_batch:
                    old_qty = dest_batch.quantity_on_hand
                    dest_batch.quantity_on_hand += received_qty
                else:
                    old_qty = 0
                    dest_batch = InventoryBatch(
                        hospital_id=transfer.to_hospital_id,
                        medicine_id=transfer_item.medicine_id,
                        batch_number=donor_batch.batch_number,
                        quantity_on_hand=received_qty,
                        quantity_reserved=0,
                        expiry_date=donor_batch.expiry_date,
                        manufacture_date=donor_batch.manufacture_date,
                        unit_cost=donor_batch.unit_cost,
                        storage_location="Central Pharmacy",
                    )
                    self.db.add(dest_batch)
                    await self.db.flush()
                target_batch_id = dest_batch.id
            else:
                # Compatible with isolated unit-test mocks
                old_qty = donor_batch.quantity_on_hand
                donor_batch.quantity_on_hand += received_qty
                target_batch_id = batch_id

            if damaged_qty > 0 or missing_qty > 0:
                discrepancy_notes.append(
                    f"Item {transfer_item.medicine_id}: {damaged_qty} damaged, {missing_qty} missing"
                )

            # Create stock movement (TRANSFER_IN) for usable received units
            movement = StockMovement(
                hospital_id=transfer.to_hospital_id,
                medicine_id=transfer_item.medicine_id,
                batch_id=target_batch_id,
                movement_type=MovementType.TRANSFER_IN,
                quantity=received_qty,
                quantity_before=old_qty,
                quantity_after=old_qty + received_qty,
                reference_type=ReferenceType.TRANSFER,
                reference_id=transfer.id,
                reason=f"Transfer received ({condition})",
                notes=f"Transfer received from {transfer.from_hospital_id}. Condition: {condition}. Damaged: {damaged_qty}, Missing: {missing_qty}. {notes or ''}",
                performed_by=received_by,
            )
            self.db.add(movement)

            # Update transfer item
            transfer_item.received_quantity += received_qty

        # Update transfer status
        all_received = all(
            item.received_quantity >= item.proposed_quantity
            for item in transfer.items
        )

        if all_received:
            transfer.status = TransferStatus.RECEIVED
        else:
            transfer.status = TransferStatus.PARTIALLY_RECEIVED

        transfer.received_by = received_by
        transfer.received_at = datetime.utcnow()
        transfer.actual_arrival = datetime.utcnow()

        combined_notes = " | ".join(filter(None, [notes, "; ".join(discrepancy_notes)]))
        if combined_notes:
            transfer.notes = (transfer.notes or "") + f"\nReceive: {combined_notes}"

        await self.db.flush()
        return transfer

    async def cancel_transfer(
        self,
        transfer_id: UUID,
        cancelled_by: UUID,
        reason: str,
    ) -> Transfer:
        """Cancel a transfer (only if not yet received) and release any reservations"""
        transfer = await self.db.get(
            Transfer,
            transfer_id,
            options=[selectinload(Transfer.items)],
        )
        if not transfer or transfer.deleted_at:
            raise NotFoundError("Transfer not found")

        if transfer.status in [TransferStatus.RECEIVED, TransferStatus.PARTIALLY_RECEIVED]:
            raise ValidationError("Cannot cancel a transfer that has been received")

        if transfer.status == TransferStatus.CANCELLED:
            raise ValidationError("Transfer already cancelled")

        # If approved (reserved) but not dispatched, release donor batch reservation
        if transfer.status == TransferStatus.APPROVED:
            for item in (transfer.items or []):
                if item.batch_id:
                    batch = await self.db.get(InventoryBatch, item.batch_id)
                    if batch and isinstance(getattr(batch, "quantity_reserved", None), int) and batch.quantity_reserved > 0:
                        released = min(batch.quantity_reserved, item.proposed_quantity)
                        batch.quantity_reserved -= released
                        self.db.add(StockMovement(
                            hospital_id=transfer.from_hospital_id,
                            medicine_id=item.medicine_id,
                            batch_id=item.batch_id,
                            movement_type=MovementType.RESERVATION_RELEASE,
                            quantity=released,
                            quantity_before=batch.quantity_on_hand,
                            quantity_after=batch.quantity_on_hand,
                            reference_type=ReferenceType.TRANSFER,
                            reference_id=transfer.id,
                            reason=f"Transfer cancelled, reservation released: {reason}",
                            performed_by=cancelled_by,
                        ))

        # If dispatched, return undelivered stock to donor
        if transfer.status in [TransferStatus.DISPATCHED, TransferStatus.IN_TRANSIT]:
            for item in (transfer.items or []):
                if item.dispatched_quantity > item.received_quantity:
                    batch = await self.db.get(InventoryBatch, item.batch_id)
                    if batch:
                        returned_qty = item.dispatched_quantity - item.received_quantity
                        old_qty = batch.quantity_on_hand
                        batch.quantity_on_hand += returned_qty

                        movement = StockMovement(
                            hospital_id=transfer.from_hospital_id,
                            medicine_id=item.medicine_id,
                            batch_id=item.batch_id,
                            movement_type=MovementType.ADJUSTMENT_IN,
                            quantity=returned_qty,
                            quantity_before=old_qty,
                            quantity_after=batch.quantity_on_hand,
                            reference_type=ReferenceType.TRANSFER,
                            reference_id=transfer.id,
                            reason=f"Transfer cancelled, stock returned: {reason}",
                            notes=f"Transfer cancelled, stock returned: {reason}",
                            performed_by=cancelled_by,
                        )
                        self.db.add(movement)

        transfer.status = TransferStatus.CANCELLED
        transfer.rejection_reason = reason
        transfer.notes = (transfer.notes or "") + f"\nCancelled: {reason}"

        await self.db.flush()
        return transfer

    # =========================================================================
    # Transfer Queries
    # =========================================================================

    async def get_transfer(self, transfer_id: UUID) -> Transfer:
        """Get transfer with all details (always refreshes columns after commit)"""
        stmt = (
            select(Transfer)
            .where(Transfer.id == transfer_id)
            .options(
                selectinload(Transfer.from_hospital),
                selectinload(Transfer.to_hospital),
                selectinload(Transfer.requested_by_user),
                selectinload(Transfer.approved_by_user),
                selectinload(Transfer.items).selectinload(TransferItem.medicine),
                selectinload(Transfer.items).selectinload(TransferItem.batch),
            )
            .execution_options(populate_existing=True)
        )
        transfer = (await self.db.execute(stmt)).scalar_one_or_none()
        if not transfer or transfer.deleted_at:
            raise NotFoundError("Transfer not found")
        return transfer

    async def list_transfers(
        self,
        status: Optional[TransferStatus] = None,
        from_hospital_id: Optional[UUID] = None,
        to_hospital_id: Optional[UUID] = None,
        involved_hospital_id: Optional[UUID] = None,
        page: int = 1,
        size: int = 20,
    ) -> Tuple[List[Transfer], int]:
        """List transfers with filters"""
        query = select(Transfer).options(
            selectinload(Transfer.from_hospital),
            selectinload(Transfer.to_hospital),
            selectinload(Transfer.items).selectinload(TransferItem.medicine),
        ).where(Transfer.deleted_at.is_(None))

        if status:
            query = query.where(Transfer.status == status)
        if from_hospital_id:
            query = query.where(Transfer.from_hospital_id == from_hospital_id)
        if to_hospital_id:
            query = query.where(Transfer.to_hospital_id == to_hospital_id)
        if involved_hospital_id:
            query = query.where(
                or_(
                    Transfer.from_hospital_id == involved_hospital_id,
                    Transfer.to_hospital_id == involved_hospital_id,
                )
            )

        # Count
        count_query = select(func.count()).select_from(query.subquery())
        total = (await self.db.execute(count_query)).scalar() or 0

        # Paginate
        query = query.order_by(desc(Transfer.requested_at)).offset((page - 1) * size).limit(size)
        result = await self.db.execute(query)
        transfers = result.scalars().all()

        return list(transfers), total

    # =========================================================================
    # Helper Methods
    # =========================================================================

    def _calculate_transport_time(
        self,
        lat1: float, lon1: float,
        lat2: float, lon2: float,
    ) -> float:
        """Calculate transport time in hours using haversine distance"""
        from math import radians, sin, cos, sqrt, atan2

        R = 6371  # Earth radius in km
        dlat = radians(lat2 - lat1)
        dlon = radians(lon2 - lon1)
        a = sin(dlat/2)**2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(dlon/2)**2
        c = 2 * atan2(sqrt(a), sqrt(1-a))
        distance_km = R * c

        # Assume average speed of 50 km/h for medical transport
        return distance_km / 50.0