"""
Unit Tests for Expiry Intelligence

Tests for:
- Expiry Analyzer
- Expiry Risk Scorer
- Expiry Service
"""

import pytest
from datetime import date, timedelta
from uuid import uuid4, UUID
from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock, patch

from app.ai.expiry import (
    ExpiryAnalyzer,
    ExpiryRiskScorer,
    ExpiryStatus,
    ExpiryRiskLevel,
    ExpiryRiskFactor,
    BatchExpiryInfo,
    ExpiryDemandEstimate,
    RedistributionEligibility,
    ExpiryAnalysisResult,
)
from app.ai.expiry.analyzer import analyze_expiry_risk, check_batch_transfer_eligibility
from app.services.expiry_service import ExpiryService
from app.ai.expiry.risk_scorer import (
    score_batch_expiry_risk,
    generate_expiry_risk_report,
    BatchRiskAssessment,
    ExpiryRiskReport,
)
from app.models.inventory import InventoryBatch
from app.models.medicine import Medicine, MedicineForm
from app.models.hospital import Hospital


class TestExpiryAnalyzer:
    """Tests for ExpiryAnalyzer"""

    @pytest.fixture
    def analyzer(self):
        return ExpiryAnalyzer()

    @pytest.fixture
    def sample_batch(self):
        """Create a sample inventory batch"""
        batch = MagicMock(spec=InventoryBatch)
        batch.id = uuid4()
        batch.batch_number = "BATCH-001"
        batch.medicine_id = uuid4()
        batch.hospital_id = uuid4()
        batch.quantity_on_hand = 100
        batch.quantity_reserved = 10
        batch.expiry_date = date.today() + timedelta(days=30)
        batch.manufacture_date = date.today() - timedelta(days=100)
        batch.unit_cost = Decimal("15.50")
        batch.storage_location = "A-01"
        batch.supplier_id = uuid4()
        batch.received_date = date.today() - timedelta(days=10)
        batch.deleted_at = None
        return batch

    @pytest.fixture
    def sample_medicine(self):
        """Create a sample medicine"""
        medicine = MagicMock(spec=Medicine)
        medicine.id = uuid4()
        medicine.generic_name = "Amoxicillin"
        medicine.strength = "500mg"
        medicine.form = MedicineForm.CAPSULE
        medicine.category = "ANTIBIOTIC"
        return medicine

    @pytest.fixture
    def sample_hospital(self):
        """Create a sample hospital"""
        hospital = MagicMock(spec=Hospital)
        hospital.id = uuid4()
        hospital.name = "Test Hospital"
        return hospital

    def test_analyze_single_batch_normal(self, analyzer, sample_batch, sample_medicine, sample_hospital):
        """Test analyzing a batch with normal expiry (> 180 days)"""
        sample_batch.expiry_date = date.today() + timedelta(days=200)

        info = analyzer._analyze_single_batch(
            batch=sample_batch,
            current_date=date.today(),
            daily_demand=5.0,
            medicine=sample_medicine,
            hospital=sample_hospital,
            fefo_position=1
        )

        assert info.expiry_status == ExpiryStatus.NORMAL
        assert info.risk_level == ExpiryRiskLevel.MINIMAL
        assert info.days_to_expiry == 200
        assert info.available_quantity == 90  # 100 - 10
        assert info.expiry_value == 90 * 15.50
        assert info.fefo_position == 1

    def test_analyze_single_batch_expiring_soon(self, analyzer, sample_batch, sample_medicine, sample_hospital):
        """Test analyzing a batch expiring within 7 days"""
        sample_batch.expiry_date = date.today() + timedelta(days=3)

        info = analyzer._analyze_single_batch(
            batch=sample_batch,
            current_date=date.today(),
            daily_demand=5.0,
            medicine=sample_medicine,
            hospital=sample_hospital,
            fefo_position=1
        )

        assert info.expiry_status == ExpiryStatus.EXPIRING_SOON
        assert info.risk_level == ExpiryRiskLevel.CRITICAL
        assert info.days_to_expiry == 3

    def test_analyze_single_batch_expired(self, analyzer, sample_batch, sample_medicine, sample_hospital):
        """Test analyzing an expired batch"""
        sample_batch.expiry_date = date.today() - timedelta(days=5)

        info = analyzer._analyze_single_batch(
            batch=sample_batch,
            current_date=date.today(),
            daily_demand=5.0,
            medicine=sample_medicine,
            hospital=sample_hospital,
            fefo_position=1
        )

        assert info.expiry_status == ExpiryStatus.EXPIRED
        assert info.risk_level == ExpiryRiskLevel.CRITICAL
        assert info.days_to_expiry == -5

    def test_analyze_single_batch_expiring_30_days(self, analyzer, sample_batch, sample_medicine, sample_hospital):
        """Test analyzing a batch expiring within 30 days"""
        sample_batch.expiry_date = date.today() + timedelta(days=15)

        info = analyzer._analyze_single_batch(
            batch=sample_batch,
            current_date=date.today(),
            daily_demand=5.0,
            medicine=sample_medicine,
            hospital=sample_hospital,
            fefo_position=1
        )

        assert info.expiry_status == ExpiryStatus.EXPIRING_30_DAYS
        assert info.risk_level == ExpiryRiskLevel.HIGH

    def test_estimate_demand_before_expiry(self, analyzer):
        """Test demand estimation before expiry"""
        estimate = analyzer._estimate_demand_before_expiry(
            batch_id=uuid4(),
            daily_demand=10.0,
            days_to_expiry=30,
            available_quantity=500,
            unit_cost=20.0
        )

        assert estimate.estimated_consumption_before_expiry == 300.0  # 10 * 30
        assert estimate.potential_wastage == 200.0  # 500 - 300
        assert estimate.wastage_value == 4000.0  # 200 * 20
        assert estimate.coverage_ratio == 0.6  # 300 / 500

    def test_estimate_demand_fully_covered(self, analyzer):
        """Test demand estimation when demand covers supply"""
        estimate = analyzer._estimate_demand_before_expiry(
            batch_id=uuid4(),
            daily_demand=20.0,
            days_to_expiry=30,
            available_quantity=500,
            unit_cost=20.0
        )

        assert estimate.estimated_consumption_before_expiry == 600.0
        assert estimate.potential_wastage == 0.0
        assert estimate.wastage_value == 0.0
        assert estimate.coverage_ratio == 1.2

    def test_check_redistribution_eligible(self, analyzer):
        """Test checking redistribution eligibility for eligible batch"""
        batch_info = BatchExpiryInfo(
            batch_id=uuid4(),
            batch_number="BATCH-001",
            medicine_id=uuid4(),
            medicine_name="Test Medicine",
            hospital_id=uuid4(),
            hospital_name="Test Hospital",
            quantity_on_hand=100,
            quantity_reserved=0,
            available_quantity=100,
            expiry_date=date.today() + timedelta(days=60),
            manufacture_date=date.today() - timedelta(days=100),
            days_to_expiry=60,
            unit_cost=10.0,
            expiry_value=1000.0,
            expiry_status=ExpiryStatus.EXPIRING_60_DAYS,
            risk_level=ExpiryRiskLevel.MEDIUM,
            fefo_position=1,
        )

        eligibility = analyzer.check_redistribution_eligibility(
            batch=batch_info,
            transport_hours=24.0,
            recipient_daily_demand=5.0
        )

        assert eligibility.is_eligible is True
        assert len(eligibility.reasons) == 0

    def test_check_redistribution_not_eligible_expired(self, analyzer):
        """Test checking redistribution eligibility for expired batch"""
        batch_info = BatchExpiryInfo(
            batch_id=uuid4(),
            batch_number="BATCH-001",
            medicine_id=uuid4(),
            medicine_name="Test Medicine",
            hospital_id=uuid4(),
            hospital_name="Test Hospital",
            quantity_on_hand=100,
            quantity_reserved=0,
            available_quantity=100,
            expiry_date=date.today() - timedelta(days=5),
            manufacture_date=date.today() - timedelta(days=100),
            days_to_expiry=-5,
            unit_cost=10.0,
            expiry_value=1000.0,
            expiry_status=ExpiryStatus.EXPIRED,
            risk_level=ExpiryRiskLevel.CRITICAL,
            fefo_position=1,
        )

        eligibility = analyzer.check_redistribution_eligibility(batch=batch_info)

        assert eligibility.is_eligible is False
        assert "Batch is already expired" in eligibility.reasons

    def test_check_redistribution_not_eligible_near_expiry(self, analyzer):
        """Test checking redistribution eligibility for near-expiry batch"""
        batch_info = BatchExpiryInfo(
            batch_id=uuid4(),
            batch_number="BATCH-001",
            medicine_id=uuid4(),
            medicine_name="Test Medicine",
            hospital_id=uuid4(),
            hospital_name="Test Hospital",
            quantity_on_hand=100,
            quantity_reserved=0,
            available_quantity=100,
            expiry_date=date.today() + timedelta(days=10),
            manufacture_date=date.today() - timedelta(days=100),
            days_to_expiry=10,
            unit_cost=10.0,
            expiry_value=1000.0,
            expiry_status=ExpiryStatus.EXPIRING_SOON,
            risk_level=ExpiryRiskLevel.CRITICAL,
            fefo_position=1,
        )

        eligibility = analyzer.check_redistribution_eligibility(
            batch=batch_info,
            transport_hours=24.0,
        )

        assert eligibility.is_eligible is False
        assert any("minimum 60 days required for transfer" in r for r in eligibility.reasons)

    def test_check_redistribution_not_eligible_recalled(self, analyzer):
        """Test checking redistribution eligibility for recalled batch"""
        batch_info = BatchExpiryInfo(
            batch_id=uuid4(),
            batch_number="BATCH-001",
            medicine_id=uuid4(),
            medicine_name="Test Medicine",
            hospital_id=uuid4(),
            hospital_name="Test Hospital",
            quantity_on_hand=100,
            quantity_reserved=0,
            available_quantity=100,
            expiry_date=date.today() + timedelta(days=60),
            manufacture_date=date.today() - timedelta(days=100),
            days_to_expiry=60,
            unit_cost=10.0,
            expiry_value=1000.0,
            expiry_status=ExpiryStatus.EXPIRING_60_DAYS,
            risk_level=ExpiryRiskLevel.MEDIUM,
            fefo_position=1,
            is_recalled=True,
        )

        eligibility = analyzer.check_redistribution_eligibility(batch=batch_info)

        assert eligibility.is_eligible is False
        assert "Batch is recalled" in eligibility.reasons

    def test_check_redistribution_not_eligible_no_quantity(self, analyzer):
        """Test checking redistribution eligibility for fully reserved batch"""
        batch_info = BatchExpiryInfo(
            batch_id=uuid4(),
            batch_number="BATCH-001",
            medicine_id=uuid4(),
            medicine_name="Test Medicine",
            hospital_id=uuid4(),
            hospital_name="Test Hospital",
            quantity_on_hand=100,
            quantity_reserved=100,
            available_quantity=0,
            expiry_date=date.today() + timedelta(days=60),
            manufacture_date=date.today() - timedelta(days=100),
            days_to_expiry=60,
            unit_cost=10.0,
            expiry_value=0.0,
            expiry_status=ExpiryStatus.EXPIRING_60_DAYS,
            risk_level=ExpiryRiskLevel.MEDIUM,
            fefo_position=1,
        )

        eligibility = analyzer.check_redistribution_eligibility(batch=batch_info)

        assert eligibility.is_eligible is False
        assert "No available quantity (fully reserved)" in eligibility.reasons

    def test_analyze_batches_empty(self, analyzer):
        """Test analyzing empty batch list"""
        result = analyzer.analyze_batches([])

        assert result.total_batches == 0
        assert result.total_quantity == 0
        assert result.overall_risk_level == ExpiryRiskLevel.MINIMAL

    def test_analyze_batches_multiple(self, analyzer, sample_medicine, sample_hospital):
        """Test analyzing multiple batches"""
        batch1 = MagicMock(spec=InventoryBatch)
        batch1.id = uuid4()
        batch1.batch_number = "BATCH-001"
        batch1.medicine_id = sample_medicine.id
        batch1.hospital_id = sample_hospital.id
        batch1.quantity_on_hand = 100
        batch1.quantity_reserved = 10
        batch1.expiry_date = date.today() + timedelta(days=30)
        batch1.manufacture_date = date.today() - timedelta(days=100)
        batch1.unit_cost = Decimal("15.50")
        batch1.storage_location = "A-01"
        batch1.supplier_id = uuid4()
        batch1.received_date = date.today() - timedelta(days=10)
        batch1.deleted_at = None

        batch2 = MagicMock(spec=InventoryBatch)
        batch2.id = uuid4()
        batch2.batch_number = "BATCH-002"
        batch2.medicine_id = sample_medicine.id
        batch2.hospital_id = sample_hospital.id
        batch2.quantity_on_hand = 200
        batch2.quantity_reserved = 0
        batch2.expiry_date = date.today() + timedelta(days=10)
        batch2.manufacture_date = date.today() - timedelta(days=50)
        batch2.unit_cost = Decimal("20.00")
        batch2.storage_location = "B-02"
        batch2.supplier_id = uuid4()
        batch2.received_date = date.today() - timedelta(days=5)
        batch2.deleted_at = None

        result = analyzer.analyze_batches(
            batches=[batch1, batch2],
            current_date=date.today(),
            daily_demand_map={sample_medicine.id: 5.0},
            medicine_map={sample_medicine.id: sample_medicine},
            hospital_map={sample_hospital.id: sample_hospital},
        )

        assert result.total_batches == 2
        assert result.total_quantity == 290  # 90 + 200
        # Both batches expire within 30 days: batch1 in 30 days, batch2 in 10 days
        assert result.expiring_30_days == 2
        assert result.expiring_7_days == 0  # Neither expires within 7 days
        assert len(result.batches_at_risk) == 2
        assert len(result.fefo_consumption_order) == 2

    def test_analyze_batches_fefo_order(self, analyzer, sample_medicine, sample_hospital):
        """Test that batches are sorted by expiry date (FEFO)"""
        batch1 = MagicMock(spec=InventoryBatch)
        batch1.id = uuid4()
        batch1.batch_number = "BATCH-LATER"
        batch1.medicine_id = sample_medicine.id
        batch1.hospital_id = sample_hospital.id
        batch1.quantity_on_hand = 100
        batch1.quantity_reserved = 0
        batch1.expiry_date = date.today() + timedelta(days=60)
        batch1.manufacture_date = date.today() - timedelta(days=100)
        batch1.unit_cost = Decimal("15.50")
        batch1.storage_location = "A-01"
        batch1.supplier_id = uuid4()
        batch1.received_date = date.today() - timedelta(days=10)
        batch1.deleted_at = None

        batch2 = MagicMock(spec=InventoryBatch)
        batch2.id = uuid4()
        batch2.batch_number = "BATCH-SOONER"
        batch2.medicine_id = sample_medicine.id
        batch2.hospital_id = sample_hospital.id
        batch2.quantity_on_hand = 100
        batch2.quantity_reserved = 0
        batch2.expiry_date = date.today() + timedelta(days=10)
        batch2.manufacture_date = date.today() - timedelta(days=100)
        batch2.unit_cost = Decimal("15.50")
        batch2.storage_location = "A-01"
        batch2.supplier_id = uuid4()
        batch2.received_date = date.today() - timedelta(days=10)
        batch2.deleted_at = None

        result = analyzer.analyze_batches(
            batches=[batch1, batch2],
            current_date=date.today(),
            daily_demand_map={sample_medicine.id: 5.0},
            medicine_map={sample_medicine.id: sample_medicine},
            hospital_map={sample_hospital.id: sample_hospital},
        )

        # FEFO: sooner expiry first
        assert result.batches_at_risk[0].batch_number == "BATCH-SOONER"
        assert result.batches_at_risk[1].batch_number == "BATCH-LATER"
        assert result.fefo_consumption_order[0] == batch2.id
        assert result.fefo_consumption_order[1] == batch1.id


