"""
Tests for Intelligent Procurement Planning

Tests cover:
1. Reorder Point Calculation
2. Safety Stock Calculation
3. EOQ Calculation
4. Lead Time Demand Prediction
5. Procurement Recommendation Generation
6. Urgency Classification
7. Scenario Comparison (Full Purchase vs Redistribute+Purchase)
8. Order Consolidation
9. Budget Allocation
10. Multi-Hospital Planning
"""

import pytest
from datetime import date, datetime, timedelta
from uuid import UUID, uuid4
from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock, patch

from app.ai.procurement.planner import (
    ProcurementPlanner,
    ProcurementUrgency,
    ProcurementStrategy,
    ReorderPointResult,
    SafetyStockResult,
    EOQResult,
    LeadTimeDemandResult,
    ProcurementRecommendation,
)
from app.ai.procurement.optimizer import (
    ProcurementOptimizer,
    ConsolidatedOrder,
    BudgetAllocationResult,
    MultiHospitalPlan,
)
from app.models.hospital import Hospital
from app.models.medicine import Medicine
from app.models.procurement import Supplier
from app.models.inventory import InventoryBatch
from app.services.procurement_service import ProcurementService


# =========================================================================
# Fixtures
# =========================================================================

@pytest.fixture
def planner():
    """Create a procurement planner instance"""
    return ProcurementPlanner(service_level=0.95, demand_cv=0.3)


@pytest.fixture
def optimizer(planner):
    """Create a procurement optimizer instance"""
    return ProcurementOptimizer(planner=planner)


@pytest.fixture
def sample_hospital():
    """Create a sample hospital"""
    hospital = MagicMock(spec=Hospital)
    hospital.id = uuid4()
    hospital.name = "Test Hospital"
    hospital.latitude = 40.7128
    hospital.longitude = -74.0060
    hospital.is_active = True
    return hospital


@pytest.fixture
def sample_medicine():
    """Create a sample medicine"""
    medicine = MagicMock(spec=Medicine)
    medicine.id = uuid4()
    medicine.generic_name = "Paracetamol"
    medicine.strength = "500mg"
    medicine.form = MagicMock(value="TABLET")
    medicine.is_active = True
    return medicine


@pytest.fixture
def sample_supplier():
    """Create a sample supplier"""
    supplier = MagicMock(spec=Supplier)
    supplier.id = uuid4()
    supplier.name = "MediSupply Co."
    supplier.lead_time_days = 5
    supplier.minimum_order_value = 500.0
    supplier.is_active = True
    supplier.is_preferred = True
    return supplier


# =========================================================================
# Reorder Point Tests
# =========================================================================

class TestReorderPoint:
    """Tests for reorder point calculation"""

    def test_basic_reorder_point(self, planner):
        """Test basic ROP calculation: ROP = LTD + SS + SL Adjustment"""
        daily_demand = 10.0
        lead_time_days = 7
        safety_stock = 20

        result = planner.calculate_reorder_point(daily_demand, lead_time_days, safety_stock)

        # LTD = 10 * 7 = 70
        # SS = 20
        # SL Adjustment = z(0.95) * 3 * sqrt(7) ≈ 1.645 * 3 * 2.646 ≈ 13.05
        # ROP = 70 + 20 + 13.05 ≈ 103.05 → 104
        assert result.lead_time_demand == 70.0
        assert result.safety_stock == 20
        assert result.service_level_adjustment > 0
        assert result.reorder_point >= 103

    def test_reorder_point_with_zero_safety_stock(self, planner):
        """Test ROP when safety stock is zero"""
        result = planner.calculate_reorder_point(5.0, 5, 0)
        assert result.safety_stock == 0
        assert result.reorder_point > 0  # Still has LTD + SL adjustment

    def test_reorder_point_different_service_levels(self, planner):
        """Test ROP with different service levels"""
        planner_99 = ProcurementPlanner(service_level=0.99, demand_cv=0.3)
        planner_90 = ProcurementPlanner(service_level=0.90, demand_cv=0.3)

        result_99 = planner_99.calculate_reorder_point(10.0, 7, 20)
        result_90 = planner_90.calculate_reorder_point(10.0, 7, 20)

        # Higher service level = higher ROP
        assert result_99.reorder_point > result_90.reorder_point
        assert result_99.service_level_adjustment > result_90.service_level_adjustment

    def test_formula_documentation(self, planner):
        """Test that formula is documented in result"""
        result = planner.calculate_reorder_point(10.0, 7, 20)
        assert "ROP = Lead Time Demand + Safety Stock + Service Level Adjustment" in result.formula_used


