"""
Redistribution Matcher

Donor-recipient matching logic for medicine transfers.
Deterministic algorithms with explainable recommendations.
"""

from typing import List, Dict, Any, Optional, Tuple
from uuid import UUID
from datetime import date
from dataclasses import dataclass, field
from enum import Enum

from app.models.hospital import Hospital
from app.models.medicine import Medicine
from app.models.inventory import InventoryBatch
from app.ai.redistribution.validator import RedistributionValidator, TransferItemValidation


class PriorityLevel(str, Enum):
    """Transfer priority levels"""
    EMERGENCY = "EMERGENCY"
    CRITICAL = "CRITICAL"
    HIGH = "HIGH"
    NORMAL = "NORMAL"
    LOW = "LOW"


@dataclass
class DonorCandidate:
    """Hospital that can donate medicine"""
    hospital_id: UUID
    hospital_name: str
    total_stock: int
    available_stock: int
    transferable_stock: int
    daily_demand: float
    safety_stock: int
    lead_time_days: int
    protected_requirement: int
    batches: List[Dict[str, Any]] = field(default_factory=list)
    latitude: Optional[float] = None
    longitude: Optional[float] = None

    @property
    def surplus_ratio(self) -> float:
        """Ratio of transferable to protected stock"""
        if self.protected_requirement == 0:
            return float('inf')
        return self.transferable_stock / self.protected_requirement


@dataclass
class RecipientNeed:
    """Hospital that needs medicine"""
    hospital_id: UUID
    hospital_name: str
    current_stock: int
    available_stock: int
    required_qty: int
    risk_score: int
    risk_level: str
    daily_demand: float
    safety_stock: int
    lead_time_days: int
    days_of_supply: float
    latitude: Optional[float] = None
    longitude: Optional[float] = None


@dataclass
class TransferMatch:
    """A matched donor-recipient pair with transfer details"""
    medicine_id: UUID
    medicine_name: str
    donor: DonorCandidate
    recipient: RecipientNeed
    proposed_quantity: int
    selected_batches: List[Dict[str, Any]]
    transport_hours: float
    distance_km: float
    estimated_cost: float
    priority: PriorityLevel
    rationale: str
    validation_errors: List[str] = field(default_factory=list)
    validation_warnings: List[str] = field(default_factory=list)


