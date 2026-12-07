"""
Stockout risk scoring and classification.
"""
from typing import Optional, Dict, Any
from datetime import date, timedelta
from dataclasses import dataclass
import math

from app.ai.forecasting.base import ForecastResult
from app.ai.stockout.calculator import calculate_days_of_supply, calculate_stockout_probability, forecast_distribution_from_result


@dataclass
class RiskAssessment:
    """Complete stockout risk assessment."""
    days_of_supply: float
    stockout_date: Optional[date]
    stockout_probability: float
    risk_score: int  # 0-100
    risk_level: str  # MINIMAL, LOW, MEDIUM, HIGH, CRITICAL
    confidence: float
    recommended_action: str
    explanation: str
    forecast_horizon: int
    current_stock: int
    safety_stock: int
    average_daily_demand: float


# Risk level thresholds
RISK_THRESHOLDS = {
    "critical": 80,
    "high": 60,
    "medium": 40,
    "low": 20,
    "minimal": 0
}

RISK_LEVELS = ["MINIMAL", "LOW", "MEDIUM", "HIGH", "CRITICAL"]


# Recommended actions per risk level
RECOMMENDED_ACTIONS = {
    "CRITICAL": "IMMEDIATE_TRANSFER",
    "HIGH": "URGENT_TRANSFER",
    "MEDIUM": "PLAN_TRANSFER",
    "LOW": "MONITOR",
    "MINIMAL": "NO_ACTION"
}


# Criticality weights for medicine importance
MEDICINE_CRITICALITY_WEIGHTS = {
    "CRITICAL": 1.5,
    "HIGH": 1.2,
    "MEDIUM": 1.0,
    "LOW": 0.8
}


def calculate_stockout_risk_score(
    days_of_supply: float,
    stockout_probability: float,
    medicine_criticality: str = "MEDIUM",
    forecast_confidence: float = 0.5,
    lead_time_days: int = 7
) -> int:
    """
    Calculate composite stockout risk score (0-100).

    Args:
        days_of_supply: Days until stockout
        stockout_probability: Probability of stockout (0-1)
        medicine_criticality: CRITICAL, HIGH, MEDIUM, LOW
        forecast_confidence: Model confidence (0-1)
        lead_time_days: Procurement/transfer lead time

    Returns:
        Risk score 0-100
    """
    # 1. Days of supply component (0 days = 100, 30+ days = 0)
    # Scale: 0 days -> 100, 30 days -> 0
    dos_score = max(0, 100 - (days_of_supply / 30 * 100))

    # 2. Probability component
    prob_score = stockout_probability * 100

    # 3. Lead time urgency (if DOS < lead time, higher risk)
    lead_time_factor = 1.0
    if days_of_supply < lead_time_days:
        lead_time_factor = 1.0 + (lead_time_days - days_of_supply) / lead_time_days * 0.3

    # 4. Criticality multiplier
    criticality_mult = MEDICINE_CRITICALITY_WEIGHTS.get(medicine_criticality, 1.0)

    # 5. Confidence adjustment (lower confidence -> higher risk)
    confidence_adj = (1 - forecast_confidence) * 20

    # Combine scores
    # Weighted: DOS 40%, Probability 40%, adjusted by criticality and lead time
    combined = (dos_score * 0.4 + prob_score * 0.4) * criticality_mult * lead_time_factor
    raw_score = combined + confidence_adj

    return min(100, max(0, int(raw_score)))


def get_risk_level(score: int) -> str:
    """Convert risk score to risk level."""
    if score >= RISK_THRESHOLDS["critical"]:
        return "CRITICAL"
    elif score >= RISK_THRESHOLDS["high"]:
        return "HIGH"
    elif score >= RISK_THRESHOLDS["medium"]:
        return "MEDIUM"
    elif score >= RISK_THRESHOLDS["low"]:
        return "LOW"
    else:
        return "MINIMAL"


def get_recommended_action(risk_level: str) -> str:
    """Get recommended action for risk level."""
    return RECOMMENDED_ACTIONS.get(risk_level, "MONITOR")


def generate_risk_explanation(
    hospital_name: str,
    medicine_name: str,
    assessment: RiskAssessment,
    lead_time_days: int,
    safety_stock: int
) -> str:
    """
    Generate human-readable explanation of risk assessment.

    Args:
        hospital_name: Name of the hospital
        medicine_name: Name of the medicine
        assessment: RiskAssessment object
        lead_time_days: Procurement/transfer lead time
        safety_stock: Safety stock level

    Returns:
        Explanation string
    """
    lines = [
        f"Stockout Risk Assessment for {medicine_name} at {hospital_name}:",
        f"",
        f"Current Status:",
        f"  - Available Stock: {assessment.current_stock} units",
        f"  - Safety Stock: {safety_stock} units",
        f"  - Average Daily Demand: {assessment.average_daily_demand:.1f} units/day",
        f"",
        f"Forecast ({assessment.forecast_horizon} days):",
        f"  - Predicted Days of Supply: {assessment.days_of_supply:.1f} days",
        f"  - Estimated Stockout Date: {assessment.stockout_date.isoformat() if assessment.stockout_date else 'Beyond forecast horizon'}",
        f"  - Stockout Probability: {assessment.stockout_probability:.1%}",
        f"",
        f"Risk Assessment:",
        f"  - Risk Score: {assessment.risk_score}/100",
        f"  - Risk Level: {assessment.risk_level}",
        f"  - Forecast Confidence: {assessment.confidence:.0%}",
        f"",
        f"Recommended Action: {assessment.recommended_action}",
        f"",
        f"Explanation:",
        f"  {assessment.explanation}"
    ]

    if assessment.days_of_supply < lead_time_days:
        lines.append(f"")
        lines.append(f"⚠️ URGENT: Days of supply ({assessment.days_of_supply:.1f}) is less than lead time ({lead_time_days} days).")
        lines.append(f"   Immediate action required to prevent stockout.")

    return "\n".join(lines)