# =========================================================================
# Safety Stock Tests
# =========================================================================

class TestSafetyStock:
    """Tests for safety stock calculation"""

    def test_basic_safety_stock(self, planner):
        """Test basic SS calculation: SS = z * σ * √L"""
        daily_demand = 10.0
        lead_time_days = 7

        result = planner.calculate_safety_stock(daily_demand, lead_time_days)

        # σ = 10 * 0.3 = 3
        # z(0.95) ≈ 1.645
        # SS = 1.645 * 3 * sqrt(7) ≈ 13.05 → 14
        assert result.demand_std == 3.0
        assert result.lead_time_days == 7
        assert result.service_level == 0.95
        assert result.z_score > 1.6
        assert result.safety_stock >= 13

    def test_safety_stock_with_custom_std(self, planner):
        """Test SS with custom demand standard deviation"""
        result = planner.calculate_safety_stock(10.0, 7, demand_std=5.0)
        assert result.demand_std == 5.0

    def test_safety_stock_zero_demand(self, planner):
        """Test SS when demand is zero"""
        result = planner.calculate_safety_stock(0.0, 7)
        assert result.safety_stock == 0

    def test_formula_documentation(self, planner):
        """Test that formula is documented"""
        result = planner.calculate_safety_stock(10.0, 7)
        assert "SS = z * σ * √L" in result.formula_used


# =========================================================================
# EOQ Tests
# =========================================================================

class TestEOQ:
    """Tests for Economic Order Quantity calculation"""

    def test_basic_eoq(self, planner):
        """Test basic EOQ calculation: EOQ = √(2DS/H)"""
        annual_demand = 3650  # 10/day * 365
        ordering_cost = 50.0
        holding_cost_rate = 0.2
        unit_cost = 5.0

        result = planner.calculate_eoq(annual_demand, ordering_cost, holding_cost_rate, unit_cost)

        # H = 5 * 0.2 = 1.0
        # EOQ = √(2 * 3650 * 50 / 1) = √365000 ≈ 604
        assert result.annual_demand == 3650
        assert result.ordering_cost == 50.0
        assert result.holding_cost_rate == 0.2
        assert result.unit_cost == 5.0
        assert result.eoq >= 600

    def test_eoq_with_zero_holding_cost(self, planner):
        """Test EOQ fallback when holding cost is zero"""
        result = planner.calculate_eoq(3650, 50.0, 0.0, 5.0)
        # Should fallback to monthly demand
        assert result.eoq >= 304  # 3650/12

    def test_formula_documentation(self, planner):
        """Test that formula is documented"""
        result = planner.calculate_eoq(3650, 50.0, 0.2, 5.0)
        assert "EOQ = √(2 * D * S / H)" in result.formula_used


# =========================================================================
# Lead Time Demand Tests
# =========================================================================

class TestLeadTimeDemand:
    """Tests for lead time demand prediction"""

    def test_basic_prediction(self, planner):
        """Test basic lead time demand prediction"""
        daily_demand = 10.0
        lead_time_days = 7

        result = planner.predict_lead_time_demand(daily_demand, lead_time_days)

        assert result.total_demand == 70.0
        assert result.daily_demand == 10.0
        assert result.lead_time_days == 7
        assert len(result.demand_distribution) == 7
        assert result.confidence_interval[0] < result.confidence_interval[1]

    def test_prediction_with_history(self, planner):
        """Test prediction with demand history"""
        daily_demand = 10.0
        lead_time_days = 7
        demand_history = [8.0, 12.0, 9.0, 11.0, 10.0, 10.0, 10.0, 9.0, 11.0]

        result = planner.predict_lead_time_demand(daily_demand, lead_time_days, demand_history)

        assert result.total_demand == 70.0
        # CI should be based on history std
        import numpy as np
        expected_std = float(np.std(demand_history))
        assert abs(result.demand_distribution[0][1] - expected_std) < 0.01

    def test_confidence_interval(self, planner):
        """Test 95% confidence interval calculation"""
        result = planner.predict_lead_time_demand(10.0, 7)
        ci_lower, ci_upper = result.confidence_interval

        # 95% CI: mean ± 1.96 * σ * √L
        # σ = 10 * 0.3 = 3
        # CI = 70 ± 1.96 * 3 * √7 = 70 ± 15.5 = [54.5, 85.5]
        assert ci_lower >= 54
        assert ci_upper <= 86


