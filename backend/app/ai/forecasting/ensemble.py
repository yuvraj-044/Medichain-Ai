"""
Ensemble forecasting combining multiple models.
"""
from typing import List, Dict, Optional, Any
import numpy as np

from app.ai.forecasting.base import BaseForecaster, ForecastResult, evaluate_forecast, calculate_forecast_confidence
from app.ai.forecasting.moving_average import SimpleMovingAverageForecaster, WeightedMovingAverageForecaster
from app.ai.forecasting.exponential_smoothing import HoltWintersForecaster


class EnsembleForecaster(BaseForecaster):
    """
    Weighted ensemble of multiple forecasting models.

    Combines predictions from SMA, WMA, and Holt-Winters using configurable weights.
    """

    def __init__(
        self,
        models: Optional[List[str]] = None,
        weights: Optional[Dict[str, float]] = None,
        sma_window: int = 7,
        wma_window: Optional[int] = None,
        wma_weights: Optional[List[float]] = None,
        hw_alpha: float = 0.3,
        hw_beta: float = 0.1,
        hw_gamma: float = 0.1,
        hw_seasonal_period: int = 7
    ):
        """
        Initialize ensemble forecaster.

        Args:
            models: List of model names to include (default: all three)
            weights: Dictionary of model weights (default: equal weights)
            sma_window: Window for SMA
            wma_window: Window for WMA
            wma_weights: Custom weights for WMA
            hw_alpha: Holt-Winters alpha
            hw_beta: Holt-Winters beta
            hw_gamma: Holt-Winters gamma
            hw_seasonal_period: Holt-Winters seasonal period
        """
        self.model_names = models or ["sma", "wma", "holt_winters"]
        self.weights = weights or {m: 1.0 / len(self.model_names) for m in self.model_names}

        # Normalize weights
        total_weight = sum(self.weights.values())
        self.weights = {k: v / total_weight for k, v in self.weights.items()}

        # Initialize sub-models
        self._models = {}
        if "sma" in self.model_names:
            self._models["sma"] = SimpleMovingAverageForecaster(window=sma_window)
        if "wma" in self.model_names:
            self._models["wma"] = WeightedMovingAverageForecaster(
                window=wma_window,
                weights=wma_weights
            )
        if "holt_winters" in self.model_names:
            self._models["holt_winters"] = HoltWintersForecaster(
                alpha=hw_alpha,
                beta=hw_beta,
                gamma=hw_gamma,
                seasonal_period=hw_seasonal_period
            )

        self._fitted_series: Optional[List[float]] = None
        self._individual_results: Dict[str, ForecastResult] = {}

    @property
    def name(self) -> str:
        return "ensemble"

    def fit(self, series: List[float], **kwargs) -> None:
        """
        Fit all sub-models.

        Args:
            series: Historical consumption data
        """
        self._fitted_series = series.copy() if series else []

        for name, model in self._models.items():
            model.fit(series)

    def predict(self, horizon: int, **kwargs) -> ForecastResult:
        """
        Generate ensemble forecast.

        Args:
            horizon: Number of periods to forecast

        Returns:
            ForecastResult with ensemble predictions
        """
        if not self._fitted_series or len(self._fitted_series) == 0:
            predictions = [0.0] * horizon
            return ForecastResult(
                predictions=predictions,
                lower_bound=predictions,
                upper_bound=predictions,
                model_weights=self.weights,
                mae=0.0,
                horizon_days=horizon,
                model_name="ensemble",
                confidence=0.0
            )

        # Get predictions from each model
        predictions_by_model = {}
        individual_results = {}

        for name, model in self._models.items():
            result = model.predict(horizon)
            predictions_by_model[name] = result.predictions
            individual_results[name] = result

        self._individual_results = individual_results

        # Compute weighted ensemble
        ensemble_predictions = []
        for h in range(horizon):
            weighted_pred = sum(
                predictions_by_model[name][h] * self.weights.get(name, 0)
                for name in self.model_names
            )
            ensemble_predictions.append(weighted_pred)

        # Calculate ensemble MAE using in-sample predictions
        in_sample_ensemble = []
        min_len = len(self._fitted_series)

        for i in range(min_len):
            weighted = sum(
                individual_results[name].predictions[i] * self.weights.get(name, 0)
                for name in self.model_names
                if i < len(individual_results[name].predictions)
            )
            in_sample_ensemble.append(weighted)

        # If individual models have shorter in-sample, use available
        if len(in_sample_ensemble) < min_len:
            in_sample_ensemble = in_sample_ensemble[:min_len]

        metrics = evaluate_forecast(
            self._fitted_series[:len(in_sample_ensemble)],
            in_sample_ensemble
        )
        mae = metrics.mae

        # Calculate confidence
        mean_demand = float(np.mean(self._fitted_series))
        confidence = calculate_forecast_confidence(mae, mean_demand)

        # Calculate prediction intervals
        # Combine intervals using weighted variance
        lower_bound = []
        upper_bound = []

        for h in range(horizon):
            # Weighted mean
            mean = ensemble_predictions[h]

            # Weighted variance of predictions
            var = sum(
                self.weights[name] * (predictions_by_model[name][h] - mean) ** 2
                for name in self.model_names
            )

            # Add model uncertainty (average MAE)
            model_uncertainty = sum(
                self.weights[name] * individual_results[name].mae
                for name in self.model_names
            )

            total_std = np.sqrt(var + model_uncertainty ** 2)
            margin = 1.96 * total_std

            lower_bound.append(max(0.0, mean - margin))
            upper_bound.append(mean + margin)

        return ForecastResult(
            predictions=ensemble_predictions,
            lower_bound=lower_bound,
            upper_bound=upper_bound,
            model_weights=self.weights,
            mae=mae,
            horizon_days=horizon,
            model_name="ensemble",
            confidence=confidence,
            metadata={
                "individual_models": {
                    name: {
                        "predictions": result.predictions,
                        "mae": result.mae,
                        "confidence": result.confidence
                    }
                    for name, result in individual_results.items()
                }
            }
        )

    def evaluate_individual_models(
        self,
        actual: List[float],
        horizon: int
    ) -> Dict[str, Any]:
        """
        Evaluate each model individually on holdout data.

        Args:
            actual: Actual values for the forecast horizon
            horizon: Forecast horizon

        Returns:
            Dictionary with metrics for each model
        """
        results = {}

        for name, model in self._models.items():
            result = model.predict(horizon)
            metrics = evaluate_forecast(actual[:horizon], result.predictions[:horizon])
            results[name] = {
                "mae": metrics.mae,
                "rmse": metrics.rmse,
                "mape": metrics.mape,
                "smape": metrics.smape,
                "coverage": metrics.coverage,
                "predictions": result.predictions
            }

        return results

    def select_best_model(
        self,
        actual: List[float],
        horizon: int,
        metric: str = "mae"
    ) -> str:
        """
        Select the best performing model based on holdout evaluation.

        Args:
            actual: Actual values
            horizon: Forecast horizon
            metric: Metric to optimize ('mae', 'rmse', 'mape', 'smape')

        Returns:
            Name of best model
        """
        evaluations = self.evaluate_individual_models(actual, horizon)

        best_model = min(
            evaluations.keys(),
            key=lambda m: evaluations[m].get(metric, float('inf'))
        )

        return best_model


