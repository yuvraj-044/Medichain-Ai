"""
Expiry Schemas

Pydantic schemas for expiry intelligence API endpoints.
"""

from typing import Optional, List, Dict, Any
from datetime import date, datetime
from uuid import UUID
from pydantic import BaseModel, Field

from app.ai.expiry import (
    ExpiryStatus,
    ExpiryRiskLevel,
    ExpiryRiskFactor,
)


# =========================================================================
# Batch Expiry Schemas
# =========================================================================

class BatchExpiryInfoResponse(BaseModel):
    """Expiry information for a single batch"""
    batch_id: UUID
    batch_number: str
    medicine_id: UUID
    medicine_name: str
    hospital_id: UUID
    hospital_name: str
    quantity_on_hand: int
    quantity_reserved: int
    available_quantity: int
    expiry_date: date
    manufacture_date: Optional[date] = None
    days_to_expiry: int
    unit_cost: Optional[float] = None
    expiry_value: float
    expiry_status: ExpiryStatus
    risk_level: ExpiryRiskLevel
    fefo_position: int
    is_recalled: bool = False
    is_quarantined: bool = False
    storage_location: Optional[str] = None
    supplier_id: Optional[UUID] = None
    received_date: Optional[date] = None


class ExpiryDemandEstimateResponse(BaseModel):
    """Estimated demand before batch expiry"""
    batch_id: UUID
    daily_demand: float
    days_to_expiry: int
    estimated_consumption_before_expiry: float
    potential_wastage: float
    wastage_value: float
    coverage_ratio: float


class RedistributionEligibilityResponse(BaseModel):
    """Whether a batch is eligible for redistribution"""
    batch_id: UUID
    is_eligible: bool
    reasons: List[str]
    transport_hours_limit: float = 72.0
    max_expiry_days_for_transfer: int = 60
    receiving_buffer_days: int = 7
    consumption_buffer_days: int = 3


# =========================================================================
# Expiry Analysis Schemas
# =========================================================================

class ExpiryAnalysisResultResponse(BaseModel):
    """Complete expiry analysis for a hospital or network"""
    hospital_id: Optional[UUID] = None
    hospital_name: Optional[str] = None
    analysis_date: date
    total_batches: int
    total_quantity: int
    total_value: float
    expired_batches: int
    expired_quantity: int
    expired_value: float
    expiring_7_days: int
    expiring_30_days: int
    expiring_60_days: int
    expiring_90_days: int
    expiring_180_days: int
    batches_at_risk: List[BatchExpiryInfoResponse]
    demand_estimates: List[ExpiryDemandEstimateResponse]
    redistribution_candidates: List[BatchExpiryInfoResponse]
    fefo_consumption_order: List[UUID]
    overall_risk_score: int
    overall_risk_level: ExpiryRiskLevel


# =========================================================================
# Risk Assessment Schemas
# =========================================================================

class ExpiryRiskBreakdownResponse(BaseModel):
    """Detailed breakdown of expiry risk score"""
    total_score: int
    factor_scores: Dict[ExpiryRiskFactor, int]
    factor_weights: Dict[ExpiryRiskFactor, float]
    factor_details: Dict[ExpiryRiskFactor, str]
    risk_level: ExpiryRiskLevel
    risk_category: str


class BatchRiskAssessmentResponse(BaseModel):
    """Risk assessment for a single batch"""
    batch_id: UUID
    batch_number: str
    medicine_name: str
    expiry_date: date
    days_to_expiry: int
    available_quantity: int
    expiry_value: float
    estimated_wastage: float
    wastage_value: float
    coverage_ratio: float
    risk_score: int
    risk_level: ExpiryRiskLevel
    risk_breakdown: ExpiryRiskBreakdownResponse
    recommended_action: str
    urgency_days: int


