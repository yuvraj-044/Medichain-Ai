"""
Emergency Scenario Simulator

Isolated simulation engine for modeling crisis situations:
- Demand surges, supply disruptions, facility outages
- Parameter modifications on snapshots
- Recalculation of shortages, redistribution, procurement
- Before/after comparison
- Preset emergency scenarios
"""
from app.ai.simulation.runner import SimulationEngine
from app.ai.simulation.scenarios import (
    ScenarioConfig,
    DemandSurgeScenario,
    SupplyDisruptionScenario,
    FacilityOutageScenario,
    CombinedScenario,
    PresetScenarios,
)
from app.ai.simulation.runner import SimulationRunner, SimulationState, SimulationResult
from app.ai.simulation.comparison import SimulationComparison

__all__ = [
    "SimulationEngine",
    "ScenarioConfig",
    "DemandSurgeScenario",
    "SupplyDisruptionScenario",
    "FacilityOutageScenario",
    "CombinedScenario",
    "PresetScenarios",
    "SimulationRunner",
    "SimulationState",
    "SimulationResult",
    "SimulationComparison",
]