class RedistributionMatcher:
    """
    Matches donors to recipients for medicine redistribution.

    Algorithm:
    1. Find all eligible donors (have transferable surplus)
    2. Find all recipients in need (above risk threshold)
    3. Sort recipients by risk score (highest first)
    4. For each recipient, find best donors (highest surplus, closest distance)
    5. Allocate quantities using FEFO batch selection
    6. Validate each match
    7. Generate rationale for each recommendation
    """

    def __init__(
        self,
        validator: Optional[RedistributionValidator] = None,
        max_transfers_per_recipient: int = 3,
        min_transfer_qty: int = 1,
    ):
        self.validator = validator or RedistributionValidator()
        self.max_transfers_per_recipient = max_transfers_per_recipient
        self.min_transfer_qty = min_transfer_qty

    def find_donors(
        self,
        medicine_id: UUID,
        medicine: Medicine,
        hospitals: List[Hospital],
        inventory: Dict[UUID, List[InventoryBatch]],
        daily_demand: Dict[UUID, float],
        exclude_hospital_id: Optional[UUID] = None,
        min_transferable: int = 10,
    ) -> List[DonorCandidate]:
        """
        Find hospitals eligible to donate a medicine.

        Args:
            medicine_id: Medicine to find donors for
            medicine: Medicine object
            hospitals: All hospitals
            inventory: Hospital -> list of batches
            daily_demand: Hospital -> avg daily demand
            exclude_hospital_id: Hospital to exclude (e.g., recipient)
            min_transferable: Minimum transferable quantity to consider

        Returns:
            List of donor candidates sorted by transferable qty (desc)
        """
        candidates = []

        for hospital in hospitals:
            if hospital.deleted_at:
                continue
            if exclude_hospital_id and hospital.id == exclude_hospital_id:
                continue

            batches = inventory.get(hospital.id, [])
            # Filter batches for this medicine
            med_batches = [b for b in batches if b.medicine_id == medicine_id and b.deleted_at is None]

            if not med_batches:
                continue

            total_on_hand = sum(b.quantity_on_hand for b in med_batches)
            total_reserved = sum(b.quantity_reserved for b in med_batches)
            available = total_on_hand - total_reserved

            if available < min_transferable:
                continue

            # Calculate protected requirement
            safety_stock = hospital.safety_stock.get(str(medicine_id), 0) if hospital.safety_stock else 0
            lead_time_days = hospital.procurement_lead_times.get(str(medicine_id), 7) if hospital.procurement_lead_times else 7
            avg_daily = daily_demand.get(hospital.id, 0)
            lead_time_demand = int(avg_daily * lead_time_days)
            protected = safety_stock + lead_time_demand

            transferable = available - protected

            if transferable < min_transferable:
                continue

            # Get batches in FEFO order with quantities we can take
            fefo_batches = self._select_batches_fefo(med_batches, transferable)

            candidates.append(DonorCandidate(
                hospital_id=hospital.id,
                hospital_name=hospital.name,
                total_stock=total_on_hand,
                available_stock=available,
                transferable_stock=transferable,
                daily_demand=avg_daily,
                safety_stock=safety_stock,
                lead_time_days=lead_time_days,
                protected_requirement=protected,
                batches=fefo_batches,
                latitude=hospital.latitude,
                longitude=hospital.longitude,
            ))

        # Sort by transferable qty (desc), then by surplus ratio (desc)
        candidates.sort(key=lambda c: (-c.transferable_stock, -c.surplus_ratio))
        return candidates

    def find_recipients(
        self,
        medicine_id: UUID,
        medicine: Medicine,
        hospitals: List[Hospital],
        inventory: Dict[UUID, List[InventoryBatch]],
        daily_demand: Dict[UUID, float],
        risk_scores: Dict[UUID, int],
        risk_threshold: int = 40,
        exclude_hospital_id: Optional[UUID] = None,
    ) -> List[RecipientNeed]:
        """
        Find hospitals in need of a medicine.

        Args:
            medicine_id: Medicine to find recipients for
            medicine: Medicine object
            hospitals: All hospitals
            inventory: Hospital -> list of batches
            daily_demand: Hospital -> avg daily demand
            risk_scores: Hospital -> stockout risk score (0-100)
            risk_threshold: Minimum risk score to consider
            exclude_hospital_id: Hospital to exclude (e.g., donor)

        Returns:
            List of recipients sorted by risk score (desc)
        """
        recipients = []

        for hospital in hospitals:
            if hospital.deleted_at:
                continue
            if exclude_hospital_id and hospital.id == exclude_hospital_id:
                continue

            risk_score = risk_scores.get(hospital.id, 0)
            if risk_score < risk_threshold:
                continue

            batches = inventory.get(hospital.id, [])
            med_batches = [b for b in batches if b.medicine_id == medicine_id and b.deleted_at is None]

            if not med_batches:
                # Hospital has zero stock - critical need
                current_stock = 0
                available_stock = 0
            else:
                current_stock = sum(b.quantity_on_hand for b in med_batches)
                available_stock = sum(b.quantity_on_hand - b.quantity_reserved for b in med_batches)

            avg_daily = daily_demand.get(hospital.id, 0)
            days_of_supply = available_stock / avg_daily if avg_daily > 0 else float('inf')

            # Calculate required quantity: lead time demand + safety stock - current available
            safety_stock = hospital.safety_stock.get(str(medicine_id), 0) if hospital.safety_stock else 0
            lead_time_days = hospital.procurement_lead_times.get(str(medicine_id), 7) if hospital.procurement_lead_times else 7
            required = int(avg_daily * lead_time_days) + safety_stock - available_stock
            required = max(required, 1)  # At least 1 unit

            # Determine risk level
            if risk_score >= 80:
                risk_level = "CRITICAL"
            elif risk_score >= 60:
                risk_level = "HIGH"
            elif risk_score >= 40:
                risk_level = "MEDIUM"
            elif risk_score >= 20:
                risk_level = "LOW"
            else:
                risk_level = "MINIMAL"

            recipients.append(RecipientNeed(
                hospital_id=hospital.id,
                hospital_name=hospital.name,
                current_stock=current_stock,
                available_stock=available_stock,
                required_qty=required,
                risk_score=risk_score,
                risk_level=risk_level,
                daily_demand=avg_daily,
                safety_stock=safety_stock,
                lead_time_days=lead_time_days,
                days_of_supply=days_of_supply,
                latitude=hospital.latitude,
                longitude=hospital.longitude,
            ))

        # Sort by risk score (desc), then by required qty (desc)
        recipients.sort(key=lambda r: (-r.risk_score, -r.required_qty))
        return recipients

    def match_donors_to_recipients(
        self,
        medicine_id: UUID,
        medicine: Medicine,
        donors: List[DonorCandidate],
        recipients: List[RecipientNeed],
    ) -> List[TransferMatch]:
        """
        Match donors to recipients to maximize coverage.

        Uses a greedy algorithm: serve highest-risk recipients first,
        using donors with most surplus and closest distance.
        """
        matches = []
        remaining_donors = {d.hospital_id: d for d in donors}

        for recipient in recipients:
            needed = recipient.required_qty
            recipient_matches = 0

            # Sort donors by: transferable qty (desc), distance (asc)
            available_donors = sorted(
                [d for d in remaining_donors.values() if d.transferable_stock > 0],
                key=lambda d: (-d.transferable_stock, self._distance(d, recipient))
            )

            for donor in available_donors:
                if needed <= 0:
                    break
                if recipient_matches >= self.max_transfers_per_recipient:
                    break

                transferable = donor.transferable_stock
                transfer_qty = min(transferable, needed)

                if transfer_qty < self.min_transfer_qty:
                    continue

                # Select batches using FEFO
                selected_batches = self._select_batches_fefo_from_candidate(donor, transfer_qty)

                if not selected_batches:
                    continue

                # Calculate transport
                distance_km = self._distance(donor, recipient)
                transport_hours = distance_km / 50.0  # 50 km/h average

                # Validate
                item = TransferItemValidation(
                    medicine_id=medicine_id,
                    batch_id=selected_batches[0]["batch_id"] if selected_batches else None,
                    proposed_quantity=transfer_qty,
                    medicine=medicine,
                    batch=None,  # Will be validated in validator
                )

                # Create temporary hospital objects for validation
                # In real usage, validator would use actual hospital objects
                donor_hospital = type('Hospital', (), {
                    'id': donor.hospital_id,
                    'name': donor.hospital_name,
                    'safety_stock': {str(medicine_id): donor.safety_stock},
                    'procurement_lead_times': {str(medicine_id): donor.lead_time_days},
                    'latitude': donor.latitude,
                    'longitude': donor.longitude,
                })()

                recipient_hospital = type('Hospital', (), {
                    'id': recipient.hospital_id,
                    'name': recipient.hospital_name,
                    'safety_stock': {str(medicine_id): recipient.safety_stock},
                    'procurement_lead_times': {str(medicine_id): recipient.lead_time_days},
                    'latitude': recipient.latitude,
                    'longitude': recipient.longitude,
                })()

                validation = self.validator.validate_transfer(
                    donor=donor_hospital,
                    recipient=recipient_hospital,
                    items=[item],
                    donor_batches={medicine_id: []},
                    recipient_batches={medicine_id: []},
                    donor_daily_demand={medicine_id: donor.daily_demand},
                    recipient_daily_demand={medicine_id: recipient.daily_demand},
                    transport_hours=transport_hours,
                )

                if not validation.is_valid:
                    continue

                # Estimate cost
                estimated_cost = transfer_qty * 2.0 + transport_hours * 10.0

                # Determine priority
                if recipient.risk_score >= 80:
                    priority = PriorityLevel.CRITICAL
                elif recipient.risk_score >= 60:
                    priority = PriorityLevel.HIGH
                elif recipient.risk_score >= 40:
                    priority = PriorityLevel.NORMAL
                else:
                    priority = PriorityLevel.LOW

                # Generate rationale
                rationale = self._generate_rationale(donor, recipient, transfer_qty, medicine)

                match = TransferMatch(
                    medicine_id=medicine_id,
                    medicine_name=f"{medicine.generic_name} {medicine.strength} {medicine.form.value if hasattr(medicine.form, 'value') else medicine.form}",
                    donor=donor,
                    recipient=recipient,
                    proposed_quantity=transfer_qty,
                    selected_batches=selected_batches,
                    transport_hours=transport_hours,
                    distance_km=distance_km,
                    estimated_cost=estimated_cost,
                    priority=priority,
                    rationale=rationale,
                    validation_warnings=validation.warning_messages,
                )

                matches.append(match)

                # Update donor's remaining transferable stock
                donor.transferable_stock -= transfer_qty
                needed -= transfer_qty
                recipient_matches += 1

        return matches

    def match_network(
        self,
        medicine_id: UUID,
        medicine: Medicine,
        hospitals: List[Hospital],
        inventory: Dict[UUID, List[InventoryBatch]],
        daily_demand: Dict[UUID, float],
        risk_scores: Dict[UUID, int],
        risk_threshold: int = 40,
    ) -> List[TransferMatch]:
        """
        Find all matches across the network for a medicine.
        """
        donors = self.find_donors(medicine_id, medicine, hospitals, inventory, daily_demand)
        recipients = self.find_recipients(medicine_id, medicine, hospitals, inventory, daily_demand, risk_scores, risk_threshold)

        return self.match_donors_to_recipients(medicine_id, medicine, donors, recipients)

    def _select_batches_fefo(
        self,
        batches: List[InventoryBatch],
        quantity_needed: int,
    ) -> List[Dict[str, Any]]:
        """Select batches in FEFO order to fulfill quantity"""
        # Sort by expiry date (earliest first)
        sorted_batches = sorted(batches, key=lambda b: b.expiry_date)

        selected = []
        remaining = quantity_needed

        for batch in sorted_batches:
            available = batch.quantity_on_hand - batch.quantity_reserved
            if available <= 0:
                continue

            take = min(available, remaining)
            selected.append({
                "batch_id": batch.id,
                "batch_number": batch.batch_number,
                "quantity": take,
                "expiry_date": batch.expiry_date,
            })
            remaining -= take

            if remaining <= 0:
                break

        return selected

    def _select_batches_fefo_from_candidate(
        self,
        donor: DonorCandidate,
        quantity_needed: int,
    ) -> List[Dict[str, Any]]:
        """Select batches from donor candidate's pre-sorted batches"""
        selected = []
        remaining = quantity_needed

        for batch_info in donor.batches:
            if remaining <= 0:
                break

            available = batch_info["quantity"]
            take = min(available, remaining)

            selected.append({
                "batch_id": batch_info["batch_id"],
                "batch_number": batch_info["batch_number"],
                "quantity": take,
                "expiry_date": batch_info["expiry_date"],
            })
            remaining -= take

        return selected

    def _distance(self, donor: DonorCandidate, recipient: RecipientNeed) -> float:
        """Calculate distance in km between donor and recipient"""
        if donor.latitude is None or donor.longitude is None:
            return 100.0  # Default if no coordinates
        if recipient.latitude is None or recipient.longitude is None:
            return 100.0

        return self._haversine_km(
            donor.latitude, donor.longitude,
            recipient.latitude, recipient.longitude
        )

    @staticmethod
    def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        """Haversine formula for distance between two points"""
        from math import radians, sin, cos, sqrt, atan2

        R = 6371  # Earth radius in km
        dlat = radians(lat2 - lat1)
        dlon = radians(lon2 - lon1)
        a = sin(dlat/2)**2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(dlon/2)**2
        c = 2 * atan2(sqrt(a), sqrt(1-a))
        return R * c

    def _generate_rationale(
        self,
        donor: DonorCandidate,
        recipient: RecipientNeed,
        transfer_qty: int,
        medicine: Medicine,
    ) -> str:
        """Generate human-readable rationale for the transfer"""
        return (
            f"Recipient {recipient.hospital_name} has {recipient.risk_level} stockout risk "
            f"({recipient.risk_score}/100) with {int(recipient.days_of_supply)} days supply. "
            f"Donor {donor.hospital_name} has {donor.transferable_stock} transferable units "
            f"after protecting {donor.protected_requirement} units "
            f"(safety: {donor.safety_stock}, lead time: {donor.lead_time_days}d × {donor.daily_demand:.1f}/day). "
            f"Transfer {transfer_qty} units of {medicine.generic_name} covers "
            f"{int(transfer_qty / max(recipient.daily_demand, 1))} days of demand."
        )