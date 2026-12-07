"""
Tests for Emergency Scenario Simulator - 5 Preset Scenarios

Tests each of the 5 built-in emergency scenarios:
1. Sudden Medicine Shortage
2. Expiry Emergency
3. Multiple Hospital Shortages (Regional Disaster)
4. Major Supplier Delay
5. Sustained Demand Increase (Pandemic Wave)
"""
import pytest
from datetime import date, timedelta
from uuid import UUID, uuid4
from unittest.mock import AsyncMock, MagicMock, patch

from app.ai.simulation.scenarios import (
    ScenarioConfig,
    ScenarioType,
    PresetScenarios,
    DemandSurgeScenario,
    SupplyDisruptionScenario,
    FacilityOutageScenario,
    CombinedScenario,
)
from app.ai.simulation.runner import (
    SimulationRunner,
    SimulationEngine,
    SimulationState,
    SimulationResult,
    HospitalSimulationResult,
    MedicineSimulationResult,
    TransferNetworkResult,
    ProcurementResult,
    DailySnapshot,
    ActionItem,
    HospitalSimState,
    SimBatch,
)
from app.ai.simulation.comparison import (
    SimulationComparison,
    ComparisonMetric,
    MetricComparison,
    HospitalComparison,
    MedicineComparison,
    NetworkComparison,
    SimulationComparisonResult,
)


class TestPresetScenarios:
    """Test all 5 preset scenarios"""

    def test_sudden_shortage_preset(self):
        """Test Sudden Medicine Shortage preset"""
        config = PresetScenarios.sudden_shortage()

        assert config.scenario_type == ScenarioType.DEMAND_SURGE
        assert config.name == "Sudden Medicine Shortage"
        assert config.duration_days == 14
        assert config.parameters["demand_multiplier"] == 5.0
        assert config.parameters["surge_pattern"] == "IMMEDIATE"
        assert config.parameters["target_medicine_categories"] == ["INSULIN", "ANTIBIOTIC", "ANTICOAGULANT", "BLOOD_PRODUCT"]
        assert config.parameters["trigger_stockout"] is True
        assert config.affected_categories == ["INSULIN", "ANTIBIOTIC", "ANTICOAGULANT", "BLOOD_PRODUCT"]

    def test_expiry_emergency_preset(self):
        """Test Expiry Emergency preset"""
        config = PresetScenarios.expiry_emergency()

        assert config.scenario_type == ScenarioType.COMBINED
        assert config.name == "Expiry Emergency"
        assert config.duration_days == 60
        assert config.parameters["demand_multiplier"] == 1.5
        assert config.parameters["surge_pattern"] == "GRADUAL"
        assert config.parameters["supplier_disruption"] is True
        assert config.parameters["simulate_expiry"] is True
        assert config.parameters["expiry_warning_days"] == 30

    def test_multiple_hospital_shortages_preset(self):
        """Test Multiple Hospital Shortages preset"""
        config = PresetScenarios.multiple_hospital_shortages()

        assert config.scenario_type == ScenarioType.COMBINED
        assert config.name == "Multiple Hospital Shortages (Regional Disaster)"
        assert config.duration_days == 21
        assert config.parameters["demand_multiplier"] == 3.0
        assert config.parameters["facility_outages"] is not None
        assert config.parameters["transport_disruption"] is True
        assert config.parameters["transport_delay_hours"] == 24
        assert config.parameters["supplier_disruption"] is True
        assert config.parameters["partial_reduction"] == 0.3

    def test_supplier_delay_preset(self):
        """Test Major Supplier Delay preset"""
        config = PresetScenarios.supplier_delay()

        assert config.scenario_type == ScenarioType.SUPPLY_DISRUPTION
        assert config.name == "Major Supplier Delay"
        assert config.duration_days == 35
        assert config.parameters["supplier_disruption"] is True
        assert config.parameters["affected_suppliers"] == "PRIMARY_SUPPLIERS"
        assert config.parameters["disruption_type"] == "COMPLETE"
        assert config.parameters["disruption_days"] == 21
        assert config.parameters["alternative_suppliers"] is True
        assert config.parameters["alternative_lead_time_penalty_days"] == 14
        assert config.parameters["demand_reduction_measures"] is True
        assert config.parameters["conservation_factor"] == 0.8

    def test_increased_demand_preset(self):
        """Test Sustained Demand Increase preset"""
        config = PresetScenarios.increased_demand()

        assert config.scenario_type == ScenarioType.DEMAND_SURGE
        assert config.name == "Sustained Demand Increase (Pandemic Wave)"
        assert config.duration_days == 60
        assert config.parameters["demand_multiplier"] == 2.5
        assert config.parameters["surge_pattern"] == "GRADUAL"
        assert config.parameters["ramp_up_days"] == 7
        assert config.parameters["ramp_down_days"] == 14
        assert "RESPIRATORY" in config.parameters["affected_categories"]
        assert "ANTIVIRAL" in config.parameters["affected_categories"]
        assert config.parameters["procurement_lead_time_increase"] == 7
        assert config.parameters["supplier_capacity_limit"] == 1.5

    def test_all_presets_available(self):
        """Test all 5 presets are available"""
        presets = PresetScenarios.all_presets()
        assert len(presets) == 5
        assert "sudden_shortage" in presets
        assert "expiry_emergency" in presets
        assert "multiple_hospital_shortages" in presets
        assert "supplier_delay" in presets
        assert "increased_demand" in presets


