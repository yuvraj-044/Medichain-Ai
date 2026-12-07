"""
Natural language explanation generation for AI recommendations.
"""
from typing import List, Dict, Any, Optional
from datetime import date, timedelta
from dataclasses import dataclass

from app.ai.forecasting.base import ForecastResult
from app.ai.stockout.risk_scorer import RiskAssessment


@dataclass
class ExplanationSection:
    """A section of an explanation."""
    title: str
    content: str
    priority: int = 0  # Lower = higher priority


def generate_forecast_explanation(
    hospital_name: str,
    medicine_name: str,
    forecast: ForecastResult,
    current_stock: int,
    safety_stock: int,
    risk_assessment: Optional[RiskAssessment] = None,
    lead_time_days: int = 7
) -> str:
    """
    Generate human-readable forecast explanation.

    Args:
        hospital_name: Hospital name
        medicine_name: Medicine name
        forecast: ForecastResult from forecasting model
        current_stock: Current available stock
        safety_stock: Safety stock level
        risk_assessment: Optional risk assessment for context
        lead_time_days: Procurement/transfer lead time

    Returns:
        Formatted explanation string
    """
    sections = []

    # Overview
    avg_daily = sum(forecast.predictions) / len(forecast.predictions) if forecast.predictions else 0
    total_predicted = sum(forecast.predictions)

    overview = ExplanationSection(
        title="Forecast Summary",
        content=(
            f"Forecast for {medicine_name} at {hospital_name} over {forecast.horizon_days} days:\n"
            f"  • Average daily consumption predicted: {avg_daily:.1f} units\n"
            f"  • Total predicted demand: {total_predicted:.0f} units\n"
            f"  • Current available stock: {current_stock} units\n"
            f"  • Safety stock level: {safety_stock} units"
        ),
        priority=1
    )
    sections.append(overview)

    # Model information
    model_names = {
        "sma": "Simple Moving Average",
        "wma": "Weighted Moving Average",
        "holt_winters": "Holt-Winters Exponential Smoothing",
        "ensemble": "Ensemble (Weighted Average)",
        "arima": "ARIMA"
    }
    models_used = ", ".join(
        model_names.get(m, m) for m in forecast.model_weights.keys()
    )

    model_info = ExplanationSection(
        title="Models Used",
        content=(
            f"  • Method: {models_used}\n"
            f"  • Model weights: {', '.join(f'{k}: {v:.0%}' for k, v in forecast.model_weights.items())}\n"
            f"  • In-sample MAE: {forecast.mae:.2f} units\n"
            f"  • Forecast confidence: {forecast.confidence:.0%}"
        ),
        priority=2
    )
    sections.append(model_info)

    # Risk assessment if available
    if risk_assessment:
        risk_section = ExplanationSection(
            title="Stockout Risk",
            content=(
                f"  • Risk Level: {risk_assessment.risk_level} ({risk_assessment.risk_score}/100)\n"
                f"  • Days of Supply: {risk_assessment.days_of_supply:.1f} days\n"
                f"  • Stockout Probability: {risk_assessment.stockout_probability:.1%}\n"
                f"  • Estimated Stockout Date: {risk_assessment.stockout_date.isoformat() if risk_assessment.stockout_date else 'Beyond forecast horizon'}\n"
                f"  • Recommended Action: {risk_assessment.recommended_action}"
            ),
            priority=0  # Highest priority
        )
        sections.append(risk_section)

        # Add urgent warning if applicable
        if risk_assessment.days_of_supply < lead_time_days:
            urgent = ExplanationSection(
                title="⚠️ URGENT WARNING",
                content=(
                    f"Days of supply ({risk_assessment.days_of_supply:.1f}) is less than "
                    f"the {lead_time_days}-day replenishment lead time. "
                    f"Immediate action required to prevent stockout."
                ),
                priority=-1  # Highest
            )
            sections.append(urgent)

    # Prediction intervals
    if forecast.lower_bound and forecast.upper_bound:
        pi_section = ExplanationSection(
            title="Prediction Intervals (95%)",
            content=(
                f"  • Day 1: {forecast.predictions[0]:.1f} "
                f"[{forecast.lower_bound[0]:.1f}, {forecast.upper_bound[0]:.1f}]\n"
                f"  • Day 7: {forecast.predictions[6]:.1f} "
                f"[{forecast.lower_bound[6]:.1f}, {forecast.upper_bound[6]:.1f}] "
                f"(if horizon >= 7)\n"
                f"  • Day 30: {forecast.predictions[29]:.1f} "
                f"[{forecast.lower_bound[29]:.1f}, {forecast.upper_bound[29]:.1f}] "
                f"(if horizon >= 30)"
            ),
            priority=3
        )
        sections.append(pi_section)

    # Sort by priority
    sections.sort(key=lambda s: s.priority)

    # Build final explanation
    lines = [s.content for s in sections]
    return "\n\n".join(lines)