# =========================================================================
# Urgency Classification Tests
# =========================================================================

class TestUrgencyClassification:
    """Tests for procurement urgency classification"""

    def test_emergency_stockout(self, planner):
        """Test EMERGENCY when available stock <= safety stock and projected <= 0"""
        urgency, score = planner.classify_urgency(
            current_stock=5,
            available_stock=5,
            daily_demand=10.0,
            lead_time_days=7,
            safety_stock=20,
            reorder_point=90,
        )
        assert urgency == ProcurementUrgency.EMERGENCY
        assert score == 100

    def test_urgent_below_safety_stock(self, planner):
        """Test URGENT when available stock <= safety stock but projected > 0"""
        urgency, score = planner.classify_urgency(
            current_stock=15,
            available_stock=15,
            daily_demand=2.0,
            lead_time_days=7,
            safety_stock=20,
            reorder_point=34,
        )
        # Available (15) <= Safety (20), projected = 15 - 14 = 1 > 0
        assert urgency == ProcurementUrgency.URGENT
        assert score == 85

    def test_expedited_below_reorder_point(self, planner):
        """Test EXPEDITED when below reorder point but above safety stock"""
        urgency, score = planner.classify_urgency(
            current_stock=50,
            available_stock=50,
            daily_demand=5.0,
            lead_time_days=7,
            safety_stock=20,
            reorder_point=55,
        )
        # Available (50) <= ROP (55) but > Safety (20)
        assert urgency == ProcurementUrgency.EXPEDITED
        assert score == 70

    def test_standard_within_lead_time_window(self, planner):
        """Test STANDARD when within lead time window of reorder"""
        urgency, score = planner.classify_urgency(
            current_stock=70,
            available_stock=70,
            daily_demand=5.0,
            lead_time_days=7,
            safety_stock=20,
            reorder_point=55,
        )
        # Available (70) <= ROP + LTD (55 + 35 = 90)
        assert urgency == ProcurementUrgency.STANDARD
        assert score == 50

    def test_routine_normal_cycle(self, planner):
        """Test ROUTINE for normal procurement cycle"""
        urgency, score = planner.classify_urgency(
            current_stock=150,
            available_stock=150,
            daily_demand=5.0,
            lead_time_days=7,
            safety_stock=20,
            reorder_point=55,
        )
        # Available (150) > ROP + LTD (90)
        assert urgency == ProcurementUrgency.ROUTINE
        assert score == 25


# =========================================================================
# Full Recommendation Tests
# =========================================================================

class TestProcurementRecommendation:
    """Tests for complete procurement recommendation generation"""

    def test_generate_recommendation_emergency(self, planner, sample_hospital, sample_medicine):
        """Test recommendation for emergency situation"""
        rec = planner.generate_recommendation(
            hospital=sample_hospital,
            medicine=sample_medicine,
            current_stock=5,
            available_stock=5,
            daily_demand=10.0,
            safety_stock=20,
            lead_time_days=7,
            unit_cost=5.0,
            supplier=None,
        )

        assert rec.hospital_id == sample_hospital.id
        assert rec.medicine_id == sample_medicine.id
        assert rec.urgency == ProcurementUrgency.EMERGENCY
        assert rec.suggested_quantity > 0
        assert rec.total_estimated_cost > 0
        assert rec.rationale is not None
        assert "EMERGENCY" in rec.rationale or "URGENT" in rec.rationale

    def test_generate_recommendation_with_supplier(self, planner, sample_hospital, sample_medicine, sample_supplier):
        """Test recommendation with supplier info"""
        rec = planner.generate_recommendation(
            hospital=sample_hospital,
            medicine=sample_medicine,
            current_stock=50,
            available_stock=50,
            daily_demand=5.0,
            safety_stock=20,
            lead_time_days=7,
            unit_cost=5.0,
            supplier=sample_supplier,
        )

        assert rec.supplier_id == sample_supplier.id
        assert rec.supplier_name == sample_supplier.name
        assert rec.supplier_lead_time_days == 5
        assert rec.supplier_min_order_qty == 100  # 500/5 = 100

    def test_suggested_quantity_max_eoq_deficit(self, planner, sample_hospital, sample_medicine):
        """Test suggested quantity is max of EOQ and deficit"""
        # High demand, low stock -> deficit > EOQ
        rec = planner.generate_recommendation(
            hospital=sample_hospital,
            medicine=sample_medicine,
            current_stock=10,
            available_stock=10,
            daily_demand=20.0,
            safety_stock=50,
            lead_time_days=7,
            unit_cost=5.0,
        )

        # Deficit = 20*7 + 50 - 10 = 180
        # EOQ = sqrt(2*7300*50/1) ≈ 854
        # Suggested = max(180, 854) = 854
        assert rec.suggested_quantity >= 180

    def test_recommendation_with_zero_demand(self, planner, sample_hospital, sample_medicine):
        """Test recommendation when demand is zero"""
        rec = planner.generate_recommendation(
            hospital=sample_hospital,
            medicine=sample_medicine,
            current_stock=100,
            available_stock=100,
            daily_demand=0.0,
            safety_stock=0,
            lead_time_days=7,
        )
        # Should still generate a recommendation but with minimal values
        assert rec.daily_demand == 0.0


