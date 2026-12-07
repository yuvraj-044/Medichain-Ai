"""
Procurement Schemas

Pydantic schemas for procurement intelligence API endpoints.
"""

from typing import Optional, List, Dict, Any
from datetime import date, datetime
from uuid import UUID
from pydantic import BaseModel, Field

from app.ai.procurement import (
    ProcurementUrgency,
    ProcurementStrategy,
)


# =========================================================================
# Reorder Point & Safety Stock
# =========================================================================

class ReorderPointRequest(BaseModel):
    """Request for reorder point calculation"""
    daily_demand: float = Field(..., ge=0, description="Average daily demand")
    lead_time_days: int = Field(..., ge=1, le=365, description="Lead time in days")
    safety_stock: int = Field(..., ge=0, description="Safety stock quantity")
    service_level: float = Field(default=0.95, ge=0.5, le=0.999, description="Service level")
    demand_cv: float = Field(default=0.3, ge=0, le=2, description="Coefficient of variation")


class ReorderPointResponse(BaseModel):
    """Reorder point calculation result"""
    reorder_point: int
    lead_time_demand: float
    safety_stock: int
    service_level_adjustment: float
    formula_used: str

    class Config:
        from_attributes = True


class SafetyStockRequest(BaseModel):
    """Request for safety stock calculation"""
    daily_demand: float = Field(..., ge=0)
    lead_time_days: int = Field(..., ge=1, le=365)
    service_level: float = Field(default=0.95, ge=0.5, le=0.999)
    demand_std: Optional[float] = Field(default=None, ge=0)


class SafetyStockResponse(BaseModel):
    """Safety stock calculation result"""
    safety_stock: int
    demand_std: float
    lead_time_days: int
    service_level: float
    z_score: float
    formula_used: str

    class Config:
        from_attributes = True


# =========================================================================
# EOQ
# =========================================================================

class EOQRequest(BaseModel):
    """Request for EOQ calculation"""
    annual_demand: float = Field(..., ge=0)
    ordering_cost: float = Field(default=50.0, ge=0)
    holding_cost_rate: float = Field(default=0.2, ge=0, le=1)
    unit_cost: float = Field(default=1.0, ge=0)


class EOQResponse(BaseModel):
    """EOQ calculation result"""
    eoq: int
    annual_demand: float
    ordering_cost: float
    holding_cost_rate: float
    unit_cost: float
    formula_used: str

    class Config:
        from_attributes = True


# =========================================================================
# Lead Time Demand
# =========================================================================

class LeadTimeDemandRequest(BaseModel):
    """Request for lead time demand prediction"""
    daily_demand: float = Field(..., ge=0)
    lead_time_days: int = Field(..., ge=1, le=365)
    demand_history: Optional[List[float]] = Field(default=None, description="Historical daily demand")


class LeadTimeDemandResponse(BaseModel):
    """Lead time demand prediction result"""
    total_demand: float
    daily_demand: float
    lead_time_days: int
    demand_distribution: List[Dict[str, float]]  # [{"mean": ..., "std": ...}]
    confidence_interval: Dict[str, float]  # {"lower": ..., "upper": ...}

    class Config:
        from_attributes = True


# =========================================================================
# Procurement Recommendation
# =========================================================================

class ProcurementRecommendationResponse(BaseModel):
    """Complete procurement recommendation"""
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
    predicted_lead_time_demand: LeadTimeDemandResponse
    eoq: int
    suggested_quantity: int
    urgency: ProcurementUrgency
    priority_score: int
    unit_cost: Optional[float] = None
    total_estimated_cost: float
    supplier_id: Optional[UUID] = None
    supplier_name: Optional[str] = None
    supplier_lead_time_days: int
    supplier_min_order_qty: Optional[int] = None
    expected_delivery_date: date
    rationale: str
    generated_at: datetime

    class Config:
        from_attributes = True


class ProcurementRecommendationListResponse(BaseModel):
    """List of procurement recommendations"""
    hospital_id: Optional[UUID] = None
    hospital_name: Optional[str] = None
    total_recommendations: int
    by_urgency: Dict[str, int]
    total_estimated_cost: float
    recommendations: List[ProcurementRecommendationResponse]

    class Config:
        from_attributes = True


# =========================================================================
# Procurement Comparison (Scenario A vs B)
# =========================================================================

class DonorHospitalInfo(BaseModel):
    """Donor hospital info for redistribution"""
    hospital_id: UUID
    hospital_name: str
    available_quantity: int
    estimated_transfer_cost: float
    transport_hours: float


class ProcurementComparisonResponse(BaseModel):
    """Comparison between Scenario A (Full Purchase) and Scenario B (Redistribute + Purchase)"""
    hospital_id: UUID
    medicine_id: UUID
    medicine_name: str
    original_shortage: int

    # Scenario A: Full Purchase
    scenario_a_purchase_qty: int
    scenario_a_cost: float
    scenario_a_supplier: Optional[str] = None
    scenario_a_delivery_date: date

    # Scenario B: Redistribute First
    transferable_stock: int
    scenario_b_purchase_qty: int
    scenario_b_cost: float
    scenario_b_supplier: Optional[str] = None
    scenario_b_delivery_date: date
    estimated_transfer_cost: float
    total_scenario_b_cost: float

    # Comparison
    cost_difference: float
    recommended_strategy: ProcurementStrategy
    reason: str

    # Redistribution details
    donor_hospitals: List[DonorHospitalInfo] = Field(default_factory=list)

    class Config:
        from_attributes = True


