"""
Forecasting Service - Business logic layer for demand forecasting and stockout prediction.
"""
from typing import List, Dict, Any, Optional, Tuple
from datetime import date, datetime, timedelta
from uuid import UUID
from sqlalchemy import select, func, and_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.inventory import InventoryBatch, Consumption
from app.models.hospital import Hospital
from app.models.medicine import Medicine
from app.models.user import User
from app.ai.forecasting import (
    SimpleMovingAverageForecaster,
    WeightedMovingAverageForecaster,
    HoltWintersForecaster,
    EnsembleForecaster,
    ARIMAForecaster,
    prepare_consumption_series,
    ForecastResult,
    evaluate_forecast,
    ForecastMetrics
)
from app.ai.stockout import (
    assess_stockout_risk,
    RiskAssessment
)
from app.ai.explanation import generate_forecast_explanation
from app.schemas.forecasting import (
    ForecastRequest,
    ForecastResponse,
    StockoutRiskResponse,
    ModelComparisonResponse,
    ModelComparisonItem
)
from app.core.exceptions import NotFoundError, ValidationError


class ForecastingService:
    """Service for demand forecasting and stockout prediction."""

    # Minimum history required for forecasting
    MIN_HISTORY_DAYS = 30
    PREFERRED_HISTORY_DAYS = 90

    # Default forecast horizons
    DEFAULT_HORIZONS = [7, 14, 30]

    def __init__(self, db: AsyncSession):
        self.db = db

    # =========================================================================
    # Consumption Data Retrieval
    # =========================================================================

    async def _get_consumption_history(
        self,
        hospital_id: UUID,
        medicine_id: UUID,
        days: int = 90
    ) -> List[Dict[str, Any]]:
        """
        Retrieve consumption history from database.

        Args:
            hospital_id: Hospital UUID
            medicine_id: Medicine UUID
            days: Number of days of history to retrieve

        Returns:
            List of consumption records with date and quantity
        """
        end_date = date.today()
        start_date = end_date - timedelta(days=days)

        query = select(Consumption).where(
            Consumption.hospital_id == hospital_id,
            Consumption.medicine_id == medicine_id,
            Consumption.consumption_date >= start_date,
            Consumption.consumption_date <= end_date,
            Consumption.deleted_at.is_(None)
        ).order_by(Consumption.consumption_date)

        result = await self.db.execute(query)
        consumptions = result.scalars().all()

        return [
            {
                "consumption_date": c.consumption_date,
                "quantity": c.quantity,
                "department": c.department
            }
            for c in consumptions
        ]

    async def _get_current_stock(
        self,
        hospital_id: UUID,
        medicine_id: UUID
    ) -> Tuple[int, int]:
        """
        Get current available stock and safety stock.

        Returns:
            Tuple of (available_stock, safety_stock)
        """
        # Get inventory batches
        query = select(InventoryBatch).where(
            InventoryBatch.hospital_id == hospital_id,
            InventoryBatch.medicine_id == medicine_id,
            InventoryBatch.deleted_at.is_(None),
            InventoryBatch.is_active == True
        )
        result = await self.db.execute(query)
        batches = result.scalars().all()

        total_on_hand = sum(b.quantity_on_hand for b in batches)
        total_reserved = sum(b.quantity_reserved for b in batches)
        available = total_on_hand - total_reserved

        # Get hospital safety stock
        hospital = await self.db.get(Hospital, hospital_id)
        safety_stock = 0
        if hospital and hospital.safety_stock:
            safety_stock = hospital.safety_stock.get(str(medicine_id), 0)

        return available, safety_stock

    async def _get_lead_time(
        self,
        hospital_id: UUID,
        medicine_id: UUID
    ) -> int:
        """Get procurement lead time for hospital-medicine combination."""
        hospital = await self.db.get(Hospital, hospital_id)
        if hospital and hospital.procurement_lead_times:
            return hospital.procurement_lead_times.get(str(medicine_id), 7)
        return 7  # Default 7 days

    async def _get_medicine_criticality(self, medicine_id: UUID) -> str:
        """Get medicine criticality level."""
        # This could be stored in medicine model or computed
        # For now, use category as proxy
        medicine = await self.db.get(Medicine, medicine_id)
        if not medicine:
            return "MEDIUM"

        # Map categories to criticality
        critical_categories = {
            "ANTIBIOTIC": "CRITICAL",
            "ANTIVIRAL": "CRITICAL",
            "ONCOLOGY": "CRITICAL",
            "BLOOD_PRODUCT": "CRITICAL",
            "ANESTHETIC": "HIGH",
            "CARDIOVASCULAR": "HIGH",
            "INSULIN": "HIGH",
            "ANTICOAGULANT": "HIGH",
        }

        category = medicine.category.upper() if medicine.category else ""
        return critical_categories.get(category, "MEDIUM")

    # =========================================================================
    # Forecasting
    # =========================================================================

    def _create_ensemble_forecaster(self, model: str = "ensemble") -> EnsembleForecaster:
        """Create forecaster based on model name."""
        if model == "sma":
            return EnsembleForecaster(models=["sma"], weights={"sma": 1.0})
        elif model == "wma":
            return EnsembleForecaster(models=["wma"], weights={"wma": 1.0})
        elif model == "holt_winters":
            return EnsembleForecaster(models=["holt_winters"], weights={"holt_winters": 1.0})
        elif model == "arima":
            return EnsembleForecaster(models=["arima"], weights={"arima": 1.0})
        else:
            # Default ensemble with all models
            return EnsembleForecaster(
                models=["sma", "wma", "holt_winters"],
                weights={"sma": 0.2, "wma": 0.3, "holt_winters": 0.5}
            )

    async def generate_forecast(
        self,
        hospital_id: UUID,
        medicine_id: UUID,
        horizon_days: int = 30,
        model: str = "ensemble",
        history_days: int = 90
    ) -> Tuple[ForecastResult, List[Dict[str, Any]]]:
        """
        Generate demand forecast for a hospital-medicine combination.

        Args:
            hospital_id: Hospital UUID
            medicine_id: Medicine UUID
            horizon_days: Forecast horizon in days
            model: Forecasting model to use
            history_days: Days of historical data to use

        Returns:
            Tuple of (ForecastResult, consumption_history)
        """
        # Validate hospital and medicine exist
        hospital = await self.db.get(Hospital, hospital_id)
        if not hospital or hospital.deleted_at:
            raise NotFoundError("Hospital not found")

        medicine = await self.db.get(Medicine, medicine_id)
        if not medicine or medicine.deleted_at:
            raise NotFoundError("Medicine not found")

        # Get consumption history
        consumption_history = await self._get_consumption_history(
            hospital_id, medicine_id, history_days
        )

        if len(consumption_history) < self.MIN_HISTORY_DAYS:
            raise ValidationError(
                f"Insufficient consumption history. "
                f"Need at least {self.MIN_HISTORY_DAYS} days, "
                f"found {len(consumption_history)} days."
            )

        # Prepare time series
        series = prepare_consumption_series(
            consumption_history,
            fill_missing=True
        )

        # Create and fit forecaster
        forecaster = self._create_ensemble_forecaster(model)
        forecaster.fit(series)

        # Generate forecast
        forecast = forecaster.predict(horizon_days)

        # Add metadata
        forecast.metadata.update({
            "hospital_id": str(hospital_id),
            "medicine_id": str(medicine_id),
            "hospital_name": hospital.name,
            "medicine_name": f"{medicine.generic_name} {medicine.strength} {medicine.form}",
            "history_days": len(series),
            "model": model
        })

        return forecast, consumption_history

    async def forecast_all_medicines(
        self,
        hospital_id: UUID,
        horizon_days: int = 30,
        model: str = "ensemble"
    ) -> List[Tuple[UUID, ForecastResult, List[Dict]]]:
        """
        Generate forecasts for all medicines at a hospital.

        Args:
            hospital_id: Hospital UUID
            horizon_days: Forecast horizon
            model: Forecasting model

        Returns:
            List of (medicine_id, ForecastResult, consumption_history)
        """
        # Get all medicines with inventory at this hospital
        query = select(InventoryBatch.medicine_id).where(
            InventoryBatch.hospital_id == hospital_id,
            InventoryBatch.deleted_at.is_(None),
            InventoryBatch.is_active == True,
            InventoryBatch.quantity_on_hand > 0
        ).distinct()

        result = await self.db.execute(query)
        medicine_ids = [row[0] for row in result.all()]

        forecasts = []
        for medicine_id in medicine_ids:
            try:
                forecast, history = await self.generate_forecast(
                    hospital_id, medicine_id, horizon_days, model
                )
                forecasts.append((medicine_id, forecast, history))
            except ValidationError:
                # Skip medicines with insufficient history
                continue

        return forecasts

    # =========================================================================
    # Stockout Risk Assessment
    # =========================================================================

    async def assess_stockout_risk(
        self,
        hospital_id: UUID,
        medicine_id: UUID,
        horizon_days: int = 30,
        model: str = "ensemble",
        history_days: int = 90,
    ) -> RiskAssessment:
        """
        Perform complete stockout risk assessment.

        Args:
            hospital_id: Hospital UUID
            medicine_id: Medicine UUID
            horizon_days: Forecast horizon
            model: Forecasting model
            history_days: Historical consumption days to evaluate

        Returns:
            RiskAssessment with complete risk analysis
        """
        # Generate forecast
        forecast, _ = await self.generate_forecast(
            hospital_id, medicine_id, horizon_days, model, history_days=history_days
        )

        # Get current stock and safety stock
        current_stock, safety_stock = await self._get_current_stock(hospital_id, medicine_id)

        # Get lead time
        lead_time = await self._get_lead_time(hospital_id, medicine_id)

        # Get medicine criticality
        criticality = await self._get_medicine_criticality(medicine_id)

        # Get hospital and medicine names
        hospital = await self.db.get(Hospital, hospital_id)
        medicine = await self.db.get(Medicine, medicine_id)

        hospital_name = hospital.name if hospital else "Unknown"
        medicine_name = f"{medicine.generic_name} {medicine.strength} {medicine.form}" if medicine else "Unknown"

        # Assess risk
        assessment = assess_stockout_risk(
            hospital_name=hospital_name,
            medicine_name=medicine_name,
            current_stock=current_stock,
            safety_stock=safety_stock,
            forecast_result=forecast,
            medicine_criticality=criticality,
            lead_time_days=lead_time
        )
        assessment.hospital_id = hospital_id
        assessment.medicine_id = medicine_id
        assessment.hospital_name = hospital_name
        assessment.medicine_name = medicine_name

        return assessment

    async def assess_all_stockout_risks(
        self,
        hospital_id: UUID,
        horizon_days: int = 30,
        model: str = "ensemble",
        risk_threshold: int = 20
    ) -> List[RiskAssessment]:
        """
        Assess stockout risk for all medicines at a hospital.

        Args:
            hospital_id: Hospital UUID
            horizon_days: Forecast horizon
            model: Forecasting model
            risk_threshold: Minimum risk score to include

        Returns:
            List of RiskAssessment sorted by risk score (highest first)
        """
        # Get all medicines with inventory
        query = select(InventoryBatch.medicine_id).where(
            InventoryBatch.hospital_id == hospital_id,
            InventoryBatch.deleted_at.is_(None),
            InventoryBatch.is_active == True,
            InventoryBatch.quantity_on_hand > 0
        ).distinct()

        result = await self.db.execute(query)
        medicine_ids = [row[0] for row in result.all()]

        assessments = []
        for medicine_id in medicine_ids:
            try:
                assessment = await self.assess_stockout_risk(
                    hospital_id, medicine_id, horizon_days, model
                )
                if assessment.risk_score >= risk_threshold:
                    assessments.append(assessment)
            except ValidationError:
                continue

        # Sort by risk score descending
        assessments.sort(key=lambda a: a.risk_score, reverse=True)
        return assessments

    async def get_network_stockout_risks(
        self,
        horizon_days: int = 30,
        model: str = "ensemble",
        risk_threshold: int = 40
    ) -> List[RiskAssessment]:
        """
        Get stockout risks across the entire network.

        Args:
            horizon_days: Forecast horizon
            model: Forecasting model
            risk_threshold: Minimum risk score

        Returns:
            List of RiskAssessment across all hospitals
        """
        # Get all active hospitals
        query = select(Hospital).where(
            Hospital.deleted_at.is_(None),
            Hospital.is_active == True
        )
        result = await self.db.execute(query)
        hospitals = result.scalars().all()

        all_assessments = []
        for hospital in hospitals:
            try:
                assessments = await self.assess_all_stockout_risks(
                    hospital.id, horizon_days, model, risk_threshold
                )
                all_assessments.extend(assessments)
            except Exception:
                continue

        # Sort by risk score descending
        all_assessments.sort(key=lambda a: a.risk_score, reverse=True)
        return all_assessments

    # =========================================================================
    # Model Evaluation & Comparison
    # =========================================================================

    async def evaluate_models(
        self,
        hospital_id: UUID,
        medicine_id: UUID,
        holdout_days: int = 30,
        history_days: int = 120
    ) -> Dict[str, Any]:
        """
        Evaluate all forecasting models on holdout data.

        Args:
            hospital_id: Hospital UUID
            medicine_id: Medicine UUID
            holdout_days: Days to hold out for testing
            history_days: Total days of history to use

        Returns:
            Dictionary with evaluation results for each model
        """
        # Get extended consumption history
        consumption_history = await self._get_consumption_history(
            hospital_id, medicine_id, history_days
        )

        if len(consumption_history) < history_days:
            raise ValidationError("Insufficient history for evaluation")

        # Prepare full series
        full_series = prepare_consumption_series(
            consumption_history,
            fill_missing=True
        )

        if len(full_series) < holdout_days + self.MIN_HISTORY_DAYS:
            raise ValidationError(
                f"Need at least {holdout_days + self.MIN_HISTORY_DAYS} days "
                f"for evaluation with {holdout_days} day holdout"
            )

        # Split into train and test
        train_series = full_series[:-holdout_days]
        test_actual = full_series[-holdout_days:]

        # Evaluate each model
        models = ["sma", "wma", "holt_winters", "ensemble"]
        evaluations = {}

        for model_name in models:
            forecaster = self._create_ensemble_forecaster(model_name)
            forecaster.fit(train_series)
            forecast = forecaster.predict(holdout_days)

            metrics = evaluate_forecast(test_actual, forecast.predictions)
            evaluations[model_name] = metrics.to_dict()
            evaluations[model_name]["predictions"] = forecast.predictions

        # Find best model
        best_model = min(
            evaluations.keys(),
            key=lambda m: evaluations[m].get("mae", float('inf'))
        )

        return {
            "evaluations": evaluations,
            "best_model": best_model,
            "holdout_days": holdout_days,
            "test_actual": test_actual,
            "train_days": len(train_series)
        }

    async def compare_models(
        self,
        hospital_id: UUID,
        medicine_id: UUID,
        horizon_days: int = 30
    ) -> List[ModelComparisonItem]:
        """
        Compare forecasting models for a hospital-medicine combination.

        Args:
            hospital_id: Hospital UUID
            medicine_id: Medicine UUID
            horizon_days: Forecast horizon

        Returns:
            List of model comparison items
        """
        evaluation = await self.evaluate_models(hospital_id, medicine_id)

        items = []
        for model_name, metrics in evaluation["evaluations"].items():
            items.append(ModelComparisonItem(
                model=model_name,
                mae=metrics["mae"],
                rmse=metrics["rmse"],
                mape=metrics["mape"],
                smape=metrics["smape"],
                coverage=metrics.get("coverage", 0),
                predictions=metrics.get("predictions", []),
                is_best=(model_name == evaluation["best_model"])
            ))

        return items

    # =========================================================================
    # Explanation Generation
    # =========================================================================

    async def generate_forecast_explanation(
        self,
        hospital_id: UUID,
        medicine_id: UUID,
        horizon_days: int = 30,
        model: str = "ensemble"
    ) -> str:
        """
        Generate human-readable explanation for a forecast.

        Args:
            hospital_id: Hospital UUID
            medicine_id: Medicine UUID
            horizon_days: Forecast horizon
            model: Forecasting model

        Returns:
            Formatted explanation string
        """
        forecast, _ = await self.generate_forecast(
            hospital_id, medicine_id, horizon_days, model
        )

        current_stock, safety_stock = await self._get_current_stock(hospital_id, medicine_id)
        risk_assessment = await self.assess_stockout_risk(hospital_id, medicine_id, horizon_days, model)
        lead_time = await self._get_lead_time(hospital_id, medicine_id)

        hospital = await self.db.get(Hospital, hospital_id)
        medicine = await self.db.get(Medicine, medicine_id)

        hospital_name = hospital.name if hospital else "Unknown"
        medicine_name = f"{medicine.generic_name} {medicine.strength} {medicine.form}" if medicine else "Unknown"

        return generate_forecast_explanation(
            hospital_name=hospital_name,
            medicine_name=medicine_name,
            forecast=forecast,
            current_stock=current_stock,
            safety_stock=safety_stock,
            risk_assessment=risk_assessment,
            lead_time_days=lead_time
        )