def assess_stockout_risk(
    hospital_name: str,
    medicine_name: str,
    current_stock: int,
    safety_stock: int,
    forecast_result: ForecastResult,
    medicine_criticality: str = "MEDIUM",
    lead_time_days: int = 7
) -> RiskAssessment:
    """
    Perform complete stockout risk assessment.

    Args:
        hospital_name: Hospital name
        medicine_name: Medicine name
        current_stock: Current available stock
        safety_stock: Safety stock level
        forecast_result: ForecastResult from forecasting model
        medicine_criticality: Medicine criticality level
        lead_time_days: Procurement/transfer lead time

    Returns:
        RiskAssessment with complete risk analysis
    """
    # Calculate days of supply
    days_of_supply = calculate_days_of_supply(
        current_stock,
        forecast_result.predictions,
        safety_stock
    )

    # Calculate stockout date
    stockout_date = None
    if days_of_supply < float('inf') and days_of_supply < len(forecast_result.predictions):
        stockout_date = date.today() + timedelta(days=int(math.ceil(days_of_supply)))

    # Convert forecast to distribution
    forecast_dist = forecast_distribution_from_result(forecast_result)

    # Calculate stockout probability
    stockout_probability = calculate_stockout_probability(
        current_stock,
        forecast_dist,
        safety_stock
    )

    # Calculate risk score
    risk_score = calculate_stockout_risk_score(
        days_of_supply=days_of_supply,
        stockout_probability=stockout_probability,
        medicine_criticality=medicine_criticality,
        forecast_confidence=forecast_result.confidence,
        lead_time_days=lead_time_days
    )

    risk_level = get_risk_level(risk_score)
    recommended_action = get_recommended_action(risk_level)

    # Average daily demand from forecast
    avg_daily = sum(forecast_result.predictions) / len(forecast_result.predictions) if forecast_result.predictions else 0.0

    # Generate explanation
    explanation = _generate_detailed_explanation(
        days_of_supply=days_of_supply,
        stockout_probability=stockout_probability,
        risk_score=risk_score,
        risk_level=risk_level,
        avg_daily=avg_daily,
        current_stock=current_stock,
        safety_stock=safety_stock,
        lead_time_days=lead_time_days,
        medicine_criticality=medicine_criticality,
        forecast_confidence=forecast_result.confidence
    )

    return RiskAssessment(
        days_of_supply=days_of_supply,
        stockout_date=stockout_date,
        stockout_probability=stockout_probability,
        risk_score=risk_score,
        risk_level=risk_level,
        confidence=forecast_result.confidence,
        recommended_action=recommended_action,
        explanation=explanation,
        forecast_horizon=forecast_result.horizon_days,
        current_stock=current_stock,
        safety_stock=safety_stock,
        average_daily_demand=avg_daily
    )


def _generate_detailed_explanation(
    days_of_supply: float,
    stockout_probability: float,
    risk_score: int,
    risk_level: str,
    avg_daily: float,
    current_stock: int,
    safety_stock: int,
    lead_time_days: int,
    medicine_criticality: str,
    forecast_confidence: float
) -> str:
    """Generate detailed explanation text."""
    parts = []

    # Supply situation
    if days_of_supply <= 0:
        parts.append("Stock is already at or below safety stock level.")
    elif days_of_supply < lead_time_days:
        parts.append(
            f"Only {days_of_supply:.1f} days of supply remaining, which is less than "
            f"the {lead_time_days}-day lead time for replenishment."
        )
    elif days_of_supply < 14:
        parts.append(
            f"Stock will last approximately {days_of_supply:.1f} days at current consumption rate."
        )
    else:
        parts.append(
            f"Stock is adequate for {days_of_supply:.1f} days at current consumption rate."
        )

    # Probability
    if stockout_probability > 0.5:
        parts.append(
            f"High probability ({stockout_probability:.1%}) of stockout within the forecast period."
        )
    elif stockout_probability > 0.2:
        parts.append(
            f"Moderate probability ({stockout_probability:.1%}) of stockout."
        )
    else:
        parts.append(
            f"Low probability ({stockout_probability:.1%}) of stockout."
        )

    # Risk factors
    factors = []
    if medicine_criticality in ["CRITICAL", "HIGH"]:
        factors.append(f"medicine is {medicine_criticality.lower()} priority")
    if forecast_confidence < 0.7:
        factors.append("forecast confidence is limited")
    if current_stock <= safety_stock:
        factors.append("stock at or below safety level")

    if factors:
        parts.append("Risk factors: " + ", ".join(factors) + ".")

    return " ".join(parts)