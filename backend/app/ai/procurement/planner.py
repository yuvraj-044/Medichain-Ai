"""
Procurement Planner

Deterministic algorithms for procurement planning:
- Reorder point calculation
- Safety stock calculation
- Lead time demand prediction
- Economic Order Quantity (EOQ)
- Procurement urgency classification
"""

from typing import List, Dict, Any, Optional, Tuple
from uuid import UUID
from datetime import date, datetime
from dataclasses import dataclass, field
from enum import Enum
import math
from decimal import Decimal

from app.models.hospital import Hospital
from app.models.medicine import Medicine
from app.models.inventory import InventoryBatch
from app.models.procurement import Supplier


# Z-score lookup table for common service levels (avoids scipy dependency at runtime)
# z = norm.ppf(service_level)
_Z_SCORE_TABLE = {
    0.50: 0.000,
    0.55: 0.126,
    0.60: 0.253,
    0.65: 0.385,
    0.70: 0.524,
    0.75: 0.674,
    0.80: 0.842,
    0.85: 1.036,
    0.90: 1.282,
    0.92: 1.405,
    0.93: 1.476,
    0.94: 1.555,
    0.95: 1.645,
    0.96: 1.751,
    0.97: 1.881,
    0.975: 1.960,
    0.98: 2.054,
    0.99: 2.326,
    0.995: 2.576,
    0.999: 3.090,
}


def _get_z_score(service_level: float) -> float:
    """
    Get z-score for a given service level using linear interpolation.

    Args:
        service_level: Desired service level (0.5 to 0.999)

    Returns:
        Corresponding z-score
    """
    # Clamp to valid range
    sl = max(0.50, min(0.999, service_level))

    # Exact match
    if sl in _Z_SCORE_TABLE:
        return _Z_SCORE_TABLE[sl]

    # Linear interpolation between two closest points
    keys = sorted(_Z_SCORE_TABLE.keys())
    for i, k in enumerate(keys):
        if k > sl:
            k_lower = keys[i - 1]
            k_upper = k
            z_lower = _Z_SCORE_TABLE[k_lower]
            z_upper = _Z_SCORE_TABLE[k_upper]
            # Linear interpolation
            ratio = (sl - k_lower) / (k_upper - k_lower)
            return z_lower + ratio * (z_upper - z_lower)

    # Should not reach here, but fallback
    return _Z_SCORE_TABLE[0.999]


class ProcurementUrgency(str, Enum):
    """Procurement urgency levels"""
    ROUTINE = "ROUTINE"           # Normal procurement cycle
    STANDARD = "STANDARD"         # Within lead time window
    EXPEDITED = "EXPEDITED"       # Below safety stock, need soon
    URGENT = "URGENT"             # Critical shortage imminent
    EMERGENCY = "EMERGENCY"       # Stockout or near stockout


class ProcurementStrategy(str, Enum):
    """Procurement strategy types"""
    FULL_PURCHASE = "FULL_PURCHASE"             # Scenario A: Buy full requirement
    REDISTRIBUTE_THEN_PURCHASE = "REDISTRIBUTE_THEN_PURCHASE"  # Scenario B: Transfer first, buy remainder


@dataclass
class ReorderPointResult:
    """Result of reorder point calculation"""
    reorder_point: int
    lead_time_demand: float
    safety_stock: int
    service_level_adjustment: float
    formula_used: str = "ROP = Lead Time Demand + Safety Stock + Service Level Adjustment"


@dataclass
class SafetyStockResult:
    """Result of safety stock calculation"""
    safety_stock: int
    demand_std: float
    lead_time_days: int
    service_level: float
    z_score: float
    formula_used: str = "SS = z * σ * √L"


@dataclass
class EOQResult:
    """Result of Economic Order Quantity calculation"""
    eoq: int
    annual_demand: float
    ordering_cost: float
    holding_cost_rate: float
    unit_cost: float
    formula_used: str = "EOQ = √(2 * D * S / H)"


