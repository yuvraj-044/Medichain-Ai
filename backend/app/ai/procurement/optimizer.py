"""
Procurement Optimizer

Deterministic algorithms for procurement optimization:
- Order consolidation by supplier
- Budget-constrained allocation
- Multi-hospital procurement planning
- Cost minimization with service level constraints
"""

from typing import List, Dict, Any, Optional, Tuple
from uuid import UUID
from datetime import date, datetime
from dataclasses import dataclass, field
from enum import Enum
from decimal import Decimal
import math

from app.models.hospital import Hospital
from app.models.medicine import Medicine
from app.models.procurement import Supplier
from app.ai.procurement.planner import (
    ProcurementPlanner,
    ProcurementRecommendation,
    ProcurementUrgency,
    ProcurementStrategy,
    ProcurementComparison,
)


@dataclass
class ConsolidatedOrder:
    """Consolidated order for a supplier"""
    supplier_id: UUID
    supplier_name: str
    items: List[ProcurementRecommendation]
    total_quantity: int
    total_cost: float
    minimum_order_value: Optional[float]
    meets_minimum_order: bool
    expected_delivery_date: date


@dataclass
class BudgetAllocationResult:
    """Result of budget-constrained procurement allocation"""
    allocated_items: List[ProcurementRecommendation]
    deferred_items: List[ProcurementRecommendation]
    total_allocated_cost: float
    total_deferred_cost: float
    budget: float
    budget_utilization: float


@dataclass
class MultiHospitalPlan:
    """Multi-hospital procurement plan"""
    hospital_plans: Dict[UUID, List[ProcurementRecommendation]]  # hospital_id -> recommendations
    consolidated_orders: List[ConsolidatedOrder]
    total_estimated_cost: float
    total_items: int
    by_priority: Dict[str, int]  # urgency -> count
    by_supplier: Dict[UUID, float]  # supplier_id -> cost
    generated_at: datetime = field(default_factory=datetime.utcnow)