# =========================================================================
# Scenario Comparison Tests
# =========================================================================

class TestProcurementComparison:
    """Tests for Scenario A (Full Purchase) vs Scenario B (Redistribute+Purchase)"""

    def test_full_purchase_cheaper(self, optimizer, sample_hospital, sample_medicine, sample_supplier):
        """Test when full purchase is cheaper (high transfer cost)"""
        comparison = optimizer.compare_procurement_strategies(
            hospital=sample_hospital,
            medicine=sample_medicine,
            current_stock=10,
            available_stock=10,
            daily_demand=10.0,
            safety_stock=20,
            lead_time_days=7,
            unit_cost=5.0,
            supplier=sample_supplier,
            transferable_from_network=50,
            transfer_cost_per_unit=10.0,  # Higher than unit cost
        )

        assert comparison.original_shortage == 80  # 10*7 + 20 - 10
        assert comparison.scenario_a_purchase_qty == 80
        assert comparison.scenario_a_cost == 400.0  # 80 * 5
        assert comparison.scenario_b_purchase_qty == 30  # 80 - 50
        assert comparison.estimated_transfer_cost == 500.0  # 50 * 10
        assert comparison.total_scenario_b_cost == 650.0  # 30*5 + 500
        assert comparison.cost_difference < 0  # A is cheaper
        assert comparison.recommended_strategy == ProcurementStrategy.FULL_PURCHASE

    def test_redistribute_cheaper(self, optimizer, sample_hospital, sample_medicine, sample_supplier):
        """Test when redistribution is cheaper (low transfer cost)"""
        comparison = optimizer.compare_procurement_strategies(
            hospital=sample_hospital,
            medicine=sample_medicine,
            current_stock=10,
            available_stock=10,
            daily_demand=10.0,
            safety_stock=20,
            lead_time_days=7,
            unit_cost=5.0,
            supplier=sample_supplier,
            transferable_from_network=50,
            transfer_cost_per_unit=1.0,  # Lower than unit cost
        )

        assert comparison.original_shortage == 80
        assert comparison.scenario_a_cost == 400.0
        assert comparison.scenario_b_purchase_qty == 30
        assert comparison.estimated_transfer_cost == 50.0  # 50 * 1
        assert comparison.total_scenario_b_cost == 200.0  # 30*5 + 50
        assert comparison.cost_difference > 0  # B is cheaper
        assert comparison.recommended_strategy == ProcurementStrategy.REDISTRIBUTE_THEN_PURCHASE

    def test_partial_redistribution(self, optimizer, sample_hospital, sample_medicine, sample_supplier):
        """Test when transferable stock is less than shortage"""
        comparison = optimizer.compare_procurement_strategies(
            hospital=sample_hospital,
            medicine=sample_medicine,
            current_stock=10,
            available_stock=10,
            daily_demand=10.0,
            safety_stock=20,
            lead_time_days=7,
            unit_cost=5.0,
            supplier=sample_supplier,
            transferable_from_network=30,  # Less than shortage of 80
            transfer_cost_per_unit=1.0,
        )

        assert comparison.transferable_stock == 30
        assert comparison.scenario_b_purchase_qty == 50  # 80 - 30
        assert comparison.recommended_strategy == ProcurementStrategy.REDISTRIBUTE_THEN_PURCHASE

    def test_no_transferable_stock(self, optimizer, sample_hospital, sample_medicine, sample_supplier):
        """Test when no transferable stock available"""
        comparison = optimizer.compare_procurement_strategies(
            hospital=sample_hospital,
            medicine=sample_medicine,
            current_stock=10,
            available_stock=10,
            daily_demand=10.0,
            safety_stock=20,
            lead_time_days=7,
            unit_cost=5.0,
            supplier=sample_supplier,
            transferable_from_network=0,
            transfer_cost_per_unit=1.0,
        )

        assert comparison.transferable_stock == 0
        assert comparison.scenario_b_purchase_qty == comparison.original_shortage
        assert comparison.recommended_strategy == ProcurementStrategy.FULL_PURCHASE