@dataclass
class LeadTimeDemandResult:
    """Predicted demand during lead time"""
    total_demand: float
    daily_demand: float
    lead_time_days: int
    demand_distribution: List[Tuple[float, float]]  # (mean, std) per day
    confidence_interval: Tuple[float, float]  # 95% CI


@dataclass
class ProcurementRecommendation:
    """Complete procurement recommendation for a hospital-medicine pair"""
    hospital_id: UUID
    hospital_name: str
    medicine_id: UUID
    medicine_name: str
    current_stock: int
    available_stock: int
    daily_demand: float
    lead_time_days: int
    safety_stock: int
    reorder_point: int
    projected_stock_at_lead_time: float
    predicted_lead_time_demand: LeadTimeDemandResult
    eoq: int
    suggested_quantity: int
    urgency: ProcurementUrgency
    priority_score: int  # 0-100
    unit_cost: Optional[float]
    total_estimated_cost: float
    supplier_id: Optional[UUID]
    supplier_name: Optional[str]
    supplier_lead_time_days: int
    supplier_min_order_qty: Optional[int]
    expected_delivery_date: date
    rationale: str
    generated_at: datetime = field(default_factory=datetime.utcnow)


@dataclass
class ProcurementComparison:
    """Comparison between Scenario A (Full Purchase) and Scenario B (Redistribute + Purchase)"""
    hospital_id: UUID
    medicine_id: UUID
    medicine_name: str
    original_shortage: int  # Full requirement without redistribution

    # Scenario A: Full Purchase
    scenario_a_purchase_qty: int
    scenario_a_cost: float
    scenario_a_supplier: Optional[str]
    scenario_a_delivery_date: date

    # Scenario B: Redistribute First
    transferable_stock: int
    scenario_b_purchase_qty: int  # Remaining after redistribution
    scenario_b_cost: float
    scenario_b_supplier: Optional[str]
    scenario_b_delivery_date: date
    estimated_transfer_cost: float
    total_scenario_b_cost: float  # transfer + purchase

    # Comparison
    cost_difference: float  # A - B (positive = B is cheaper)
    recommended_strategy: ProcurementStrategy
    reason: str

    # Redistribution details
    donor_hospitals: List[Dict[str, Any]] = field(default_factory=list)


