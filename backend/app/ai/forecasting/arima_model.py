"""
ARIMA/SARIMA forecasting model (optional, for advanced use cases).

This is a simplified implementation. For production, consider using statsmodels.
"""
from typing import List, Optional, Tuple
import numpy as np
import warnings

from app.ai.forecasting.base import BaseForecaster, ForecastResult, evaluate_forecast, calculate_forecast_confidence


class ARIMAForecaster(BaseForecaster):
    """
    ARIMA/SARIMA forecaster.

    Note: This is a simplified implementation. For production use,
    consider using statsmodels.tsa.arima.model.ARIMA or
    statsmodels.tsa.statespace.sarimax.SARIMAX.
    """

    def __init__(
        self,
        order: Tuple[int, int, int] = (1, 1, 1),
        seasonal_order: Tuple[int, int, int, int] = (0, 0, 0, 0),
        trend: str = 'c'
    ):
        """
        Initialize ARIMA forecaster.

        Args:
            order: (p, d, q) - AR order, differencing, MA order
            seasonal_order: (P, D, Q, s) - Seasonal AR, diff, MA, period
            trend: Trend component ('n', 'c', 't', 'ct')
        """
        self.order = order
        self.seasonal_order = seasonal_order
        self.trend = trend

        self._fitted_series: Optional[List[float]] = None
        self._model = None
        self._fitted_values: Optional[List[float]] = None

    @property
    def name(self) -> str:
        return "arima"

    def fit(self, series: List[float], **kwargs) -> None:
        """
        Fit ARIMA model.

        Tries to use statsmodels if available, otherwise uses simple approximation.
        """
        if not series:
            self._fitted_series = []
            return

        self._fitted_series = series.copy()

        try:
            # Try to use statsmodels
            from statsmodels.tsa.arima.model import ARIMA
            from statsmodels.tsa.statespace.sarimax import SARIMAX

            if any(x > 0 for x in self.seasonal_order):
                model = SARIMAX(
                    series,
                    order=self.order,
                    seasonal_order=self.seasonal_order,
                    trend=self.trend if self.trend != 'n' else None,
                    enforce_stationarity=False,
                    enforce_invertibility=False
                )
            else:
                model = ARIMA(
                    series,
                    order=self.order,
                    trend=self.trend if self.trend != 'n' else None,
                    enforce_stationarity=False,
                    enforce_invertibility=False
                )

            self._model = model.fit(disp=False)
            self._fitted_values = self._model.fittedvalues.tolist()

        except ImportError:
            # Fallback: simple AR(1) approximation
            warnings.warn("statsmodels not available, using AR(1) approximation")
            self._fit_simple_ar(series)

    def _fit_simple_ar(self, series: List[float]) -> None:
        """Simple AR(1) fallback."""
        if len(series) < 2:
            self._fitted_values = series.copy()
            return

        # Simple AR(1): y_t = c + phi * y_{t-1} + epsilon
        y = np.array(series[:-1])
        y_next = np.array(series[1:])

        # OLS estimation
        X = np.column_stack([np.ones(len(y)), y])
        coeffs = np.linalg.lstsq(X, y_next, rcond=None)[0]

        c, phi = coeffs[0], coeffs[1]

        # Generate fitted values
        fitted = [series[0]]
        for i in range(1, len(series)):
            fitted.append(c + phi * series[i - 1])

        self._fitted_values = fitted

    def predict(self, horizon: int, **kwargs) -> ForecastResult:
        """
        Generate ARIMA forecast.

        Args:
            horizon: Number of periods to forecast

        Returns:
            ForecastResult with predictions
        """
        if not self._fitted_series or len(self._fitted_series) == 0:
            predictions = [0.0] * horizon
            return ForecastResult(
                predictions=predictions,
                lower_bound=predictions,
                upper_bound=predictions,
                model_weights={"arima": 1.0},
                mae=0.0,
                horizon_days=horizon,
                model_name="arima",
                confidence=0.0
            )

        try:
            if self._model is not None:
                # Use statsmodels
                forecast_result = self._model.forecast(steps=horizon)
                predictions = forecast_result.tolist()

                # Get prediction intervals
                if hasattr(self._model, 'get_forecast'):
                    pred_int = self._model.get_forecast(steps=horizon).conf_int()
                    lower_bound = pred_int[:, 0].tolist()
                    upper_bound = pred_int[:, 1].tolist()
                else:
                    # Approximate intervals
                    residuals = np.array(self._fitted_series) - np.array(self._fitted_values)
                    std = float(np.std(residuals))
                    margin = 1.96 * std
                    lower_bound = [max(0.0, p - margin) for p in predictions]
                    upper_bound = [p + margin for p in predictions]
            else:
                # Simple AR(1) fallback
                predictions = self._predict_simple_ar(horizon)
                residuals = np.array(self._fitted_series) - np.array(self._fitted_values)
                std = float(np.std(residuals))
                margin = 1.96 * std
                lower_bound = [max(0.0, p - margin) for p in predictions]
                upper_bound = [p + margin for p in predictions]

        except Exception:
            # Ultimate fallback
            predictions = [float(np.mean(self._fitted_series))] * horizon
            lower_bound = [0.0] * horizon
            upper_bound = [p * 2 for p in predictions]

        # Calculate MAE
        if self._fitted_values and len(self._fitted_values) == len(self._fitted_series):
            metrics = evaluate_forecast(self._fitted_series, self._fitted_values)
            mae = metrics.mae
        else:
            mae = 0.0

        # Confidence
        mean_demand = float(np.mean(self._fitted_series))
        confidence = calculate_forecast_confidence(mae, mean_demand)

        return ForecastResult(
            predictions=predictions,
            lower_bound=lower_bound,
            upper_bound=upper_bound,
            model_weights={"arima": 1.0},
            mae=mae,
            horizon_days=horizon,
            model_name="arima",
            confidence=confidence,
            metadata={
                "order": self.order,
                "seasonal_order": self.seasonal_order,
                "aic": getattr(self._model, 'aic', None) if self._model else None
            }
        )

    def _predict_simple_ar(self, horizon: int) -> List[float]:
        """Generate forecasts using simple AR(1) model."""
        if len(self._fitted_series) < 2:
            return [self._fitted_series[0]] * horizon if self._fitted_series else [0.0] * horizon

        y = np.array(self._fitted_series[:-1])
        y_next = np.array(self._fitted_series[1:])
        X = np.column_stack([np.ones(len(y)), y])
        coeffs = np.linalg.lstsq(X, y_next, rcond=None)[0]
        c, phi = coeffs[0], coeffs[1]

        predictions = []
        last_value = self._fitted_series[-1]
        for _ in range(horizon):
            next_val = c + phi * last_value
            predictions.append(max(0.0, next_val))
            last_value = next_val

        return predictions


