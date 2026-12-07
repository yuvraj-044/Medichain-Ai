"""
Expiry Risk Scorer

Calculates composite expiry risk scores (0-100) based on:
- Days to expiry
- Quantity at risk
- Estimated wastage value
- Demand coverage ratio
- Batch criticality (medicine criticality)
- Storage constraints
"""

from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass, field
from datetime import date, timedelta
from uuid import UUID
from enum import Enum
import math

from app.ai.expiry.analyzer import (
    BatchExpiryInfo,
    ExpiryDemandEstimate,
    ExpiryStatus,
    ExpiryRiskLevel,
    ExpiryAnalysisResult,
)
from app.models.medicine import Medicine


class ExpiryRiskFactor(str, Enum):
    """Individual risk factors contributing to expiry risk"""
    DAYS_TO_EXPIRY = "days_to_expiry"
    QUANTITY_AT_RISK = "quantity_at_risk"
    WASTAGE_VALUE = "wastage_value"
    COVERAGE_RATIO = "coverage_ratio"
    MEDICINE_CRITICALITY = "medicine_criticality"
    STORAGE_CONSTRAINT = "storage_constraint"
    RECALL_QUARANTINE = "recall_quarantine"


@dataclass
class ExpiryRiskBreakdown:
    """Detailed breakdown of expiry risk score"""
    total_score: int
    factor_scores: Dict[ExpiryRiskFactor, int]
    factor_weights: Dict[ExpiryRiskFactor, float]
    factor_details: Dict[ExpiryRiskFactor, str]
    risk_level: ExpiryRiskLevel
    risk_category: str  # Human-readable category


@dataclass
class BatchRiskAssessment:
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
    risk_breakdown: ExpiryRiskBreakdown
    recommended_action: str
    urgency_days: int  # Days until critical action needed


@dataclass
class ExpiryRiskReport:
    """Complete expiry risk report for a hospital/network"""
    hospital_id: Optional[UUID]
    hospital_name: Optional[str]
    analysis_date: date
    total_batches_analyzed: int
    total_quantity_at_risk: int
    total_wastage_value: float
    average_risk_score: float
    overall_risk_level: ExpiryRiskLevel
    batch_assessments: List[BatchRiskAssessment]
    high_risk_batches: List[BatchRiskAssessment]
    critical_batches: List[BatchRiskAssessment]
    recommended_actions: List[str]