class TestExpiryRiskScorer:
    """Tests for ExpiryRiskScorer"""

    @pytest.fixture
    def scorer(self):
        return ExpiryRiskScorer()

    @pytest.fixture
    def batch_info_critical(self):
        """Batch expiring tomorrow"""
        return BatchExpiryInfo(
            batch_id=uuid4(),
            batch_number="BATCH-001",
            medicine_id=uuid4(),
            medicine_name="Critical Medicine",
            hospital_id=uuid4(),
            hospital_name="Test Hospital",
            quantity_on_hand=100,
            quantity_reserved=0,
            available_quantity=100,
            expiry_date=date.today() + timedelta(days=1),
            manufacture_date=date.today() - timedelta(days=100),
            days_to_expiry=1,
            unit_cost=50.0,
            expiry_value=5000.0,
            expiry_status=ExpiryStatus.EXPIRING_SOON,
            risk_level=ExpiryRiskLevel.CRITICAL,
            fefo_position=1,
        )

    @pytest.fixture
    def batch_info_high(self):
        """Batch expiring in 15 days"""
        return BatchExpiryInfo(
            batch_id=uuid4(),
            batch_number="BATCH-002",
            medicine_id=uuid4(),
            medicine_name="High Risk Medicine",
            hospital_id=uuid4(),
            hospital_name="Test Hospital",
            quantity_on_hand=500,
            quantity_reserved=0,
            available_quantity=500,
            expiry_date=date.today() + timedelta(days=15),
            manufacture_date=date.today() - timedelta(days=100),
            days_to_expiry=15,
            unit_cost=20.0,
            expiry_value=10000.0,
            expiry_status=ExpiryStatus.EXPIRING_30_DAYS,
            risk_level=ExpiryRiskLevel.HIGH,
            fefo_position=2,
        )

    @pytest.fixture
    def batch_info_medium(self):
        """Batch expiring in 45 days"""
        return BatchExpiryInfo(
            batch_id=uuid4(),
            batch_number="BATCH-003",
            medicine_id=uuid4(),
            medicine_name="Medium Risk Medicine",
            hospital_id=uuid4(),
            hospital_name="Test Hospital",
            quantity_on_hand=200,
            quantity_reserved=0,
            available_quantity=200,
            expiry_date=date.today() + timedelta(days=45),
            manufacture_date=date.today() - timedelta(days=100),
            days_to_expiry=45,
            unit_cost=10.0,
            expiry_value=2000.0,
            expiry_status=ExpiryStatus.EXPIRING_60_DAYS,
            risk_level=ExpiryRiskLevel.MEDIUM,
            fefo_position=3,
        )

    @pytest.fixture
    def demand_estimate_low_coverage(self):
        """Demand estimate with low coverage (high wastage)"""
        return ExpiryDemandEstimate(
            batch_id=uuid4(),
            daily_demand=2.0,
            days_to_expiry=15,
            estimated_consumption_before_expiry=30.0,
            potential_wastage=470.0,
            wastage_value=9400.0,
            coverage_ratio=0.06,
        )

    @pytest.fixture
    def demand_estimate_high_coverage(self):
        """Demand estimate with high coverage (low wastage)"""
        return ExpiryDemandEstimate(
            batch_id=uuid4(),
            daily_demand=20.0,
            days_to_expiry=45,
            estimated_consumption_before_expiry=900.0,
            potential_wastage=0.0,
            wastage_value=0.0,
            coverage_ratio=1.8,
        )

    @pytest.fixture
    def sample_medicine_antibiotic(self):
        """Antibiotic medicine (high criticality)"""
        medicine = MagicMock(spec=Medicine)
        medicine.id = uuid4()
        medicine.category = "ANTIBIOTIC"
        return medicine

    def test_assess_batch_risk_critical(self, scorer, batch_info_critical, demand_estimate_low_coverage, sample_medicine_antibiotic):
        """Test risk assessment for critical batch"""
        assessment = scorer.assess_batch_risk(
            batch=batch_info_critical,
            demand_estimate=demand_estimate_low_coverage,
            medicine=sample_medicine_antibiotic,
        )

        assert assessment.risk_score >= 80
        assert assessment.risk_level == ExpiryRiskLevel.CRITICAL
        assert "URGENT" in assessment.recommended_action
        assert assessment.urgency_days <= 7

    def test_assess_batch_risk_high(self, scorer, batch_info_high, demand_estimate_low_coverage, sample_medicine_antibiotic):
        """Test risk assessment for high risk batch"""
        assessment = scorer.assess_batch_risk(
            batch=batch_info_high,
            demand_estimate=demand_estimate_low_coverage,
            medicine=sample_medicine_antibiotic,
        )

        assert assessment.risk_score >= 60
        assert assessment.risk_level == ExpiryRiskLevel.HIGH
        assert "HIGH" in assessment.recommended_action

    def test_assess_batch_risk_medium(self, scorer, batch_info_medium, demand_estimate_high_coverage, sample_medicine_antibiotic):
        """Test risk assessment for medium risk batch"""
        assessment = scorer.assess_batch_risk(
            batch=batch_info_medium,
            demand_estimate=demand_estimate_high_coverage,
            medicine=sample_medicine_antibiotic,
        )

        # Score may be lower due to high coverage ratio and low wastage
        assert assessment.risk_score >= 30
        assert assessment.risk_level in [ExpiryRiskLevel.MEDIUM, ExpiryRiskLevel.LOW]

    def test_assess_batch_risk_recalled(self, scorer, batch_info_critical, demand_estimate_low_coverage):
        """Test risk assessment for recalled batch"""
        assessment = scorer.assess_batch_risk(
            batch=batch_info_critical,
            demand_estimate=demand_estimate_low_coverage,
            is_recalled=True,
        )

        assert assessment.risk_score == 100
        assert assessment.risk_level == ExpiryRiskLevel.CRITICAL
        assert assessment.risk_breakdown.factor_scores[ExpiryRiskFactor.RECALL_QUARANTINE] == 100

    def test_assess_batch_risk_quarantined(self, scorer, batch_info_critical, demand_estimate_low_coverage):
        """Test risk assessment for quarantined batch"""
        assessment = scorer.assess_batch_risk(
            batch=batch_info_critical,
            demand_estimate=demand_estimate_low_coverage,
            is_quarantined=True,
        )

        assert assessment.risk_score == 100
        assert assessment.risk_level == ExpiryRiskLevel.CRITICAL

    def test_score_days_to_expiry(self, scorer):
        """Test days to expiry scoring"""
        assert scorer._score_days_to_expiry(-5) == 100  # Expired
        assert scorer._score_days_to_expiry(0) == 95   # Today
        assert scorer._score_days_to_expiry(1) == 89   # Tomorrow
        assert scorer._score_days_to_expiry(7) == 83   # 7 days
        assert scorer._score_days_to_expiry(15) == 75  # 15 days
        assert scorer._score_days_to_expiry(30) == 60  # 30 days
        assert scorer._score_days_to_expiry(60) == 40  # 60 days
        assert scorer._score_days_to_expiry(180) == 10 # 180 days
        assert scorer._score_days_to_expiry(365) < 10  # > 180 days

    def test_score_quantity_at_risk(self, scorer):
        """Test quantity at risk scoring"""
        assert scorer._score_quantity_at_risk(0) == 0
        assert scorer._score_quantity_at_risk(1) >= 10
        assert scorer._score_quantity_at_risk(100) >= 50
        assert scorer._score_quantity_at_risk(10000) <= 100

    def test_score_wastage_value(self, scorer):
        """Test wastage value scoring"""
        assert scorer._score_wastage_value(0) == 0
        assert scorer._score_wastage_value(100) >= 30
        assert scorer._score_wastage_value(100000) <= 100

    def test_score_coverage_ratio(self, scorer):
        """Test coverage ratio scoring"""
        assert scorer._score_coverage_ratio(1.5) == 0   # Over covered
        assert scorer._score_coverage_ratio(1.0) == 0   # Fully covered
        assert scorer._score_coverage_ratio(0.8) == 20
        assert scorer._score_coverage_ratio(0.5) == 40
        assert scorer._score_coverage_ratio(0.1) == 80
        assert scorer._score_coverage_ratio(0.01) == 100  # Almost no coverage

    def test_assess_network_risk(self, scorer, batch_info_critical, batch_info_high, batch_info_medium,
                                  sample_medicine_antibiotic):
        """Test network risk assessment"""
        # Create demand estimates with matching batch IDs
        demand_est_1 = ExpiryDemandEstimate(
            batch_id=batch_info_critical.batch_id,
            daily_demand=2.0,
            days_to_expiry=1,
            estimated_consumption_before_expiry=2.0,
            potential_wastage=98.0,
            wastage_value=4900.0,
            coverage_ratio=0.02,
        )
        demand_est_2 = ExpiryDemandEstimate(
            batch_id=batch_info_high.batch_id,
            daily_demand=10.0,
            days_to_expiry=15,
            estimated_consumption_before_expiry=150.0,
            potential_wastage=350.0,
            wastage_value=7000.0,
            coverage_ratio=0.3,
        )
        demand_est_3 = ExpiryDemandEstimate(
            batch_id=batch_info_medium.batch_id,
            daily_demand=20.0,
            days_to_expiry=45,
            estimated_consumption_before_expiry=900.0,
            potential_wastage=0.0,
            wastage_value=0.0,
            coverage_ratio=4.5,
        )

        # Create analysis result
        analysis = ExpiryAnalysisResult(
            hospital_id=uuid4(),
            hospital_name="Test Hospital",
            analysis_date=date.today(),
            total_batches=3,
            total_quantity=800,
            total_value=17000.0,
            expired_batches=0,
            expired_quantity=0,
            expired_value=0.0,
            expiring_7_days=1,
            expiring_30_days=1,
            expiring_60_days=1,
            expiring_90_days=0,
            expiring_180_days=0,
            batches_at_risk=[batch_info_critical, batch_info_high, batch_info_medium],
            demand_estimates=[demand_est_1, demand_est_2, demand_est_3],
            redistribution_candidates=[],
            fefo_consumption_order=[b.batch_id for b in [batch_info_critical, batch_info_high, batch_info_medium]],
            overall_risk_score=70,
            overall_risk_level=ExpiryRiskLevel.HIGH,
        )

        medicine_map = {
            batch_info_critical.medicine_id: sample_medicine_antibiotic,
            batch_info_high.medicine_id: sample_medicine_antibiotic,
            batch_info_medium.medicine_id: sample_medicine_antibiotic,
        }

        report = scorer.assess_network_risk(analysis, medicine_map)

        assert report.total_batches_analyzed == 3
        assert report.total_quantity_at_risk == 800
        assert len(report.batch_assessments) == 3
        # With high wastage and critical expiry, should have high/critical risk batches
        assert len(report.high_risk_batches) >= 1
        assert len(report.recommended_actions) > 0


