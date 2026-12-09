"""
Simulation API Schemas

Pydantic models for simulation API requests and responses.
"""
from typing import Annotated, Dict, List, Optional, Any, Union
from datetime import date, datetime
from uuid import UUID
from enum import Enum

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field, field_validator

RoundedInt = Annotated[int, BeforeValidator(lambda v: int(round(v)) if isinstance(v, float) else v)]


class ScenarioType(str, Enum):
    """Types of emergency scenarios"""
    DEMAND_SURGE = "DEMAND_SURGE"
    SUPPLY_DISRUPTION = "SUPPLY_DISRUPTION"
    FACILITY_OUTAGE = "FACILITY_OUTAGE"
    COMBINED = "COMBINED"


class SimulationStatus(str, Enum):
    """Simulation status"""
    CREATED = "CREATED"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


class SurgePattern(str, Enum):
    """Demand surge patterns"""
    IMMEDIATE = "IMMEDIATE"
    GRADUAL = "GRADUAL"
    SEASONAL = "SEASONAL"
    SPIKE = "SPIKE"


class DisruptionType(str, Enum):
    """Supply disruption types"""
    COMPLETE = "COMPLETE"
    PARTIAL = "PARTIAL"


class OutageType(str, Enum):
    """Facility outage types"""
    FULL = "FULL"
    PARTIAL = "PARTIAL"


class InteractionModel(str, Enum):
    """How multiple sub-scenarios interact"""
    MULTIPLICATIVE = "MULTIPLICATIVE"
    ADDITIVE = "ADDITIVE"


# =========================================================================
# Request Schemas
# =========================================================================

class ScenarioParameter(BaseModel):
    """Single scenario parameter with validation"""
    name: str
    value: Any
    description: str
    param_type: str  # "float", "int", "bool", "list", "string"
    min_value: Optional[float] = None
    max_value: Optional[float] = None
    allowed_values: Optional[List[Any]] = None


class ScenarioConfigRequest(BaseModel):
    """Request to create a custom scenario"""
    scenario_type: ScenarioType
    name: str = Field(..., min_length=1, max_length=200)
    description: str = Field(..., min_length=1, max_length=2000)
    duration_days: int = Field(..., ge=1, le=180)
    parameters: Dict[str, Any] = Field(default_factory=dict)
    affected_hospitals: Union[str, List[UUID]] = "ALL"  # "ALL", "REGIONAL_CLUSTER", or list
    affected_medicines: Union[str, List[UUID]] = "ALL"
    affected_categories: List[str] = Field(default_factory=list)

    @field_validator("parameters")
    @classmethod
    def validate_parameters(cls, v: Dict) -> Dict:
        """Basic parameter validation"""
        return v


class RunSimulationRequest(BaseModel):
    """Request to run a simulation"""
    scenario_id: UUID
    affected_hospital_ids: Optional[List[UUID]] = None
    affected_medicine_ids: Optional[List[UUID]] = None


class RunPresetRequest(BaseModel):
    """Request to run a preset scenario"""
    preset_id: str
    affected_hospital_ids: Optional[List[UUID]] = None
    affected_medicine_ids: Optional[List[UUID]] = None


class CompareRequest(BaseModel):
    """Request for comparison"""
    scenario_id: UUID
    baseline_scenario_id: Optional[UUID] = None


class MultiRunCompareRequest(BaseModel):
    """Request to compare multiple runs"""
    scenario_ids: List[UUID] = Field(..., min_length=2)
    names: Optional[List[str]] = None


# =========================================================================
# Response Schemas
# =========================================================================

class ScenarioConfigResponse(BaseModel):
    """Scenario configuration response"""
    scenario_type: ScenarioType
    name: str
    description: str
    duration_days: int
    parameters: Dict[str, Any]
    affected_hospitals: Union[str, List[str]]
    affected_medicines: Union[str, List[str]]
    affected_categories: List[str]

    class Config:
        from_attributes = True


class PresetScenarioResponse(BaseModel):
    """Preset scenario response"""
    id: str
    name: str
    description: str
    scenario_type: ScenarioType
    duration_days: int
    parameters: Dict[str, Any]
    affected_hospitals: Union[str, List[str]]
    affected_medicines: Union[str, List[str]]
    affected_categories: List[str]


class ValidationResponse(BaseModel):
    """Scenario validation response"""
    valid: bool
    errors: List[str]
    warnings: List[str]


class ScenarioResponse(BaseModel):
    """Simulation scenario response"""
    id: UUID
    name: str
    description: str
    scenario_type: ScenarioType
    config: Dict[str, Any]
    status: SimulationStatus
    created_by: Optional[UUID] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    duration_seconds: Optional[float] = None
    error_message: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class ScenarioListResponse(BaseModel):
    """Paginated scenario list"""
    scenarios: List[ScenarioResponse]
    total: int
    limit: int
    offset: int


# =========================================================================
# Simulation Result Schemas
# =========================================================================

class DailySnapshotResponse(BaseModel):
    """Daily simulation snapshot"""
    model_config = ConfigDict(from_attributes=True)
    day: int
    date: date
    total_network_stock: RoundedInt
    total_shortages: RoundedInt
    hospitals_at_risk: int
    transfers_in_transit: int
    procurement_pending: int