class ExpiryRiskReportResponse(BaseModel):
    """Complete expiry risk report for a hospital/network"""
    hospital_id: Optional[UUID] = None
    hospital_name: Optional[str] = None
    analysis_date: date
    total_batches_analyzed: int
    total_quantity_at_risk: int
    total_wastage_value: float
    average_risk_score: float
    overall_risk_level: ExpiryRiskLevel
    batch_assessments: List[BatchRiskAssessmentResponse]
    high_risk_batches: List[BatchRiskAssessmentResponse]
    critical_batches: List[BatchRiskAssessmentResponse]
    recommended_actions: List[str]


# =========================================================================
# FEFO Schemas
# =========================================================================

class FefoConsumptionOrderResponse(BaseModel):
    """FEFO consumption order for a medicine at a hospital"""
    hospital_id: UUID
    hospital_name: str
    medicine_id: UUID
    medicine_name: str
    current_date: date
    batches: List[BatchExpiryInfoResponse]
    total_available: int
    total_value: float


# =========================================================================
# Expiring Batches Query
# =========================================================================

class ExpiringBatchesQuery(BaseModel):
    """Query parameters for expiring batches"""
    hospital_id: Optional[UUID] = None
    days_ahead: int = Field(default=90, ge=1, le=365)
    min_quantity: int = Field(default=1, ge=1)
    expiry_status: Optional[ExpiryStatus] = None
    medicine_id: Optional[UUID] = None
    page: int = Field(default=1, ge=1)
    size: int = Field(default=20, ge=1, le=100)


class ExpiringBatchesResponse(BaseModel):
    """Paginated response for expiring batches"""
    data: List[BatchExpiryInfoResponse]
    meta: Dict[str, Any]  # page, size, total, pages


# =========================================================================
# Redistribution Candidates
# =========================================================================

class RedistributionCandidateResponse(BaseModel):
    """Batch eligible for redistribution"""
    batch: BatchExpiryInfoResponse
    estimated_wastage: float
    wastage_value: float
    demand_estimate: Optional[ExpiryDemandEstimateResponse] = None
    eligible_recipients: List[Dict[str, Any]] = Field(default_factory=list)


class RedistributionCandidatesResponse(BaseModel):
    """Redistribution candidates for a hospital"""
    hospital_id: UUID
    hospital_name: str
    analysis_date: date
    candidates: List[RedistributionCandidateResponse]
    total_candidates: int
    total_wastage_value: float


# =========================================================================
# Expiry Alerts
# =========================================================================

class ExpiryAlertResponse(BaseModel):
    """Expiry alert"""
    id: UUID
    hospital_id: UUID
    hospital_name: str
    alert_type: str
    severity: str
    title: str
    message: str
    batch_id: UUID
    batch_number: str
    medicine_name: str
    days_to_expiry: int
    quantity_at_risk: int
    created_at: datetime
    status: str


class GenerateExpiryAlertsRequest(BaseModel):
    """Request to generate expiry alerts"""
    hospital_id: Optional[UUID] = None
    current_date: Optional[date] = None


class GenerateExpiryAlertsResponse(BaseModel):
    """Response from generating expiry alerts"""
    alerts_created: int
    alerts: List[ExpiryAlertResponse]


# =========================================================================
# Expiry Statistics
# =========================================================================

class ExpiryStatisticsResponse(BaseModel):
    """Network-wide expiry statistics"""
    analysis_date: date
    total_batches: int
    total_quantity: int
    total_value: float
    expired_batches: int
    expired_quantity: int
    expired_value: float
    expiring_7_days: int
    expiring_30_days: int
    expiring_60_days: int
    expiring_90_days: int
    expiring_180_days: int
    normal_batches: int
    by_hospital: List[Dict[str, Any]]
    by_medicine: List[Dict[str, Any]]
    by_status: Dict[str, int]
    top_risk_batches: List[BatchExpiryInfoResponse]


# =========================================================================
# Batch Risk Assessment Request
# =========================================================================

class BatchRiskAssessmentRequest(BaseModel):
    """Request for single batch risk assessment"""
    batch_id: UUID
    current_date: Optional[date] = None