class TestScenarioConfig:
    """Test scenario configuration serialization"""

    def test_to_dict(self):
        """Test serialization to dictionary"""
        config = PresetScenarios.sudden_shortage()
        data = config.to_dict()

        assert data["scenario_type"] == "DEMAND_SURGE"
        assert data["name"] == "Sudden Medicine Shortage"
        assert data["duration_days"] == 14
        assert data["parameters"]["demand_multiplier"] == 5.0
        assert data["affected_categories"] == ["INSULIN", "ANTIBIOTIC", "ANTICOAGULANT", "BLOOD_PRODUCT"]

    def test_from_dict(self):
        """Test deserialization from dictionary"""
        original = PresetScenarios.sudden_shortage()
        data = original.to_dict()
        restored = ScenarioConfig.from_dict(data)

        assert restored.scenario_type == original.scenario_type
        assert restored.name == original.name
        assert restored.duration_days == original.duration_days
        assert restored.parameters == original.parameters


class TestDemandSurgeScenario:
    """Test demand surge scenario logic"""

    def test_immediate_multiplier(self):
        """Test immediate surge pattern"""
        config = ScenarioConfig(
            scenario_type=ScenarioType.DEMAND_SURGE,
            name="Test",
            description="Test",
            duration_days=10,
            parameters={"demand_multiplier": 3.0, "surge_pattern": "IMMEDIATE"},
        )
        scenario = DemandSurgeScenario(config)

        # Should be 3.0 for all days
        for day in range(1, 11):
            assert scenario.get_multiplier(day) == 3.0

    def test_gradual_ramp_up(self):
        """Test gradual ramp up pattern"""
        config = ScenarioConfig(
            scenario_type=ScenarioType.DEMAND_SURGE,
            name="Test",
            description="Test",
            duration_days=10,
            parameters={
                "demand_multiplier": 3.0,
                "surge_pattern": "GRADUAL",
                "ramp_up_days": 5,
                "ramp_down_days": 2,
            },
        )
        scenario = DemandSurgeScenario(config)

        # Day 1: 1.0 + (3-1)*1/5 = 1.4
        assert abs(scenario.get_multiplier(1) - 1.4) < 0.01
        # Day 5: 3.0 (peak)
        assert scenario.get_multiplier(5) == 3.0
        # Day 9: ramp down starts (day 10 - 2 + 1 = 9)
        assert scenario.get_multiplier(9) < 3.0
        # Day 10: back towards 1.0
        assert scenario.get_multiplier(10) < scenario.get_multiplier(9)

    def test_seasonal_pattern(self):
        """Test seasonal sinusoidal pattern"""
        config = ScenarioConfig(
            scenario_type=ScenarioType.DEMAND_SURGE,
            name="Test",
            description="Test",
            duration_days=12,
            parameters={"demand_multiplier": 3.0, "surge_pattern": "SEASONAL"},
        )
        scenario = DemandSurgeScenario(config)

        # Should vary between 1.0 and 3.0
        multipliers = [scenario.get_multiplier(d) for d in range(1, 13)]
        assert min(multipliers) >= 1.0
        assert max(multipliers) <= 3.0

    def test_spike_pattern(self):
        """Test spike pattern"""
        config = ScenarioConfig(
            scenario_type=ScenarioType.DEMAND_SURGE,
            name="Test",
            description="Test",
            duration_days=12,
            parameters={"demand_multiplier": 5.0, "surge_pattern": "SPIKE"},
        )
        scenario = DemandSurgeScenario(config)

        # Spike in middle (days 4-5 for duration 12)
        assert scenario.get_multiplier(1) == 1.0
        assert scenario.get_multiplier(4) == 5.0
        assert scenario.get_multiplier(5) == 5.0
        assert scenario.get_multiplier(6) == 1.0
        assert scenario.get_multiplier(12) == 1.0

    def test_is_affected_filtering(self):
        """Test hospital/medicine filtering"""
        config = ScenarioConfig(
            scenario_type=ScenarioType.DEMAND_SURGE,
            name="Test",
            description="Test",
            duration_days=10,
            parameters={"demand_multiplier": 2.0},
            affected_hospitals="ALL",
            affected_categories=["ANTIBIOTIC"],
        )
        scenario = DemandSurgeScenario(config)

        hospital_id = uuid4()
        medicine_id = uuid4()

        # Affected category
        assert scenario.is_affected(hospital_id, medicine_id, ["ANTIBIOTIC"]) is True
        # Non-affected category
        assert scenario.is_affected(hospital_id, medicine_id, ["ANALGESIC"]) is False