class HospitalSimulationResultResponse(BaseModel):
    """Per-hospital simulation result"""
    model_config = ConfigDict(from_attributes=True)
    hospital_id: UUID
    hospital_name: str
    initial_total_stock: RoundedInt
    final_total_stock: RoundedInt
    peak_shortage_units: RoundedInt
    days_with_shortage: int
    stockout_events: int
    transfers_received: int
    transfers_sent: int
    procurement_received: int
    waste_from_expiry: RoundedInt
    cost_impact: float
    medicine_details: List[Dict[str, Any]]


class MedicineSimulationResultResponse(BaseModel):
    """Per-medicine simulation result"""
    model_config = ConfigDict(from_attributes=True)
    medicine_id: UUID
    medicine_name: str
    hospitals_affected: int
    total_initial_stock: RoundedInt
    total_final_stock: RoundedInt
    network_shortage_peak: RoundedInt
    network_days_short: int
    transfers_executed: int
    procurement_executed: int
    criticality: str


class TransferNetworkResultResponse(BaseModel):
    """Transfer network results"""
    model_config = ConfigDict(from_attributes=True)
    total_proposed: int
    total_executed: int
    total_quantity: RoundedInt
    avg_transport_hours: float
    completion_rate: float
    donor_utilization: Dict[str, float]
    recipient_coverage: Dict[str, float]


class ProcurementResultResponse(BaseModel):
    """Procurement results"""
    model_config = ConfigDict(from_attributes=True)
    total_orders: int
    total_quantity: RoundedInt
    total_cost: float
    by_supplier: Dict[str, Dict]
    by_urgency: Dict[str, int]


class ActionItemResponse(BaseModel):
    """Action item from simulation"""
    model_config = ConfigDict(from_attributes=True)
    priority: str
    category: str
    description: str
    hospital_id: Optional[UUID] = None
    medicine_id: Optional[UUID] = None
    estimated_cost: float = 0.0


class SimulationResultResponse(BaseModel):
    """Complete simulation results"""
    model_config = ConfigDict(from_attributes=True)
    scenario_id: UUID
    scenario_name: str
    status: str
    duration_seconds: float

    # Network summary
    total_hospitals: int
    medicines_affected: int
    projected_stockouts: int
    critical_gaps: int
    recommended_transfers: int
    emergency_procurement_needed: int
    estimated_cost: float

    # Detailed results
    hospital_results: List[HospitalSimulationResultResponse]
    medicine_results: List[MedicineSimulationResultResponse]
    transfer_network: TransferNetworkResultResponse
    procurement_plan: ProcurementResultResponse
    daily_snapshots: List[DailySnapshotResponse]

    # Insights
    key_findings: List[str]
    action_items: List[ActionItemResponse]

    started_at: datetime
    completed_at: datetime


# =========================================================================
# Comparison Schemas
# =========================================================================

class MetricComparisonResponse(BaseModel):
    """Single metric comparison"""
    metric: str
    baseline_value: float
    scenario_value: float
    absolute_change: float
    relative_change_pct: float
    direction: str
    interpretation: str


class HospitalComparisonResponse(BaseModel):
    """Per-hospital comparison"""
    hospital_id: UUID
    hospital_name: str
    metrics: List[MetricComparisonResponse]
    overall_impact: str
    key_changes: List[str]


class MedicineComparisonResponse(BaseModel):
    """Per-medicine comparison"""
    medicine_id: UUID
    medicine_name: str
    metrics: List[MetricComparisonResponse]
    overall_impact: str
    key_changes: List[str]


class NetworkComparisonResponse(BaseModel):
    """Network-wide comparison"""
    baseline: Dict[str, Any]
    scenario: Dict[str, Any]
    metrics: List[MetricComparisonResponse]
    summary: str
    risk_level_change: str


class SimulationComparisonResponse(BaseModel):
    """Complete comparison result"""
    scenario_id: UUID
    scenario_name: str
    baseline_scenario_id: Optional[UUID] = None
    comparison_date: datetime
    network_comparison: NetworkComparisonResponse
    hospital_comparisons: List[HospitalComparisonResponse]
    medicine_comparisons: List[MedicineComparisonResponse]
    key_insights: List[str]
    recommended_actions: List[str]


class MultiRunComparisonResponse(BaseModel):
    """Multiple run comparison"""
    run_count: int
    scenario_names: List[str]
    statistics: Dict[str, Any]
    stability: Dict[str, str]
    conclusion: str


class SimulationStatusResponse(BaseModel):
    """Simulation status"""
    scenario_id: UUID
    name: str
    status: SimulationStatus
    scenario_type: ScenarioType
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    duration_seconds: Optional[float] = None
    error_message: Optional[str] = None
    has_results: bool


# =========================================================================
# Preset Scenario Schemas (for documentation)
# =========================================================================

class PresetScenarioDetailResponse(BaseModel):
    """Detailed preset scenario with parameter documentation"""
    id: str
    name: str
    description: str
    scenario_type: ScenarioType
    duration_days: int
    parameters: Dict[str, Any]
    parameter_docs: Dict[str, str]  # parameter -> description
    affected_hospitals: Union[str, List[str]]
    affected_medicines: Union[str, List[str]]
    affected_categories: List[str]
    use_case: str
    expected_outcomes: List[str]