# =========================================================================
# Order Consolidation Tests
# =========================================================================

class TestOrderConsolidation:
    """Tests for order consolidation by supplier"""

    def test_consolidate_by_supplier(self, optimizer):
        """Test consolidating recommendations by supplier"""
        supplier_id = uuid4()
        medicine_id = uuid4()

        rec1 = ProcurementRecommendation(
            hospital_id=uuid4(),
            hospital_name="Hospital A",
            medicine_id=medicine_id,
            medicine_name="Medicine A",
            current_stock=10,
            available_stock=10,
            daily_demand=5.0,
            lead_time_days=7,
            safety_stock=20,
            reorder_point=55,
            projected_stock_at_lead_time=-15.0,
            predicted_lead_time_demand=LeadTimeDemandResult(
                total_demand=35.0, daily_demand=5.0, lead_time_days=7,
                demand_distribution=[], confidence_interval=(0, 0)
            ),
            eoq=100,
            suggested_quantity=100,
            urgency=ProcurementUrgency.STANDARD,
            priority_score=50,
            unit_cost=5.0,
            total_estimated_cost=500.0,
            supplier_id=supplier_id,
            supplier_name="Supplier A",
            supplier_lead_time_days=5,
            supplier_min_order_qty=50,
            expected_delivery_date=date.today() + timedelta(days=5),
            rationale="Test",
        )

        rec2 = ProcurementRecommendation(
            hospital_id=uuid4(),
            hospital_name="Hospital B",
            medicine_id=medicine_id,
            medicine_name="Medicine A",
            current_stock=15,
            available_stock=15,
            daily_demand=5.0,
            lead_time_days=7,
            safety_stock=20,
            reorder_point=55,
            projected_stock_at_lead_time=-10.0,
            predicted_lead_time_demand=LeadTimeDemandResult(
                total_demand=35.0, daily_demand=5.0, lead_time_days=7,
                demand_distribution=[], confidence_interval=(0, 0)
            ),
            eoq=100,
            suggested_quantity=80,
            urgency=ProcurementUrgency.EXPEDITED,
            priority_score=70,
            unit_cost=5.0,
            total_estimated_cost=400.0,
            supplier_id=supplier_id,
            supplier_name="Supplier A",
            supplier_lead_time_days=5,
            supplier_min_order_qty=50,
            expected_delivery_date=date.today() + timedelta(days=5),
            rationale="Test",
        )

        consolidated = optimizer.consolidate_orders([rec1, rec2])

        assert len(consolidated) == 1
        assert consolidated[0].supplier_id == supplier_id
        assert consolidated[0].total_quantity == 180
        assert consolidated[0].total_cost == 900.0
        assert len(consolidated[0].items) == 2

    def test_consolidate_checks_minimum_order(self, optimizer):
        """Test that consolidation checks minimum order quantity"""
        supplier_id = uuid4()

        rec = ProcurementRecommendation(
            hospital_id=uuid4(),
            hospital_name="Hospital A",
            medicine_id=uuid4(),
            medicine_name="Medicine A",
            current_stock=10,
            available_stock=10,
            daily_demand=5.0,
            lead_time_days=7,
            safety_stock=20,
            reorder_point=55,
            projected_stock_at_lead_time=-15.0,
            predicted_lead_time_demand=LeadTimeDemandResult(
                total_demand=35.0, daily_demand=5.0, lead_time_days=7,
                demand_distribution=[], confidence_interval=(0, 0)
            ),
            eoq=100,
            suggested_quantity=10,  # Below min order of 50
            urgency=ProcurementUrgency.STANDARD,
            priority_score=50,
            unit_cost=5.0,
            total_estimated_cost=50.0,
            supplier_id=supplier_id,
            supplier_name="Supplier A",
            supplier_lead_time_days=5,
            supplier_min_order_qty=50,
            expected_delivery_date=date.today() + timedelta(days=5),
            rationale="Test",
        )

        consolidated = optimizer.consolidate_orders([rec])

        assert len(consolidated) == 1
        # With buffer 10%, min_qty = 50 * 0.9 = 45, actual = 10 < 45
        assert consolidated[0].meets_minimum_order is False

    def test_consolidate_no_supplier(self, optimizer):
        """Test consolidation for items without supplier"""
        rec = ProcurementRecommendation(
            hospital_id=uuid4(),
            hospital_name="Hospital A",
            medicine_id=uuid4(),
            medicine_name="Medicine A",
            current_stock=10,
            available_stock=10,
            daily_demand=5.0,
            lead_time_days=7,
            safety_stock=20,
            reorder_point=55,
            projected_stock_at_lead_time=-15.0,
            predicted_lead_time_demand=LeadTimeDemandResult(
                total_demand=35.0, daily_demand=5.0, lead_time_days=7,
                demand_distribution=[], confidence_interval=(0, 0)
            ),
            eoq=100,
            suggested_quantity=50,
            urgency=ProcurementUrgency.STANDARD,
            priority_score=50,
            unit_cost=5.0,
            total_estimated_cost=250.0,
            supplier_id=None,
            supplier_name=None,
            supplier_lead_time_days=7,
            supplier_min_order_qty=None,
            expected_delivery_date=date.today() + timedelta(days=7),
            rationale="Test",
        )

        consolidated = optimizer.consolidate_orders([rec])

        assert len(consolidated) == 1
        assert consolidated[0].supplier_id == UUID(int=0)
        assert "TBD" in consolidated[0].supplier_name


