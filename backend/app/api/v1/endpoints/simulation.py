"""
Simulation API Endpoints

Emergency scenario simulator endpoints for testing crisis responses.
"""
import logging
from typing import Dict, List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.schemas.simulation import (
    ScenarioConfigRequest,
    RunSimulationRequest,
    RunPresetRequest,
    CompareRequest,
    MultiRunCompareRequest,
    ScenarioResponse,
    ScenarioListResponse,
    PresetScenarioResponse,
    ValidationResponse,
    SimulationResultResponse,
    SimulationComparisonResponse,
    MultiRunComparisonResponse,
    SimulationStatusResponse,
    PresetScenarioDetailResponse,
)
from app.services.simulation_service import SimulationService
from app.ai.simulation.scenarios import PresetScenarios

logger = logging.getLogger(__name__)

router = APIRouter(tags=["simulations"])


# =========================================================================
# Preset Scenarios
# =========================================================================

@router.get(
    "/presets",
    response_model=List[PresetScenarioResponse],
    summary="List all preset emergency scenarios",
    description="Get all 5 built-in emergency scenarios with their configurations"
)
async def list_preset_scenarios() -> List[PresetScenarioResponse]:
    """
    List all preset emergency scenarios.

    Returns the 5 built-in scenarios:
    1. sudden_shortage - Sudden Medicine Shortage
    2. expiry_emergency - Expiry Emergency
    3. multiple_hospital_shortages - Multiple Hospital Shortages (Regional Disaster)
    4. supplier_delay - Major Supplier Delay
    5. increased_demand - Sustained Demand Increase (Pandemic Wave)
    """
    service = SimulationService(None)  # No DB needed for presets
    presets = service.get_preset_scenarios()
    return [PresetScenarioResponse(**preset) for preset in presets.values()]


@router.get(
    "/presets/{preset_id}",
    response_model=PresetScenarioDetailResponse,
    summary="Get detailed preset scenario",
    description="Get full details of a specific preset scenario including parameter documentation"
)
async def get_preset_scenario(
    preset_id: str,
) -> PresetScenarioDetailResponse:
    """
    Get detailed information about a preset scenario.

    Includes parameter documentation, use cases, and expected outcomes.
    """
    service = SimulationService(None)
    config = service.get_preset_scenario(preset_id)
    if not config:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Preset scenario '{preset_id}' not found. Available: sudden_shortage, expiry_emergency, multiple_hospital_shortages, supplier_delay, increased_demand"
        )

    # Build detailed response with documentation
    param_docs = _get_parameter_docs(config)
    use_case, outcomes = _get_use_case_and_outcomes(preset_id)

    return PresetScenarioDetailResponse(
        id=preset_id,
        name=config.name,
        description=config.description,
        scenario_type=config.scenario_type,
        duration_days=config.duration_days,
        parameters=config.parameters,
        parameter_docs=param_docs,
        affected_hospitals=config.affected_hospitals if isinstance(config.affected_hospitals, str) else [str(h) for h in config.affected_hospitals],
        affected_medicines=config.affected_medicines if isinstance(config.affected_medicines, str) else [str(m) for m in config.affected_medicines],
        affected_categories=config.affected_categories,
        use_case=use_case,
        expected_outcomes=outcomes,
    )


def _get_parameter_docs(config) -> Dict[str, str]:
    """Get parameter documentation for a scenario"""
    docs = {
        "demand_multiplier": "Multiplier for baseline demand (e.g., 2.5 = 250% of normal)",
        "surge_pattern": "How demand changes over time: IMMEDIATE, GRADUAL, SEASONAL, SPIKE",
        "ramp_up_days": "Days to reach peak demand (for GRADUAL pattern)",
        "ramp_down_days": "Days to return to normal after peak",
        "target_medicine_categories": "Medicine categories affected by demand surge",
        "trigger_stockout": "Whether to force immediate stockout at start",
        "supplier_disruption": "Whether supplier disruption is active",
        "affected_suppliers": "Which suppliers affected: PRIMARY_SUPPLIERS or list",
        "disruption_type": "COMPLETE (0% supply) or PARTIAL (reduced supply)",
        "disruption_days": "Duration of supply disruption in days",
        "alternative_suppliers": "Whether to activate alternative suppliers",
        "alternative_lead_time_penalty_days": "Extra days for alternative supplier delivery",
        "lead_time_increase_days": "Additional procurement lead time",
        "demand_reduction_measures": "Whether conservation measures are active",
        "conservation_factor": "Demand reduction factor (0.8 = 20% reduction)",
        "facility_outages": "List of facility outage configurations",
        "transport_disruption": "Whether transport is disrupted",
        "transport_delay_hours": "Additional transport delay in hours",
        "transport_affected_routes": "Which routes affected: REGIONAL or ALL",
        "simulate_expiry": "Whether to simulate expiry during run",
        "expiry_acceleration_days": "Days to accelerate expiry dates (0 = real dates)",
        "expiry_warning_days": "Days ahead to flag expiring batches",
        "procurement_lead_time_increase": "Additional procurement lead time days",
        "supplier_capacity_limit": "Supplier capacity multiplier (1.5 = 150% normal)",
    }
    return {k: v for k, v in docs.items() if k in config.parameters}


