"""
Explanation generation module exports.
"""
from app.ai.explanation.generator import (
    generate_forecast_explanation,
    generate_transfer_explanation,
    generate_procurement_explanation,
    generate_expiry_explanation,
    format_forecast_comparison,
    ExplanationSection
)

__all__ = [
    "generate_forecast_explanation",
    "generate_transfer_explanation",
    "generate_procurement_explanation",
    "generate_expiry_explanation",
    "format_forecast_comparison",
    "ExplanationSection",
]