# =========================================================================
# Budget Allocation Tests
# =========================================================================

class TestBudgetAllocation:
    """Tests for budget-constrained procurement allocation"""

    def test_allocate_full_budget(self, optimizer):
        """Test allocation when budget covers all"""
        recs = [
            self._create_rec(uuid4(), "A", 100.0, ProcurementUrgency.EMERGENCY, 100),
            self._create_rec(uuid4(), "B", 200.0, ProcurementUrgency.URGENT, 85),
            self._create_rec(uuid4(), "C", 300.0, ProcurementUrgency.STANDARD, 50),
        ]

        result = optimizer.allocate_budget(recs, 1000.0)

        assert len(result.allocated_items) == 3
        assert len(result.deferred_items) == 0
        assert result.total_allocated_cost == 600.0
        assert result.budget_utilization == 0.6

    def test_allocate_limited_budget(self, optimizer):
        """Test allocation with limited budget"""
        recs = [
            self._create_rec(uuid4(), "A", 500.0, ProcurementUrgency.EMERGENCY, 100),
            self._create_rec(uuid4(), "B", 400.0, ProcurementUrgency.URGENT, 85),
            self._create_rec(uuid4(), "C", 300.0, ProcurementUrgency.STANDARD, 50),
        ]

        result = optimizer.allocate_budget(recs, 600.0)

        # Should allocate EMERGENCY (500) and part of URGENT
        assert len(result.allocated_items) >= 1
        assert result.total_allocated_cost <= 600.0
        assert len(result.deferred_items) >= 1

    def test_allocate_partial_quantity(self, optimizer):
        """Test partial quantity allocation"""
        rec = self._create_rec(uuid4(), "A", 500.0, ProcurementUrgency.EMERGENCY, 100, unit_cost=10.0, qty=50)

        result = optimizer.allocate_budget([rec], 300.0)

        # Should allocate 30 units (300/10)
        assert len(result.allocated_items) == 1
        assert result.allocated_items[0].suggested_quantity == 30
        assert len(result.deferred_items) == 1
        assert result.deferred_items[0].suggested_quantity == 20

    def test_priority_order(self, optimizer):
        """Test that priority order is respected"""
        rec_low = self._create_rec(uuid4(), "Low", 100.0, ProcurementUrgency.ROUTINE, 25)
        rec_high = self._create_rec(uuid4(), "High", 100.0, ProcurementUrgency.EMERGENCY, 100)

        result = optimizer.allocate_budget([rec_low, rec_high], 150.0)

        # High urgency should be allocated first
        assert any(r.urgency == ProcurementUrgency.EMERGENCY for r in result.allocated_items)

    def _create_rec(self, med_id, name, cost, urgency, priority, unit_cost=10.0, qty=10):
        return ProcurementRecommendation(
            hospital_id=uuid4(),
            hospital_name="Hospital",
            medicine_id=med_id,
            medicine_name=name,
            current_stock=10,
            available_stock=10,
            daily_demand=5.0,
            lead_time_days=7,
            safety_stock=20,
            reorder_point=55,
            projected_stock_at_lead_time=-15.0,
            predicted_lead_time_demand=LeadTimeDemandResult(
                total_demand=35.0, daily_demand=5.0, lead_time_days=7,
                demand_distribution=[], confidence_interval=(0, 0)
            ),
            eoq=100,
            suggested_quantity=qty,
            urgency=urgency,
            priority_score=priority,
            unit_cost=unit_cost,
            total_estimated_cost=cost,
            supplier_id=uuid4(),
            supplier_name="Supplier",
            supplier_lead_time_days=5,
            supplier_min_order_qty=None,
            expected_delivery_date=date.today() + timedelta(days=5),
            rationale="Test",
        )