class ProcurementOptimizer:
    """
    Deterministic procurement optimization algorithms.

    Features:
    - Consolidate orders by supplier for volume discounts
    - Budget-constrained allocation with priority-based selection
    - Multi-hospital planning with network-wide optimization
    - Scenario comparison: Full purchase vs Redistribute+Purchase
    """

    def __init__(
        self,
        planner: Optional[ProcurementPlanner] = None,
        min_order_buffer_pct: float = 0.1,  # 10% buffer for minimum orders
    ):
        self.planner = planner or ProcurementPlanner()
        self.min_order_buffer_pct = min_order_buffer_pct

    # =========================================================================
    # Order Consolidation
    # =========================================================================

    def consolidate_orders(
        self,
        recommendations: List[ProcurementRecommendation],
    ) -> List[ConsolidatedOrder]:
        """
        Consolidate procurement recommendations by supplier.

        Groups items by supplier to enable volume discounts and
        reduce ordering overhead.
        """
        # Group by supplier
        by_supplier: Dict[UUID, List[ProcurementRecommendation]] = {}
        no_supplier: List[ProcurementRecommendation] = []

        for rec in recommendations:
            if rec.supplier_id:
                if rec.supplier_id not in by_supplier:
                    by_supplier[rec.supplier_id] = []
                by_supplier[rec.supplier_id].append(rec)
            else:
                no_supplier.append(rec)

        # Create consolidated orders
        consolidated = []

        for supplier_id, items in by_supplier.items():
            # Get supplier info from first item
            first_item = items[0]
            supplier_name = first_item.supplier_name or "Unknown Supplier"
            min_order_qty = items[0].supplier_min_order_qty

            total_qty = sum(item.suggested_quantity for item in items)
            total_cost = sum(item.total_estimated_cost for item in items)
            earliest_delivery = min(item.expected_delivery_date for item in items)

            # Check minimum order
            meets_minimum = True
            if min_order_qty:
                # min_order_qty is already a quantity, not a value
                meets_minimum = total_qty >= min_order_qty * (1 - self.min_order_buffer_pct)

            consolidated.append(ConsolidatedOrder(
                supplier_id=supplier_id,
                supplier_name=supplier_name,
                items=items,
                total_quantity=total_qty,
                total_cost=total_cost,
                minimum_order_value=min_order_qty,
                meets_minimum_order=meets_minimum,
                expected_delivery_date=earliest_delivery,
            ))

        # Handle items without supplier (assign to preferred suppliers if possible)
        if no_supplier:
            # For now, create a "TBD" supplier group
            total_qty = sum(item.suggested_quantity for item in no_supplier)
            total_cost = sum(item.total_estimated_cost for item in no_supplier)
            earliest_delivery = min(item.expected_delivery_date for item in no_supplier)

            consolidated.append(ConsolidatedOrder(
                supplier_id=UUID(int=0),  # Special ID for TBD
                supplier_name="TBD - Supplier Selection Needed",
                items=no_supplier,
                total_quantity=total_qty,
                total_cost=total_cost,
                minimum_order_value=None,
                meets_minimum_order=True,
                expected_delivery_date=earliest_delivery,
            ))

        return consolidated

    # =========================================================================
    # Budget Allocation
    # =========================================================================

    def allocate_budget(
        self,
        recommendations: List[ProcurementRecommendation],
        budget: float,
    ) -> BudgetAllocationResult:
        """
        Allocate limited budget to procurement recommendations.

        Prioritizes by:
        1. Urgency (EMERGENCY > URGENT > EXPEDITED > STANDARD > ROUTINE)
        2. Priority score within urgency
        3. Cost-effectiveness (cost per unit of need met)
        """
        # Sort by urgency and priority
        urgency_order = {
            ProcurementUrgency.EMERGENCY: 5,
            ProcurementUrgency.URGENT: 4,
            ProcurementUrgency.EXPEDITED: 3,
            ProcurementUrgency.STANDARD: 2,
            ProcurementUrgency.ROUTINE: 1,
        }

        sorted_recs = sorted(
            recommendations,
            key=lambda r: (-urgency_order.get(r.urgency, 0), -r.priority_score, r.total_estimated_cost)
        )

        allocated = []
        deferred = []
        remaining_budget = budget

        for rec in sorted_recs:
            if rec.total_estimated_cost <= remaining_budget:
                allocated.append(rec)
                remaining_budget -= rec.total_estimated_cost
            else:
                # Try to allocate partial quantity if possible
                if rec.unit_cost and rec.unit_cost > 0:
                    max_qty = int(remaining_budget / rec.unit_cost)
                    if max_qty >= 1:
                        # Create partial allocation
                        partial_rec = self._create_partial_recommendation(rec, max_qty)
                        allocated.append(partial_rec)
                        remaining_budget -= partial_rec.total_estimated_cost
                        # Add remainder as deferred
                        remainder_qty = rec.suggested_quantity - max_qty
                        if remainder_qty > 0:
                            deferred_rec = self._create_partial_recommendation(rec, remainder_qty)
                            deferred.append(deferred_rec)
                    else:
                        deferred.append(rec)
                else:
                    deferred.append(rec)

        total_allocated = sum(r.total_estimated_cost for r in allocated)
        total_deferred = sum(r.total_estimated_cost for r in deferred)

        return BudgetAllocationResult(
            allocated_items=allocated,
            deferred_items=deferred,
            total_allocated_cost=total_allocated,
            total_deferred_cost=total_deferred,
            budget=budget,
            budget_utilization=total_allocated / budget if budget > 0 else 0.0,
        )

    def _create_partial_recommendation(
        self,
        rec: ProcurementRecommendation,
        quantity: int,
    ) -> ProcurementRecommendation:
        """Create a copy of recommendation with adjusted quantity."""
        # Create new instance with modified quantity
        new_rec = ProcurementRecommendation(
            hospital_id=rec.hospital_id,
            hospital_name=rec.hospital_name,
            medicine_id=rec.medicine_id,
            medicine_name=rec.medicine_name,
            current_stock=rec.current_stock,
            available_stock=rec.available_stock,
            daily_demand=rec.daily_demand,
            lead_time_days=rec.lead_time_days,
            safety_stock=rec.safety_stock,
            reorder_point=rec.reorder_point,
            projected_stock_at_lead_time=rec.projected_stock_at_lead_time,
            predicted_lead_time_demand=rec.predicted_lead_time_demand,
            eoq=rec.eoq,
            suggested_quantity=quantity,
            urgency=rec.urgency,
            priority_score=rec.priority_score,
            unit_cost=rec.unit_cost,
            total_estimated_cost=quantity * (rec.unit_cost or 0),
            supplier_id=rec.supplier_id,
            supplier_name=rec.supplier_name,
            supplier_lead_time_days=rec.supplier_lead_time_days,
            supplier_min_order_qty=rec.supplier_min_order_qty,
            expected_delivery_date=rec.expected_delivery_date,
            rationale=rec.rationale + f"\n[PARTIAL ALLOCATION: {quantity} of {rec.suggested_quantity}]",
            generated_at=rec.generated_at,
        )
        return new_rec

    # =========================================================================
    # Multi-Hospital Planning
    # =========================================================================

    def generate_multi_hospital_plan(
        self,
        hospitals: List[Hospital],
        medicines: List[Medicine],
        inventory_by_hospital: Dict[UUID, List],  # hospital_id -> inventory batches
        consumption_by_hospital: Dict[Tuple[UUID, UUID], List[float]],  # (hospital_id, medicine_id) -> daily consumption
        safety_stock_by_hospital: Dict[Tuple[UUID, UUID], int],  # (hospital_id, medicine_id) -> safety stock
        lead_times_by_hospital: Dict[Tuple[UUID, UUID], int],  # (hospital_id, medicine_id) -> lead time
        suppliers: List[Supplier],
        unit_costs: Dict[Tuple[UUID, UUID], float],  # (hospital_id, medicine_id) -> unit cost
    ) -> MultiHospitalPlan:
        """
        Generate consolidated procurement plan for multiple hospitals.
        """
        # Build supplier lookup
        supplier_lookup = {s.id: s for s in suppliers}

        # Generate recommendations for each hospital-medicine pair
        hospital_plans: Dict[UUID, List[ProcurementRecommendation]] = {}

        for hospital in hospitals:
            hospital_plans[hospital.id] = []

            for medicine in medicines:
                # Get data
                hospital_inventory = inventory_by_hospital.get(hospital.id, [])
                med_batches = [b for b in hospital_inventory if b.medicine_id == medicine.id]
                current_stock = sum(b.quantity_on_hand for b in med_batches)
                available_stock = sum(b.quantity_on_hand - b.quantity_reserved for b in med_batches)

                if current_stock == 0 and available_stock == 0:
                    # No stock at all - still generate recommendation if demand exists
                    pass

                daily_demand = self._get_avg_daily_demand(
                    consumption_by_hospital, hospital.id, medicine.id
                )

                if daily_demand == 0:
                    continue  # No demand, no procurement needed

                safety_stock = safety_stock_by_hospital.get((hospital.id, medicine.id), 0)
                lead_time = lead_times_by_hospital.get((hospital.id, medicine.id), 7)
                unit_cost = unit_costs.get((hospital.id, medicine.id))

                # Find supplier for this medicine
                supplier = self._find_supplier_for_medicine(medicine, suppliers)

                # Generate recommendation
                rec = self.planner.generate_recommendation(
                    hospital=hospital,
                    medicine=medicine,
                    current_stock=current_stock,
                    available_stock=available_stock,
                    daily_demand=daily_demand,
                    safety_stock=safety_stock,
                    lead_time_days=lead_time,
                    unit_cost=unit_cost,
                    supplier=supplier,
                )

                # Only include if procurement is needed
                if rec.projected_stock_at_lead_time < rec.safety_stock:
                    hospital_plans[hospital.id].append(rec)

        # Consolidate across all hospitals
        all_recommendations = []
        for recs in hospital_plans.values():
            all_recommendations.extend(recs)

        consolidated = self.consolidate_orders(all_recommendations)

        # Calculate totals
        total_cost = sum(r.total_estimated_cost for r in all_recommendations)
        total_items = len(all_recommendations)

        by_priority = {}
        for rec in all_recommendations:
            by_priority[rec.urgency.value] = by_priority.get(rec.urgency.value, 0) + 1

        by_supplier = {}
        for order in consolidated:
            if order.supplier_id != UUID(int=0):
                by_supplier[order.supplier_id] = by_supplier.get(order.supplier_id, 0) + order.total_cost

        return MultiHospitalPlan(
            hospital_plans=hospital_plans,
            consolidated_orders=consolidated,
            total_estimated_cost=total_cost,
            total_items=total_items,
            by_priority=by_priority,
            by_supplier=by_supplier,
        )

    def _get_avg_daily_demand(
        self,
        consumption_data: Dict[Tuple[UUID, UUID], List[float]],
        hospital_id: UUID,
        medicine_id: UUID,
    ) -> float:
        """Get average daily demand from consumption history."""
        history = consumption_data.get((hospital_id, medicine_id), [])
        if not history:
            return 0.0
        return sum(history) / len(history)

    def _find_supplier_for_medicine(
        self,
        medicine: Medicine,
        suppliers: List[Supplier],
    ) -> Optional[Supplier]:
        """Find preferred supplier for a medicine."""
        preferred = [s for s in suppliers if s.is_preferred and s.is_active]
        if preferred:
            return preferred[0]
        active = [s for s in suppliers if s.is_active]
        return active[0] if active else None

    # =========================================================================
    # Scenario Comparison: Full Purchase vs Redistribute+Purchase
    # =========================================================================

    def compare_procurement_strategies(
        self,
        hospital: Hospital,
        medicine: Medicine,
        current_stock: int,
        available_stock: int,
        daily_demand: float,
        safety_stock: int,
        lead_time_days: int,
        unit_cost: Optional[float],
        supplier: Optional[Supplier],
        transferable_from_network: int,  # Total stock available via redistribution
        transfer_cost_per_unit: float = 2.0,
        transport_hours: float = 24.0,
    ) -> ProcurementComparison:
        """
        Compare Scenario A (Full Purchase) vs Scenario B (Redistribute First).

        Scenario A: Purchase the complete shortage requirement
        Scenario B: Redistribute available stock first, purchase only remaining
        """
        # Calculate original shortage requirement
        lead_time_demand = daily_demand * lead_time_days
        original_shortage = int(math.ceil(lead_time_demand + safety_stock - available_stock))
        original_shortage = max(original_shortage, 0)

        # Scenario A: Full Purchase
        # Use planner to get full recommendation
        scenario_a_rec = self.planner.generate_recommendation(
            hospital=hospital,
            medicine=medicine,
            current_stock=current_stock,
            available_stock=available_stock,
            daily_demand=daily_demand,
            safety_stock=safety_stock,
            lead_time_days=lead_time_days,
            unit_cost=unit_cost,
            supplier=supplier,
        )

        scenario_a_qty = original_shortage
        scenario_a_cost = scenario_a_qty * (unit_cost or 0)
        scenario_a_supplier = supplier.name if supplier else "TBD"
        scenario_a_delivery = scenario_a_rec.expected_delivery_date

        # Scenario B: Redistribute + Purchase
        # Determine how much can be transferred
        transfer_qty = min(transferable_from_network, original_shortage)
        remaining_purchase = original_shortage - transfer_qty

        scenario_b_purchase_cost = remaining_purchase * (unit_cost or 0)
        scenario_b_transfer_cost = transfer_qty * transfer_cost_per_unit
        scenario_b_total_cost = scenario_b_purchase_cost + scenario_b_transfer_cost

        scenario_b_supplier = supplier.name if supplier and remaining_purchase > 0 else "N/A"
        scenario_b_delivery = scenario_a_rec.expected_delivery_date if remaining_purchase > 0 else date.today()

        # Cost difference (A - B, positive means B is cheaper)
        cost_difference = scenario_a_cost - scenario_b_total_cost

        # Determine recommended strategy
        if cost_difference > 0:
            recommended = ProcurementStrategy.REDISTRIBUTE_THEN_PURCHASE
            reason = (
                f"Redistribution saves ${cost_difference:.2f}. "
                f"Transfer {transfer_qty} units from network (cost: ${scenario_b_transfer_cost:.2f}) "
                f"and purchase {remaining_purchase} units (cost: ${scenario_b_purchase_cost:.2f}) "
                f"instead of purchasing all {original_shortage} units (cost: ${scenario_a_cost:.2f})."
            )
        else:
            recommended = ProcurementStrategy.FULL_PURCHASE
            reason = (
                f"Full purchase is more cost-effective. "
                f"Redistribution would cost ${abs(cost_difference):.2f} more. "
                f"Transfer cost per unit (${transfer_cost_per_unit:.2f}) exceeds savings."
            )

        # Build donor info (placeholder - would come from redistribution service)
        donor_hospitals = []
        if transfer_qty > 0:
            donor_hospitals.append({
                "note": f"Network can provide {transfer_qty} units via redistribution",
                "estimated_transfer_cost": scenario_b_transfer_cost,
            })

        return ProcurementComparison(
            hospital_id=hospital.id,
            medicine_id=medicine.id,
            medicine_name=f"{medicine.generic_name} {medicine.strength}",
            original_shortage=original_shortage,
            scenario_a_purchase_qty=scenario_a_qty,
            scenario_a_cost=scenario_a_cost,
            scenario_a_supplier=scenario_a_supplier,
            scenario_a_delivery_date=scenario_a_delivery,
            transferable_stock=transferable_from_network,
            scenario_b_purchase_qty=remaining_purchase,
            scenario_b_cost=scenario_b_purchase_cost,
            scenario_b_supplier=scenario_b_supplier,
            scenario_b_delivery_date=scenario_b_delivery,
            estimated_transfer_cost=scenario_b_transfer_cost,
            total_scenario_b_cost=scenario_b_total_cost,
            cost_difference=cost_difference,
            recommended_strategy=recommended,
            reason=reason,
            donor_hospitals=donor_hospitals,
        )


def consolidate_orders_simple(
    recommendations: List[ProcurementRecommendation],
) -> List[ConsolidatedOrder]:
    """Simple order consolidation."""
    optimizer = ProcurementOptimizer()
    return optimizer.consolidate_orders(recommendations)


def allocate_budget_simple(
    recommendations: List[ProcurementRecommendation],
    budget: float,
) -> BudgetAllocationResult:
    """Simple budget allocation."""
    optimizer = ProcurementOptimizer()
    return optimizer.allocate_budget(recommendations, budget)


def compare_strategies_simple(
    hospital: Hospital,
    medicine: Medicine,
    current_stock: int,
    available_stock: int,
    daily_demand: float,
    safety_stock: int,
    lead_time_days: int,
    unit_cost: float,
    transferable_stock: int,
) -> ProcurementComparison:
    """Simple strategy comparison."""
    optimizer = ProcurementOptimizer()
    return optimizer.compare_procurement_strategies(
        hospital=hospital,
        medicine=medicine,
        current_stock=current_stock,
        available_stock=available_stock,
        daily_demand=daily_demand,
        safety_stock=safety_stock,
        lead_time_days=lead_time_days,
        unit_cost=unit_cost,
        supplier=None,
        transferable_from_network=transferable_stock,
    )