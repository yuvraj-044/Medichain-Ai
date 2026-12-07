"""
Forecasting module exports.
"""
from app.ai.forecasting.base import (
    BaseForecaster,
    ForecastResult,
    ForecastMetrics,
    evaluate_forecast,
    calculate_forecast_confidence,
    prepare_consumption_series
)
from app.ai.forecasting.moving_average import (
    SimpleMovingAverageForecaster,
    WeightedMovingAverageForecaster
)
from app.ai.forecasting.exponential_smoothing import HoltWintersForecaster
from app.ai.forecasting.ensemble import EnsembleForecaster, AdaptiveEnsembleForecaster
from app.ai.forecasting.arima_model import ARIMAForecaster, auto_arima

__all__ = [
    "BaseForecaster",
    "ForecastResult",
    "ForecastMetrics",
    "evaluate_forecast",
    "calculate_forecast_confidence",
    "prepare_consumption_series",
    "SimpleMovingAverageForecaster",
    "WeightedMovingAverageForecaster",
    "HoltWintersForecaster",
    "EnsembleForecaster",
    "AdaptiveEnsembleForecaster",
    "ARIMAForecaster",
    "auto_arima",
]