class ProcurementPlanner:
    """
    Deterministic procurement planning algorithms.

    All calculations are explainable and use actual historical data.
    """

    # Configuration defaults
    DEFAULT_SERVICE_LEVEL = 0.95
    DEFAULT_HOLDING_COST_RATE = 0.20  # 20% annual
    DEFAULT_ORDERING_COST = 50.0
    DEFAULT_DEMAND_CV = 0.3  # Coefficient of variation estimate

    def __init__(
        self,
        service_level: float = DEFAULT_SERVICE_LEVEL,
        holding_cost_rate: float = DEFAULT_HOLDING_COST_RATE,
        ordering_cost: float = DEFAULT_ORDERING_COST,
        demand_cv: float = DEFAULT_DEMAND_CV,
    ):
        self.service_level = service_level
        self.holding_cost_rate = holding_cost_rate
        self.ordering_cost = ordering_cost
        self.demand_cv = demand_cv

    # =========================================================================
    # Reorder Point Calculation
    # =========================================================================

    def calculate_reorder_point(
        self,
        daily_demand: float,
        lead_time_days: int,
        safety_stock: int,
    ) -> ReorderPointResult:
        """
        Calculate reorder point with safety stock and service level adjustment.

        ROP = Lead Time Demand + Safety Stock + Service Level Adjustment

        Where Service Level Adjustment = z * σ_d * √L
        """
        lead_time_demand = daily_demand * lead_time_days

        # Demand variability
        demand_std = daily_demand * self.demand_cv

        # Z-score for service level
        z_score = _get_z_score(self.service_level)

        # Service level adjustment (safety stock for variability during lead time)
        service_level_adjustment = z_score * demand_std * math.sqrt(lead_time_days)

        reorder_point = int(math.ceil(lead_time_demand + safety_stock + service_level_adjustment))

        return ReorderPointResult(
            reorder_point=reorder_point,
            lead_time_demand=lead_time_demand,
            safety_stock=safety_stock,
            service_level_adjustment=service_level_adjustment,
        )

    # =========================================================================
    # Safety Stock Calculation
    # =========================================================================

    def calculate_safety_stock(
        self,
        daily_demand: float,
        lead_time_days: int,
        service_level: Optional[float] = None,
        demand_std: Optional[float] = None,
    ) -> SafetyStockResult:
        """
        Calculate safety stock based on demand variability and service level.

        SS = z * σ_d * √L

        Where:
        - z = z-score for desired service level
        - σ_d = standard deviation of daily demand
        - L = lead time in days
        """
        sl = service_level or self.service_level
        std = demand_std or (daily_demand * self.demand_cv)

        z_score = _get_z_score(sl)

        safety_stock = int(math.ceil(z_score * std * math.sqrt(lead_time_days)))

        return SafetyStockResult(
            safety_stock=safety_stock,
            demand_std=std,
            lead_time_days=lead_time_days,
            service_level=sl,
            z_score=z_score,
        )

    # =========================================================================
    # Lead Time Demand Prediction
    # =========================================================================

    def predict_lead_time_demand(
        self,
        daily_demand: float,
        lead_time_days: int,
        demand_history: Optional[List[float]] = None,
    ) -> LeadTimeDemandResult:
        """
        Predict total demand during lead time with confidence intervals.

        Uses historical demand distribution to estimate variability.
        """
        total_demand = daily_demand * lead_time_days

        # Estimate demand standard deviation
        if demand_history and len(demand_history) > 1:
            import numpy as np
            demand_std = float(np.std(demand_history))
        else:
            demand_std = daily_demand * self.demand_cv

        # Build per-day distribution
        daily_dist = [(daily_demand, demand_std)] * lead_time_days

        # 95% CI for total demand
        total_std = demand_std * math.sqrt(lead_time_days)
        z_95 = 1.96
        ci_lower = max(0, total_demand - z_95 * total_std)
        ci_upper = total_demand + z_95 * total_std

        return LeadTimeDemandResult(
            total_demand=total_demand,
            daily_demand=daily_demand,
            lead_time_days=lead_time_days,
            demand_distribution=daily_dist,
            confidence_interval=(ci_lower, ci_upper),
        )

    # =========================================================================
    # Economic Order Quantity
    # =========================================================================

    def calculate_eoq(
        self,
        annual_demand: float,
        ordering_cost: Optional[float] = None,
        holding_cost_rate: Optional[float] = None,
        unit_cost: Optional[float] = None,
    ) -> EOQResult:
        """
        Calculate Economic Order Quantity.

        EOQ = √(2 * D * S / H)

        Where:
        - D = Annual demand
        - S = Ordering cost per order
        - H = Holding cost per unit per year = unit_cost * holding_cost_rate
        """
        S = ordering_cost or self.ordering_cost
        H_rate = holding_cost_rate or self.holding_cost_rate
        uc = unit_cost or 1.0

        H = uc * H_rate

        if H <= 0:
            # Fallback: monthly order quantity
            eoq = max(1, int(annual_demand / 12))
        else:
            eoq = max(1, int(math.sqrt(2 * annual_demand * S / H)))

        return EOQResult(
            eoq=eoq,
            annual_demand=annual_demand,
            ordering_cost=S,
            holding_cost_rate=H_rate,
            unit_cost=uc,
        )

    # =========================================================================
    # Urgency Classification
    # =========================================================================

    def classify_urgency(
        self,
        current_stock: int,
        available_stock: int,
        daily_demand: float,
        lead_time_days: int,
        safety_stock: int,
        reorder_point: int,
    ) -> Tuple[ProcurementUrgency, int]:
        """
        Classify procurement urgency based on stock levels.

        Returns (urgency_level, priority_score 0-100)
        """
        days_of_supply = available_stock / daily_demand if daily_demand > 0 else float('inf')
        projected_at_lead_time = available_stock - (daily_demand * lead_time_days)

        # Emergency: Already at or below safety stock, stockout imminent
        if available_stock <= safety_stock:
            if projected_at_lead_time <= 0:
                return ProcurementUrgency.EMERGENCY, 100
            return ProcurementUrgency.URGENT, 85

        # Urgent: Below reorder point
        if available_stock <= reorder_point:
            return ProcurementUrgency.EXPEDITED, 70

        # Standard: Within lead time window of reorder
        if available_stock <= reorder_point + (daily_demand * lead_time_days):
            return ProcurementUrgency.STANDARD, 50

        # Routine: Normal procurement cycle
        return ProcurementUrgency.ROUTINE, 25

    # =========================================================================
    # Full Procurement Recommendation
    # =========================================================================

    def generate_recommendation(
        self,
        hospital: Hospital,
        medicine: Medicine,
        current_stock: int,
        available_stock: int,
        daily_demand: float,
        safety_stock: int,
        lead_time_days: int,
        unit_cost: Optional[float] = None,
        supplier: Optional[Supplier] = None,
        demand_history: Optional[List[float]] = None,
    ) -> ProcurementRecommendation:
        """
        Generate complete procurement recommendation.
        """
        # Calculate safety stock if not provided
        if safety_stock == 0:
            safety_result = self.calculate_safety_stock(daily_demand, lead_time_days)
            safety_stock = safety_result.safety_stock

        # Reorder point
        rop_result = self.calculate_reorder_point(daily_demand, lead_time_days, safety_stock)
        reorder_point = rop_result.reorder_point

        # Lead time demand prediction
        lead_time_demand = self.predict_lead_time_demand(daily_demand, lead_time_days, demand_history)

        # Projected stock at lead time
        projected_stock = available_stock - lead_time_demand.total_demand

        # EOQ
        annual_demand = daily_demand * 365
        eoq_result = self.calculate_eoq(
            annual_demand=annual_demand,
            unit_cost=unit_cost,
        )
        eoq = eoq_result.eoq

        # Suggested quantity: max of EOQ and deficit
        deficit = int(math.ceil(lead_time_demand.total_demand + safety_stock - available_stock))
        deficit = max(deficit, 1)
        suggested_qty = max(eoq, deficit)

        # Urgency
        urgency, priority_score = self.classify_urgency(
            current_stock, available_stock, daily_demand,
            lead_time_days, safety_stock, reorder_point
        )

        # Supplier info
        supplier_id = supplier.id if supplier else None
        supplier_name = supplier.name if supplier else None
        supplier_lead_time = supplier.lead_time_days if supplier else lead_time_days
        supplier_min_qty = supplier.minimum_order_value if supplier else None
        if supplier_min_qty and unit_cost:
            supplier_min_qty = int(math.ceil(supplier_min_qty / unit_cost))

        # Expected delivery
        expected_delivery = date.today()
        from datetime import timedelta
        expected_delivery += timedelta(days=supplier_lead_time)

        # Total cost
        total_cost = suggested_qty * (unit_cost or 0)

        # Rationale
        rationale = self._generate_rationale(
            hospital.name, medicine.generic_name, medicine.strength,
            available_stock, daily_demand, lead_time_days, safety_stock,
            reorder_point, urgency, suggested_qty, eoq, supplier_name
        )

        return ProcurementRecommendation(
            hospital_id=hospital.id,
            hospital_name=hospital.name,
            medicine_id=medicine.id,
            medicine_name=f"{medicine.generic_name} {medicine.strength}",
            current_stock=current_stock,
            available_stock=available_stock,
            daily_demand=daily_demand,
            lead_time_days=lead_time_days,
            safety_stock=safety_stock,
            reorder_point=reorder_point,
            projected_stock_at_lead_time=projected_stock,
            predicted_lead_time_demand=lead_time_demand,
            eoq=eoq,
            suggested_quantity=suggested_qty,
            urgency=urgency,
            priority_score=priority_score,
            unit_cost=unit_cost,
            total_estimated_cost=total_cost,
            supplier_id=supplier_id,
            supplier_name=supplier_name,
            supplier_lead_time_days=supplier_lead_time,
            supplier_min_order_qty=supplier_min_qty,
            expected_delivery_date=expected_delivery,
            rationale=rationale,
        )

    def _generate_rationale(
        self,
        hospital_name: str,
        medicine_name: str,
        strength: str,
        available_stock: int,
        daily_demand: float,
        lead_time_days: int,
        safety_stock: int,
        reorder_point: int,
        urgency: ProcurementUrgency,
        suggested_qty: int,
        eoq: int,
        supplier_name: Optional[str],
    ) -> str:
        """Generate human-readable rationale for the recommendation."""
        days_supply = available_stock / daily_demand if daily_demand > 0 else float('inf')
        lead_time_demand = daily_demand * lead_time_days

        rationale = (
            f"Procurement recommendation for {medicine_name} {strength} at {hospital_name}:\n"
            f"- Current available stock: {available_stock} units\n"
            f"- Average daily demand: {daily_demand:.1f} units/day\n"
            f"- Lead time: {lead_time_days} days\n"
            f"- Lead time demand: {lead_time_demand:.1f} units\n"
            f"- Safety stock: {safety_stock} units\n"
            f"- Reorder point: {reorder_point} units\n"
            f"- Days of supply: {days_supply:.1f} days\n"
            f"- Urgency: {urgency.value}\n"
            f"- EOQ: {eoq} units\n"
            f"- Suggested order quantity: {suggested_qty} units\n"
        )

        if supplier_name:
            rationale += f"- Preferred supplier: {supplier_name}\n"

        if urgency in [ProcurementUrgency.URGENT, ProcurementUrgency.EMERGENCY]:
            rationale += "⚠️ URGENT: Stockout risk is critical. Expedite procurement."
        elif urgency == ProcurementUrgency.EXPEDITED:
            rationale += "⚠️ WARNING: Stock below reorder point. Order soon."
        elif urgency == ProcurementUrgency.STANDARD:
            rationale += "📋 Standard: Plan procurement within lead time window."
        else:
            rationale += "✅ Routine: Normal procurement cycle."

        return rationale