def generate_transfer_explanation(
    donor_name: str,
    recipient_name: str,
    medicine_name: str,
    transfer_qty: int,
    donor_stock: int,
    recipient_stock: int,
    recipient_risk_score: int,
    transport_hours: float,
    batches: List[Dict[str, Any]],
    rationale: str
) -> str:
    """
    Generate explanation for a transfer recommendation.

    Args:
        donor_name: Donor hospital name
        recipient_name: Recipient hospital name
        medicine_name: Medicine name
        transfer_qty: Quantity to transfer
        donor_stock: Donor's available stock
        recipient_stock: Recipient's available stock
        recipient_risk_score: Recipient's risk score
        transport_hours: Transport time in hours
        batches: List of batch info (batch_number, quantity, expiry_date)
        rationale: Transfer rationale

    Returns:
        Formatted explanation string
    """
    sections = []

    # Overview
    overview = ExplanationSection(
        title="Transfer Recommendation",
        content=(
            f"Transfer {transfer_qty} units of {medicine_name}\n"
            f"  From: {donor_name} (Stock: {donor_stock}, Surplus after: {donor_stock - transfer_qty})\n"
            f"  To: {recipient_name} (Stock: {recipient_stock}, Risk: {recipient_risk_score}/100)\n"
            f"  Transport: {transport_hours:.1f} hours"
        ),
        priority=1
    )
    sections.append(overview)

    # Batch details
    if batches:
        batch_lines = []
        for batch in batches:
            expiry = batch.get('expiry_date', 'Unknown')
            if isinstance(expiry, date):
                expiry = expiry.isoformat()
            batch_lines.append(
                f"  • {batch.get('batch_number', 'Unknown')}: "
                f"{batch.get('quantity', 0)} units, expires {expiry}"
            )
        batch_section = ExplanationSection(
            title="Batches (FEFO Selection)",
            content="\n".join(batch_lines),
            priority=2
        )
        sections.append(batch_section)

    # Rationale
    rationale_section = ExplanationSection(
        title="Rationale",
        content=rationale,
        priority=0
    )
    sections.append(rationale_section)

    # Sort and build
    sections.sort(key=lambda s: s.priority)
    return "\n\n".join(s.content for s in sections)


