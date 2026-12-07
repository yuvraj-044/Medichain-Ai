"""
Base forecasting interface and data classes.
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Optional, Any
import numpy as np


@dataclass
class ForecastResult:
    """Result of a forecast computation."""
    predictions: List[float]           # Point forecasts for each horizon day
    lower_bound: List[float]           # Lower bound of prediction interval
    upper_bound: List[float]           # Upper bound of prediction interval
    model_weights: Dict[str, float]    # Weights used in ensemble (if applicable)
    mae: float                         # In-sample Mean Absolute Error
    horizon_days: int                  # Forecast horizon
    generated_at: datetime = field(default_factory=datetime.utcnow)
    model_name: str = "unknown"
    confidence: float = 0.0            # Confidence score 0-1
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ForecastMetrics:
    """Model evaluation metrics."""
    mae: float
    rmse: float
    mape: float
    smape: float
    coverage: float = 0.0              # Prediction interval coverage

    def to_dict(self) -> Dict[str, float]:
        return {
            "mae": self.mae,
            "rmse": self.rmse,
            "mape": self.mape,
            "smape": self.smape,
            "coverage": self.coverage
        }


class BaseForecaster(ABC):
    """Abstract base class for all forecasting models."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Unique identifier for the forecaster."""
        pass

    @abstractmethod
    def fit(self, series: List[float], **kwargs) -> None:
        """Fit the model to historical data."""
        pass

    @abstractmethod
    def predict(self, horizon: int, **kwargs) -> ForecastResult:
        """Generate forecasts for the given horizon."""
        pass

    def evaluate(
        self,
        actual: List[float],
        predicted: List[float],
        lower_bound: Optional[List[float]] = None,
        upper_bound: Optional[List[float]] = None
    ) -> ForecastMetrics:
        """Evaluate forecast accuracy."""
        return evaluate_forecast(actual, predicted, lower_bound, upper_bound)


def evaluate_forecast(
    actual: List[float],
    predicted: List[float],
    lower_bound: Optional[List[float]] = None,
    upper_bound: Optional[List[float]] = None
) -> ForecastMetrics:
    """
    Calculate forecast accuracy metrics.

    Args:
        actual: Actual observed values
        predicted: Predicted values
        lower_bound: Optional lower prediction interval bounds
        upper_bound: Optional upper prediction interval bounds

    Returns:
        ForecastMetrics with MAE, RMSE, MAPE, SMAPE, and coverage
    """
    if not actual or not predicted:
        return ForecastMetrics(mae=0.0, rmse=0.0, mape=0.0, smape=0.0)

    # Ensure same length
    min_len = min(len(actual), len(predicted))
    actual_arr = np.array(actual[:min_len], dtype=float)
    pred_arr = np.array(predicted[:min_len], dtype=float)

    # MAE
    mae = float(np.mean(np.abs(actual_arr - pred_arr)))

    # RMSE
    rmse = float(np.sqrt(np.mean((actual_arr - pred_arr) ** 2)))

    # MAPE - avoid division by zero
    mask = actual_arr != 0
    if np.any(mask):
        mape = float(np.mean(np.abs((actual_arr[mask] - pred_arr[mask]) / actual_arr[mask])) * 100)
    else:
        mape = float('inf')

    # SMAPE
    denominator = np.abs(actual_arr) + np.abs(pred_arr)
    mask_smape = denominator != 0
    if np.any(mask_smape):
        smape = float(np.mean(2 * np.abs(actual_arr[mask_smape] - pred_arr[mask_smape]) / denominator[mask_smape]) * 100)
    else:
        smape = 0.0

    # Prediction interval coverage
    coverage = 0.0
    if lower_bound is not None and upper_bound is not None:
        lb = np.array(lower_bound[:min_len])
        ub = np.array(upper_bound[:min_len])
        in_interval = (actual_arr >= lb) & (actual_arr <= ub)
        coverage = float(np.mean(in_interval) * 100)

    return ForecastMetrics(
        mae=mae,
        rmse=rmse,
        mape=mape,
        smape=smape,
        coverage=coverage
    )


def calculate_forecast_confidence(mae: float, mean_demand: float) -> float:
    """
    Calculate confidence score based on MAE relative to mean demand.

    Args:
        mae: Mean Absolute Error
        mean_demand: Mean of historical demand

    Returns:
        Confidence score 0-1 (higher is better)
    """
    if mean_demand <= 0:
        return 0.0

    # Normalize MAE by mean demand
    normalized_mae = mae / mean_demand

    # Convert to confidence: lower normalized MAE = higher confidence
    # Using exponential decay: confidence = exp(-k * normalized_mae)
    # k=2 gives ~67% confidence at MAE=20% of mean, ~13% at MAE=100% of mean
    confidence = float(np.exp(-2.0 * normalized_mae))

    return max(0.0, min(1.0, confidence))


def prepare_consumption_series(
    consumption_records: List[Dict[str, Any]],
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    fill_missing: bool = True
) -> List[float]:
    """
    Prepare daily consumption time series from database records.

    Args:
        consumption_records: List of dicts with 'consumption_date' and 'quantity'
        start_date: Start date for series (defaults to earliest record)
        end_date: End date for series (defaults to latest record)
        fill_missing: If True, fill missing dates with 0; if False, raise error on gaps

    Returns:
        List of daily consumption values

    Raises:
        ValueError: If fill_missing=False and there are gaps in data
    """
    if not consumption_records:
        return []

    # Parse dates and aggregate by date
    daily_totals = {}
    for record in consumption_records:
        date_val = record.get('consumption_date')
        if isinstance(date_val, str):
            date_val = datetime.fromisoformat(date_val).date()
        elif isinstance(date_val, datetime):
            date_val = date_val.date()

        qty = record.get('quantity', 0)
        daily_totals[date_val] = daily_totals.get(date_val, 0) + qty

    if not daily_totals:
        return []

    # Determine date range
    dates = sorted(daily_totals.keys())
    if start_date is None:
        start_date = dates[0]
    if isinstance(start_date, datetime):
        start_date = start_date.date()

    if end_date is None:
        end_date = dates[-1]
    if isinstance(end_date, datetime):
        end_date = end_date.date()

    # Build continuous series
    series = []
    current = start_date
    while current <= end_date:
        if current in daily_totals:
            series.append(float(daily_totals[current]))
        else:
            if fill_missing:
                series.append(0.0)
            else:
                raise ValueError(f"Missing consumption data for {current}")
        current = datetime.fromordinal(current.toordinal() + 1).date()

    return series