# =========================================================================
# Order Consolidation
# =========================================================================

class ConsolidatedOrderItem(BaseModel):
    """Item in a consolidated order"""
    medicine_id: UUID
    medicine_name: str
    hospital_id: UUID
    hospital_name: str
    quantity: int
    unit_cost: float
    total_cost: float
    urgency: ProcurementUrgency


class ConsolidatedOrderResponse(BaseModel):
    """Consolidated order for a supplier"""
    supplier_id: UUID
    supplier_name: str
    items: List[ConsolidatedOrderItem]
    total_quantity: int
    total_cost: float
    minimum_order_value: Optional[float] = None
    meets_minimum_order: bool
    expected_delivery_date: date

    class Config:
        from_attributes = True


class OrderConsolidationResponse(BaseModel):
    """Response for order consolidation"""
    consolidated_orders: List[ConsolidatedOrderResponse]
    total_items: int
    total_cost: float
    suppliers_with_min_order_issues: List[UUID]

    class Config:
        from_attributes = True


# =========================================================================
# Budget Allocation
# =========================================================================

class BudgetAllocationRequest(BaseModel):
    """Request for budget-constrained allocation"""
    recommendations: List[ProcurementRecommendationResponse]
    budget: float = Field(..., ge=0)


class BudgetAllocationResponse(BaseModel):
    """Result of budget-constrained allocation"""
    allocated_items: List[ProcurementRecommendationResponse]
    deferred_items: List[ProcurementRecommendationResponse]
    total_allocated_cost: float
    total_deferred_cost: float
    budget: float
    budget_utilization: float

    class Config:
        from_attributes = True


# =========================================================================
# Multi-Hospital Plan
# =========================================================================

class MultiHospitalPlanResponse(BaseModel):
    """Multi-hospital procurement plan"""
    hospital_plans: Dict[str, List[ProcurementRecommendationResponse]]  # hospital_id -> recommendations
    consolidated_orders: List[ConsolidatedOrderResponse]
    total_estimated_cost: float
    total_items: int
    by_priority: Dict[str, int]
    by_supplier: Dict[str, float]
    generated_at: datetime

    class Config:
        from_attributes = True


# =========================================================================
# Procurement History
# =========================================================================

class ProcurementHistoryItem(BaseModel):
    """Historical procurement recommendation"""
    recommendation_id: UUID
    hospital_id: UUID
    hospital_name: str
    medicine_id: UUID
    medicine_name: str
    suggested_quantity: int
    unit_cost: float
    total_estimated_cost: float
    urgency: ProcurementUrgency
    supplier_name: Optional[str] = None
    expected_delivery_date: date
    status: str  # PENDING, APPROVED, ORDERED, RECEIVED, CANCELLED
    created_at: datetime
    approved_at: Optional[datetime] = None
    ordered_at: Optional[datetime] = None
    received_at: Optional[datetime] = None


class ProcurementHistoryResponse(BaseModel):
    """Procurement recommendation history"""
    hospital_id: Optional[UUID] = None
    medicine_id: Optional[UUID] = None
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    total_items: int
    total_cost: float
    history: List[ProcurementHistoryItem]

    class Config:
        from_attributes = True


# =========================================================================
# Generate Recommendations Request
# =========================================================================

class GenerateRecommendationsRequest(BaseModel):
    """Request to generate procurement recommendations"""
    hospital_id: Optional[UUID] = Field(default=None, description="Specific hospital (None = all)")
    medicine_id: Optional[UUID] = Field(default=None, description="Specific medicine (None = all)")
    include_adequate_stock: bool = Field(default=False, description="Include items with adequate stock")
    min_urgency: Optional[ProcurementUrgency] = Field(default=None, description="Minimum urgency level")


class GenerateRecommendationsResponse(BaseModel):
    """Response for generated recommendations"""
    hospital_id: Optional[UUID] = None
    hospital_name: Optional[str] = None
    generated_at: datetime
    total_recommendations: int
    by_urgency: Dict[str, int]
    total_estimated_cost: float
    recommendations: List[ProcurementRecommendationResponse]
    comparisons: List[ProcurementComparisonResponse] = Field(default_factory=list)

    class Config:
        from_attributes = True


# =========================================================================
# Statistics
# =========================================================================

class ProcurementStatisticsResponse(BaseModel):
    """Network-wide procurement statistics"""
    analysis_date: date
    total_recommendations: int
    total_estimated_cost: float
    by_urgency: Dict[str, int]
    by_hospital: List[Dict[str, Any]]
    by_medicine: List[Dict[str, Any]]
    by_supplier: List[Dict[str, Any]]
    budget_utilization: float
    avg_delivery_days: float

    class Config:
        from_attributes = True