# Convenience functions for simple use cases

def calculate_reorder_point_simple(
    daily_demand: float,
    lead_time_days: int,
    safety_stock: int,
    service_level: float = 0.95,
    demand_cv: float = 0.3,
) -> int:
    """Simple reorder point calculation."""
    planner = ProcurementPlanner(service_level=service_level, demand_cv=demand_cv)
    return planner.calculate_reorder_point(daily_demand, lead_time_days, safety_stock).reorder_point


def calculate_eoq_simple(
    annual_demand: float,
    ordering_cost: float = 50.0,
    holding_cost_rate: float = 0.2,
    unit_cost: float = 1.0,
) -> int:
    """Simple EOQ calculation."""
    planner = ProcurementPlanner(ordering_cost=ordering_cost, holding_cost_rate=holding_cost_rate)
    return planner.calculate_eoq(annual_demand, unit_cost=unit_cost).eoq


def predict_lead_time_demand_simple(
    daily_demand: float,
    lead_time_days: int,
    demand_history: Optional[List[float]] = None,
) -> Tuple[float, Tuple[float, float]]:
    """Simple lead time demand prediction with 95% CI."""
    planner = ProcurementPlanner()
    result = planner.predict_lead_time_demand(daily_demand, lead_time_days, demand_history)
    return result.total_demand, result.confidence_interval