"""
Scenario Configurations for Emergency Simulator

Defines all scenario types and preset emergency scenarios.
"""
import math
from typing import Dict, Any, List, Optional, Union
from dataclasses import dataclass, field
from enum import Enum
from datetime import date, timedelta
from uuid import UUID


class ScenarioType(str, Enum):
    """Types of emergency scenarios"""
    DEMAND_SURGE = "DEMAND_SURGE"
    SUPPLY_DISRUPTION = "SUPPLY_DISRUPTION"
    FACILITY_OUTAGE = "FACILITY_OUTAGE"
    COMBINED = "COMBINED"


class SurgePattern(str, Enum):
    """Demand surge patterns"""
    IMMEDIATE = "IMMEDIATE"      # Instant jump to multiplier
    GRADUAL = "GRADUAL"          # Linear ramp up
    SEASONAL = "SEASONAL"        # Sinusoidal pattern
    SPIKE = "SPIKE"              # Short intense spike


@dataclass
class ScenarioParameter:
    """Single scenario parameter with validation"""
    name: str
    value: Any
    description: str
    param_type: str  # "float", "int", "bool", "list", "string"
    min_value: Optional[float] = None
    max_value: Optional[float] = None
    allowed_values: Optional[List[Any]] = None

    def validate(self) -> bool:
        """Validate parameter value"""
        if self.param_type in ("float", "int"):
            val = float(self.value)
            if self.min_value is not None and val < self.min_value:
                return False
            if self.max_value is not None and val > self.max_value:
                return False
        if self.allowed_values is not None:
            if self.value not in self.allowed_values:
                return False
        return True