class TestSupplyDisruptionScenario:
    """Test supply disruption scenario logic"""

    def test_complete_disruption(self):
        """Test complete supply disruption"""
        config = ScenarioConfig(
            scenario_type=ScenarioType.SUPPLY_DISRUPTION,
            name="Test",
            description="Test",
            duration_days=20,
            parameters={
                "supplier_disruption": True,
                "affected_suppliers": "PRIMARY_SUPPLIERS",
                "disruption_type": "COMPLETE",
                "disruption_days": 14,
            },
        )
        scenario = SupplyDisruptionScenario(config)

        supplier_id = uuid4()
        assert scenario.is_supplier_affected(supplier_id) is True

        # During disruption
        assert scenario.get_supply_factor(1) == 0.0
        assert scenario.get_supply_factor(14) == 0.0
        # After disruption
        assert scenario.get_supply_factor(15) == 1.0

        # Lead time penalty during disruption
        assert scenario.get_lead_time_penalty(1) == 7  # default
        assert scenario.get_lead_time_penalty(15) == 0

    def test_partial_disruption(self):
        """Test partial supply disruption"""
        config = ScenarioConfig(
            scenario_type=ScenarioType.SUPPLY_DISRUPTION,
            name="Test",
            description="Test",
            duration_days=20,
            parameters={
                "supplier_disruption": True,
                "disruption_type": "PARTIAL",
                "partial_reduction": 0.4,
                "disruption_days": 10,
            },
        )
        scenario = SupplyDisruptionScenario(config)

        assert scenario.get_supply_factor(1) == 0.4
        assert scenario.get_supply_factor(10) == 0.4
        assert scenario.get_supply_factor(11) == 1.0


