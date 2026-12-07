"""
Simulation Service

High-level service for managing emergency simulations.
Integrates with the simulation engine and provides API-ready interfaces.
"""
import logging
from typing import Dict, List, Optional, Any
from uuid import UUID
from datetime import datetime
from dataclasses import asdict

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload

from app.models.simulation import Simulation, SimulationStatus, ScenarioType
from app.ai.simulation.runner import SimulationEngine
from app.ai.simulation.scenarios import ScenarioConfig, PresetScenarios
from app.ai.simulation.comparison import SimulationComparison, compare_scenario_impact
from app.ai.simulation.runner import SimulationResult

logger = logging.getLogger(__name__)


class SimulationService:
    """
    Service for creating, running, and managing emergency simulations.
    """

    def __init__(self, db: AsyncSession):
        self.db = db
        self.engine = SimulationEngine(db)
        self.comparator = SimulationComparison()

    # =========================================================================
    # Preset Scenarios
    # =========================================================================

    def get_preset_scenarios(self) -> Dict[str, Dict[str, Any]]:
        """Get all preset scenarios with metadata"""
        presets = PresetScenarios.all_presets()
        result = {}
        for key, config in presets.items():
            result[key] = {
                "id": key,
                "name": config.name,
                "description": config.description,
                "scenario_type": config.scenario_type.value,
                "duration_days": config.duration_days,
                "parameters": config.parameters,
                "affected_hospitals": config.affected_hospitals,
                "affected_medicines": config.affected_medicines,
                "affected_categories": config.affected_categories,
            }
        return result

    def get_preset_scenario(self, preset_id: str) -> Optional[ScenarioConfig]:
        """Get a specific preset scenario"""
        presets = PresetScenarios.all_presets()
        return presets.get(preset_id)

    def validate_scenario_config(self, config: ScenarioConfig) -> Dict[str, Any]:
        """Validate scenario configuration"""
        errors = []
        warnings = []

        # Duration validation
        if config.duration_days < 1:
            errors.append("Duration must be at least 1 day")
        if config.duration_days > 180:
            warnings.append("Duration > 180 days may be slow to simulate")

        # Parameter validation
        if config.scenario_type == ScenarioType.DEMAND_SURGE:
            multiplier = config.parameters.get("demand_multiplier", 1.0)
            if multiplier < 1.0:
                errors.append("Demand multiplier must be >= 1.0 for surge scenario")
            if multiplier > 10.0:
                warnings.append("Demand multiplier > 10x is extreme")

        if config.scenario_type == ScenarioType.SUPPLY_DISRUPTION:
            if not config.parameters.get("supplier_disruption", False):
                errors.append("Supply disruption scenario requires supplier_disruption=true")

        # Affected hospitals/medicines validation
        if config.affected_hospitals != "ALL" and config.affected_hospitals != "REGIONAL_CLUSTER":
            if isinstance(config.affected_hospitals, list) and len(config.affected_hospitals) == 0:
                errors.append("Affected hospitals list cannot be empty")

        return {
            "valid": len(errors) == 0,
            "errors": errors,
            "warnings": warnings,
        }

    # =========================================================================
    # Simulation CRUD
    # =========================================================================

    async def create_scenario(
        self,
        config: ScenarioConfig,
        created_by: Optional[UUID] = None,
    ) -> Simulation:
        """Create a new simulation scenario"""
        scenario = Simulation(
            name=config.name,
            description=config.description,
            scenario_type=config.scenario_type,
            config=config.to_dict(),
            status=SimulationStatus.CREATED,
            created_by=created_by,
        )
        self.db.add(scenario)
        await self.db.flush()
        await self.db.refresh(scenario)
        return scenario

    async def get_scenario(self, scenario_id: UUID) -> Optional[Simulation]:
        """Get scenario by ID"""
        query = select(Simulation).where(Simulation.id == scenario_id)
        result = await self.db.execute(query)
        return result.scalar_one_or_none()

    async def list_scenarios(
        self,
        status: Optional[SimulationStatus] = None,
        scenario_type: Optional[ScenarioType] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> List[Simulation]:
        """List scenarios with filters"""
        query = select(Simulation).order_by(Simulation.created_at.desc())

        if status:
            query = query.where(Simulation.status == status)
        if scenario_type:
            query = query.where(Simulation.scenario_type == scenario_type)

        query = query.limit(limit).offset(offset)
        result = await self.db.execute(query)
        return result.scalars().all()

    async def delete_scenario(self, scenario_id: UUID) -> bool:
        """Delete a scenario (only if not running)"""
        scenario = await self.get_scenario(scenario_id)
        if not scenario:
            return False

        if scenario.status == SimulationStatus.RUNNING:
            raise ValueError("Cannot delete running simulation")

        await self.db.delete(scenario)
        await self.db.flush()
        return True

    # =========================================================================
    # Simulation Execution
    # =========================================================================

    async def run_scenario(
        self,
        scenario_id: UUID,
        affected_hospital_ids: Optional[List[UUID]] = None,
        affected_medicine_ids: Optional[List[UUID]] = None,
    ) -> SimulationResult:
        """
        Run an existing scenario.

        Args:
            scenario_id: Scenario to run
            affected_hospital_ids: Optional subset of hospitals
            affected_medicine_ids: Optional subset of medicines

        Returns:
            SimulationResult with complete results
        """
        scenario = await self.get_scenario(scenario_id)
        if not scenario:
            raise ValueError(f"Scenario {scenario_id} not found")

        if scenario.status == SimulationStatus.RUNNING:
            raise ValueError("Simulation already running")

        # Parse config
        config = ScenarioConfig.from_dict(scenario.config)

        # Run simulation
        result = await self.engine.run_existing(
            scenario_id,
            affected_hospital_ids,
            affected_medicine_ids,
        )

        return result

    async def create_and_run(
        self,
        config: ScenarioConfig,
        created_by: Optional[UUID] = None,
        affected_hospital_ids: Optional[List[UUID]] = None,
        affected_medicine_ids: Optional[List[UUID]] = None,
    ) -> SimulationResult:
        """
        Create and immediately run a new scenario.

        Args:
            config: Scenario configuration
            created_by: User who created it
            affected_hospital_ids: Optional subset
            affected_medicine_ids: Optional subset

        Returns:
            SimulationResult
        """
        # Validate
        validation = self.validate_scenario_config(config)
        if not validation["valid"]:
            raise ValueError(f"Invalid scenario config: {validation['errors']}")

        # Create and run
        return await self.engine.create_and_run(
            config,
            created_by,
            affected_hospital_ids,
            affected_medicine_ids,
        )

    async def run_preset(
        self,
        preset_id: str,
        created_by: Optional[UUID] = None,
        affected_hospital_ids: Optional[List[UUID]] = None,
        affected_medicine_ids: Optional[List[UUID]] = None,
    ) -> SimulationResult:
        """Run a preset scenario"""
        config = self.get_preset_scenario(preset_id)
        if not config:
            raise ValueError(f"Unknown preset: {preset_id}")

        return await self.create_and_run(
            config,
            created_by,
            affected_hospital_ids,
            affected_medicine_ids,
        )

    async def reset_scenario(self, scenario_id: UUID) -> SimulationResult:
        """Reset and re-run a scenario"""
        scenario = await self.get_scenario(scenario_id)
        if not scenario:
            raise ValueError(f"Scenario {scenario_id} not found")

        config = ScenarioConfig.from_dict(scenario.config)

        return await self.engine.reset_and_rerun(scenario_id)

    # =========================================================================
    # Results and Comparison
    # =========================================================================

    async def get_results(self, scenario_id: UUID) -> Optional[Dict[str, Any]]:
        """Get simulation results"""
        scenario = await self.get_scenario(scenario_id)
        if not scenario or not scenario.results:
            return None
        return scenario.results

    async def compare_with_baseline(
        self,
        scenario_id: UUID,
        baseline_scenario_id: Optional[UUID] = None,
    ) -> Optional[Dict[str, Any]]:
        """
        Compare scenario results with baseline (pre-crisis state).
        If baseline_scenario_id not provided, uses initial state from scenario results.
        """
        scenario = await self.get_scenario(scenario_id)
        if not scenario or not scenario.results:
            return None

        scenario_results = scenario.results

        # Get baseline - either from separate baseline scenario or from initial state
        if baseline_scenario_id:
            baseline_scenario = await self.get_scenario(baseline_scenario_id)
            if not baseline_scenario or not baseline_scenario.results:
                return None
            baseline_results = baseline_scenario.results
        else:
            # Extract baseline from scenario's initial state
            baseline_results = self._extract_baseline(scenario_results)

        comparison = self.comparator.compare_with_baseline(
            baseline_results,
            scenario_results,
            scenario_id,
            scenario.name,
            baseline_scenario_id,
        )

        return self._comparison_to_dict(comparison)

    async def compare_multiple_runs(
        self,
        scenario_ids: List[UUID],
        names: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """Compare multiple independent runs of the same scenario type"""
        if not scenario_ids:
            raise ValueError("At least one scenario ID required")

        runs = []
        run_names = names or []

        for i, sid in enumerate(scenario_ids):
            scenario = await self.get_scenario(sid)
            if not scenario or not scenario.results:
                continue
            runs.append(scenario.results)
            if i >= len(run_names):
                run_names.append(f"Run {i+1}")

        if len(runs) < 2:
            raise ValueError("Need at least 2 completed runs to compare")

        return self.comparator.compare_multiple_runs(runs, run_names)

    def _extract_baseline(self, scenario_results: Dict) -> Dict:
        """Extract baseline (pre-crisis) state from scenario results"""
        # The initial state is in the first daily snapshot or hospital_results initial values
        hospital_results = scenario_results.get("hospital_results", [])

        # Reconstruct baseline from initial_total_stock
        baseline_hospitals = []
        for h in hospital_results:
            baseline_hospitals.append({
                "hospital_id": h["hospital_id"],
                "hospital_name": h["hospital_name"],
                "initial_total_stock": h["initial_total_stock"],
                "final_total_stock": h["initial_total_stock"],  # Baseline = initial
                "stockout_events": 0,
                "transfers_received": 0,
                "transfers_sent": 0,
                "waste_from_expiry": 0,
            })

        # Build medicine baseline
        medicine_results = scenario_results.get("medicine_results", [])
        baseline_medicines = []
        for m in medicine_results:
            baseline_medicines.append({
                "medicine_id": m["medicine_id"],
                "medicine_name": m["medicine_name"],
                "network_shortage_peak": 0,
                "hospitals_affected": 0,
                "transfers_executed": 0,
                "procurement_executed": 0,
            })

        return {
            "summary": {
                "total_hospitals": scenario_results.get("total_hospitals", 0),
                "projected_stockouts": 0,
                "critical_gaps": 0,
                "recommended_transfers": 0,
                "emergency_procurement_needed": 0,
                "estimated_cost": 0,
            },
            "hospital_results": baseline_hospitals,
            "medicine_results": baseline_medicines,
        }

    def _comparison_to_dict(self, comparison) -> Dict[str, Any]:
        """Convert comparison result to dictionary"""
        return {
            "scenario_id": str(comparison.scenario_id),
            "scenario_name": comparison.scenario_name,
            "baseline_scenario_id": str(comparison.baseline_scenario_id) if comparison.baseline_scenario_id else None,
            "comparison_date": comparison.comparison_date.isoformat(),
            "network_comparison": {
                "baseline": comparison.network_comparison.baseline,
                "scenario": comparison.network_comparison.scenario,
                "metrics": [
                    {
                        "metric": m.metric.value,
                        "baseline_value": m.baseline_value,
                        "scenario_value": m.scenario_value,
                        "absolute_change": m.absolute_change,
                        "relative_change_pct": m.relative_change_pct,
                        "direction": m.direction,
                        "interpretation": m.interpretation,
                    }
                    for m in comparison.network_comparison.metrics
                ],
                "summary": comparison.network_comparison.summary,
                "risk_level_change": comparison.network_comparison.risk_level_change,
            },
            "hospital_comparisons": [
                {
                    "hospital_id": str(h.hospital_id),
                    "hospital_name": h.hospital_name,
                    "metrics": [
                        {
                            "metric": m.metric.value,
                            "baseline_value": m.baseline_value,
                            "scenario_value": m.scenario_value,
                            "absolute_change": m.absolute_change,
                            "relative_change_pct": m.relative_change_pct,
                            "direction": m.direction,
                            "interpretation": m.interpretation,
                        }
                        for m in h.metrics
                    ],
                    "overall_impact": h.overall_impact,
                    "key_changes": h.key_changes,
                }
                for h in comparison.hospital_comparisons
            ],
            "medicine_comparisons": [
                {
                    "medicine_id": str(m.medicine_id),
                    "medicine_name": m.medicine_name,
                    "metrics": [
                        {
                            "metric": m2.metric.value,
                            "baseline_value": m2.baseline_value,
                            "scenario_value": m2.scenario_value,
                            "absolute_change": m2.absolute_change,
                            "relative_change_pct": m2.relative_change_pct,
                            "direction": m2.direction,
                            "interpretation": m2.interpretation,
                        }
                        for m2 in m.metrics
                    ],
                    "overall_impact": m.overall_impact,
                    "key_changes": m.key_changes,
                }
                for m in comparison.medicine_comparisons
            ],
            "key_insights": comparison.key_insights,
            "recommended_actions": comparison.recommended_actions,
        }

    # =========================================================================
    # Utility
    # =========================================================================

    async def get_simulation_status(self, scenario_id: UUID) -> Optional[Dict[str, Any]]:
        """Get current status of a simulation"""
        scenario = await self.get_scenario(scenario_id)
        if not scenario:
            return None

        return {
            "scenario_id": str(scenario.id),
            "name": scenario.name,
            "status": scenario.status.value,
            "scenario_type": scenario.scenario_type.value,
            "started_at": scenario.started_at.isoformat() if scenario.started_at else None,
            "completed_at": scenario.completed_at.isoformat() if scenario.completed_at else None,
            "duration_seconds": scenario.duration_seconds,
            "error_message": scenario.error_message,
            "has_results": scenario.results is not None,
        }

    async def cancel_simulation(self, scenario_id: UUID) -> bool:
        """Cancel a running simulation (mark as failed)"""
        scenario = await self.get_scenario(scenario_id)
        if not scenario:
            return False

        if scenario.status != SimulationStatus.RUNNING:
            raise ValueError(f"Cannot cancel simulation in {scenario.status} status")

        scenario.status = SimulationStatus.FAILED
        scenario.error_message = "Cancelled by user"
        scenario.completed_at = datetime.utcnow()
        await self.db.flush()
        return True