"""
Simple Moving Average (SMA) and Weighted Moving Average (WMA) forecasting models.
"""
from typing import List, Optional
import numpy as np

from app.ai.forecasting.base import BaseForecaster, ForecastResult, evaluate_forecast, calculate_forecast_confidence


class SimpleMovingAverageForecaster(BaseForecaster):
    """
    Simple Moving Average forecaster.

    Uses the average of the last `window` observations as the forecast
    for all future periods (flat forecast).
    """

    def __init__(self, window: int = 7):
        """
        Initialize SMA forecaster.

        Args:
            window: Number of periods to average over (default 7)
        """
        self.window = window
        self._fitted_series: Optional[List[float]] = None
        self._mean: float = 0.0

    @property
    def name(self) -> str:
        return "sma"

    def fit(self, series: List[float], **kwargs) -> None:
        """
        Fit the SMA model by computing the moving average.

        Args:
            series: Historical consumption data
        """
        if not series:
            self._fitted_series = []
            self._mean = 0.0
            return

        self._fitted_series = series.copy()
        effective_window = min(self.window, len(series))
        self._mean = float(np.mean(series[-effective_window:]))

    def predict(self, horizon: int, **kwargs) -> ForecastResult:
        """
        Generate flat forecast using the moving average.

        Args:
            horizon: Number of periods to forecast

        Returns:
            ForecastResult with flat predictions
        """
        if self._mean == 0.0 and (not self._fitted_series or len(self._fitted_series) == 0):
            # No data fitted
            predictions = [0.0] * horizon
            mae = 0.0
        else:
            predictions = [self._mean] * horizon
            # Calculate in-sample MAE
            if self._fitted_series:
                effective_window = min(self.window, len(self._fitted_series))
                in_sample_preds = [self._mean] * len(self._fitted_series[-effective_window:])
                metrics = evaluate_forecast(
                    self._fitted_series[-effective_window:],
                    in_sample_preds
                )
                mae = metrics.mae
            else:
                mae = 0.0

        # Calculate confidence
        mean_demand = float(np.mean(self._fitted_series)) if self._fitted_series else 0.0
        confidence = calculate_forecast_confidence(mae, mean_demand)

        # Simple prediction intervals based on historical std
        if self._fitted_series and len(self._fitted_series) > 1:
            std = float(np.std(self._fitted_series))
            margin = 1.96 * std
        else:
            margin = 0.0

        return ForecastResult(
            predictions=predictions,
            lower_bound=[max(0.0, p - margin) for p in predictions],
            upper_bound=[p + margin for p in predictions],
            model_weights={"sma": 1.0},
            mae=mae,
            horizon_days=horizon,
            model_name="sma",
            confidence=confidence,
            metadata={"window": self.window, "mean": self._mean}
        )


class WeightedMovingAverageForecaster(BaseForecaster):
    """
    Weighted Moving Average forecaster.

    Uses linearly increasing weights favoring more recent observations.
    """

    def __init__(self, window: Optional[int] = None, weights: Optional[List[float]] = None):
        """
        Initialize WMA forecaster.

        Args:
            window: Number of periods to consider (if weights not provided)
            weights: Custom weights for each period (most recent last)
        """
        self.window = window
        self.weights = weights
        self._fitted_series: Optional[List[float]] = None
        self._mean: float = 0.0

    @property
    def name(self) -> str:
        return "wma"

    def _get_effective_weights(self, series_length: int) -> np.ndarray:
        """Get weights adjusted to series length."""
        if self.weights:
            weights = np.array(self.weights, dtype=float)
            if len(weights) > series_length:
                weights = weights[-series_length:]
        else:
            effective_window = min(self.window or 7, series_length)
            # Linear weights: 1, 2, 3, ..., effective_window
            weights = np.arange(1, effective_window + 1, dtype=float)

        return weights

    def fit(self, series: List[float], **kwargs) -> None:
        """
        Fit the WMA model by computing weighted average.

        Args:
            series: Historical consumption data
        """
        if not series:
            self._fitted_series = []
            self._mean = 0.0
            return

        self._fitted_series = series.copy()
        weights = self._get_effective_weights(len(series))
        recent_series = np.array(series[-len(weights):], dtype=float)
        self._mean = float(np.average(recent_series, weights=weights))

    def predict(self, horizon: int, **kwargs) -> ForecastResult:
        """
        Generate flat forecast using the weighted moving average.

        Args:
            horizon: Number of periods to forecast

        Returns:
            ForecastResult with flat predictions
        """
        if self._mean == 0.0 and (not self._fitted_series or len(self._fitted_series) == 0):
            predictions = [0.0] * horizon
            mae = 0.0
        else:
            predictions = [self._mean] * horizon
            # Calculate in-sample MAE
            if self._fitted_series:
                weights = self._get_effective_weights(len(self._fitted_series))
                recent_series = self._fitted_series[-len(weights):]
                in_sample_preds = [self._mean] * len(recent_series)
                metrics = evaluate_forecast(recent_series, in_sample_preds)
                mae = metrics.mae
            else:
                mae = 0.0

        # Calculate confidence
        mean_demand = float(np.mean(self._fitted_series)) if self._fitted_series else 0.0
        confidence = calculate_forecast_confidence(mae, mean_demand)

        # Prediction intervals
        if self._fitted_series and len(self._fitted_series) > 1:
            weights = self._get_effective_weights(len(self._fitted_series))
            recent_series = np.array(self._fitted_series[-len(weights):], dtype=float)
            # Weighted standard deviation
            weighted_mean = np.average(recent_series, weights=weights)
            weighted_var = np.average((recent_series - weighted_mean) ** 2, weights=weights)
            weighted_std = float(np.sqrt(weighted_var))
            margin = 1.96 * weighted_std
        else:
            margin = 0.0

        return ForecastResult(
            predictions=predictions,
            lower_bound=[max(0.0, p - margin) for p in predictions],
            upper_bound=[p + margin for p in predictions],
            model_weights={"wma": 1.0},
            mae=mae,
            horizon_days=horizon,
            model_name="wma",
            confidence=confidence,
            metadata={"window": len(self._get_effective_weights(len(self._fitted_series))) if self._fitted_series else 0, "mean": self._mean}
        )