class TestFacilityOutageScenario:
    """Test facility outage scenario logic"""

    def test_outage_status(self):
        """Test outage status retrieval"""
        config = ScenarioConfig(
            scenario_type=ScenarioType.FACILITY_OUTAGE,
            name="Test",
            description="Test",
            duration_days=14,
            parameters={
                "facility_outages": [
                    {"hospital_id": "AUTO_SELECT_5", "outage_days": 7, "outage_type": "PARTIAL", "inventory_accessible": False},
                ]
            },
        )
        scenario = FacilityOutageScenario(config)

        hospital_id = uuid4()

        # During outage
        status = scenario.get_outage_status(hospital_id, 1)
        assert status["is_outage"] is True
        assert status["outage_type"] == "PARTIAL"
        assert status["inventory_accessible"] is False

        status = scenario.get_outage_status(hospital_id, 7)
        assert status["is_outage"] is True

        # After outage
        status = scenario.get_outage_status(hospital_id, 8)
        assert status["is_outage"] is False

    def test_patient_transfer_demand(self):
        """Test patient transfer demand calculation"""
        config = ScenarioConfig(
            scenario_type=ScenarioType.FACILITY_OUTAGE,
            name="Test",
            description="Test",
            duration_days=14,
            parameters={
                "facility_outages": [
                    {"hospital_id": "AUTO_SELECT_5", "outage_days": 7, "outage_type": "PARTIAL", "patient_transfer": True},
                ]
            },
        )
        scenario = FacilityOutageScenario(config)

        hospital_id = uuid4()

        # During outage with patient transfer
        demand = scenario.get_patient_transfer_demand(hospital_id, 1)
        assert demand == 0.2

        # After outage
        demand = scenario.get_patient_transfer_demand(hospital_id, 8)
        assert demand == 0.0


class TestCombinedScenario:
    """Test combined scenario logic"""

    def test_multiplicative_interaction(self):
        """Test multiplicative interaction of sub-scenarios"""
        config = ScenarioConfig(
            scenario_type=ScenarioType.COMBINED,
            name="Test",
            description="Test",
            duration_days=10,
            parameters={
                "interaction_model": "MULTIPLICATIVE",
                "sub_scenarios": [
                    {"type": "DEMAND_SURGE", "parameters": {"demand_multiplier": 2.0, "surge_pattern": "IMMEDIATE"}},
                    {"type": "DEMAND_SURGE", "parameters": {"demand_multiplier": 1.5, "surge_pattern": "IMMEDIATE"}},
                ],
            },
        )
        scenario = CombinedScenario(config)

        multiplier = scenario.get_combined_demand_multiplier(1, uuid4(), uuid4(), ["TEST"])
        # 2.0 * 1.5 = 3.0
        assert abs(multiplier - 3.0) < 0.01

    def test_additive_interaction(self):
        """Test additive interaction of sub-scenarios"""
        config = ScenarioConfig(
            scenario_type=ScenarioType.COMBINED,
            name="Test",
            description="Test",
            duration_days=10,
            parameters={
                "interaction_model": "ADDITIVE",
                "sub_scenarios": [
                    {"type": "DEMAND_SURGE", "parameters": {"demand_multiplier": 2.0, "surge_pattern": "IMMEDIATE"}},
                    {"type": "DEMAND_SURGE", "parameters": {"demand_multiplier": 1.5, "surge_pattern": "IMMEDIATE"}},
                ],
            },
        )
        scenario = CombinedScenario(config)

        multiplier = scenario.get_combined_demand_multiplier(1, uuid4(), uuid4(), ["TEST"])
        # (2.0 - 1) + (1.5 - 1) + 1 = 2.5
        assert abs(multiplier - 2.5) < 0.01

    def test_supply_factor_min(self):
        """Test supply factor takes minimum (most restrictive)"""
        config = ScenarioConfig(
            scenario_type=ScenarioType.COMBINED,
            name="Test",
            description="Test",
            duration_days=20,
            parameters={
                "sub_scenarios": [
                    {"type": "SUPPLY_DISRUPTION", "parameters": {"disruption_type": "COMPLETE", "disruption_days": 10, "affected_suppliers": "PRIMARY_SUPPLIERS"}},
                    {"type": "SUPPLY_DISRUPTION", "parameters": {"disruption_type": "PARTIAL", "partial_reduction": 0.5, "disruption_days": 10, "affected_suppliers": "PRIMARY_SUPPLIERS"}},
                ],
            },
        )
        scenario = CombinedScenario(config)

        supplier_id = uuid4()
        # Should take minimum (0.0 for complete disruption)
        assert scenario.get_supply_factor(1, supplier_id) == 0.0