def _get_use_case_and_outcomes(preset_id: str) -> tuple:
    """Get use case and expected outcomes for preset"""
    use_cases = {
        "sudden_shortage": (
            "Test network's ability to redistribute critical medicines when multiple hospitals "
            "simultaneously run out of essential drugs (insulin, antibiotics, anticoagulants).",
            [
                "Identify which hospitals can serve as donors",
                "Calculate emergency transfer quantities and routes",
                "Determine if emergency procurement is needed",
                "Assess time-to-resolution for each hospital"
            ]
        ),
        "expiry_emergency": (
            "Evaluate waste minimization when large quantities of medicines approach expiry "
            "across the network. Tests FEFO consumption acceleration and redistribution.",
            [
                "Quantify potential waste value",
                "Identify batches for accelerated consumption",
                "Find redistribution opportunities to high-demand hospitals",
                "Calculate cost savings vs. waste"
            ]
        ),
        "multiple_hospital_shortages": (
            "Simulate regional disaster (earthquake, flood, power outage) affecting multiple "
            "hospitals simultaneously with demand surge, facility outages, and transport disruption.",
            [
                "Test prioritization algorithm under resource constraints",
                "Evaluate transport network resilience",
                "Identify hospitals that become isolated",
                "Assess network-wide coordination effectiveness"
            ]
        ),
        "supplier_delay": (
            "Model extended disruption of primary supplier (quality issue, regulatory, logistics). "
            "Tests alternative sourcing, inventory conservation, and redistribution.",
            [
                "Determine how long current inventory lasts",
                "Identify alternative supplier activation timeline",
                "Calculate conservation measures needed",
                "Assess redistribution to stretch inventory"
            ]
        ),
        "increased_demand": (
            "Model pandemic wave or severe seasonal outbreak causing sustained 2.5x demand "
            "for respiratory, antiviral, and supportive care medicines over 60 days.",
            [
                "Project long-term procurement requirements",
                "Identify supplier capacity bottlenecks",
                "Evaluate redistribution sustainability",
                "Plan capacity expansion triggers"
            ]
        ),
    }
    return use_cases.get(preset_id, ("Custom scenario", ["Custom outcomes"]))


@router.post(
    "/presets/validate",
    response_model=ValidationResponse,
    summary="Validate scenario configuration",
    description="Validate a custom scenario configuration before creating"
)
async def validate_scenario(
    config: ScenarioConfigRequest,
) -> ValidationResponse:
    """Validate a scenario configuration"""
    from app.ai.simulation.scenarios import ScenarioConfig, ScenarioType

    # Convert to internal config
    internal_config = ScenarioConfig(
        scenario_type=config.scenario_type,
        name=config.name,
        description=config.description,
        duration_days=config.duration_days,
        parameters=config.parameters,
        affected_hospitals=config.affected_hospitals,
        affected_medicines=config.affected_medicines,
        affected_categories=config.affected_categories,
    )

    service = SimulationService(None)
    validation = service.validate_scenario_config(internal_config)
    return ValidationResponse(**validation)


# =========================================================================
# Scenario CRUD
# =========================================================================