class TestConvenienceFunctions:
    """Tests for convenience functions"""

    def test_analyze_expiry_risk(self):
        """Test analyze_expiry_risk convenience function"""
        batch = MagicMock(spec=InventoryBatch)
        batch.id = uuid4()
        batch.batch_number = "BATCH-001"
        batch.medicine_id = uuid4()
        batch.hospital_id = uuid4()
        batch.quantity_on_hand = 100
        batch.quantity_reserved = 0
        batch.expiry_date = date.today() + timedelta(days=30)
        batch.manufacture_date = date.today() - timedelta(days=100)
        batch.unit_cost = Decimal("15.50")
        batch.storage_location = "A-01"
        batch.supplier_id = uuid4()
        batch.received_date = date.today() - timedelta(days=10)
        batch.deleted_at = None

        result = analyze_expiry_risk([batch])

        assert result.total_batches == 1
        assert isinstance(result, ExpiryAnalysisResult)

    def test_check_batch_transfer_eligibility(self):
        """Test check_batch_transfer_eligibility convenience function"""
        batch = MagicMock(spec=InventoryBatch)
        batch.id = uuid4()
        batch.batch_number = "BATCH-001"
        batch.medicine_id = uuid4()
        batch.hospital_id = uuid4()
        batch.quantity_on_hand = 100
        batch.quantity_reserved = 0
        batch.expiry_date = date.today() + timedelta(days=60)
        batch.manufacture_date = date.today() - timedelta(days=100)
        batch.unit_cost = Decimal("15.50")
        batch.storage_location = "A-01"
        batch.supplier_id = uuid4()
        batch.received_date = date.today() - timedelta(days=10)
        batch.deleted_at = None

        medicine = MagicMock(spec=Medicine)
        medicine.generic_name = "Test"
        medicine.strength = "100mg"
        medicine.form = MedicineForm.TABLET

        hospital = MagicMock(spec=Hospital)
        hospital.name = "Test Hospital"

        eligibility = check_batch_transfer_eligibility(
            batch=batch,
            transport_hours=24.0,
            current_date=date.today(),
            recipient_daily_demand=5.0,
            medicine=medicine,
            hospital=hospital,
        )

        assert isinstance(eligibility, RedistributionEligibility)


