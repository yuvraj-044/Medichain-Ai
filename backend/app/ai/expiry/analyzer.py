"""
Expiry Analyzer

Batch-level expiry analysis with FEFO ordering, demand estimation,
and redistribution eligibility assessment.
"""

from typing import List, Optional, Dict, Tuple, Any
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from uuid import UUID
from enum import Enum
import math

from app.models.inventory import InventoryBatch
from app.models.medicine import Medicine
from app.models.hospital import Hospital


class ExpiryStatus(str, Enum):
    """Expiry status categories"""
    EXPIRED = "EXPIRED"
    EXPIRING_SOON = "EXPIRING_SOON"       # <= 7 days
    EXPIRING_30_DAYS = "EXPIRING_30_DAYS"  # 8-30 days
    EXPIRING_60_DAYS = "EXPIRING_60_DAYS"  # 31-60 days
    EXPIRING_90_DAYS = "EXPIRING_90_DAYS"  # 61-90 days
    EXPIRING_180_DAYS = "EXPIRING_180_DAYS"  # 91-180 days
    NORMAL = "NORMAL"                      # > 180 days


class ExpiryRiskLevel(str, Enum):
    """Expiry risk levels"""
    CRITICAL = "CRITICAL"
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"
    MINIMAL = "MINIMAL"


@dataclass
class BatchExpiryInfo:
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
    manufacture_date: Optional[date]
    days_to_expiry: int
    unit_cost: Optional[float]
    expiry_value: float
    expiry_status: ExpiryStatus
    risk_level: ExpiryRiskLevel
    fefo_position: int
    is_recalled: bool = False
    is_quarantined: bool = False
    storage_location: Optional[str] = None
    supplier_id: Optional[UUID] = None
    received_date: Optional[date] = None


@dataclass
class ExpiryDemandEstimate:
    """Estimated demand before batch expiry"""
    batch_id: UUID
    daily_demand: float
    days_to_expiry: int
    estimated_consumption_before_expiry: float
    potential_wastage: float
    wastage_value: float
    coverage_ratio: float  # estimated_consumption / available_quantity


@dataclass
class RedistributionEligibility:
    """Whether a batch is eligible for redistribution"""
    batch_id: UUID
    is_eligible: bool
    reasons: List[str]  # If not eligible, why
    transport_hours_limit: float = 72.0
    max_expiry_days_for_transfer: int = 60
    receiving_buffer_days: int = 7
    consumption_buffer_days: int = 3


@dataclass
class ExpiryAnalysisResult:
    """Complete expiry analysis for a hospital or network"""
    hospital_id: Optional[UUID]
    hospital_name: Optional[str]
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
    batches_at_risk: List[BatchExpiryInfo]
    demand_estimates: List[ExpiryDemandEstimate]
    redistribution_candidates: List[BatchExpiryInfo]
    fefo_consumption_order: List[UUID]
    overall_risk_score: int
    overall_risk_level: ExpiryRiskLevel