@router.post(
    "",
    response_model=ScenarioResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new simulation scenario",
    description="Create a custom simulation scenario with full configuration"
)
async def create_scenario(
    config: ScenarioConfigRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ScenarioResponse:
    """Create a new simulation scenario"""
    # Validate
    from app.ai.simulation.scenarios import ScenarioConfig
    internal_config = ScenarioConfig(
        scenario_type=config.scenario_type,
        name=config.name,
        description=config.description,
        duration_days=config.duration_days,
        parameters=config.parameters,
        affected_hospitals=config.affected_hospitals,
        affected_medicines=config.affected_medicines,
        affected_categories=config.affected_categories,
    )

    service = SimulationService(db)
    validation = service.validate_scenario_config(internal_config)
    if not validation["valid"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"message": "Invalid scenario configuration", "errors": validation["errors"]}
        )

    scenario = await service.create_scenario(internal_config, current_user.id)
    await db.commit()
    await db.refresh(scenario)

    return ScenarioResponse.model_validate(scenario)


@router.get(
    "",
    response_model=ScenarioListResponse,
    summary="List simulation scenarios",
    description="List all simulation scenarios with optional filters"
)
async def list_scenarios(
    status: Optional[str] = Query(None, description="Filter by status"),
    scenario_type: Optional[str] = Query(None, description="Filter by scenario type"),
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ScenarioListResponse:
    """List simulation scenarios"""
    service = SimulationService(db)

    status_filter = None
    if status:
        try:
            from app.models.simulation import SimulationStatus
            status_filter = SimulationStatus(status)
        except ValueError:
            raise HTTPException(status_code=400, detail=f"Invalid status: {status}")

    type_filter = None
    if scenario_type:
        try:
            from app.ai.simulation.scenarios import ScenarioType
            type_filter = ScenarioType(scenario_type)
        except ValueError:
            raise HTTPException(status_code=400, detail=f"Invalid scenario type: {scenario_type}")

    scenarios = await service.list_scenarios(status_filter, type_filter, limit, offset)

    # Get total count
    from sqlalchemy import select, func
    from app.models.simulation import Simulation
    query = select(func.count(Simulation.id))
    if status_filter:
        query = query.where(Simulation.status == status_filter)
    if type_filter:
        query = query.where(Simulation.scenario_type == type_filter)
    total_result = await db.execute(query)
    total = total_result.scalar() or 0

    return ScenarioListResponse(
        scenarios=[ScenarioResponse.model_validate(s) for s in scenarios],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get(
    "/{scenario_id}",
    response_model=ScenarioResponse,
    summary="Get simulation scenario",
    description="Get details of a specific simulation scenario"
)
async def get_scenario(
    scenario_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ScenarioResponse:
    """Get a simulation scenario by ID"""
    service = SimulationService(db)
    scenario = await service.get_scenario(scenario_id)
    if not scenario:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Scenario {scenario_id} not found"
        )
    return ScenarioResponse.model_validate(scenario)


@router.delete(
    "/{scenario_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete simulation scenario",
    description="Delete a scenario (only if not running)"
)
async def delete_scenario(
    scenario_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Delete a simulation scenario"""
    service = SimulationService(db)
    try:
        deleted = await service.delete_scenario(scenario_id)
        if not deleted:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Scenario {scenario_id} not found"
            )
        await db.commit()
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


# =========================================================================
# Simulation Execution
# =========================================================================

@router.post(
    "/{scenario_id}/run",
    response_model=SimulationResultResponse,
    summary="Run simulation scenario",
    description="Execute a simulation scenario on isolated inventory snapshot"
)
async def run_simulation(
    scenario_id: UUID,
    request: Optional[RunSimulationRequest] = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> SimulationResultResponse:
    """
    Run a simulation scenario.

    Creates an isolated copy of current inventory, applies scenario parameters,
    and runs day-by-day simulation recalculating:
    - Shortage risks and stockouts
    - Emergency redistribution proposals
    - Emergency procurement orders
    - Expiry waste

    Returns complete results with before/after comparison.
    """
    service = SimulationService(db)

    affected_hospitals = request.affected_hospital_ids if request else None
    affected_medicines = request.affected_medicine_ids if request else None

    try:
        result = await service.run_scenario(scenario_id, affected_hospitals, affected_medicines)
        await db.commit()
        return SimulationResultResponse.model_validate(result)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Simulation failed: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Simulation execution failed: {str(e)}"
        )


@router.post(
    "/run-preset",
    response_model=SimulationResultResponse,
    summary="Run a preset scenario",
    description="Create and run one of the 5 preset emergency scenarios"
)
async def run_preset_scenario(
    request: RunPresetRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> SimulationResultResponse:
    """
    Run a preset emergency scenario.

    Available presets:
    - sudden_shortage: Sudden Medicine Shortage (14 days)
    - expiry_emergency: Expiry Emergency (60 days)
    - multiple_hospital_shortages: Multiple Hospital Shortages - Regional Disaster (21 days)
    - supplier_delay: Major Supplier Delay (35 days)
    - increased_demand: Sustained Demand Increase - Pandemic Wave (60 days)
    """
    service = SimulationService(db)

    try:
        result = await service.run_preset(
            request.preset_id,
            current_user.id,
            request.affected_hospital_ids,
            request.affected_medicine_ids,
        )
        await db.commit()
        return SimulationResultResponse.model_validate(result)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Preset simulation failed: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Simulation execution failed: {str(e)}"
        )


@router.post(
    "/{scenario_id}/reset",
    response_model=SimulationResultResponse,
    summary="Reset and re-run simulation",
    description="Reset scenario to initial state and re-run"
)
async def reset_simulation(
    scenario_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> SimulationResultResponse:
    """Reset and re-run a simulation"""
    service = SimulationService(db)

    try:
        result = await service.reset_scenario(scenario_id)
        await db.commit()
        return SimulationResultResponse.model_validate(result)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Simulation reset failed: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Simulation reset failed: {str(e)}"
        )


# =========================================================================
# Results and Comparison
# =========================================================================

@router.get(
    "/{scenario_id}/results",
    response_model=SimulationResultResponse,
    summary="Get simulation results",
    description="Get complete results for a completed simulation"
)
async def get_results(
    scenario_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> SimulationResultResponse:
    """Get simulation results"""
    service = SimulationService(db)
    results = await service.get_results(scenario_id)
    if not results:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No results found for scenario {scenario_id}. Run the simulation first."
        )
    return SimulationResultResponse.model_validate(results)


@router.post(
    "/{scenario_id}/compare",
    response_model=SimulationComparisonResponse,
    summary="Compare with baseline",
    description="Compare scenario results against baseline (pre-crisis) state"
)
async def compare_with_baseline(
    scenario_id: UUID,
    request: CompareRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> SimulationComparisonResponse:
    """
    Compare simulation results with baseline.

    If baseline_scenario_id not provided, uses initial state from the scenario.
    If provided, compares against another completed scenario's results.
    """
    service = SimulationService(db)

    comparison = await service.compare_with_baseline(
        scenario_id,
        request.baseline_scenario_id,
    )
    if not comparison:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Comparison not available. Ensure both scenarios have completed results."
        )
    return SimulationComparisonResponse.model_validate(comparison)


@router.post(
    "/compare-runs",
    response_model=MultiRunComparisonResponse,
    summary="Compare multiple runs",
    description="Compare multiple independent runs of the same scenario type"
)
async def compare_multiple_runs(
    request: MultiRunCompareRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> MultiRunComparisonResponse:
    """
    Compare multiple independent simulation runs.

    Useful for:
    - Assessing simulation stability/determinism
    - Comparing different parameter variations
    - Statistical analysis of scenario outcomes
    """
    service = SimulationService(db)

    comparison = await service.compare_multiple_runs(
        request.scenario_ids,
        request.names,
    )
    return MultiRunComparisonResponse.model_validate(comparison)


@router.get(
    "/{scenario_id}/status",
    response_model=SimulationStatusResponse,
    summary="Get simulation status",
    description="Get current status of a simulation (running, completed, failed)"
)
async def get_status(
    scenario_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> SimulationStatusResponse:
    """Get simulation status"""
    service = SimulationService(db)
    status = await service.get_simulation_status(scenario_id)
    if not status:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Scenario {scenario_id} not found"
        )
    return SimulationStatusResponse.model_validate(status)


@router.post(
    "/{scenario_id}/cancel",
    status_code=status.HTTP_200_OK,
    summary="Cancel running simulation",
    description="Cancel a simulation that is currently running"
)
async def cancel_simulation(
    scenario_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    """Cancel a running simulation"""
    service = SimulationService(db)

    try:
        cancelled = await service.cancel_simulation(scenario_id)
        if not cancelled:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Scenario {scenario_id} not found"
            )
        await db.commit()
        return {"message": "Simulation cancelled", "scenario_id": str(scenario_id)}
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )