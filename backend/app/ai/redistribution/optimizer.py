"""
Redistribution Optimizer

Deterministic allocation algorithm for medicine transfers.
Designed to be replaceable with OR-Tools optimization later.
"""

from typing import List, Dict, Any, Optional, Tuple
from uuid import UUID
from dataclasses import dataclass, field
from enum import Enum

from app.models.hospital import Hospital
from app.models.medicine import Medicine
from app.models.inventory import InventoryBatch
from app.ai.redistribution.matcher import (
    RedistributionMatcher,
    DonorCandidate,
    RecipientNeed,
    TransferMatch,
    PriorityLevel,
)
from app.ai.redistribution.validator import RedistributionValidator, TransferItemValidation


class OptimizationObjective(str, Enum):
    """Objective for optimization"""
    MAXIMIZE_COVERAGE = "maximize_coverage"  # Meet as much need as possible
    MINIMIZE_COST = "minimize_cost"  # Minimize transport cost
    MINIMIZE_DONORS = "minimize_donors"  # Use fewest donors
    BALANCE = "balance"  # Balanced approach


@dataclass
class OptimizationConfig:
    """Configuration for the optimizer"""
    objective: OptimizationObjective = OptimizationObjective.MAXIMIZE_COVERAGE
    max_transfers_per_recipient: int = 3
    max_transport_hours: float = 72.0
    min_expiry_days: int = 30
    protected_days_of_supply: int = 7
    min_transfer_qty: int = 1
    cost_per_unit: float = 2.0
    cost_per_transport_hour: float = 10.0
    use_or_tools: bool = False  # Future: enable OR-Tools


@dataclass
class OptimizedTransferPlan:
    """Result of optimization"""
    matches: List[TransferMatch]
    total_quantity_transferred: int
    total_recipients_served: int
    total_donors_used: int
    total_estimated_cost: float
    unmet_need: Dict[UUID, int]  # recipient_hospital_id -> unmet qty
    donor_utilization: Dict[UUID, float]  # donor_hospital_id -> % of transferable used
    recipient_coverage: Dict[UUID, float]  # recipient_hospital_id -> % of need met
    computation_time_ms: float
    solver_status: str = "OPTIMAL"


