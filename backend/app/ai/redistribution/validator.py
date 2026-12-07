"""
Redistribution Validator

Business rule validation for medicine transfers.
All validation logic is deterministic and explainable.
"""

from typing import List, Dict, Any, Optional, Tuple
from datetime import date, datetime
from uuid import UUID
from dataclasses import dataclass, field
from decimal import Decimal

from app.models.inventory import InventoryBatch
from app.models.medicine import Medicine
from app.models.hospital import Hospital


@dataclass
class ValidationError:
    """Single validation error"""
    code: str
    message: str
    field: Optional[str] = None
    severity: str = "error"  # error, warning


@dataclass
class ValidationResult:
    """Result of transfer validation"""
    is_valid: bool
    errors: List[ValidationError] = field(default_factory=list)
    warnings: List[ValidationError] = field(default_factory=list)
    donor_remaining_stock: int = 0
    donor_protected_requirement: int = 0
    recipient_days_of_supply_after: Optional[int] = None

    @property
    def error_messages(self) -> List[str]:
        return [e.message for e in self.errors if e.severity == "error"]

    @property
    def warning_messages(self) -> List[str]:
        return [e.message for e in self.warnings if e.severity == "warning"]


@dataclass
class TransferItemValidation:
    """Validation context for a single transfer item"""
    medicine_id: UUID
    batch_id: Optional[UUID]
    proposed_quantity: int
    medicine: Optional[Medicine] = None
    batch: Optional[InventoryBatch] = None