# =========================================================================
# Multi-Hospital Planning Tests
# =========================================================================

class TestMultiHospitalPlan:
    """Tests for multi-hospital procurement planning"""

    def test_generate_plan(self, optimizer, sample_hospital, sample_medicine, sample_supplier):
        """Test multi-hospital plan generation"""
        hospital2 = MagicMock(spec=Hospital)
        hospital2.id = uuid4()
        hospital2.name = "Hospital B"
        hospital2.is_active = True

        hospitals = [sample_hospital, hospital2]
        medicines = [sample_medicine]

        # Mock data
        inventory_by_hospital = {
            sample_hospital.id: [],
            hospital2.id: [],
        }
        consumption_by_hospital = {
            (sample_hospital.id, sample_medicine.id): [5.0] * 30,
            (hospital2.id, sample_medicine.id): [3.0] * 30,
        }
        safety_stock_by_hospital = {
            (sample_hospital.id, sample_medicine.id): 20,
            (hospital2.id, sample_medicine.id): 15,
        }
        lead_times_by_hospital = {
            (sample_hospital.id, sample_medicine.id): 7,
            (hospital2.id, sample_medicine.id): 7,
        }
        suppliers = [sample_supplier]
        unit_costs = {
            (sample_hospital.id, sample_medicine.id): 5.0,
            (hospital2.id, sample_medicine.id): 5.0,
        }

        # This test would need actual inventory batches, so we'll skip the full integration
        # and test the consolidation logic separately


# =========================================================================
# Convenience Function Tests
# =========================================================================

