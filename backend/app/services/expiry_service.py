"""
Expiry Service

Business logic for medicine expiry intelligence:
- Batch-level expiry analysis
- FEFO consumption guidance
- Redistribution eligibility checking
- Expiry risk reporting
- Expiry alerts generation
"""

from typing import List, Optional, Dict, Tuple, Any
from datetime import date, datetime, timedelta
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_, func
from sqlalchemy.orm import selectinload

from app.models.inventory import InventoryBatch, Consumption
from app.models.medicine import Medicine
from app.models.hospital import Hospital
from app.models.alert import Alert, AlertType, AlertSeverity, AlertStatus
from app.ai.expiry import (
    ExpiryAnalyzer,
    ExpiryRiskScorer,
    ExpiryAnalysisResult,
    ExpiryRiskReport,
    BatchExpiryInfo,
    BatchRiskAssessment,
    ExpiryDemandEstimate,
    RedistributionEligibility,
    ExpiryStatus,
    ExpiryRiskLevel,
    ExpiryRiskFactor,
    analyze_expiry_risk,
    check_batch_transfer_eligibility,
    score_batch_expiry_risk,
    generate_expiry_risk_report,
)


class ExpiryService:
    """
    Service for medicine expiry intelligence operations.

    Provides batch-level expiry analysis, FEFO ordering,
    risk scoring, redistribution eligibility, and alerting.
    """

    def __init__(self, db: AsyncSession):
        self.db = db
        self.analyzer = ExpiryAnalyzer()
        self.risk_scorer = ExpiryRiskScorer()

    async def analyze_hospital_expiry(
        self,
        hospital_id: UUID,
        current_date: Optional[date] = None,
        include_demand: bool = True,
    ) -> ExpiryAnalysisResult:
        """
        Analyze expiry risk for a single hospital.

        Args:
            hospital_id: Hospital to analyze
            current_date: Date for analysis (defaults to today)
            include_demand: Whether to calculate demand estimates

        Returns:
            ExpiryAnalysisResult with complete analysis
        """
        current_date = current_date or date.today()

        # Fetch batches for hospital
        stmt = select(InventoryBatch).where(
            and_(
                InventoryBatch.hospital_id == hospital_id,
                InventoryBatch.deleted_at.is_(None),
            )
        ).options(
            selectinload(InventoryBatch.medicine),
            selectinload(InventoryBatch.hospital),
        )

        result = await self.db.execute(stmt)
        batches = result.scalars().all()

        if not batches:
            # Return empty result
            hospital = await self._get_hospital(hospital_id)
            return ExpiryAnalysisResult(
                hospital_id=hospital_id,
                hospital_name=hospital.name if hospital else None,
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

        # Get daily demand if needed
        daily_demand_map = {}
        if include_demand:
            daily_demand_map = await self._get_daily_demand_map(hospital_id)

        # Get medicine and hospital maps
        medicine_map = {b.medicine_id: b.medicine for b in batches if b.medicine}
        hospital_map = {hospital_id: (await self._get_hospital(hospital_id))}

        # Analyze
        return self.analyzer.analyze_batches(
            batches=list(batches),
            current_date=current_date,
            daily_demand_map=daily_demand_map,
            medicine_map=medicine_map,
            hospital_map=hospital_map,
        )

    async def analyze_network_expiry(
        self,
        current_date: Optional[date] = None,
        include_demand: bool = True,
        hospital_ids: Optional[List[UUID]] = None,
    ) -> ExpiryAnalysisResult:
        """
        Analyze expiry risk across the entire network.

        Args:
            current_date: Date for analysis (defaults to today)
            include_demand: Whether to calculate demand estimates
            hospital_ids: Optional list of hospital IDs to include

        Returns:
            ExpiryAnalysisResult with network-wide analysis
        """
        current_date = current_date or date.today()

        # Fetch all active batches
        conditions = [InventoryBatch.deleted_at.is_(None)]
        if hospital_ids:
            conditions.append(InventoryBatch.hospital_id.in_(hospital_ids))

        stmt = select(InventoryBatch).where(and_(*conditions)).options(
            selectinload(InventoryBatch.medicine),
            selectinload(InventoryBatch.hospital),
        )

        result = await self.db.execute(stmt)
        batches = result.scalars().all()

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

        # Get daily demand for all hospitals
        daily_demand_map = {}
        if include_demand:
            hospital_ids_list = list(set(b.hospital_id for b in batches))
            for hid in hospital_ids_list:
                demand_map = await self._get_daily_demand_map(hid)
                daily_demand_map.update(demand_map)

        # Get medicine and hospital maps
        medicine_map = {b.medicine_id: b.medicine for b in batches if b.medicine}
        hospital_ids_list = list(set(b.hospital_id for b in batches))
        hospitals = await self._get_hospitals(hospital_ids_list)
        hospital_map = {h.id: h for h in hospitals}

        # Analyze
        return self.analyzer.analyze_batches(
            batches=list(batches),
            current_date=current_date,
            daily_demand_map=daily_demand_map,
            medicine_map=medicine_map,
            hospital_map=hospital_map,
        )

    async def get_fefo_consumption_order(
        self,
        hospital_id: UUID,
        medicine_id: UUID,
        current_date: Optional[date] = None,
    ) -> List[BatchExpiryInfo]:
        """
        Get FEFO (First Expired First Out) consumption order for a medicine at a hospital.

        Args:
            hospital_id: Hospital
            medicine_id: Medicine
            current_date: Date for analysis

        Returns:
            List of batches sorted by expiry date (FEFO)
        """
        current_date = current_date or date.today()

        stmt = select(InventoryBatch).where(
            and_(
                InventoryBatch.hospital_id == hospital_id,
                InventoryBatch.medicine_id == medicine_id,
                InventoryBatch.deleted_at.is_(None),
                InventoryBatch.quantity_on_hand > InventoryBatch.quantity_reserved,
            )
        ).options(
            selectinload(InventoryBatch.medicine),
            selectinload(InventoryBatch.hospital),
        ).order_by(InventoryBatch.expiry_date.asc())

        result = await self.db.execute(stmt)
        batches = result.scalars().all()

        # Get daily demand
        daily_demand_map = await self._get_daily_demand_map(hospital_id)
        daily_demand = daily_demand_map.get(medicine_id, 0.0)

        medicine = batches[0].medicine if batches else None
        hospital = await self._get_hospital(hospital_id)

        medicine_map = {medicine_id: medicine} if medicine else {}
        hospital_map = {hospital_id: hospital} if hospital else {}

        analysis = self.analyzer.analyze_batches(
            batches=list(batches),
            current_date=current_date,
            daily_demand_map={medicine_id: daily_demand} if daily_demand > 0 else {},
            medicine_map=medicine_map,
            hospital_map=hospital_map,
        )

        # Return sorted by FEFO position
        return analysis.batches_at_risk

    async def check_redistribution_eligibility(
        self,
        batch_id: UUID,
        recipient_hospital_id: UUID,
        transport_hours: float = 24.0,
    ) -> RedistributionEligibility:
        """
        Check if a batch is eligible for redistribution to a specific hospital.

        Args:
            batch_id: Batch to check
            recipient_hospital_id: Target recipient hospital
            transport_hours: Estimated transport time

        Returns:
            RedistributionEligibility with details
        """
        # Get batch with medicine and hospital
        stmt = select(InventoryBatch).where(
            and_(
                InventoryBatch.id == batch_id,
                InventoryBatch.deleted_at.is_(None),
            )
        ).options(
            selectinload(InventoryBatch.medicine),
            selectinload(InventoryBatch.hospital),
        )

        result = await self.db.execute(stmt)
        batch = result.scalar_one_or_none()

        if not batch:
            return RedistributionEligibility(
                batch_id=batch_id,
                is_eligible=False,
                reasons=["Batch not found"]
            )

        # Get recipient daily demand for this medicine
        demand_map = await self._get_daily_demand_map(recipient_hospital_id)
        recipient_daily_demand = demand_map.get(batch.medicine_id, 0.0)

        # Check eligibility
        return check_batch_transfer_eligibility(
            batch=batch,
            transport_hours=transport_hours,
            current_date=date.today(),
            daily_demand=0.0,  # Not used for donor
            recipient_daily_demand=recipient_daily_demand,
            medicine=batch.medicine,
            hospital=batch.hospital,
        )

    async def get_expiry_risk_report(
        self,
        hospital_id: Optional[UUID] = None,
        current_date: Optional[date] = None,
    ) -> ExpiryRiskReport:
        """
        Generate detailed expiry risk report.

        Args:
            hospital_id: Optional hospital filter (None = network-wide)
            current_date: Date for analysis

        Returns:
            ExpiryRiskReport with detailed risk assessments
        """
        if hospital_id:
            analysis = await self.analyze_hospital_expiry(hospital_id, current_date)
        else:
            analysis = await self.analyze_network_expiry(current_date)

        # Get medicine map for criticality
        medicine_ids = list(set(b.medicine_id for b in analysis.batches_at_risk))
        medicines = await self._get_medicines(medicine_ids)
        medicine_map = {m.id: m for m in medicines}

        return self.risk_scorer.assess_network_risk(analysis, medicine_map)

    async def get_expiring_batches(
        self,
        hospital_id: Optional[UUID] = None,
        days_ahead: int = 90,
        current_date: Optional[date] = None,
        min_quantity: int = 1,
    ) -> List[BatchExpiryInfo]:
        """
        Get all batches expiring within specified days.

        Args:
            hospital_id: Optional hospital filter
            days_ahead: Look ahead window in days
            current_date: Reference date
            min_quantity: Minimum available quantity

        Returns:
            List of expiring batches sorted by expiry date
        """
        current_date = current_date or date.today()
        expiry_cutoff = current_date + timedelta(days=days_ahead)

        conditions = [
            InventoryBatch.deleted_at.is_(None),
            InventoryBatch.expiry_date <= expiry_cutoff,
            InventoryBatch.expiry_date >= current_date,
            (InventoryBatch.quantity_on_hand - InventoryBatch.quantity_reserved) >= min_quantity,
        ]

        if hospital_id:
            conditions.append(InventoryBatch.hospital_id == hospital_id)

        stmt = select(InventoryBatch).where(and_(*conditions)).options(
            selectinload(InventoryBatch.medicine),
            selectinload(InventoryBatch.hospital),
        ).order_by(InventoryBatch.expiry_date.asc())

        result = await self.db.execute(stmt)
        batches = result.scalars().all()

        if not batches:
            return []

        # Analyze
        analysis = self.analyzer.analyze_batches(
            batches=list(batches),
            current_date=current_date,
            daily_demand_map={},
            medicine_map={b.medicine_id: b.medicine for b in batches if b.medicine},
            hospital_map={b.hospital_id: b.hospital for b in batches if b.hospital},
        )

        return analysis.batches_at_risk

    async def get_expired_batches(
        self,
        hospital_id: Optional[UUID] = None,
        current_date: Optional[date] = None,
    ) -> List[BatchExpiryInfo]:
        """
        Get all expired batches.

        Args:
            hospital_id: Optional hospital filter
            current_date: Reference date

        Returns:
            List of expired batches
        """
        current_date = current_date or date.today()

        conditions = [
            InventoryBatch.deleted_at.is_(None),
            InventoryBatch.expiry_date < current_date,
            (InventoryBatch.quantity_on_hand - InventoryBatch.quantity_reserved) > 0,
        ]

        if hospital_id:
            conditions.append(InventoryBatch.hospital_id == hospital_id)

        stmt = select(InventoryBatch).where(and_(*conditions)).options(
            selectinload(InventoryBatch.medicine),
            selectinload(InventoryBatch.hospital),
        ).order_by(InventoryBatch.expiry_date.asc())

        result = await self.db.execute(stmt)
        batches = result.scalars().all()

        if not batches:
            return []

        analysis = self.analyzer.analyze_batches(
            batches=list(batches),
            current_date=current_date,
            daily_demand_map={},
            medicine_map={b.medicine_id: b.medicine for b in batches if b.medicine},
            hospital_map={b.hospital_id: b.hospital for b in batches if b.hospital},
        )

        return [b for b in analysis.batches_at_risk if b.expiry_status == ExpiryStatus.EXPIRED]

    async def generate_expiry_alerts(
        self,
        hospital_id: Optional[UUID] = None,
        current_date: Optional[date] = None,
    ) -> List[Alert]:
        """
        Generate expiry alerts for batches nearing expiry.

        Args:
            hospital_id: Optional hospital filter
            current_date: Reference date

        Returns:
            List of created alerts
        """
        current_date = current_date or date.today()
        alerts = []

        # Get expiring batches
        expiring_batches = await self.get_expiring_batches(
            hospital_id=hospital_id,
            days_ahead=90,
            current_date=current_date,
        )

        for batch in expiring_batches:
            # Determine alert type and severity based on days to expiry
            if batch.days_to_expiry < 0:
                alert_type = AlertType.EXPIRY_CRITICAL
                severity = AlertSeverity.CRITICAL
                message = f"Batch {batch.batch_number} of {batch.medicine_name} expired {abs(batch.days_to_expiry)} days ago ({batch.available_quantity} units)"
            elif batch.days_to_expiry <= 7:
                alert_type = AlertType.EXPIRY_CRITICAL
                severity = AlertSeverity.CRITICAL
                message = f"Batch {batch.batch_number} of {batch.medicine_name} expires in {batch.days_to_expiry} days ({batch.available_quantity} units)"
            elif batch.days_to_expiry <= 30:
                alert_type = AlertType.EXPIRY_WARNING
                severity = AlertSeverity.HIGH
                message = f"Batch {batch.batch_number} of {batch.medicine_name} expires in {batch.days_to_expiry} days ({batch.available_quantity} units)"
            elif batch.days_to_expiry <= 90:
                alert_type = AlertType.EXPIRY_WARNING
                severity = AlertSeverity.WARNING
                message = f"Batch {batch.batch_number} of {batch.medicine_name} expires in {batch.days_to_expiry} days ({batch.available_quantity} units)"
            else:
                continue  # No alert for > 90 days

            # Check if alert already exists for this batch
            existing = await self._get_existing_alert(batch.batch_id, alert_type)
            if existing:
                continue

            # Create alert
            alert = Alert(
                hospital_id=batch.hospital_id,
                alert_type=alert_type,
                severity=severity,
                title=f"Expiry Alert: {batch.medicine_name}",
                message=message,
                related_entity_type="InventoryBatch",
                related_entity_id=batch.batch_id,
                status=AlertStatus.ACTIVE,
            )
            self.db.add(alert)
            alerts.append(alert)

        if alerts:
            await self.db.commit()
            for alert in alerts:
                await self.db.refresh(alert)

        return alerts

    async def get_redistribution_candidates(
        self,
        hospital_id: UUID,
        current_date: Optional[date] = None,
        max_days_to_expiry: int = 60,
    ) -> List[BatchExpiryInfo]:
        """
        Get batches eligible for redistribution from a hospital.

        Args:
            hospital_id: Source hospital
            current_date: Reference date
            max_days_to_expiry: Maximum days to expiry for transfer eligibility

        Returns:
            List of redistribution candidate batches
        """
        current_date = current_date or date.today()

        # Get near-expiry batches with surplus
        conditions = [
            InventoryBatch.hospital_id == hospital_id,
            InventoryBatch.deleted_at.is_(None),
            InventoryBatch.expiry_date <= current_date + timedelta(days=max_days_to_expiry),
            InventoryBatch.expiry_date > current_date,  # Not expired
            (InventoryBatch.quantity_on_hand - InventoryBatch.quantity_reserved) > 0,
        ]

        stmt = select(InventoryBatch).where(and_(*conditions)).options(
            selectinload(InventoryBatch.medicine),
            selectinload(InventoryBatch.hospital),
        ).order_by(InventoryBatch.expiry_date.asc())

        result = await self.db.execute(stmt)
        batches = result.scalars().all()

        if not batches:
            return []

        # Get daily demand to estimate wastage
        daily_demand_map = await self._get_daily_demand_map(hospital_id)

        analysis = self.analyzer.analyze_batches(
            batches=list(batches),
            current_date=current_date,
            daily_demand_map=daily_demand_map,
            medicine_map={b.medicine_id: b.medicine for b in batches if b.medicine},
            hospital_map={hospital_id: await self._get_hospital(hospital_id)},
        )

        # Filter to only redistribution candidates (near expiry with potential wastage)
        candidates = []
        for batch in analysis.redistribution_candidates:
            # Check if there's estimated wastage
            demand_est = next(
                (d for d in analysis.demand_estimates if d.batch_id == batch.batch_id),
                None
            )
            if demand_est and demand_est.potential_wastage > 0:
                candidates.append(batch)

        return candidates

    async def get_batch_risk_assessment(
        self,
        batch_id: UUID,
        current_date: Optional[date] = None,
    ) -> Optional[BatchRiskAssessment]:
        """
        Get detailed risk assessment for a single batch.

        Args:
            batch_id: Batch to assess
            current_date: Reference date

        Returns:
            BatchRiskAssessment or None if not found
        """
        current_date = current_date or date.today()

        stmt = select(InventoryBatch).where(
            and_(
                InventoryBatch.id == batch_id,
                InventoryBatch.deleted_at.is_(None),
            )
        ).options(
            selectinload(InventoryBatch.medicine),
            selectinload(InventoryBatch.hospital),
        )

        result = await self.db.execute(stmt)
        batch = result.scalar_one_or_none()

        if not batch:
            return None

        # Get demand estimate
        daily_demand_map = await self._get_daily_demand_map(batch.hospital_id)
        daily_demand = daily_demand_map.get(batch.medicine_id, 0.0)

        batch_info = self.analyzer._analyze_single_batch(
            batch=batch,
            current_date=current_date,
            daily_demand=daily_demand,
            medicine=batch.medicine,
            hospital=batch.hospital,
            fefo_position=1
        )

        demand_estimate = None
        if batch_info.days_to_expiry > 0 and daily_demand > 0:
            demand_estimate = self.analyzer._estimate_demand_before_expiry(
                batch_id=batch.id,
                daily_demand=daily_demand,
                days_to_expiry=batch_info.days_to_expiry,
                available_quantity=batch_info.available_quantity,
                unit_cost=batch_info.unit_cost
            )

        return self.risk_scorer.assess_batch_risk(
            batch=batch_info,
            demand_estimate=demand_estimate,
            medicine=batch.medicine,
        )

    # =========================================================================
    # Helper Methods
    # =========================================================================

    async def _get_daily_demand_map(
        self,
        hospital_id: UUID,
        days_back: int = 90
    ) -> Dict[UUID, float]:
        """Get average daily demand per medicine for a hospital."""
        cutoff_date = date.today() - timedelta(days=days_back)

        stmt = select(
            Consumption.medicine_id,
            func.sum(Consumption.quantity).label("total_consumed")
        ).where(
            and_(
                Consumption.hospital_id == hospital_id,
                Consumption.consumption_date >= cutoff_date,
                Consumption.deleted_at.is_(None),
            )
        ).group_by(Consumption.medicine_id)

        result = await self.db.execute(stmt)
        rows = result.all()

        daily_demand = {}
        for row in rows:
            daily_demand[row.medicine_id] = row.total_consumed / days_back

        return daily_demand

    async def _get_hospital(self, hospital_id: UUID) -> Optional[Hospital]:
        """Get hospital by ID."""
        stmt = select(Hospital).where(
            and_(Hospital.id == hospital_id, Hospital.deleted_at.is_(None))
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_network_expiry_risks(self, days: int = 90) -> List[Dict[str, Any]]:
        """Get expiring batches across the network formatted as dicts for assistant/context queries."""
        batches = await self.get_expiring_batches(hospital_id=None, days_ahead=days)
        return [
            {
                "batch_id": str(b.batch_id),
                "batch_number": b.batch_number,
                "medicine_id": str(b.medicine_id),
                "medicine_name": b.medicine_name,
                "hospital_id": str(b.hospital_id),
                "hospital_name": b.hospital_name,
                "available_quantity": b.available_quantity,
                "expiry_date": b.expiry_date.isoformat() if b.expiry_date else None,
                "days_to_expiry": b.days_to_expiry,
                "expiring_value": float(b.expiry_value or 0),
                "risk_level": b.risk_level.value if hasattr(b.risk_level, "value") else str(b.risk_level),
            }
            for b in batches
        ]

    async def _get_hospitals(self, hospital_ids: List[UUID]) -> List[Hospital]:
        """Get multiple hospitals by IDs."""
        if not hospital_ids:
            return []
        stmt = select(Hospital).where(
            and_(Hospital.id.in_(hospital_ids), Hospital.deleted_at.is_(None))
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def _get_medicines(self, medicine_ids: List[UUID]) -> List[Medicine]:
        """Get multiple medicines by IDs."""
        if not medicine_ids:
            return []
        stmt = select(Medicine).where(
            and_(Medicine.id.in_(medicine_ids), Medicine.deleted_at.is_(None))
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def _get_existing_alert(
        self,
        batch_id: UUID,
        alert_type: AlertType
    ) -> Optional[Alert]:
        """Check if alert already exists for batch."""
        stmt = select(Alert).where(
            and_(
                Alert.related_entity_type == "InventoryBatch",
                Alert.related_entity_id == batch_id,
                Alert.alert_type == alert_type,
                Alert.status == AlertStatus.ACTIVE,
                Alert.deleted_at.is_(None),
            )
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_network_expiry_risks(self, days: int = 90) -> List[Dict[str, Any]]:
        """Get expiring batches across the network formatted as dicts for assistant/context queries."""
        batches = await self.get_expiring_batches(hospital_id=None, days_ahead=days)
        return [
            {
                "batch_id": str(b.batch_id),
                "batch_number": b.batch_number,
                "medicine_id": str(b.medicine_id),
                "medicine_name": b.medicine_name,
                "hospital_id": str(b.hospital_id),
                "hospital_name": b.hospital_name,
                "available_quantity": b.available_quantity,
                "expiry_date": b.expiry_date.isoformat() if b.expiry_date else None,
                "days_to_expiry": b.days_to_expiry,
                "expiring_value": float(b.expiry_value or 0),
                "risk_level": b.risk_level.value if hasattr(b.risk_level, "value") else str(b.risk_level),
            }
            for b in batches
        ]