def auto_arima(
    series: List[float],
    max_p: int = 3,
    max_d: int = 2,
    max_q: int = 3,
    seasonal: bool = False,
    max_P: int = 1,
    max_D: int = 1,
    max_Q: int = 1,
    m: int = 7,
    criterion: str = 'aic'
) -> Tuple[Tuple[int, int, int], Tuple[int, int, int, int]]:
    """
    Automatically select best ARIMA parameters using grid search.

    Args:
        series: Time series data
        max_p, max_d, max_q: Max orders for non-seasonal
        seasonal: Whether to include seasonal terms
        max_P, max_D, max_Q: Max seasonal orders
        m: Seasonal period
        criterion: 'aic' or 'bic'

    Returns:
        Best (order, seasonal_order)
    """
    try:
        from statsmodels.tsa.arima.model import ARIMA
        from statsmodels.tsa.statespace.sarimax import SARIMAX
    except ImportError:
        # Return default
        return (1, 1, 1), (0, 0, 0, 0)

    best_score = float('inf')
    best_order = (1, 1, 1)
    best_seasonal = (0, 0, 0, 0)

    for p in range(max_p + 1):
        for d in range(max_d + 1):
            for q in range(max_q + 1):
                if p == 0 and d == 0 and q == 0:
                    continue

                try:
                    if seasonal:
                        for P in range(max_P + 1):
                            for D in range(max_D + 1):
                                for Q in range(max_Q + 1):
                                    seasonal_order = (P, D, Q, m)
                                    model = SARIMAX(
                                        series,
                                        order=(p, d, q),
                                        seasonal_order=seasonal_order,
                                        enforce_stationarity=False,
                                        enforce_invertibility=False
                                    )
                                    result = model.fit(disp=False)
                                    score = result.aic if criterion == 'aic' else result.bic
                    else:
                        model = ARIMA(
                            series,
                            order=(p, d, q),
                            enforce_stationarity=False,
                            enforce_invertibility=False
                        )
                        result = model.fit(disp=False)
                        score = result.aic if criterion == 'aic' else result.bic

                    if score < best_score:
                        best_score = score
                        best_order = (p, d, q)
                        best_seasonal = seasonal_order if seasonal else (0, 0, 0, 0)
                except Exception:
                    continue

    return best_order, best_seasonal