class RedistributionOptimizer:
    """
    Deterministic transfer allocation optimizer.

    Current implementation: Greedy algorithm with priority-based allocation.
    Future: Replace with OR-Tools MIP solver for global optimization.

    Algorithm:
    1. For each medicine, find donors and recipients
    2. Sort recipients by risk score (highest priority first)
    3. For each recipient, allocate from best donors
    4. Validate each allocation
    5. Track utilization and coverage
    """

    def __init__(
        self,
        config: Optional[OptimizationConfig] = None,
        matcher: Optional[RedistributionMatcher] = None,
        validator: Optional[RedistributionValidator] = None,
    ):
        self.config = config or OptimizationConfig()
        self.matcher = matcher or RedistributionMatcher(
            validator=validator,
            max_transfers_per_recipient=self.config.max_transfers_per_recipient,
            min_transfer_qty=self.config.min_transfer_qty,
        )
        self.validator = validator or RedistributionValidator()

    def optimize_single_medicine(
        self,
        medicine_id: UUID,
        medicine: Medicine,
        hospitals: List[Hospital],
        inventory: Dict[UUID, List[InventoryBatch]],
        daily_demand: Dict[UUID, float],
        risk_scores: Dict[UUID, int],
    ) -> OptimizedTransferPlan:
        """
        Optimize transfers for a single medicine across the network.

        Args:
            medicine_id: Medicine to optimize for
            medicine: Medicine object
            hospitals: All hospitals
            inventory: Hospital -> list of batches
            daily_demand: Hospital -> avg daily demand
            risk_scores: Hospital -> stockout risk score

        Returns:
            OptimizedTransferPlan with matches and metrics
        """
        import time
        start_time = time.perf_counter()

        # Find donors and recipients
        donors = self.matcher.find_donors(
            medicine_id=medicine_id,
            medicine=medicine,
            hospitals=hospitals,
            inventory=inventory,
            daily_demand=daily_demand,
        )

        recipients = self.matcher.find_recipients(
            medicine_id=medicine_id,
            medicine=medicine,
            hospitals=hospitals,
            inventory=inventory,
            daily_demand=daily_demand,
            risk_scores=risk_scores,
        )

        if not donors or not recipients:
            return OptimizedTransferPlan(
                matches=[],
                total_quantity_transferred=0,
                total_recipients_served=0,
                total_donors_used=0,
                total_estimated_cost=0.0,
                unmet_need={r.hospital_id: r.required_qty for r in recipients},
                donor_utilization={},
                recipient_coverage={},
                computation_time_ms=(time.perf_counter() - start_time) * 1000,
            )

        # Match donors to recipients
        matches = self.matcher.match_donors_to_recipients(
            medicine_id=medicine_id,
            medicine=medicine,
            donors=donors,
            recipients=recipients,
        )

        # Compute metrics
        total_qty = sum(m.proposed_quantity for m in matches)
        donors_used = len(set(m.donor.hospital_id for m in matches))
        recipients_served = len(set(m.recipient.hospital_id for m in matches))
        total_cost = sum(m.estimated_cost for m in matches)

        # Track unmet need
        unmet_need = {}
        for recipient in recipients:
            received = sum(m.proposed_quantity for m in matches if m.recipient.hospital_id == recipient.hospital_id)
            unmet = max(0, recipient.required_qty - received)
            if unmet > 0:
                unmet_need[recipient.hospital_id] = unmet

        # Track donor utilization
        donor_utilization = {}
        for donor in donors:
            used = sum(m.proposed_quantity for m in matches if m.donor.hospital_id == donor.hospital_id)
            if donor.transferable_stock > 0:
                donor_utilization[donor.hospital_id] = used / donor.transferable_stock
            else:
                donor_utilization[donor.hospital_id] = 0.0

        # Track recipient coverage
        recipient_coverage = {}
        for recipient in recipients:
            received = sum(m.proposed_quantity for m in matches if m.recipient.hospital_id == recipient.hospital_id)
            if recipient.required_qty > 0:
                recipient_coverage[recipient.hospital_id] = min(1.0, received / recipient.required_qty)
            else:
                recipient_coverage[recipient.hospital_id] = 1.0

        return OptimizedTransferPlan(
            matches=matches,
            total_quantity_transferred=total_qty,
            total_recipients_served=recipients_served,
            total_donors_used=donors_used,
            total_estimated_cost=total_cost,
            unmet_need=unmet_need,
            donor_utilization=donor_utilization,
            recipient_coverage=recipient_coverage,
            computation_time_ms=(time.perf_counter() - start_time) * 1000,
        )

    def optimize_network(
        self,
        medicines: List[Medicine],
        hospitals: List[Hospital],
        inventory: Dict[UUID, List[InventoryBatch]],
        daily_demand: Dict[Tuple[UUID, UUID], float],  # (hospital_id, medicine_id) -> demand
        risk_scores: Dict[Tuple[UUID, UUID], int],  # (hospital_id, medicine_id) -> risk
    ) -> List[OptimizedTransferPlan]:
        """
        Optimize transfers for all medicines across the network.

        Args:
            medicines: All medicines
            hospitals: All hospitals
            inventory: Hospital -> list of batches
            daily_demand: (hospital_id, medicine_id) -> avg daily demand
            risk_scores: (hospital_id, medicine_id) -> stockout risk score

        Returns:
            List of OptimizedTransferPlan, one per medicine
        """
        plans = []

        for medicine in medicines:
            # Filter data for this medicine
            med_demand = {h: d for (h, m), d in daily_demand.items() if m == medicine.id}
            med_risk = {h: r for (h, m), r in risk_scores.items() if m == medicine.id}

            plan = self.optimize_single_medicine(
                medicine_id=medicine.id,
                medicine=medicine,
                hospitals=hospitals,
                inventory=inventory,
                daily_demand=med_demand,
                risk_scores=med_risk,
            )
            plans.append(plan)

        return plans

    def optimize_for_recipient(
        self,
        medicine_id: UUID,
        medicine: Medicine,
        recipient_hospital_id: UUID,
        hospitals: List[Hospital],
        inventory: Dict[UUID, List[InventoryBatch]],
        daily_demand: Dict[UUID, float],
        risk_score: int,
    ) -> OptimizedTransferPlan:
        """
        Optimize transfers for a specific recipient hospital and medicine.
        Useful for targeted redistribution.
        """
        import time
        start_time = time.perf_counter()

        recipient_hospital = next((h for h in hospitals if h.id == recipient_hospital_id), None)
        if not recipient_hospital:
            return OptimizedTransferPlan(
                matches=[],
                total_quantity_transferred=0,
                total_recipients_served=0,
                total_donors_used=0,
                total_estimated_cost=0.0,
                unmet_need={recipient_hospital_id: 0},
                donor_utilization={},
                recipient_coverage={},
                computation_time_ms=(time.perf_counter() - start_time) * 1000,
            )

        # Find donors (excluding recipient)
        donors = self.matcher.find_donors(
            medicine_id=medicine_id,
            medicine=medicine,
            hospitals=hospitals,
            inventory=inventory,
            daily_demand=daily_demand,
            exclude_hospital_id=recipient_hospital_id,
        )

        # Create single recipient
        batches = inventory.get(recipient_hospital_id, [])
        med_batches = [b for b in batches if b.medicine_id == medicine_id and b.deleted_at is None]
        current_stock = sum(b.quantity_on_hand for b in med_batches)
        available_stock = sum(b.quantity_on_hand - b.quantity_reserved for b in med_batches)
        avg_daily = daily_demand.get(recipient_hospital_id, 0)

        safety_stock = recipient_hospital.safety_stock.get(str(medicine_id), 0) if recipient_hospital.safety_stock else 0
        lead_time_days = recipient_hospital.procurement_lead_times.get(str(medicine_id), 7) if recipient_hospital.procurement_lead_times else 7
        required = int(avg_daily * lead_time_days) + safety_stock - available_stock
        required = max(required, 1)

        recipient = self.matcher.find_recipients(
            medicine_id=medicine_id,
            medicine=medicine,
            hospitals=[recipient_hospital],
            inventory=inventory,
            daily_demand=daily_demand,
            risk_scores={recipient_hospital_id: risk_score},
            exclude_hospital_id=None,
        )[0] if required > 0 else None

        if not recipient or not donors:
            return OptimizedTransferPlan(
                matches=[],
                total_quantity_transferred=0,
                total_recipients_served=0,
                total_donors_used=0,
                total_estimated_cost=0.0,
                unmet_need={recipient_hospital_id: required if recipient else 0},
                donor_utilization={},
                recipient_coverage={recipient_hospital_id: 0.0} if recipient else {},
                computation_time_ms=(time.perf_counter() - start_time) * 1000,
            )

        matches = self.matcher.match_donors_to_recipients(
            medicine_id=medicine_id,
            medicine=medicine,
            donors=donors,
            recipients=[recipient],
        )

        total_qty = sum(m.proposed_quantity for m in matches)
        donors_used = len(set(m.donor.hospital_id for m in matches))
        total_cost = sum(m.estimated_cost for m in matches)

        unmet = max(0, required - total_qty)
        unmet_need = {recipient_hospital_id: unmet} if unmet > 0 else {}

        donor_utilization = {}
        for donor in donors:
            used = sum(m.proposed_quantity for m in matches if m.donor.hospital_id == donor.hospital_id)
            donor_utilization[donor.hospital_id] = used / donor.transferable_stock if donor.transferable_stock > 0 else 0.0

        return OptimizedTransferPlan(
            matches=matches,
            total_quantity_transferred=total_qty,
            total_recipients_served=1 if matches else 0,
            total_donors_used=donors_used,
            total_estimated_cost=total_cost,
            unmet_need=unmet_need,
            donor_utilization=donor_utilization,
            recipient_coverage={recipient_hospital_id: min(1.0, total_qty / required) if required > 0 else 1.0},
            computation_time_ms=(time.perf_counter() - start_time) * 1000,
        )

    # =========================================================================
    # Future: OR-Tools Integration
    # =========================================================================

    def _optimize_with_or_tools(
        self,
        medicine_id: UUID,
        medicine: Medicine,
        hospitals: List[Hospital],
        inventory: Dict[UUID, List[InventoryBatch]],
        daily_demand: Dict[UUID, float],
        risk_scores: Dict[UUID, int],
    ) -> OptimizedTransferPlan:
        """
        Placeholder for OR-Tools MIP optimization.

        When enabled (config.use_or_tools = True), this would formulate the problem as:
        - Variables: x_{d,r} = quantity transferred from donor d to recipient r
        - Objective: Maximize sum of coverage (or minimize cost)
        - Constraints:
          - For each donor: sum_r x_{d,r} <= transferable_d
          - For each recipient: sum_d x_{d,r} <= required_r
          - x_{d,r} >= 0
          - Transport time <= max_transport_hours
          - Batch expiry >= min_expiry_days
          - Donor remaining >= protected_requirement

        This is a transportation problem / minimum cost flow problem.
        """
        # TODO: Implement OR-Tools MIP solver
        # For now, fall back to greedy algorithm
        return self.optimize_single_medicine(
            medicine_id, medicine, hospitals, inventory, daily_demand, risk_scores
        )