class TestSimulationComparison:
    """Test simulation comparison functionality"""

    def test_metric_comparison(self):
        """Test single metric comparison"""
        comparator = SimulationComparison()

        # Test improvement (lower is better for stockouts)
        metric = comparator._create_metric_comparison(
            ComparisonMetric.SHORTAGE_EVENTS,
            baseline=10.0,
            scenario=5.0,
            direction_polarity=-1,
            interpretation="Fewer stockouts = better",
        )

        assert metric.baseline_value == 10.0
        assert metric.scenario_value == 5.0
        assert metric.absolute_change == -5.0
        assert metric.relative_change_pct == -50.0
        assert metric.direction == "improved"

    def test_metric_comparison_worsened(self):
        """Test metric worsening"""
        comparator = SimulationComparison()

        metric = comparator._create_metric_comparison(
            ComparisonMetric.ESTIMATED_COST,
            baseline=1000.0,
            scenario=1500.0,
            direction_polarity=-1,
            interpretation="Higher cost = worse",
        )

        assert metric.direction == "worsened"
        assert metric.relative_change_pct == 50.0

    def test_compare_with_baseline(self):
        """Test full comparison with baseline"""
        comparator = SimulationComparison()

        baseline = {
            "summary": {
                "total_hospitals": 10,
                "projected_stockouts": 5,
                "critical_gaps": 1,
                "recommended_transfers": 3,
                "emergency_procurement_needed": 2,
                "estimated_cost": 50000,
            },
            "hospital_results": [
                {
                    "hospital_id": str(uuid4()),
                    "hospital_name": "Hospital A",
                    "initial_total_stock": 1000,
                    "final_total_stock": 1000,
                    "stockout_events": 0,
                    "transfers_received": 0,
                    "transfers_sent": 0,
                    "waste_from_expiry": 0,
                }
            ],
            "medicine_results": [
                {
                    "medicine_id": str(uuid4()),
                    "medicine_name": "Medicine X",
                    "network_shortage_peak": 0,
                    "transfers_executed": 0,
                    "procurement_executed": 0,
                }
            ],
        }

        scenario = {
            "summary": {
                "total_hospitals": 10,
                "projected_stockouts": 15,
                "critical_gaps": 4,
                "recommended_transfers": 12,
                "emergency_procurement_needed": 8,
                "estimated_cost": 120000,
            },
            "hospital_results": [
                {
                    "hospital_id": str(uuid4()),
                    "hospital_name": "Hospital A",
                    "initial_total_stock": 1000,
                    "final_total_stock": 500,
                    "stockout_events": 5,
                    "transfers_received": 3,
                    "transfers_sent": 1,
                    "waste_from_expiry": 50,
                }
            ],
            "medicine_results": [
                {
                    "medicine_id": str(uuid4()),
                    "medicine_name": "Medicine X",
                    "network_shortage_peak": 500,
                    "transfers_executed": 10,
                    "procurement_executed": 5,
                }
            ],
        }

        scenario_id = uuid4()
        comparison = comparator.compare_with_baseline(baseline, scenario, scenario_id, "Test Scenario")

        assert comparison.scenario_id == scenario_id
        assert comparison.scenario_name == "Test Scenario"
        assert comparison.network_comparison.risk_level_change == "ESCALATED"
        assert comparison.network_comparison.summary == "Scenario worsens network position: 5 metrics worsened, 0 improved."
        assert len(comparison.hospital_comparisons) == 2  # Two hospitals (different IDs in baseline vs scenario)
        assert len(comparison.key_insights) > 0
        assert len(comparison.recommended_actions) > 0