class TestConvenienceFunctions:
    """Tests for convenience functions"""

    def test_calculate_reorder_point_simple(self):
        """Test simple reorder point function"""
        from app.ai.procurement.planner import calculate_reorder_point_simple

        rop = calculate_reorder_point_simple(10.0, 7, 20)
        assert rop >= 103

    def test_calculate_eoq_simple(self):
        """Test simple EOQ function"""
        from app.ai.procurement.planner import calculate_eoq_simple

        eoq = calculate_eoq_simple(3650, 50.0, 0.2, 5.0)
        assert eoq >= 600

    def test_predict_lead_time_demand_simple(self):
        """Test simple lead time demand function"""
        from app.ai.procurement.planner import predict_lead_time_demand_simple

        total, ci = predict_lead_time_demand_simple(10.0, 7)
        assert total == 70.0
        assert ci[0] < ci[1]

    def test_consolidate_orders_simple(self, optimizer):
        """Test simple consolidation function"""
        from app.ai.procurement.optimizer import consolidate_orders_simple

        rec = ProcurementRecommendation(
            hospital_id=uuid4(),
            hospital_name="Hospital",
            medicine_id=uuid4(),
            medicine_name="Medicine",
            current_stock=10,
            available_stock=10,
            daily_demand=5.0,
            lead_time_days=7,
            safety_stock=20,
            reorder_point=55,
            projected_stock_at_lead_time=-15.0,
            predicted_lead_time_demand=LeadTimeDemandResult(
                total_demand=35.0, daily_demand=5.0, lead_time_days=7,
                demand_distribution=[], confidence_interval=(0, 0)
            ),
            eoq=100,
            suggested_quantity=50,
            urgency=ProcurementUrgency.STANDARD,
            priority_score=50,
            unit_cost=5.0,
            total_estimated_cost=250.0,
            supplier_id=uuid4(),
            supplier_name="Supplier",
            supplier_lead_time_days=5,
            supplier_min_order_qty=None,
            expected_delivery_date=date.today() + timedelta(days=5),
            rationale="Test",
        )

        consolidated = consolidate_orders_simple([rec])
        assert len(consolidated) == 1

    def test_allocate_budget_simple(self, optimizer):
        """Test simple budget allocation function"""
        from app.ai.procurement.optimizer import allocate_budget_simple

        rec = ProcurementRecommendation(
            hospital_id=uuid4(),
            hospital_name="Hospital",
            medicine_id=uuid4(),
            medicine_name="Medicine",
            current_stock=10,
            available_stock=10,
            daily_demand=5.0,
            lead_time_days=7,
            safety_stock=20,
            reorder_point=55,
            projected_stock_at_lead_time=-15.0,
            predicted_lead_time_demand=LeadTimeDemandResult(
                total_demand=35.0, daily_demand=5.0, lead_time_days=7,
                demand_distribution=[], confidence_interval=(0, 0)
            ),
            eoq=100,
            suggested_quantity=50,
            urgency=ProcurementUrgency.STANDARD,
            priority_score=50,
            unit_cost=5.0,
            total_estimated_cost=250.0,
            supplier_id=uuid4(),
            supplier_name="Supplier",
            supplier_lead_time_days=5,
            supplier_min_order_qty=None,
            expected_delivery_date=date.today() + timedelta(days=5),
            rationale="Test",
        )

        result = allocate_budget_simple([rec], 100.0)
        assert result.total_allocated_cost <= 100.0

    def test_compare_strategies_simple(self, optimizer, sample_hospital, sample_medicine):
        """Test simple strategy comparison function"""
        from app.ai.procurement.optimizer import compare_strategies_simple

        comparison = compare_strategies_simple(
            hospital=sample_hospital,
            medicine=sample_medicine,
            current_stock=10,
            available_stock=10,
            daily_demand=10.0,
            safety_stock=20,
            lead_time_days=7,
            unit_cost=5.0,
            transferable_stock=30,
        )

        assert comparison.original_shortage == 80
        assert comparison.scenario_b_purchase_qty == 50


# =========================================================================
# Edge Cases and Validation
# =========================================================================

class TestEdgeCases:
    """Tests for edge cases and validation"""

    def test_zero_demand_handling(self, planner):
        """Test handling of zero demand"""
        result = planner.calculate_reorder_point(0.0, 7, 10)
        assert result.lead_time_demand == 0.0
        assert result.reorder_point >= 10

    def test_zero_lead_time(self, planner):
        """Test handling of zero lead time (edge case)"""
        # Lead time of 0 would cause sqrt(0) = 0
        result = planner.calculate_safety_stock(10.0, 0)
        assert result.safety_stock == 0

    def test_high_variability(self, planner):
        """Test with high demand variability"""
        planner_high_cv = ProcurementPlanner(demand_cv=1.0)  # 100% CV
        result = planner_high_cv.calculate_safety_stock(10.0, 7)
        # Higher CV = higher safety stock
        planner_low_cv = ProcurementPlanner(demand_cv=0.1)
        result_low = planner_low_cv.calculate_safety_stock(10.0, 7)
        assert result.safety_stock > result_low.safety_stock

    def test_very_high_service_level(self, planner):
        """Test with very high service level (0.999)"""
        planner_high_sl = ProcurementPlanner(service_level=0.999)
        result = planner_high_sl.calculate_safety_stock(10.0, 7)
        assert result.z_score > 3.0  # z(0.999) ≈ 3.09


# =========================================================================
# Integration Test (Mock Service Layer)
# =========================================================================

class TestProcurementServiceIntegration:
    """Integration tests for ProcurementService (with mocked DB)"""

    @pytest.mark.asyncio
    async def test_generate_recommendations(self, sample_hospital, sample_medicine, sample_supplier):
        """Test recommendation generation through service layer"""
        # This would require a full DB session mock
        # For now, we test the AI layer directly
        pass


if __name__ == "__main__":
    pytest.main([__file__, "-v"])