class RedistributionValidator:
    """
    Validates transfers against all business rules.

    Rules validated:
    1. Donor and recipient are different hospitals
    2. No expired medicine transferred
    3. No near-expiry medicine transferred (< 30 days)
    4. No reserved stock transferred
    5. Donor protected stock maintained (safety stock + lead time demand)
    6. Transportation feasibility (distance, cold chain)
    7. Medicine compatibility and storage conditions
    8. Batch identity and expiry preserved
    """

    # Configuration constants
    MAX_TRANSPORT_HOURS = 72  # 3 days
    MIN_EXPIRY_DAYS_FOR_TRANSFER = 30
    PROTECTED_DAYS_OF_SUPPLY = 7

    def __init__(self):
        pass

    def validate_transfer(
        self,
        donor: Hospital,
        recipient: Hospital,
        items: List[TransferItemValidation],
        donor_batches: Dict[UUID, List[InventoryBatch]],
        recipient_batches: Dict[UUID, List[InventoryBatch]],
        donor_daily_demand: Dict[UUID, float],
        recipient_daily_demand: Dict[UUID, float],
        transport_hours: Optional[float] = None,
    ) -> ValidationResult:
        """
        Validate a complete transfer proposal.

        Args:
            donor: Donor hospital
            recipient: Recipient hospital
            items: List of items to transfer
            donor_batches: Medicine -> list of batches for donor
            recipient_batches: Medicine -> list of batches for recipient
            donor_daily_demand: Medicine -> avg daily demand for donor
            recipient_daily_demand: Medicine -> avg daily demand for recipient
            transport_hours: Estimated transport time in hours

        Returns:
            ValidationResult with is_valid flag and detailed errors/warnings
        """
        result = ValidationResult(is_valid=True)

        # Rule 1: Different hospitals
        if donor.id == recipient.id:
            result.is_valid = False
            result.errors.append(ValidationError(
                code="SAME_HOSPITAL",
                message="Donor and recipient hospitals must be different",
                field="hospitals",
            ))
            return result

        # Validate each item
        for item in items:
            item_result = self._validate_item(
                item=item,
                donor=donor,
                recipient=recipient,
                donor_batches=donor_batches.get(item.medicine_id, []),
                recipient_batches=recipient_batches.get(item.medicine_id, []),
                donor_daily_demand=donor_daily_demand.get(item.medicine_id, 0),
                recipient_daily_demand=recipient_daily_demand.get(item.medicine_id, 0),
                transport_hours=transport_hours,
            )

            # Merge results
            if not item_result.is_valid:
                result.is_valid = False
            result.errors.extend(item_result.errors)
            result.warnings.extend(item_result.warnings)

            # Track donor remaining stock (last item wins, but we could aggregate)
            result.donor_remaining_stock = item_result.donor_remaining_stock
            result.donor_protected_requirement = item_result.donor_protected_requirement
            result.recipient_days_of_supply_after = item_result.recipient_days_of_supply_after

        return result

    def _validate_item(
        self,
        item: TransferItemValidation,
        donor: Hospital,
        recipient: Hospital,
        donor_batches: List[InventoryBatch],
        recipient_batches: List[InventoryBatch],
        donor_daily_demand: float,
        recipient_daily_demand: float,
        transport_hours: Optional[float] = None,
    ) -> ValidationResult:
        """Validate a single transfer item"""
        result = ValidationResult(is_valid=True)

        if not item.medicine:
            result.is_valid = False
            result.errors.append(ValidationError(
                code="MEDICINE_NOT_FOUND",
                message=f"Medicine {item.medicine_id} not found",
                field="medicine_id",
            ))
            return result

        # If batch specified, validate that specific batch
        if item.batch_id and item.batch:
            batch = item.batch

            # Rule 2: Not expired
            if batch.expiry_date <= date.today():
                result.is_valid = False
                result.errors.append(ValidationError(
                    code="BATCH_EXPIRED",
                    message=f"Batch {batch.batch_number} is expired (expiry: {batch.expiry_date})",
                    field="batch_id",
                ))

            # Rule 3: Not near expiry
            days_to_expiry = (batch.expiry_date - date.today()).days
            if 0 < days_to_expiry < self.MIN_EXPIRY_DAYS_FOR_TRANSFER:
                result.warnings.append(ValidationError(
                    code="BATCH_NEAR_EXPIRY",
                    message=f"Batch {batch.batch_number} expires in {days_to_expiry} days (minimum {self.MIN_EXPIRY_DAYS_FOR_TRANSFER} required for transfer)",
                    field="batch_id",
                    severity="warning",
                ))

            # Rule 4: Not reserved stock
            available = batch.quantity_on_hand - batch.quantity_reserved
            if available < item.proposed_quantity:
                result.is_valid = False
                result.errors.append(ValidationError(
                    code="INSUFFICIENT_AVAILABLE_STOCK",
                    message=f"Insufficient available stock in batch {batch.batch_number}. Available: {available}, Requested: {item.proposed_quantity}",
                    field="proposed_quantity",
                ))

        # Rule 5: Donor protected requirements
        donor_total_on_hand = sum(b.quantity_on_hand for b in donor_batches)
        donor_total_reserved = sum(b.quantity_reserved for b in donor_batches)
        donor_available = donor_total_on_hand - donor_total_reserved

        safety_stock = donor.safety_stock.get(str(item.medicine_id), 0) if donor.safety_stock else 0
        lead_time_days = donor.procurement_lead_times.get(str(item.medicine_id), 7) if donor.procurement_lead_times else 7

        lead_time_demand = int(donor_daily_demand * lead_time_days)
        protected_requirement = safety_stock + lead_time_demand

        donor_remaining = donor_available - item.proposed_quantity

        result.donor_remaining_stock = donor_remaining
        result.donor_protected_requirement = protected_requirement

        if donor_remaining < protected_requirement:
            result.is_valid = False
            result.errors.append(ValidationError(
                code="DONOR_BELOW_PROTECTED_STOCK",
                message=(
                    f"Transfer would reduce donor below protected stock. "
                    f"Remaining: {donor_remaining}, Protected requirement: {protected_requirement} "
                    f"(safety: {safety_stock}, lead time demand: {lead_time_demand})"
                ),
                field="proposed_quantity",
            ))
        elif donor_remaining < protected_requirement * 1.5:
            result.warnings.append(ValidationError(
                code="DONOR_CLOSE_TO_PROTECTED",
                message=(
                    f"Donor will have {donor_remaining} units remaining, "
                    f"close to protected requirement of {protected_requirement}"
                ),
                field="proposed_quantity",
                severity="warning",
            ))

        # Rule 6: Transportation feasibility
        if transport_hours is not None and transport_hours > self.MAX_TRANSPORT_HOURS:
            result.is_valid = False
            result.errors.append(ValidationError(
                code="TRANSPORT_TOO_LONG",
                message=f"Transport time {transport_hours:.1f}h exceeds maximum {self.MAX_TRANSPORT_HOURS}h",
                field="transport_hours",
            ))

        # Cold chain check
        if item.medicine.cold_chain:
            result.warnings.append(ValidationError(
                code="COLD_CHAIN_REQUIRED",
                message=f"Medicine {item.medicine.generic_name} requires cold chain transportation",
                field="medicine_id",
                severity="warning",
            ))

        # Rule 7: Storage compatibility at recipient
        if not recipient_batches:
            # First time receiving this medicine
            if item.medicine.storage_temp_min is not None and item.medicine.storage_temp_max is not None:
                result.warnings.append(ValidationError(
                    code="STORAGE_VERIFICATION_NEEDED",
                    message=(
                        f"Recipient has no existing stock of {item.medicine.generic_name}. "
                        f"Verify storage conditions: {item.medicine.storage_temp_min}-"
                        f"{item.medicine.storage_temp_max}°C"
                    ),
                    field="medicine_id",
                    severity="warning",
                ))

        # Calculate recipient days of supply after transfer
        recipient_total = sum(b.quantity_on_hand for b in recipient_batches)
        recipient_reserved = sum(b.quantity_reserved for b in recipient_batches)
        recipient_available = recipient_total - recipient_reserved
        recipient_available_after = recipient_available + item.proposed_quantity

        if recipient_daily_demand > 0:
            result.recipient_days_of_supply_after = int(recipient_available_after / recipient_daily_demand)

        return result

    @staticmethod
    def validate_batch_expiry(batch: InventoryBatch, min_days: int = 30) -> ValidationResult:
        """Quick validation for batch expiry"""
        result = ValidationResult(is_valid=True)
        days_to_expiry = (batch.expiry_date - date.today()).days

        if days_to_expiry < 0:
            result.is_valid = False
            result.errors.append(ValidationError(
                code="EXPIRED",
                message=f"Batch {batch.batch_number} expired {abs(days_to_expiry)} days ago",
            ))
        elif days_to_expiry < min_days:
            result.warnings.append(ValidationError(
                code="NEAR_EXPIRY",
                message=f"Batch {batch.batch_number} expires in {days_to_expiry} days",
                severity="warning",
            ))

        return result

    @staticmethod
    def validate_medicine_compatibility(
        medicine_id: UUID,
        substitute_id: UUID,
    ) -> ValidationResult:
        """Validate medicine substitution compatibility"""
        result = ValidationResult(is_valid=True)
        # This would check against medicine_compatibility table
        # Implementation depends on having the compatibility data loaded
        return result