class AdaptiveEnsembleForecaster(EnsembleForecaster):
    """
    Adaptive ensemble that adjusts weights based on recent performance.
    """

    def __init__(
        self,
        *args,
        adaptation_window: int = 30,
        min_weight: float = 0.1,
        **kwargs
    ):
        """
        Initialize adaptive ensemble.

        Args:
            adaptation_window: Number of periods to evaluate for weight adjustment
            min_weight: Minimum weight for any model
            *args, **kwargs: Passed to parent EnsembleForecaster
        """
        super().__init__(*args, **kwargs)
        self.adaptation_window = adaptation_window
        self.min_weight = min_weight
        self._performance_history: Dict[str, List[float]] = {name: [] for name in self.model_names}

    def update_performance(self, actual: List[float], predicted_by_model: Dict[str, List[float]]) -> None:
        """
        Update performance history for adaptive weighting.

        Args:
            actual: Actual observed values
            predicted_by_model: Predictions from each model
        """
        for name in self.model_names:
            if name in predicted_by_model:
                preds = predicted_by_model[name]
                min_len = min(len(actual), len(preds))
                if min_len > 0:
                    errors = np.abs(np.array(actual[:min_len]) - np.array(preds[:min_len]))
                    self._performance_history[name].extend(errors.tolist())

                    # Keep only recent window
                    if len(self._performance_history[name]) > self.adaptation_window:
                        self._performance_history[name] = self._performance_history[name][-self.adaptation_window:]

    def _compute_adaptive_weights(self) -> Dict[str, float]:
        """Compute weights based on recent performance."""
        inv_errors = {}
        for name in self.model_names:
            if self._performance_history[name]:
                avg_error = np.mean(self._performance_history[name])
                inv_errors[name] = 1.0 / (avg_error + 1e-8)
            else:
                inv_errors[name] = 1.0

        # Normalize inverse errors to weights
        total = sum(inv_errors.values())
        weights = {name: val / total for name, val in inv_errors.items()}

        # Apply minimum weight constraint
        for name in weights:
            weights[name] = max(weights[name], self.min_weight)

        # Renormalize
        total = sum(weights.values())
        weights = {name: val / total for name, val in weights.items()}

        return weights

    def fit(self, series: List[float], **kwargs) -> None:
        """Fit and compute adaptive weights."""
        super().fit(series)
        if self._performance_history:
            self.weights = self._compute_adaptive_weights()