class ExpiryAnalyzer:
    """
    Batch-level expiry analysis service.

    Analyzes individual batches for expiry risk, estimates demand before expiry,
    calculates potential wastage, and identifies redistribution candidates.
    """

    # Alert windows (days)
    ALERT_WINDOWS = [7, 30, 60, 90, 180]

    # Transfer constraints
    MAX_TRANSPORT_HOURS = 72.0
    MAX_EXPIRY_DAYS_FOR_TRANSFER = 60
    RECEIVING_BUFFER_DAYS = 7
    CONSUMPTION_BUFFER_DAYS = 3

    def __init__(
        self,
        alert_windows: Optional[List[int]] = None,
        max_transport_hours: float = 72.0,
        max_expiry_days_for_transfer: int = 60,
        receiving_buffer_days: int = 7,
        consumption_buffer_days: int = 3
    ):
        self.alert_windows = alert_windows or self.ALERT_WINDOWS
        self.max_transport_hours = max_transport_hours
        self.max_expiry_days_for_transfer = max_expiry_days_for_transfer
        self.receiving_buffer_days = receiving_buffer_days
        self.consumption_buffer_days = consumption_buffer_days

    def analyze_batches(
        self,
        batches: List[InventoryBatch],
        current_date: Optional[date] = None,
        daily_demand_map: Optional[Dict[UUID, float]] = None,
        medicine_map: Optional[Dict[UUID, Medicine]] = None,
        hospital_map: Optional[Dict[UUID, Hospital]] = None
    ) -> ExpiryAnalysisResult:
        """
        Analyze a collection of batches for expiry risk.

        Args:
            batches: List of inventory batches to analyze
            current_date: Date for analysis (defaults to today)
            daily_demand_map: Map of medicine_id -> average daily demand
            medicine_map: Map of medicine_id -> Medicine object
            hospital_map: Map of hospital_id -> Hospital object

        Returns:
            ExpiryAnalysisResult with complete analysis
        """
        current_date = current_date or date.today()
        daily_demand_map = daily_demand_map or {}
        medicine_map = medicine_map or {}
        hospital_map = hospital_map or {}

        if not batches:
            return ExpiryAnalysisResult(
                hospital_id=None,
                hospital_name=None,
                analysis_date=current_date,
                total_batches=0,
                total_quantity=0,
                total_value=0.0,
                expired_batches=0,
                expired_quantity=0,
                expired_value=0.0,
                expiring_7_days=0,
                expiring_30_days=0,
                expiring_60_days=0,
                expiring_90_days=0,
                expiring_180_days=0,
                batches_at_risk=[],
                demand_estimates=[],
                redistribution_candidates=[],
                fefo_consumption_order=[],
                overall_risk_score=0,
                overall_risk_level=ExpiryRiskLevel.MINIMAL
            )

        # Sort batches by expiry date (FEFO)
        sorted_batches = sorted(batches, key=lambda b: b.expiry_date)

        batch_infos = []
        demand_estimates = []
        total_quantity = 0
        total_value = 0.0

        for i, batch in enumerate(sorted_batches):
            medicine = medicine_map.get(batch.medicine_id)
            hospital = hospital_map.get(batch.hospital_id)
            daily_demand = daily_demand_map.get(batch.medicine_id, 0.0)

            info = self._analyze_single_batch(
                batch=batch,
                current_date=current_date,
                daily_demand=daily_demand,
                medicine=medicine,
                hospital=hospital,
                fefo_position=i + 1
            )
            batch_infos.append(info)

            total_quantity += info.available_quantity
            total_value += info.expiry_value

            # Estimate demand before expiry
            if info.days_to_expiry > 0 and daily_demand > 0:
                estimate = self._estimate_demand_before_expiry(
                    batch_id=batch.id,
                    daily_demand=daily_demand,
                    days_to_expiry=info.days_to_expiry,
                    available_quantity=info.available_quantity,
                    unit_cost=info.unit_cost
                )
                demand_estimates.append(estimate)

        # Calculate summary statistics
        expired_batches = sum(1 for b in batch_infos if b.expiry_status == ExpiryStatus.EXPIRED)
        expired_quantity = sum(b.available_quantity for b in batch_infos if b.expiry_status == ExpiryStatus.EXPIRED)
        expired_value = sum(b.expiry_value for b in batch_infos if b.expiry_status == ExpiryStatus.EXPIRED)

        expiring_7_days = sum(1 for b in batch_infos if b.expiry_status == ExpiryStatus.EXPIRING_SOON)
        expiring_30_days = sum(1 for b in batch_infos if b.expiry_status == ExpiryStatus.EXPIRING_30_DAYS)
        expiring_60_days = sum(1 for b in batch_infos if b.expiry_status == ExpiryStatus.EXPIRING_60_DAYS)
        expiring_90_days = sum(1 for b in batch_infos if b.expiry_status == ExpiryStatus.EXPIRING_90_DAYS)
        expiring_180_days = sum(1 for b in batch_infos if b.expiry_status == ExpiryStatus.EXPIRING_180_DAYS)

        # Identify redistribution candidates
        redistribution_candidates = self._identify_redistribution_candidates(batch_infos)

        # FEFO consumption order
        fefo_order = [b.batch_id for b in batch_infos]

        # Overall risk score
        overall_risk_score = self._calculate_overall_risk_score(batch_infos, total_quantity)
        overall_risk_level = self._score_to_risk_level(overall_risk_score)

        # Hospital info (if single hospital)
        hospital_id = batches[0].hospital_id if batches else None
        hospital_name = hospital_map.get(hospital_id).name if hospital_id and hospital_id in hospital_map else None

        return ExpiryAnalysisResult(
            hospital_id=hospital_id,
            hospital_name=hospital_name,
            analysis_date=current_date,
            total_batches=len(batches),
            total_quantity=total_quantity,
            total_value=total_value,
            expired_batches=expired_batches,
            expired_quantity=expired_quantity,
            expired_value=expired_value,
            expiring_7_days=expiring_7_days,
            expiring_30_days=expiring_30_days,
            expiring_60_days=expiring_60_days,
            expiring_90_days=expiring_90_days,
            expiring_180_days=expiring_180_days,
            batches_at_risk=batch_infos,
            demand_estimates=demand_estimates,
            redistribution_candidates=redistribution_candidates,
            fefo_consumption_order=fefo_order,
            overall_risk_score=overall_risk_score,
            overall_risk_level=overall_risk_level
        )

    def _analyze_single_batch(
        self,
        batch: InventoryBatch,
        current_date: date,
        daily_demand: float,
        medicine: Optional[Medicine],
        hospital: Optional[Hospital],
        fefo_position: int
    ) -> BatchExpiryInfo:
        """Analyze a single batch for expiry."""
        days_to_expiry = (batch.expiry_date - current_date).days

        # Determine expiry status
        if days_to_expiry < 0:
            expiry_status = ExpiryStatus.EXPIRED
        elif days_to_expiry <= 7:
            expiry_status = ExpiryStatus.EXPIRING_SOON
        elif days_to_expiry <= 30:
            expiry_status = ExpiryStatus.EXPIRING_30_DAYS
        elif days_to_expiry <= 60:
            expiry_status = ExpiryStatus.EXPIRING_60_DAYS
        elif days_to_expiry <= 90:
            expiry_status = ExpiryStatus.EXPIRING_90_DAYS
        elif days_to_expiry <= 180:
            expiry_status = ExpiryStatus.EXPIRING_180_DAYS
        else:
            expiry_status = ExpiryStatus.NORMAL

        # Determine risk level
        risk_level = self._status_to_risk_level(expiry_status)

        # Available quantity
        available_qty = batch.quantity_on_hand - batch.quantity_reserved

        # Unit cost and expiry value
        unit_cost = float(batch.unit_cost) if batch.unit_cost else 0.0
        expiry_value = available_qty * unit_cost

        medicine_name = "Unknown"
        if medicine:
            medicine_name = f"{medicine.generic_name} {medicine.strength} {medicine.form.value if hasattr(medicine.form, 'value') else medicine.form}"

        hospital_name = hospital.name if hospital else "Unknown"

        return BatchExpiryInfo(
            batch_id=batch.id,
            batch_number=batch.batch_number,
            medicine_id=batch.medicine_id,
            medicine_name=medicine_name,
            hospital_id=batch.hospital_id,
            hospital_name=hospital_name,
            quantity_on_hand=batch.quantity_on_hand,
            quantity_reserved=batch.quantity_reserved,
            available_quantity=available_qty,
            expiry_date=batch.expiry_date,
            manufacture_date=batch.manufacture_date,
            days_to_expiry=days_to_expiry,
            unit_cost=unit_cost if unit_cost > 0 else None,
            expiry_value=expiry_value,
            expiry_status=expiry_status,
            risk_level=risk_level,
            fefo_position=fefo_position,
            storage_location=batch.storage_location,
            supplier_id=batch.supplier_id,
            received_date=batch.received_date
        )

    def _estimate_demand_before_expiry(
        self,
        batch_id: UUID,
        daily_demand: float,
        days_to_expiry: int,
        available_quantity: int,
        unit_cost: Optional[float]
    ) -> ExpiryDemandEstimate:
        """Estimate consumption before batch expiry."""
        estimated_consumption = daily_demand * days_to_expiry
        potential_wastage = max(0, available_quantity - estimated_consumption)
        unit_cost_val = unit_cost or 0.0
        wastage_value = potential_wastage * unit_cost_val
        coverage_ratio = estimated_consumption / available_quantity if available_quantity > 0 else 0.0

        return ExpiryDemandEstimate(
            batch_id=batch_id,
            daily_demand=daily_demand,
            days_to_expiry=days_to_expiry,
            estimated_consumption_before_expiry=estimated_consumption,
            potential_wastage=potential_wastage,
            wastage_value=wastage_value,
            coverage_ratio=coverage_ratio
        )

    def check_redistribution_eligibility(
        self,
        batch: BatchExpiryInfo,
        transport_hours: float = 0.0,
        recipient_daily_demand: float = 0.0
    ) -> RedistributionEligibility:
        """
        Check if a batch is eligible for redistribution.

        Args:
            batch: Batch expiry info
            transport_hours: Estimated transport time to recipient
            recipient_daily_demand: Daily demand at recipient hospital

        Returns:
            RedistributionEligibility with reasons if not eligible
        """
        reasons = []

        # 1. Never transfer expired stock
        if batch.expiry_status == ExpiryStatus.EXPIRED:
            reasons.append("Batch is already expired")

        # 2. Never transfer near-expiry stock (< 30 days for transfer)
        days_to_expiry = batch.days_to_expiry
        min_days_for_transfer = self.max_expiry_days_for_transfer
        if days_to_expiry < min_days_for_transfer:
            reasons.append(f"Batch expires in {days_to_expiry} days, minimum {min_days_for_transfer} days required for transfer")

        # 3. Account for transport time
        transport_days = math.ceil(transport_hours / 24)
        if days_to_expiry <= transport_days + self.receiving_buffer_days + self.consumption_buffer_days:
            reasons.append(
                f"Insufficient shelf life for transport ({transport_days}d) + "
                f"receiving ({self.receiving_buffer_days}d) + consumption ({self.consumption_buffer_days}d) buffers"
            )

        # 4. Check if recalled or quarantined
        if batch.is_recalled:
            reasons.append("Batch is recalled")
        if batch.is_quarantined:
            reasons.append("Batch is quarantined")

        # 5. Check available quantity
        if batch.available_quantity <= 0:
            reasons.append("No available quantity (fully reserved)")

        # 6. Check if quantity is meaningful for transfer
        min_transfer_qty = 1
        if recipient_daily_demand > 0:
            min_transfer_qty = max(min_transfer_qty, int(recipient_daily_demand * 7))  # At least 1 week supply
        if batch.available_quantity < min_transfer_qty:
            reasons.append(f"Available quantity ({batch.available_quantity}) below minimum transfer threshold ({min_transfer_qty})")

        is_eligible = len(reasons) == 0

        return RedistributionEligibility(
            batch_id=batch.batch_id,
            is_eligible=is_eligible,
            reasons=reasons,
            transport_hours_limit=self.max_transport_hours,
            max_expiry_days_for_transfer=self.max_expiry_days_for_transfer,
            receiving_buffer_days=self.receiving_buffer_days,
            consumption_buffer_days=self.consumption_buffer_days
        )

    def _identify_redistribution_candidates(
        self,
        batch_infos: List[BatchExpiryInfo]
    ) -> List[BatchExpiryInfo]:
        """Identify batches that could be redistributed (near expiry with surplus)."""
        candidates = []
        for batch in batch_infos:
            # Only consider batches that are near expiry but not expired
            if batch.expiry_status in [ExpiryStatus.EXPIRING_SOON, ExpiryStatus.EXPIRING_30_DAYS, ExpiryStatus.EXPIRING_60_DAYS]:
                if batch.available_quantity > 0:
                    # Check if there's estimated wastage (demand < available)
                    candidates.append(batch)
        return candidates

    def _calculate_overall_risk_score(
        self,
        batch_infos: List[BatchExpiryInfo],
        total_quantity: int
    ) -> int:
        """Calculate overall expiry risk score (0-100)."""
        if not batch_infos or total_quantity == 0:
            return 0

        # Weight by quantity and risk level
        risk_weights = {
            ExpiryRiskLevel.CRITICAL: 100,
            ExpiryRiskLevel.HIGH: 70,
            ExpiryRiskLevel.MEDIUM: 40,
            ExpiryRiskLevel.LOW: 15,
            ExpiryRiskLevel.MINIMAL: 0
        }

        weighted_sum = sum(
            b.available_quantity * risk_weights.get(b.risk_level, 0)
            for b in batch_infos
        )

        return min(100, int(weighted_sum / total_quantity)) if total_quantity > 0 else 0

    def _status_to_risk_level(self, status: ExpiryStatus) -> ExpiryRiskLevel:
        """Map expiry status to risk level."""
        mapping = {
            ExpiryStatus.EXPIRED: ExpiryRiskLevel.CRITICAL,
            ExpiryStatus.EXPIRING_SOON: ExpiryRiskLevel.CRITICAL,
            ExpiryStatus.EXPIRING_30_DAYS: ExpiryRiskLevel.HIGH,
            ExpiryStatus.EXPIRING_60_DAYS: ExpiryRiskLevel.MEDIUM,
            ExpiryStatus.EXPIRING_90_DAYS: ExpiryRiskLevel.LOW,
            ExpiryStatus.EXPIRING_180_DAYS: ExpiryRiskLevel.LOW,
            ExpiryStatus.NORMAL: ExpiryRiskLevel.MINIMAL
        }
        return mapping.get(status, ExpiryRiskLevel.MINIMAL)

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