def generate_procurement_explanation(
    hospital_name: str,
    medicine_name: str,
    suggested_qty: int,
    current_stock: int,
    projected_demand: float,
    lead_time_days: int,
    safety_stock: int,
    eoq: int,
    supplier_name: Optional[str] = None
) -> str:
    """
    Generate explanation for a procurement recommendation.

    Args:
        hospital_name: Hospital name
        medicine_name: Medicine name
        suggested_qty: Suggested order quantity
        current_stock: Current stock
        projected_demand: Projected demand over horizon
        lead_time_days: Supplier lead time
        safety_stock: Safety stock level
        eoq: Economic Order Quantity
        supplier_name: Supplier name (optional)

    Returns:
        Formatted explanation string
    """
    lines = [
        f"Procurement Recommendation for {medicine_name} at {hospital_name}:",
        f"",
        f"  • Current Stock: {current_stock} units",
        f"  • Projected Demand (90 days): {projected_demand:.0f} units",
        f"  • Lead Time: {lead_time_days} days",
        f"  • Safety Stock: {safety_stock} units",
        f"  • Economic Order Quantity (EOQ): {eoq} units",
        f"  • Suggested Order Quantity: {suggested_qty} units"
    ]

    if supplier_name:
        lines.append(f"  • Preferred Supplier: {supplier_name}")

    deficit = projected_demand + safety_stock - current_stock
    if deficit > 0:
        lines.append(f"")
        lines.append(f"  • Projected Deficit: {deficit:.0f} units")
        lines.append(f"  • Order covers deficit with {max(0, suggested_qty - deficit):.0f} units buffer")

    return "\n".join(lines)


def generate_expiry_explanation(
    hospital_name: str,
    medicine_name: str,
    batches_at_risk: List[Dict[str, Any]],
    total_expiring_value: float,
    fefo_order: List[str],
    risk_score: int
) -> str:
    """
    Generate explanation for expiry risk.

    Args:
        hospital_name: Hospital name
        medicine_name: Medicine name
        batches_at_risk: List of batches with expiry risk
        total_expiring_value: Total monetary value at risk
        fefo_order: FEFO consumption order (batch IDs)
        risk_score: Expiry risk score

    Returns:
        Formatted explanation string
    """
    lines = [
        f"Expiry Risk Analysis for {medicine_name} at {hospital_name}:",
        f"",
        f"  • Expiry Risk Score: {risk_score}/100",
        f"  • Total Expiring Value: ${total_expiring_value:,.2f}",
        f"  • Batches at Risk: {len(batches_at_risk)}",
        f""
    ]

    if batches_at_risk:
        lines.append("  Batches at Risk:")
        for batch in batches_at_risk:
            days = batch.get('days_to_expiry', 0)
            status = batch.get('status', 'UNKNOWN')
            lines.append(
                f"    • {batch.get('batch_number', 'Unknown')}: "
                f"{batch.get('quantity', 0)} units, "
                f"{days} days to expiry ({status})"
            )

    lines.append(f"")
    lines.append(f"  FEFO Consumption Order: {' → '.join(fefo_order[:5])}"
                 f"{'...' if len(fefo_order) > 5 else ''}")

    if risk_score >= 80:
        lines.append(f"")
        lines.append(f"  ⚠️ CRITICAL: High expiry risk. Consider redistribution or accelerated consumption.")

    return "\n".join(lines)


def format_forecast_comparison(
    evaluations: Dict[str, Dict[str, float]],
    best_model: str,
    holdout_period: str
) -> str:
    """
    Format model comparison results.

    Args:
        evaluations: Dict of model_name -> metrics
        best_model: Name of best performing model
        holdout_period: Description of evaluation period

    Returns:
        Formatted comparison string
    """
    lines = [
        f"Forecast Model Comparison ({holdout_period}):",
        f"",
        f"{'Model':<20} {'MAE':>8} {'RMSE':>8} {'MAPE':>8} {'SMAPE':>8} {'Coverage':>8}",
        f"{'-' * 60}"
    ]

    for model, metrics in evaluations.items():
        marker = " ← BEST" if model == best_model else ""
        lines.append(
            f"{model:<20} {metrics.get('mae', 0):>8.2f} "
            f"{metrics.get('rmse', 0):>8.2f} "
            f"{metrics.get('mape', 0):>7.1f}% "
            f"{metrics.get('smape', 0):>7.1f}% "
            f"{metrics.get('coverage', 0):>7.1f}%{marker}"
        )

    lines.append(f"")
    lines.append(f"Best model: {best_model}")

    return "\n".join(lines)