class TestExpiryService:
    """Tests for ExpiryService (integration tests with mocked DB)"""

    @pytest.fixture
    def mock_db(self):
        return AsyncMock()

    @pytest.fixture
    def service(self, mock_db):
        return ExpiryService(mock_db)

    @pytest.mark.asyncio
    async def test_analyze_hospital_expiry_empty(self, service, mock_db):
        """Test analyzing hospital with no batches"""
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = []
        mock_db.execute.return_value = mock_result

        result = await service.analyze_hospital_expiry(uuid4())

        assert result.total_batches == 0
        assert result.overall_risk_level == ExpiryRiskLevel.MINIMAL

    @pytest.mark.asyncio
    async def test_get_expiring_batches(self, service, mock_db):
        """Test getting expiring batches"""
        batch = MagicMock(spec=InventoryBatch)
        batch.id = uuid4()
        batch.batch_number = "BATCH-001"
        batch.medicine_id = uuid4()
        batch.hospital_id = uuid4()
        batch.quantity_on_hand = 100
        batch.quantity_reserved = 10
        batch.expiry_date = date.today() + timedelta(days=30)
        batch.manufacture_date = date.today() - timedelta(days=100)
        batch.unit_cost = Decimal("15.50")
        batch.storage_location = "A-01"
        batch.supplier_id = uuid4()
        batch.received_date = date.today() - timedelta(days=10)
        batch.deleted_at = None
        batch.medicine = None
        batch.hospital = None

        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = [batch]
        mock_db.execute.return_value = mock_result

        batches = await service.get_expiring_batches(days_ahead=90)

        assert len(batches) == 1
        assert batches[0].batch_number == "BATCH-001"

    @pytest.mark.asyncio
    async def test_get_expired_batches(self, service, mock_db):
        """Test getting expired batches"""
        batch = MagicMock(spec=InventoryBatch)
        batch.id = uuid4()
        batch.batch_number = "BATCH-EXPIRED"
        batch.medicine_id = uuid4()
        batch.hospital_id = uuid4()
        batch.quantity_on_hand = 100
        batch.quantity_reserved = 0
        batch.expiry_date = date.today() - timedelta(days=5)
        batch.manufacture_date = date.today() - timedelta(days=100)
        batch.unit_cost = Decimal("15.50")
        batch.storage_location = "A-01"
        batch.supplier_id = uuid4()
        batch.received_date = date.today() - timedelta(days=10)
        batch.deleted_at = None
        batch.medicine = None
        batch.hospital = None

        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = [batch]
        mock_db.execute.return_value = mock_result

        batches = await service.get_expired_batches()

        assert len(batches) == 1
        assert batches[0].expiry_status == ExpiryStatus.EXPIRED


if __name__ == "__main__":
    pytest.main([__file__, "-v"])