class TestMultiRunComparison:
    """Test multiple run comparison"""

    def test_compare_multiple_runs(self):
        """Test statistical comparison across runs"""
        comparator = SimulationComparison()

        runs = [
            {"projected_stockouts": 10, "critical_gaps": 2, "recommended_transfers": 5, "emergency_procurement_needed": 3, "estimated_cost": 50000, "daily_snapshots": list(range(14)), "hospital_results": []},
            {"projected_stockouts": 12, "critical_gaps": 2, "recommended_transfers": 6, "emergency_procurement_needed": 4, "estimated_cost": 55000, "daily_snapshots": list(range(14)), "hospital_results": []},
            {"projected_stockouts": 11, "critical_gaps": 3, "recommended_transfers": 5, "emergency_procurement_needed": 3, "estimated_cost": 52000, "daily_snapshots": list(range(14)), "hospital_results": []},
        ]

        names = ["Run 1", "Run 2", "Run 3"]
        result = comparator.compare_multiple_runs(runs, names)

        assert result["run_count"] == 3
        # The method uses different key names internally
        assert "total_stockouts" in result["statistics"]
        stats = result["statistics"]["total_stockouts"]
        assert stats["min"] == 10
        assert stats["max"] == 12
        assert stats["mean"] == 11.0
        assert "stability" in result
        assert "conclusion" in result


class TestSimulationRunner:
    """Test simulation runner components"""

    def test_simulation_state_creation(self):
        """Test simulation state data structure"""
        scenario_id = uuid4()
        config = PresetScenarios.sudden_shortage()

        state = SimulationState(
            scenario_id=scenario_id,
            scenario_config=config,
        )

        assert state.scenario_id == scenario_id
        assert state.scenario_config == config
        assert state.current_day == 0
        assert state.hospitals == {}
        assert state.events == []

    def test_hospital_sim_state(self):
        """Test hospital simulation state"""
        hospital_id = uuid4()
        state = HospitalSimState(
            hospital_id=hospital_id,
            hospital_name="Test Hospital",
            latitude=40.7128,
            longitude=-74.0060,
            safety_stock={"med1": 100},
            procurement_lead_times={"med1": 7},
        )

        assert state.hospital_id == hospital_id
        assert state.hospital_name == "Test Hospital"
        assert state.safety_stock["med1"] == 100

    def test_sim_batch_available_quantity(self):
        """Test SimBatch available quantity calculation"""
        batch = SimBatch(
            id=uuid4(),
            hospital_id=uuid4(),
            medicine_id=uuid4(),
            batch_number="BATCH001",
            quantity_on_hand=500,
            quantity_reserved=50,
            expiry_date=date.today() + timedelta(days=30),
        )

        assert batch.available_quantity == 450


class TestSimulationResult:
    """Test simulation result data structures"""

    def test_simulation_result_creation(self):
        """Test creating a complete simulation result"""
        scenario_id = uuid4()

        result = SimulationResult(
            scenario_id=scenario_id,
            scenario_name="Test Scenario",
            status="COMPLETED",
            duration_seconds=5.5,
            total_hospitals=10,
            medicines_affected=5,
            projected_stockouts=15,
            critical_gaps=3,
            recommended_transfers=10,
            emergency_procurement_needed=5,
            estimated_cost=125000.0,
            hospital_results=[],
            medicine_results=[],
            transfer_network=TransferNetworkResult(
                total_proposed=10,
                total_executed=8,
                total_quantity=5000,
                avg_transport_hours=12.5,
                completion_rate=0.8,
                donor_utilization={},
                recipient_coverage={},
            ),
            procurement_plan=ProcurementResult(
                total_orders=5,
                total_quantity=2000,
                total_cost=75000.0,
                by_supplier={},
                by_urgency={"EMERGENCY": 5},
            ),
            daily_snapshots=[],
            key_findings=["Finding 1", "Finding 2"],
            action_items=[
                ActionItem(priority="CRITICAL", category="TRANSFER", description="Urgent transfer needed"),
            ],
            started_at=date.today(),
            completed_at=date.today(),
        )

        assert result.scenario_id == scenario_id
        assert result.projected_stockouts == 15
        assert len(result.key_findings) == 2
        assert len(result.action_items) == 1


# Pytest configuration
pytestmark = pytest.mark.asyncio


if __name__ == "__main__":
    pytest.main([__file__, "-v"])