# Convenience function for simple use cases
def optimize_transfer_allocation(
    donors: List[DonorCandidate],
    recipients: List[RecipientNeed],
    medicine_id: UUID,
    medicine: Medicine,
    config: Optional[OptimizationConfig] = None,
) -> OptimizedTransferPlan:
    """
    Simple function to optimize transfer allocation given pre-computed donors and recipients.
    """
    optimizer = RedistributionOptimizer(config=config)
    # This is a simplified version - in practice would use the full optimizer
    matches = optimizer.matcher.match_donors_to_recipients(
        medicine_id=medicine_id,
        medicine=medicine,
        donors=donors,
        recipients=recipients,
    )

    total_qty = sum(m.proposed_quantity for m in matches)
    donors_used = len(set(m.donor.hospital_id for m in matches))
    recipients_served = len(set(m.recipient.hospital_id for m in matches))
    total_cost = sum(m.estimated_cost for m in matches)

    unmet_need = {}
    for r in recipients:
        received = sum(m.proposed_quantity for m in matches if m.recipient.hospital_id == r.hospital_id)
        unmet = max(0, r.required_qty - received)
        if unmet > 0:
            unmet_need[r.hospital_id] = unmet

    donor_util = {}
    for d in donors:
        used = sum(m.proposed_quantity for m in matches if m.donor.hospital_id == d.hospital_id)
        donor_util[d.hospital_id] = used / d.transferable_stock if d.transferable_stock > 0 else 0.0

    recip_coverage = {}
    for r in recipients:
        received = sum(m.proposed_quantity for m in matches if m.recipient.hospital_id == r.hospital_id)
        recip_coverage[r.hospital_id] = min(1.0, received / r.required_qty) if r.required_qty > 0 else 1.0

    return OptimizedTransferPlan(
        matches=matches,
        total_quantity_transferred=total_qty,
        total_recipients_served=recipients_served,
        total_donors_used=donors_used,
        total_estimated_cost=total_cost,
        unmet_need=unmet_need,
        donor_utilization=donor_util,
        recipient_coverage=recip_coverage,
        computation_time_ms=0.0,
    )