@dataclass
class ScenarioConfig:
    """Base scenario configuration"""
    scenario_type: ScenarioType
    name: str
    description: str
    duration_days: int
    parameters: Dict[str, Any] = field(default_factory=dict)
    affected_hospitals: Union[str, List[UUID]] = "ALL"  # "ALL" or list of UUIDs
    affected_medicines: Union[str, List[UUID]] = "ALL"
    affected_categories: List[str] = field(default_factory=list)  # Medicine categories
    created_at: date = field(default_factory=date.today)

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dictionary"""
        return {
            "scenario_type": self.scenario_type.value,
            "name": self.name,
            "description": self.description,
            "duration_days": self.duration_days,
            "parameters": self.parameters,
            "affected_hospitals": self.affected_hospitals if isinstance(self.affected_hospitals, str) else [str(h) for h in self.affected_hospitals],
            "affected_medicines": self.affected_medicines if isinstance(self.affected_medicines, str) else [str(m) for m in self.affected_medicines],
            "affected_categories": self.affected_categories,
            "created_at": self.created_at.isoformat(),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ScenarioConfig":
        """Deserialize from dictionary"""
        return cls(
            scenario_type=ScenarioType(data["scenario_type"]),
            name=data["name"],
            description=data["description"],
            duration_days=data["duration_days"],
            parameters=data.get("parameters", {}),
            affected_hospitals=data.get("affected_hospitals", "ALL"),
            affected_medicines=data.get("affected_medicines", "ALL"),
            affected_categories=data.get("affected_categories", []),
        )


# =========================================================================
# Preset Scenario Builders
# =========================================================================

class PresetScenarios:
    """Factory for preset emergency scenarios"""

    @staticmethod
    def sudden_shortage() -> ScenarioConfig:
        """
        Scenario 1: Sudden Medicine Shortage
        - Critical medicine runs out at multiple hospitals
        - Tests redistribution and emergency procurement
        """
        return ScenarioConfig(
            scenario_type=ScenarioType.DEMAND_SURGE,
            name="Sudden Medicine Shortage",
            description="Critical medicine (e.g., insulin, antibiotics) experiences sudden stockout at 3+ hospitals simultaneously. Tests network redistribution capacity and emergency procurement.",
            duration_days=14,
            parameters={
                "demand_multiplier": 5.0,        # 5x normal demand for specific medicines
                "surge_pattern": "IMMEDIATE",
                "ramp_up_days": 0,
                "ramp_down_days": 3,
                "target_medicine_categories": ["INSULIN", "ANTIBIOTIC", "ANTICOAGULANT", "BLOOD_PRODUCT"],
                "trigger_stockout": True,
            },
            affected_hospitals="ALL",
            affected_categories=["INSULIN", "ANTIBIOTIC", "ANTICOAGULANT", "BLOOD_PRODUCT"],
        )

    @staticmethod
    def expiry_emergency() -> ScenarioConfig:
        """
        Scenario 2: Expiry Emergency
        - Large batches approaching expiry across network
        - Tests FEFO consumption, redistribution to avoid waste
        """
        return ScenarioConfig(
            scenario_type=ScenarioType.COMBINED,
            name="Expiry Emergency",
            description="Multiple hospitals have large quantities of medicines expiring within 30 days. Tests accelerated consumption, redistribution to high-demand hospitals, and waste minimization.",
            duration_days=60,
            parameters={
                # Demand surge to accelerate consumption
                "demand_multiplier": 1.5,
                "surge_pattern": "GRADUAL",
                "ramp_up_days": 7,
                # Supply disruption - no new supply for expiring items
                "supplier_disruption": True,
                "affected_suppliers": "EXPIRING_MEDICINES",
                "disruption_days": 60,
                # Expiry simulation
                "simulate_expiry": True,
                "expiry_acceleration_days": 0,  # Use actual expiry dates
                "expiry_warning_days": 30,
            },
            affected_hospitals="ALL",
            affected_medicines="ALL",
        )

    @staticmethod
    def multiple_hospital_shortages() -> ScenarioConfig:
        """
        Scenario 3: Multiple Hospital Shortages
        - Regional disaster affects multiple hospitals
        - Tests network-wide coordination
        """
        return ScenarioConfig(
            scenario_type=ScenarioType.COMBINED,
            name="Multiple Hospital Shortages (Regional Disaster)",
            description="Regional event (earthquake, flood, power outage) affects 5+ hospitals in same area. Simultaneous demand surge + facility outages + transport disruption. Tests network-wide coordination and prioritization.",
            duration_days=21,
            parameters={
                # Demand surge
                "demand_multiplier": 3.0,
                "surge_pattern": "IMMEDIATE",
                "ramp_up_days": 1,
                "ramp_down_days": 7,
                # Facility outages
                "facility_outages": [
                    {"hospital_id": "AUTO_SELECT_5", "outage_days": 7, "outage_type": "PARTIAL"},
                ],
                # Transport disruption
                "transport_disruption": True,
                "transport_delay_hours": 24,
                "transport_affected_routes": "REGIONAL",
                # Supply disruption
                "supplier_disruption": True,
                "disruption_days": 14,
                "partial_reduction": 0.3,
            },
            affected_hospitals="REGIONAL_CLUSTER",
            affected_categories=["ALL"],
        )

    @staticmethod
    def supplier_delay() -> ScenarioConfig:
        """
        Scenario 4: Supplier Delay
        - Major supplier has extended disruption
        - Tests alternative sourcing and inventory stretching
        """
        return ScenarioConfig(
            scenario_type=ScenarioType.SUPPLY_DISRUPTION,
            name="Major Supplier Delay",
            description="Primary supplier for critical medicines experiences 21-day disruption (quality issue, regulatory, logistics). Tests alternative supplier activation, inventory conservation, and redistribution.",
            duration_days=35,
            parameters={
                "supplier_disruption": True,
                "affected_suppliers": "PRIMARY_SUPPLIERS",
                "disruption_type": "COMPLETE",
                "disruption_days": 21,
                "alternative_suppliers": True,
                "alternative_lead_time_penalty_days": 14,
                "lead_time_increase_days": 14,
                # Inventory conservation
                "demand_reduction_measures": True,
                "conservation_factor": 0.8,  # 20% demand reduction through rationing
            },
            affected_hospitals="ALL",
            affected_medicines="FROM_AFFECTED_SUPPLIERS",
        )

    @staticmethod
    def increased_demand() -> ScenarioConfig:
        """
        Scenario 5: Increased Demand (Pandemic/Seasonal)
        - Sustained 2-3x demand increase over 60-90 days
        - Tests long-term procurement planning and capacity
        """
        return ScenarioConfig(
            scenario_type=ScenarioType.DEMAND_SURGE,
            name="Sustained Demand Increase (Pandemic Wave)",
            description="Pandemic wave or severe seasonal outbreak causes 2.5x sustained demand for respiratory, antiviral, and supportive care medicines over 60 days. Tests long-term procurement, redistribution, and capacity planning.",
            duration_days=60,
            parameters={
                "demand_multiplier": 2.5,
                "surge_pattern": "GRADUAL",
                "ramp_up_days": 7,
                "ramp_down_days": 14,
                "affected_categories": ["RESPIRATORY", "ANTIVIRAL", "ANTIBIOTIC", "ANALGESIC", "CORTICOSTEROID", "ANTICOAGULANT"],
                # Procurement stress
                "procurement_lead_time_increase": 7,
                "supplier_capacity_limit": 1.5,  # Suppliers can only deliver 1.5x normal
            },
            affected_hospitals="ALL",
            affected_categories=["RESPIRATORY", "ANTIVIRAL", "ANTIBIOTIC", "ANALGESIC", "CORTICOSTEROID", "ANTICOAGULANT"],
        )

    @staticmethod
    def all_presets() -> Dict[str, ScenarioConfig]:
        """Get all preset scenarios"""
        return {
            "sudden_shortage": PresetScenarios.sudden_shortage(),
            "expiry_emergency": PresetScenarios.expiry_emergency(),
            "multiple_hospital_shortages": PresetScenarios.multiple_hospital_shortages(),
            "supplier_delay": PresetScenarios.supplier_delay(),
            "increased_demand": PresetScenarios.increased_demand(),
        }


# =========================================================================
# Detailed Scenario Classes (for engine consumption)
# =========================================================================

class DemandSurgeScenario:
    """Demand surge scenario logic"""

    def __init__(self, config: ScenarioConfig):
        self.config = config
        self.params = config.parameters

    def get_multiplier(self, day: int) -> float:
        """Get demand multiplier for a specific day"""
        base_multiplier = self.params.get("demand_multiplier", 2.0)
        pattern = self.params.get("surge_pattern", "IMMEDIATE")
        ramp_up = self.params.get("ramp_up_days", 0)
        ramp_down = self.params.get("ramp_down_days", 0)
        duration = self.config.duration_days

        if pattern == "IMMEDIATE":
            return base_multiplier

        elif pattern == "GRADUAL":
            if day <= ramp_up:
                # Linear ramp up
                return 1.0 + (base_multiplier - 1.0) * (day / max(ramp_up, 1))
            elif day > duration - ramp_down:
                # Linear ramp down
                progress = (day - (duration - ramp_down)) / max(ramp_down, 1)
                return base_multiplier - (base_multiplier - 1.0) * progress
            else:
                return base_multiplier

        elif pattern == "SEASONAL":
            # Sinusoidal pattern
            phase = (day / duration) * 2 * math.pi
            return 1.0 + (base_multiplier - 1.0) * 0.5 * (1 + math.sin(phase - math.pi/2))

        elif pattern == "SPIKE":
            # Short spike in middle
            spike_start = duration // 3
            spike_duration = duration // 6
            if spike_start <= day < spike_start + spike_duration:
                return base_multiplier
            return 1.0

        return base_multiplier

    def is_affected(self, hospital_id: UUID, medicine_id: UUID, hospital_categories: List[str]) -> bool:
        """Check if hospital-medicine is affected"""
        # Check hospital filter
        if self.config.affected_hospitals != "ALL":
            if isinstance(self.config.affected_hospitals, list):
                if hospital_id not in self.config.affected_hospitals:
                    return False
            elif self.config.affected_hospitals == "REGIONAL_CLUSTER":
                # Would need geographic logic - simplified for now
                pass

        # Check medicine/category filter
        if self.config.affected_categories:
            if not any(cat in hospital_categories for cat in self.config.affected_categories):
                return False

        return True


class SupplyDisruptionScenario:
    """Supply disruption scenario logic"""

    def __init__(self, config: ScenarioConfig):
        self.config = config
        self.params = config.parameters

    def is_supplier_affected(self, supplier_id: UUID) -> bool:
        """Check if supplier is affected"""
        affected = self.params.get("affected_suppliers", [])
        if affected == "PRIMARY_SUPPLIERS":
            # Would check supplier.is_preferred in real implementation
            return True
        if isinstance(affected, list):
            return supplier_id in affected
        return False

    def get_supply_factor(self, day: int) -> float:
        """Get supply availability factor (0-1)"""
        disruption_days = self.params.get("disruption_days", 14)
        disruption_type = self.params.get("disruption_type", "COMPLETE")
        partial_reduction = self.params.get("partial_reduction", 0.5)

        if day <= disruption_days:
            if disruption_type == "COMPLETE":
                return 0.0
            else:
                return partial_reduction
        return 1.0

    def get_lead_time_penalty(self, day: int) -> int:
        """Get additional lead time days"""
        if day <= self.params.get("disruption_days", 14):
            return self.params.get("lead_time_increase_days", 7)
        return 0


class FacilityOutageScenario:
    """Facility outage scenario logic"""

    def __init__(self, config: ScenarioConfig):
        self.config = config
        self.params = config.parameters

    def is_hospital_affected(self, hospital_id: UUID) -> bool:
        """Check if hospital has outage"""
        outages = self.params.get("facility_outages", [])
        for outage in outages:
            if outage.get("hospital_id") == "AUTO_SELECT_5":
                # In real implementation, would select based on geography
                return True
            if outage.get("hospital_id") == str(hospital_id):
                return True
        return False

    def get_outage_status(self, hospital_id: UUID, day: int) -> Dict[str, Any]:
        """Get outage status for hospital on day"""
        outages = self.params.get("facility_outages", [])
        for outage in outages:
            if outage.get("hospital_id") in [str(hospital_id), "AUTO_SELECT_5"]:
                outage_days = outage.get("outage_days", 7)
                if day <= outage_days:
                    return {
                        "is_outage": True,
                        "outage_type": outage.get("outage_type", "PARTIAL"),
                        "inventory_accessible": outage.get("inventory_accessible", False),
                        "patient_transfer": outage.get("patient_transfer", True),
                        "receiving_hospitals": outage.get("receiving_hospitals", []),
                    }
        return {"is_outage": False}

    def get_patient_transfer_demand(self, hospital_id: UUID, day: int) -> float:
        """Get additional demand from patient transfers"""
        status = self.get_outage_status(hospital_id, day)
        if status.get("is_outage") and status.get("patient_transfer"):
            # Simplified: receiving hospitals get 20% more demand
            return 0.2
        return 0.0


class CombinedScenario:
    """Combined scenario with multiple sub-scenarios"""

    def __init__(self, config: ScenarioConfig):
        self.config = config
        self.params = config.parameters
        self.sub_scenarios = self._parse_sub_scenarios()

    def _parse_sub_scenarios(self) -> List:
        """Parse sub-scenarios from config"""
        subs = []
        for sub_config in self.params.get("sub_scenarios", []):
            sub_type = sub_config.get("type")
            if sub_type == "DEMAND_SURGE":
                subs.append(DemandSurgeScenario(ScenarioConfig(
                    scenario_type=ScenarioType.DEMAND_SURGE,
                    name="sub",
                    description="",
                    duration_days=self.config.duration_days,
                    parameters=sub_config.get("parameters", {}),
                )))
            elif sub_type == "SUPPLY_DISRUPTION":
                subs.append(SupplyDisruptionScenario(ScenarioConfig(
                    scenario_type=ScenarioType.SUPPLY_DISRUPTION,
                    name="sub",
                    description="",
                    duration_days=self.config.duration_days,
                    parameters=sub_config.get("parameters", {}),
                )))
            elif sub_type == "FACILITY_OUTAGE":
                subs.append(FacilityOutageScenario(ScenarioConfig(
                    scenario_type=ScenarioType.FACILITY_OUTAGE,
                    name="sub",
                    description="",
                    duration_days=self.config.duration_days,
                    parameters=sub_config.get("parameters", {}),
                )))
        return subs

    def get_combined_demand_multiplier(self, day: int, hospital_id: UUID, medicine_id: UUID, hospital_categories: List[str]) -> float:
        """Combine demand multipliers from all sub-scenarios"""
        multipliers = [1.0]
        for sub in self.sub_scenarios:
            if isinstance(sub, DemandSurgeScenario):
                if sub.is_affected(hospital_id, medicine_id, hospital_categories):
                    multipliers.append(sub.get_multiplier(day))

        interaction = self.params.get("interaction_model", "MULTIPLICATIVE")
        if interaction == "MULTIPLICATIVE":
            result = 1.0
            for m in multipliers:
                result *= m
            return result
        else:  # ADDITIVE
            return sum(multipliers) - (len(multipliers) - 1)

    def get_supply_factor(self, day: int, supplier_id: UUID) -> float:
        """Combine supply factors"""
        factors = [1.0]
        for sub in self.sub_scenarios:
            if isinstance(sub, SupplyDisruptionScenario):
                if sub.is_supplier_affected(supplier_id):
                    factors.append(sub.get_supply_factor(day))
        return min(factors)  # Most restrictive

    def get_hospital_status(self, hospital_id: UUID, day: int) -> Dict[str, Any]:
        """Get combined hospital status"""
        status = {"is_outage": False}
        for sub in self.sub_scenarios:
            if isinstance(sub, FacilityOutageScenario):
                sub_status = sub.get_outage_status(hospital_id, day)
                if sub_status.get("is_outage"):
                    status = sub_status
                    break
        return status