"""
Procurement AI Package

Deterministic algorithms for intelligent procurement planning and optimization.
"""

from app.ai.procurement.planner import (
    ProcurementPlanner,
    ProcurementUrgency,
    ProcurementStrategy,
    ReorderPointResult,
    SafetyStockResult,
    EOQResult,
    LeadTimeDemandResult,
    ProcurementRecommendation,
    ProcurementComparison,
    calculate_reorder_point_simple,
    calculate_eoq_simple,
    predict_lead_time_demand_simple,
)

from app.ai.procurement.optimizer import (
    ProcurementOptimizer,
    ConsolidatedOrder,
    BudgetAllocationResult,
    MultiHospitalPlan,
    consolidate_orders_simple,
    allocate_budget_simple,
    compare_strategies_simple,
)

__all__ = [
    # Planner
    "ProcurementPlanner",
    "ProcurementUrgency",
    "ProcurementStrategy",
    "ReorderPointResult",
    "SafetyStockResult",
    "EOQResult",
    "LeadTimeDemandResult",
    "ProcurementRecommendation",
    "ProcurementComparison",
    "calculate_reorder_point_simple",
    "calculate_eoq_simple",
    "predict_lead_time_demand_simple",
    # Optimizer
    "ProcurementOptimizer",
    "ConsolidatedOrder",
    "BudgetAllocationResult",
    "MultiHospitalPlan",
    "consolidate_orders_simple",
    "allocate_budget_simple",
    "compare_strategies_simple",
]