def analyze_expiry_risk(
    batches: List[InventoryBatch],
    current_date: Optional[date] = None,
    daily_demand_map: Optional[Dict[UUID, float]] = None,
    medicine_map: Optional[Dict[UUID, Medicine]] = None,
    hospital_map: Optional[Dict[UUID, Hospital]] = None
) -> ExpiryAnalysisResult:
    """Convenience function for expiry analysis."""
    analyzer = ExpiryAnalyzer()
    return analyzer.analyze_batches(
        batches=batches,
        current_date=current_date,
        daily_demand_map=daily_demand_map,
        medicine_map=medicine_map,
        hospital_map=hospital_map
    )


def check_batch_transfer_eligibility(
    batch: InventoryBatch,
    transport_hours: float,
    current_date: Optional[date] = None,
    daily_demand: float = 0.0,
    recipient_daily_demand: float = 0.0,
    medicine: Optional[Medicine] = None,
    hospital: Optional[Hospital] = None
) -> RedistributionEligibility:
    """Convenience function to check single batch transfer eligibility."""
    analyzer = ExpiryAnalyzer()
    current_date = current_date or date.today()

    # Create batch info
    days_to_expiry = (batch.expiry_date - current_date).days
    available_qty = batch.quantity_on_hand - batch.quantity_reserved

    if days_to_expiry < 0:
        expiry_status = ExpiryStatus.EXPIRED
    elif days_to_expiry <= 7:
        expiry_status = ExpiryStatus.EXPIRING_SOON
    elif days_to_expiry <= 30:
        expiry_status = ExpiryStatus.EXPIRING_30_DAYS
    elif days_to_expiry <= 60:
        expiry_status = ExpiryStatus.EXPIRING_60_DAYS
    elif days_to_expiry <= 90:
        expiry_status = ExpiryStatus.EXPIRING_90_DAYS
    elif days_to_expiry <= 180:
        expiry_status = ExpiryStatus.EXPIRING_180_DAYS
    else:
        expiry_status = ExpiryStatus.NORMAL

    risk_level = analyzer._status_to_risk_level(expiry_status)

    batch_info = BatchExpiryInfo(
        batch_id=batch.id,
        batch_number=batch.batch_number,
        medicine_id=batch.medicine_id,
        medicine_name=f"{medicine.generic_name} {medicine.strength} {medicine.form.value if hasattr(medicine.form, 'value') else medicine.form}" if medicine else "Unknown",
        hospital_id=batch.hospital_id,
        hospital_name=hospital.name if hospital else "Unknown",
        quantity_on_hand=batch.quantity_on_hand,
        quantity_reserved=batch.quantity_reserved,
        available_quantity=available_qty,
        expiry_date=batch.expiry_date,
        manufacture_date=batch.manufacture_date,
        days_to_expiry=days_to_expiry,
        unit_cost=float(batch.unit_cost) if batch.unit_cost else None,
        expiry_value=available_qty * (float(batch.unit_cost) if batch.unit_cost else 0.0),
        expiry_status=expiry_status,
        risk_level=risk_level,
        fefo_position=1
    )

    return analyzer.check_redistribution_eligibility(
        batch=batch_info,
        transport_hours=transport_hours,
        recipient_daily_demand=recipient_daily_demand
    )