class ExpiryRiskScorer:
    """
    Composite expiry risk scoring engine.

    Calculates risk scores based on multiple factors:
    1. Days to Expiry (30% weight) - Urgency of expiry
    2. Quantity at Risk (20% weight) - Volume impact
    3. Wastage Value (20% weight) - Financial impact
    4. Coverage Ratio (15% weight) - Demand vs supply
    5. Medicine Criticality (10% weight) - Clinical importance
    6. Storage Constraint (5% weight) - Special handling needs
    """

    # Default weights for risk factors (sum = 1.0)
    DEFAULT_WEIGHTS = {
        ExpiryRiskFactor.DAYS_TO_EXPIRY: 0.30,
        ExpiryRiskFactor.QUANTITY_AT_RISK: 0.20,
        ExpiryRiskFactor.WASTAGE_VALUE: 0.20,
        ExpiryRiskFactor.COVERAGE_RATIO: 0.15,
        ExpiryRiskFactor.MEDICINE_CRITICALITY: 0.10,
        ExpiryRiskFactor.STORAGE_CONSTRAINT: 0.05,
        ExpiryRiskFactor.RECALL_QUARANTINE: 0.00,  # Handled separately as hard constraint
    }

    # Criticality scores for medicine categories
    MEDICINE_CRITICALITY = {
        "ANTIBIOTIC": 100,
        "ANTINEOPLASTIC": 100,
        "ANTIVIRAL": 90,
        "ANTIRETROVIRAL": 90,
        "IMMUNOSUPPRESSANT": 90,
        "ANTICOAGULANT": 85,
        "ANTIHYPERTENSIVE": 80,
        "ANTIDIABETIC": 80,
        "CARDIOVASCULAR": 80,
        "RESPIRATORY": 75,
        "ANALGESIC": 70,
        "ANTIINFLAMMATORY": 65,
        "GASTROINTESTINAL": 60,
        "DERMATOLOGICAL": 50,
        "VITAMIN": 40,
        "SUPPLEMENT": 30,
        "OTHER": 50,
    }

    # Storage constraint severity
    STORAGE_SEVERITY = {
        "FROZEN": 100,
        "REFRIGERATED": 80,
        "CONTROLLED_ROOM_TEMP": 60,
        "PROTECTED_FROM_LIGHT": 40,
        "ROOM_TEMPERATURE": 20,
    }

    def __init__(
        self,
        weights: Optional[Dict[ExpiryRiskFactor, float]] = None,
        medicine_criticality: Optional[Dict[str, int]] = None,
        storage_severity: Optional[Dict[str, int]] = None
    ):
        self.weights = weights or self.DEFAULT_WEIGHTS
        self.medicine_criticality = medicine_criticality or self.MEDICINE_CRITICALITY
        self.storage_severity = storage_severity or self.STORAGE_SEVERITY

        # Normalize weights
        total_weight = sum(self.weights.values())
        if total_weight > 0:
            self.weights = {k: v / total_weight for k, v in self.weights.items()}

    def assess_batch_risk(
        self,
        batch: BatchExpiryInfo,
        demand_estimate: Optional[ExpiryDemandEstimate] = None,
        medicine: Optional[Medicine] = None,
        is_recalled: bool = False,
        is_quarantined: bool = False,
    ) -> BatchRiskAssessment:
        """
        Assess expiry risk for a single batch.

        Args:
            batch: Batch expiry information
            demand_estimate: Estimated demand before expiry
            medicine: Medicine object for criticality assessment
            is_recalled: Whether batch is recalled
            is_quarantined: Whether batch is quarantined

        Returns:
            BatchRiskAssessment with detailed risk breakdown
        """
        # Calculate individual factor scores (0-100 each)
        factor_scores = {}
        factor_details = {}

        # 1. Days to Expiry Score (0-100, higher = more urgent)
        factor_scores[ExpiryRiskFactor.DAYS_TO_EXPIRY] = self._score_days_to_expiry(
            batch.days_to_expiry
        )
        factor_details[ExpiryRiskFactor.DAYS_TO_EXPIRY] = (
            f"Expires in {batch.days_to_expiry} days" if batch.days_to_expiry >= 0
            else f"Expired {abs(batch.days_to_expiry)} days ago"
        )

        # 2. Quantity at Risk Score
        factor_scores[ExpiryRiskFactor.QUANTITY_AT_RISK] = self._score_quantity_at_risk(
            batch.available_quantity
        )
        factor_details[ExpiryRiskFactor.QUANTITY_AT_RISK] = (
            f"{batch.available_quantity} units available"
        )

        # 3. Wastage Value Score
        wastage_value = demand_estimate.wastage_value if demand_estimate else 0.0
        factor_scores[ExpiryRiskFactor.WASTAGE_VALUE] = self._score_wastage_value(
            wastage_value
        )
        factor_details[ExpiryRiskFactor.WASTAGE_VALUE] = (
            f"Estimated wastage value: ${wastage_value:,.2f}"
        )

        # 4. Coverage Ratio Score
        coverage_ratio = demand_estimate.coverage_ratio if demand_estimate else 1.0
        factor_scores[ExpiryRiskFactor.COVERAGE_RATIO] = self._score_coverage_ratio(
            coverage_ratio
        )
        factor_details[ExpiryRiskFactor.COVERAGE_RATIO] = (
            f"Demand coverage: {coverage_ratio:.1%}" if demand_estimate
            else "No demand data"
        )

        # 5. Medicine Criticality Score
        criticality = self._get_medicine_criticality(medicine)
        factor_scores[ExpiryRiskFactor.MEDICINE_CRITICALITY] = criticality
        factor_details[ExpiryRiskFactor.MEDICINE_CRITICALITY] = (
            f"Medicine criticality: {criticality}/100"
        )

        # 6. Storage Constraint Score
        storage_score = self._get_storage_severity(batch)
        factor_scores[ExpiryRiskFactor.STORAGE_CONSTRAINT] = storage_score
        factor_details[ExpiryRiskFactor.STORAGE_CONSTRAINT] = (
            f"Storage constraint severity: {storage_score}/100"
        )

        # 7. Recall/Quarantine (hard constraint - maxes out score)
        if is_recalled or is_quarantined:
            factor_scores[ExpiryRiskFactor.RECALL_QUARANTINE] = 100
            factor_details[ExpiryRiskFactor.RECALL_QUARANTINE] = (
                "RECALLED" if is_recalled else "QUARANTINED"
            )

        # Calculate weighted total score
        total_score = sum(
            factor_scores[factor] * self.weights.get(factor, 0)
            for factor in factor_scores
            if factor != ExpiryRiskFactor.RECALL_QUARANTINE
        )

        # Apply recall/quarantine override
        if factor_scores.get(ExpiryRiskFactor.RECALL_QUARANTINE, 0) > 0:
            total_score = 100

        total_score = min(100, int(round(total_score)))

        # Determine risk level
        risk_level = self._score_to_risk_level(total_score)

        # Determine recommended action and urgency
        recommended_action, urgency_days = self._get_recommended_action(
            batch, risk_level, total_score, demand_estimate
        )

        # Build breakdown
        breakdown = ExpiryRiskBreakdown(
            total_score=total_score,
            factor_scores=factor_scores,
            factor_weights=self.weights,
            factor_details=factor_details,
            risk_level=risk_level,
            risk_category=self._get_risk_category(total_score)
        )

        return BatchRiskAssessment(
            batch_id=batch.batch_id,
            batch_number=batch.batch_number,
            medicine_name=batch.medicine_name,
            expiry_date=batch.expiry_date,
            days_to_expiry=batch.days_to_expiry,
            available_quantity=batch.available_quantity,
            expiry_value=batch.expiry_value,
            estimated_wastage=demand_estimate.potential_wastage if demand_estimate else 0.0,
            wastage_value=wastage_value,
            coverage_ratio=coverage_ratio,
            risk_score=total_score,
            risk_level=risk_level,
            risk_breakdown=breakdown,
            recommended_action=recommended_action,
            urgency_days=urgency_days
        )

    def assess_network_risk(
        self,
        analysis_result: ExpiryAnalysisResult,
        medicine_map: Optional[Dict[UUID, Medicine]] = None
    ) -> ExpiryRiskReport:
        """
        Generate complete expiry risk report for a network/hospital.

        Args:
            analysis_result: Result from ExpiryAnalyzer
            medicine_map: Map of medicine_id -> Medicine for criticality

        Returns:
            ExpiryRiskReport with all batch assessments
        """
        medicine_map = medicine_map or {}

        batch_assessments = []
        demand_estimates_map = {de.batch_id: de for de in analysis_result.demand_estimates}

        for batch in analysis_result.batches_at_risk:
            medicine = medicine_map.get(batch.medicine_id)
            demand_estimate = demand_estimates_map.get(batch.batch_id)

            assessment = self.assess_batch_risk(
                batch=batch,
                demand_estimate=demand_estimate,
                medicine=medicine,
                is_recalled=batch.is_recalled,
                is_quarantined=batch.is_quarantined,
            )
            batch_assessments.append(assessment)

        # Sort by risk score descending
        batch_assessments.sort(key=lambda a: a.risk_score, reverse=True)

        # Calculate aggregates
        total_batches = len(batch_assessments)
        total_quantity_at_risk = sum(a.available_quantity for a in batch_assessments)
        total_wastage_value = sum(a.wastage_value for a in batch_assessments)
        avg_risk_score = (
            sum(a.risk_score for a in batch_assessments) / total_batches
            if total_batches > 0 else 0.0
        )

        # Identify high-risk and critical batches
        high_risk_batches = [a for a in batch_assessments if a.risk_score >= 60]
        critical_batches = [a for a in batch_assessments if a.risk_score >= 80]

        # Overall risk level
        overall_risk_level = self._score_to_risk_level(int(avg_risk_score))

        # Generate recommended actions
        recommended_actions = self._generate_network_recommendations(
            batch_assessments, high_risk_batches, critical_batches
        )

        return ExpiryRiskReport(
            hospital_id=analysis_result.hospital_id,
            hospital_name=analysis_result.hospital_name,
            analysis_date=analysis_result.analysis_date,
            total_batches_analyzed=total_batches,
            total_quantity_at_risk=total_quantity_at_risk,
            total_wastage_value=total_wastage_value,
            average_risk_score=round(avg_risk_score, 1),
            overall_risk_level=overall_risk_level,
            batch_assessments=batch_assessments,
            high_risk_batches=high_risk_batches,
            critical_batches=critical_batches,
            recommended_actions=recommended_actions
        )

    def _score_days_to_expiry(self, days_to_expiry: int) -> int:
        """Score based on days to expiry (0-100)."""
        if days_to_expiry < 0:
            return 100  # Already expired
        elif days_to_expiry == 0:
            return 95   # Expires today
        elif days_to_expiry <= 7:
            return 90 - days_to_expiry  # 83-90 for 7-1 days
        elif days_to_expiry <= 30:
            return 60 + (30 - days_to_expiry) * 1  # 60-82 for 30-8 days
        elif days_to_expiry <= 60:
            return 40 + (60 - days_to_expiry) * 0.67  # 40-60 for 60-31 days
        elif days_to_expiry <= 90:
            return 25 + (90 - days_to_expiry) * 0.5  # 25-40 for 90-61 days
        elif days_to_expiry <= 180:
            return 10 + (180 - days_to_expiry) * 0.14  # 10-25 for 180-91 days
        else:
            return max(0, 10 - (days_to_expiry - 180) * 0.02)  # Decreasing to 0

    def _score_quantity_at_risk(self, quantity: int) -> int:
        """Score based on quantity at risk (0-100)."""
        # Logarithmic scale: 1 unit = 10, 10 = 30, 100 = 50, 1000 = 70, 10000 = 90
        if quantity <= 0:
            return 0
        return min(100, int(10 + 20 * math.log10(quantity + 1)))

    def _score_wastage_value(self, wastage_value: float) -> int:
        """Score based on estimated wastage value (0-100)."""
        # Logarithmic scale: $10 = 10, $100 = 30, $1000 = 50, $10000 = 70, $100000 = 90
        if wastage_value <= 0:
            return 0
        return min(100, int(10 + 20 * math.log10(wastage_value + 1)))

    def _score_coverage_ratio(self, coverage_ratio: float) -> int:
        """Score based on demand coverage ratio (0-100)."""
        if coverage_ratio >= 1.0:
            return 0  # Fully covered by demand
        elif coverage_ratio >= 0.8:
            return 20
        elif coverage_ratio >= 0.5:
            return 40
        elif coverage_ratio >= 0.3:
            return 60
        elif coverage_ratio >= 0.1:
            return 80
        else:
            return 100  # Almost no demand coverage

    def _get_medicine_criticality(self, medicine: Optional[Medicine]) -> int:
        """Get medicine criticality score (0-100)."""
        if not medicine or not hasattr(medicine, 'category'):
            return 50  # Default medium criticality

        category = getattr(medicine.category, 'value', str(medicine.category)).upper()
        return self.medicine_criticality.get(category, 50)

    def _get_storage_severity(self, batch: BatchExpiryInfo) -> int:
        """Get storage constraint severity (0-100)."""
        # In a real implementation, this would come from medicine storage requirements
        # For now, use a default based on typical categories
        return self.storage_severity.get("ROOM_TEMPERATURE", 20)

    def _score_to_risk_level(self, score: int) -> ExpiryRiskLevel:
        """Map risk score to risk level."""
        if score >= 80:
            return ExpiryRiskLevel.CRITICAL
        elif score >= 60:
            return ExpiryRiskLevel.HIGH
        elif score >= 40:
            return ExpiryRiskLevel.MEDIUM
        elif score >= 20:
            return ExpiryRiskLevel.LOW
        else:
            return ExpiryRiskLevel.MINIMAL

    def _get_risk_category(self, score: int) -> str:
        """Get human-readable risk category."""
        if score >= 80:
            return "Critical - Immediate Action Required"
        elif score >= 60:
            return "High - Action Within 48 Hours"
        elif score >= 40:
            return "Medium - Action Within 1 Week"
        elif score >= 20:
            return "Low - Monitor and Plan"
        else:
            return "Minimal - Routine Monitoring"

    def _get_recommended_action(
        self,
        batch: BatchExpiryInfo,
        risk_level: ExpiryRiskLevel,
        risk_score: int,
        demand_estimate: Optional[ExpiryDemandEstimate]
    ) -> Tuple[str, int]:
        """Get recommended action and urgency in days."""
        days = batch.days_to_expiry

        if risk_level == ExpiryRiskLevel.CRITICAL:
            if days < 0:
                return "IMMEDIATE DISPOSAL - Already expired", 0
            elif days <= 7:
                return "URGENT: Redistribute or dispose immediately", max(1, days)
            else:
                return "CRITICAL: Prioritize for immediate redistribution", min(7, days)

        elif risk_level == ExpiryRiskLevel.HIGH:
            if days <= 30:
                return "HIGH PRIORITY: Arrange redistribution within 2 weeks", min(14, days)
            else:
                return "HIGH: Plan redistribution this month", min(30, days)

        elif risk_level == ExpiryRiskLevel.MEDIUM:
            if days <= 60:
                return "MEDIUM: Schedule redistribution within 4-6 weeks", min(45, days)
            else:
                return "MEDIUM: Add to redistribution pipeline", 60

        elif risk_level == ExpiryRiskLevel.LOW:
            return "LOW: Monitor, consider for future redistribution", 90

        else:
            return "ROUTINE: Continue standard FEFO consumption", 180

    def _generate_network_recommendations(
        self,
        all_assessments: List[BatchRiskAssessment],
        high_risk: List[BatchRiskAssessment],
        critical: List[BatchRiskAssessment]
    ) -> List[str]:
        """Generate network-level recommendations."""
        recommendations = []

        if critical:
            recommendations.append(
                f"CRITICAL: {len(critical)} batches require immediate action (disposal or emergency redistribution)"
            )

        if high_risk:
            recommendations.append(
                f"HIGH: {len(high_risk)} batches need redistribution within 2 weeks"
            )

        # Group by medicine
        by_medicine: Dict[str, List[BatchRiskAssessment]] = {}
        for a in high_risk + critical:
            by_medicine.setdefault(a.medicine_name, []).append(a)

        for med, assessments in by_medicine.items():
            total_qty = sum(a.available_quantity for a in assessments)
            total_value = sum(a.wastage_value for a in assessments)
            if total_qty > 0:
                recommendations.append(
                    f"Consolidate {med}: {len(assessments)} batches, {total_qty} units, ${total_value:,.2f} at risk"
                )

        # FEFO recommendation
        fefo_batches = [a for a in all_assessments if a.days_to_expiry > 0 and a.days_to_expiry <= 90]
        if fefo_batches:
            recommendations.append(
                f"FEFO: Prioritize consumption of {len(fefo_batches)} batches expiring within 90 days"
            )

        if not recommendations:
            recommendations.append("No immediate expiry risks detected. Continue routine monitoring.")

        return recommendations


def score_batch_expiry_risk(
    batch: BatchExpiryInfo,
    demand_estimate: Optional[ExpiryDemandEstimate] = None,
    medicine: Optional[Medicine] = None,
) -> BatchRiskAssessment:
    """Convenience function for single batch risk scoring."""
    scorer = ExpiryRiskScorer()
    return scorer.assess_batch_risk(batch, demand_estimate, medicine)


def generate_expiry_risk_report(
    analysis_result: ExpiryAnalysisResult,
    medicine_map: Optional[Dict[UUID, Medicine]] = None
) -> ExpiryRiskReport:
    """Convenience function for network expiry risk report."""
    scorer = ExpiryRiskScorer()
    return scorer.assess_network_risk(analysis_result, medicine_map)