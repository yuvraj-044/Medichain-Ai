"""
Unit tests for forecasting algorithms with known input/output values.

Tests cover:
- Simple Moving Average (SMA)
- Weighted Moving Average (WMA)
- Holt-Winters Exponential Smoothing
- Ensemble Forecaster
- ARIMA Forecaster
- Stockout Calculator
- Risk Scorer
- Explanation Generator
"""
import pytest
import numpy as np
from datetime import date, datetime, timedelta
from uuid import uuid4

from app.ai.forecasting.moving_average import (
    SimpleMovingAverageForecaster,
    WeightedMovingAverageForecaster,
)
from app.ai.forecasting.exponential_smoothing import HoltWintersForecaster
from app.ai.forecasting.ensemble import EnsembleForecaster, AdaptiveEnsembleForecaster
from app.ai.forecasting.arima_model import ARIMAForecaster
from app.ai.forecasting.base import (
    evaluate_forecast,
    calculate_forecast_confidence,
    prepare_consumption_series,
)
from app.ai.stockout.calculator import (
    calculate_days_of_supply,
    calculate_stockout_probability,
    calculate_stockout_probability_monte_carlo,
    forecast_distribution_from_result,
)
from app.ai.stockout.risk_scorer import (
    calculate_stockout_risk_score,
    get_risk_level,
    get_recommended_action,
    assess_stockout_risk,
    RiskAssessment,
    generate_risk_explanation,
)
from app.ai.explanation.generator import (
    generate_forecast_explanation,
    generate_transfer_explanation,
    generate_procurement_explanation,
    generate_expiry_explanation,
    format_forecast_comparison,
)
from app.ai.forecasting.base import ForecastResult


# =========================================================================
# Test Data - Known values for deterministic testing
# =========================================================================

# Simple test series with known properties
SIMPLE_SERIES = [10.0, 12.0, 11.0, 13.0, 12.0, 14.0, 13.0, 15.0, 14.0, 16.0]
# Mean = 13.0, Linear trend = +0.2 per period

# Weekly seasonal series (7-day period)
SEASONAL_SERIES = [
    10, 12, 11, 13, 12, 14, 13,  # Week 1
    11, 13, 12, 14, 13, 15, 14,  # Week 2
    12, 14, 13, 15, 14, 16, 15,  # Week 3
    13, 15, 14, 16, 15, 17, 16,  # Week 4
]
# Mean increases by 1 per week, daily pattern repeats

# Constant series
CONSTANT_SERIES = [10.0] * 20

# Linear trend series
LINEAR_SERIES = [float(i) for i in range(1, 21)]  # 1, 2, 3, ..., 20


# =========================================================================
# Simple Moving Average Tests
# =========================================================================

class TestSimpleMovingAverageForecaster:
    """Tests for SimpleMovingAverageForecaster."""

    def test_sma_basic_forecast(self):
        """Test SMA forecast with known series."""
        forecaster = SimpleMovingAverageForecaster(window=3)
        forecaster.fit(SIMPLE_SERIES)
        result = forecaster.predict(horizon=5)

        # Last 3 values: 14, 15, 16 -> mean = 15.0
        # All predictions should be 15.0
        assert len(result.predictions) == 5
        for pred in result.predictions:
            assert abs(pred - 15.0) < 0.01

    def test_sma_window_1(self):
        """Test SMA with window=1 (naive forecast)."""
        forecaster = SimpleMovingAverageForecaster(window=1)
        forecaster.fit(SIMPLE_SERIES)
        result = forecaster.predict(horizon=3)

        # Should predict last value = 16.0
        for pred in result.predictions:
            assert abs(pred - 16.0) < 0.01

    def test_sma_window_equals_series(self):
        """Test SMA with window equal to series length."""
        forecaster = SimpleMovingAverageForecaster(window=len(SIMPLE_SERIES))
        forecaster.fit(SIMPLE_SERIES)
        result = forecaster.predict(horizon=2)

        expected_mean = np.mean(SIMPLE_SERIES)
        for pred in result.predictions:
            assert abs(pred - expected_mean) < 0.01

    def test_sma_empty_series(self):
        """Test SMA with empty series."""
        forecaster = SimpleMovingAverageForecaster(window=3)
        forecaster.fit([])
        result = forecaster.predict(horizon=3)

        assert result.predictions == [0.0, 0.0, 0.0]
        assert result.mae == 0.0

    def test_sma_short_series(self):
        """Test SMA with series shorter than window."""
        forecaster = SimpleMovingAverageForecaster(window=10)
        forecaster.fit([5.0, 6.0, 7.0])  # Only 3 points
        result = forecaster.predict(horizon=2)

        expected_mean = np.mean([5.0, 6.0, 7.0])
        for pred in result.predictions:
            assert abs(pred - expected_mean) < 0.01

    def test_sma_constant_series(self):
        """Test SMA on constant series."""
        forecaster = SimpleMovingAverageForecaster(window=5)
        forecaster.fit(CONSTANT_SERIES)
        result = forecaster.predict(horizon=5)

        for pred in result.predictions:
            assert abs(pred - 10.0) < 0.01
        assert result.mae == 0.0  # Perfect fit on constant

    def test_sma_evaluation_metrics(self):
        """Test SMA evaluation metrics on known data."""
        forecaster = SimpleMovingAverageForecaster(window=3)
        forecaster.fit(SIMPLE_SERIES)
        result = forecaster.predict(horizon=1)

        # In-sample predictions: for i >= 3, prediction = mean of previous 3
        # Actual in-sample MAE calculation
        assert result.mae >= 0
        assert result.confidence >= 0
        assert result.confidence <= 1.0


# =========================================================================
# Weighted Moving Average Tests
# =========================================================================

class TestWeightedMovingAverageForecaster:
    """Tests for WeightedMovingAverageForecaster."""

    def test_wma_linear_weights(self):
        """Test WMA with linear weights (default)."""
        forecaster = WeightedMovingAverageForecaster(window=4)
        forecaster.fit(SIMPLE_SERIES)
        result = forecaster.predict(horizon=3)

        # Last 4 values: 13, 15, 14, 16
        # Linear weights: [1, 2, 3, 4], sum = 10
        # Weighted avg = (13*1 + 15*2 + 14*3 + 16*4) / 10
        # = (13 + 30 + 42 + 64) / 10 = 149/10 = 14.9
        expected = (13*1 + 15*2 + 14*3 + 16*4) / 10
        for pred in result.predictions:
            assert abs(pred - expected) < 0.01

    def test_wma_custom_weights(self):
        """Test WMA with custom weights."""
        forecaster = WeightedMovingAverageForecaster(weights=[0.1, 0.2, 0.3, 0.4])
        forecaster.fit(SIMPLE_SERIES)
        result = forecaster.predict(horizon=3)

        # Last 4 values: 13, 15, 14, 16
        # Custom weights: [0.1, 0.2, 0.3, 0.4], sum = 1.0
        expected = 13*0.1 + 15*0.2 + 14*0.3 + 16*0.4
        for pred in result.predictions:
            assert abs(pred - expected) < 0.01

    def test_wma_constant_series(self):
        """Test WMA on constant series."""
        forecaster = WeightedMovingAverageForecaster(window=5)
        forecaster.fit(CONSTANT_SERIES)
        result = forecaster.predict(horizon=3)

        for pred in result.predictions:
            assert abs(pred - 10.0) < 0.01

    def test_wma_empty_series(self):
        """Test WMA with empty series."""
        forecaster = WeightedMovingAverageForecaster(window=3)
        forecaster.fit([])
        result = forecaster.predict(horizon=2)

        assert result.predictions == [0.0, 0.0]
        assert result.mae == 0.0

    def test_wma_short_series(self):
        """Test WMA with series shorter than window."""
        forecaster = WeightedMovingAverageForecaster(window=10)
        forecaster.fit([5.0, 6.0, 7.0])
        result = forecaster.predict(horizon=2)

        # Should use all 3 points with weights [1, 2, 3]
        expected = (5*1 + 6*2 + 7*3) / 6
        for pred in result.predictions:
            assert abs(pred - expected) < 0.01


# =========================================================================
# Holt-Winters Tests
# =========================================================================

class TestHoltWintersForecaster:
    """Tests for HoltWintersForecaster."""

    def test_holt_winters_basic(self):
        """Test basic Holt-Winters on seasonal series."""
        forecaster = HoltWintersForecaster(
            alpha=0.3,
            beta=0.1,
            gamma=0.1,
            seasonal_period=7
        )
        forecaster.fit(SEASONAL_SERIES)
        result = forecaster.predict(horizon=7)

        assert len(result.predictions) == 7
        assert result.horizon_days == 7
        assert result.model_name == "holt_winters"
        assert all(p >= 0 for p in result.predictions)

    def test_holt_winters_constant_series(self):
        """Test Holt-Winters on constant series."""
        forecaster = HoltWintersForecaster(
            alpha=0.3,
            beta=0.1,
            gamma=0.1,
            seasonal_period=7
        )
        forecaster.fit(CONSTANT_SERIES)
        result = forecaster.predict(horizon=5)

        # Should predict around 10.0
        for pred in result.predictions:
            assert abs(pred - 10.0) < 1.0  # Allow some variance due to init
        assert result.confidence > 0.9  # High confidence on constant

    def test_holt_winters_linear_trend(self):
        """Test Holt-Winters on linear trend series."""
        forecaster = HoltWintersForecaster(
            alpha=0.3,
            beta=0.1,
            gamma=0.1,
            seasonal_period=7
        )
        forecaster.fit(LINEAR_SERIES)
        result = forecaster.predict(horizon=5)

        # Should capture upward trend
        assert result.predictions[0] > 20  # Last value was 20
        assert result.predictions[-1] > result.predictions[0]

    def test_holt_winters_short_series(self):
        """Test Holt-Winters with series shorter than 2 seasons."""
        short_series = [10, 12, 11, 13, 12]  # Only 5 points, seasonal_period=7
        forecaster = HoltWintersForecaster(seasonal_period=7)
        forecaster.fit(short_series)
        result = forecaster.predict(horizon=3)

        assert len(result.predictions) == 3
        # Falls back to simple initialization

    def test_holt_winters_empty_series(self):
        """Test Holt-Winters with empty series."""
        forecaster = HoltWintersForecaster()
        forecaster.fit([])
        result = forecaster.predict(horizon=3)

        assert result.predictions == [0.0, 0.0, 0.0]
        assert result.confidence == 0.0

    def test_holt_winters_damped_trend(self):
        """Test Holt-Winters with damped trend."""
        forecaster = HoltWintersForecaster(
            alpha=0.3,
            beta=0.1,
            gamma=0.1,
            seasonal_period=7,
            damped_trend=True,
            phi=0.9
        )
        forecaster.fit(LINEAR_SERIES)
        result = forecaster.predict(horizon=5)

        # Damped trend should grow slower than undamped
        assert all(p >= 0 for p in result.predictions)

    def test_holt_winters_parameter_optimization(self):
        """Test Holt-Winters parameter optimization."""
        forecaster = HoltWintersForecaster(
            alpha=0.3,
            beta=0.1,
            gamma=0.1,
            seasonal_period=7
        )
        best_params = forecaster.optimize_parameters(SEASONAL_SERIES)

        assert 'alpha' in best_params
        assert 'beta' in best_params
        assert 'gamma' in best_params
        assert 0 < best_params['alpha'] < 1
        assert 0 < best_params['beta'] < 1
        assert 0 < best_params['gamma'] < 1

    def test_holt_winters_prediction_intervals(self):
        """Test Holt-Winters prediction intervals."""
        forecaster = HoltWintersForecaster(seasonal_period=7)
        forecaster.fit(SEASONAL_SERIES)
        result = forecaster.predict(horizon=5)

        assert len(result.lower_bound) == 5
        assert len(result.upper_bound) == 5
        for i in range(5):
            assert result.lower_bound[i] <= result.predictions[i] <= result.upper_bound[i]


# =========================================================================
# Ensemble Tests
# =========================================================================

class TestEnsembleForecaster:
    """Tests for EnsembleForecaster."""

    def test_ensemble_basic(self):
        """Test basic ensemble forecaster with default models."""
        forecaster = EnsembleForecaster(
            models=["sma", "wma", "holt_winters"],
            weights={"sma": 0.2, "wma": 0.3, "holt_winters": 0.5},
            sma_window=3,
            wma_window=3,
            hw_seasonal_period=7
        )
        forecaster.fit(SEASONAL_SERIES)
        result = forecaster.predict(horizon=3)

        assert len(result.predictions) == 3
        assert "sma" in result.model_weights
        assert "wma" in result.model_weights
        assert "holt_winters" in result.model_weights
        assert abs(sum(result.model_weights.values()) - 1.0) < 0.01

    def test_ensemble_equal_weights(self):
        """Test ensemble with equal weights (default)."""
        forecaster = EnsembleForecaster(
            models=["sma", "wma"],
            sma_window=2,
            wma_window=2
        )  # No weights provided -> equal
        forecaster.fit(SIMPLE_SERIES)
        result = forecaster.predict(horizon=2)

        assert abs(result.model_weights["sma"] - 0.5) < 0.01
        assert abs(result.model_weights["wma"] - 0.5) < 0.01

    def test_ensemble_normalization(self):
        """Test ensemble weight normalization."""
        forecaster = EnsembleForecaster(
            models=["sma", "wma"],
            weights={"sma": 2.0, "wma": 3.0},  # Not normalized
            sma_window=3,
            wma_window=3
        )
        forecaster.fit(SIMPLE_SERIES)
        result = forecaster.predict(horizon=1)

        # Should normalize to sum = 1
        assert abs(sum(result.model_weights.values()) - 1.0) < 0.01
        assert abs(result.model_weights["sma"] - 0.4) < 0.01
        assert abs(result.model_weights["wma"] - 0.6) < 0.01

    def test_ensemble_evaluate_individual(self):
        """Test individual model evaluation."""
        forecaster = EnsembleForecaster(
            models=["sma", "wma"],
            sma_window=3,
            wma_window=3
        )
        forecaster.fit(SIMPLE_SERIES)

        # Evaluate on holdout (last 3 values)
        holdout = SIMPLE_SERIES[-3:]
        evaluations = forecaster.evaluate_individual_models(holdout, horizon=3)

        assert "sma" in evaluations
        assert "wma" in evaluations
        assert "mae" in evaluations["sma"]
        assert "predictions" in evaluations["sma"]


class TestAdaptiveEnsembleForecaster:
    """Tests for AdaptiveEnsembleForecaster."""

    def test_adaptive_ensemble_basic(self):
        """Test adaptive ensemble forecaster."""
        forecaster = AdaptiveEnsembleForecaster(
            models=["sma", "wma"],
            sma_window=3,
            wma_window=3
        )
        forecaster.fit(SIMPLE_SERIES)
        result = forecaster.predict(horizon=3)

        assert len(result.predictions) == 3
        assert len(result.model_weights) == 2

    def test_adaptive_ensemble_update_performance(self):
        """Test performance update for adaptive weighting."""
        forecaster = AdaptiveEnsembleForecaster(
            models=["sma", "wma"],
            sma_window=3,
            wma_window=3
        )
        forecaster.fit(SIMPLE_SERIES)

        # Update with actual vs predicted
        actual = [15.0, 16.0, 17.0]
        predicted_by_model = {
            "sma": [14.5, 15.5, 16.5],
            "wma": [14.8, 15.8, 16.8]
        }
        forecaster.update_performance(actual, predicted_by_model)

        # Weights should be updated
        assert "sma" in forecaster.weights
        assert "wma" in forecaster.weights


# =========================================================================
# ARIMA Tests (if statsmodels available)
# =========================================================================

class TestARIMAForecaster:
    """Tests for ARIMAForecaster."""

    def test_arima_basic(self):
        """Test ARIMA forecaster basic functionality."""
        forecaster = ARIMAForecaster(
            order=(1, 1, 1),
            seasonal_order=(0, 0, 0, 0)
        )
        forecaster.fit(LINEAR_SERIES)
        result = forecaster.predict(horizon=3)

        assert len(result.predictions) == 3
        assert result.model_name == "arima"
        assert all(p >= 0 for p in result.predictions)

    def test_arima_constant_series(self):
        """Test ARIMA on constant series."""
        forecaster = ARIMAForecaster()
        forecaster.fit(CONSTANT_SERIES)
        result = forecaster.predict(horizon=3)

        for pred in result.predictions:
            assert abs(pred - 10.0) < 1.0  # Should be close to 10

    def test_arima_auto_arima(self):
        """Test ARIMA with auto_arima (grid search)."""
        forecaster = ARIMAForecaster()
        # Don't run full grid search in unit test - just test it doesn't crash
        forecaster.fit(SIMPLE_SERIES)
        result = forecaster.predict(horizon=2)

        assert len(result.predictions) == 2

    def test_arima_short_series(self):
        """Test ARIMA with very short series."""
        forecaster = ARIMAForecaster()
        forecaster.fit([10.0, 11.0, 12.0])
        result = forecaster.predict(horizon=2)

        assert len(result.predictions) == 2


# =========================================================================
# Base Module Tests
# =========================================================================

class TestBaseForecastingFunctions:
    """Tests for base forecasting functions."""

    def test_evaluate_forecast_perfect(self):
        """Test evaluation on perfect forecast."""
        actual = [10.0, 12.0, 11.0, 13.0]
        predicted = [10.0, 12.0, 11.0, 13.0]

        metrics = evaluate_forecast(actual, predicted)

        assert metrics.mae == 0.0
        assert metrics.rmse == 0.0
        assert metrics.mape == 0.0
        assert metrics.smape == 0.0

    def test_evaluate_forecast_constant_error(self):
        """Test evaluation with constant error."""
        actual = [10.0, 10.0, 10.0, 10.0]
        predicted = [12.0, 12.0, 12.0, 12.0]  # Always off by 2

        metrics = evaluate_forecast(actual, predicted)

        assert metrics.mae == 2.0
        assert metrics.rmse == 2.0
        # MAPE = 2/10 * 100 = 20%
        assert abs(metrics.mape - 20.0) < 0.01
        # SMAPE = 2/11 * 100 = 18.18%
        assert abs(metrics.smape - 18.18) < 0.1

    def test_evaluate_forecast_zero_actual(self):
        """Test evaluation with zero actual values."""
        actual = [0.0, 10.0, 10.0]
        predicted = [1.0, 11.0, 11.0]

        metrics = evaluate_forecast(actual, predicted)

        # Should handle zero actual gracefully
        assert metrics.mae > 0
        assert metrics.mape > 0

    def test_evaluate_forecast_empty(self):
        """Test evaluation with empty arrays."""
        metrics = evaluate_forecast([], [])

        assert metrics.mae == 0.0
        assert metrics.rmse == 0.0
        assert metrics.mape == 0.0
        assert metrics.smape == 0.0

    def test_calculate_forecast_confidence(self):
        """Test confidence calculation."""
        # Low error relative to mean -> high confidence
        confidence = calculate_forecast_confidence(mae=1.0, mean_demand=100.0)
        assert confidence > 0.9

        # High error relative to mean -> low confidence
        confidence = calculate_forecast_confidence(mae=50.0, mean_demand=100.0)
        assert confidence < 0.5

        # Zero demand -> zero confidence
        confidence = calculate_forecast_confidence(mae=1.0, mean_demand=0.0)
        assert confidence == 0.0

    def test_prepare_consumption_series(self):
        """Test consumption series preparation."""
        records = []
        base_date = date.today()
        for i in range(10):
            records.append({
                "consumption_date": base_date - timedelta(days=9-i),
                "quantity": float(10 + i),
            })

        series = prepare_consumption_series(records, fill_missing=True)

        assert len(series) == 10
        # Should be ordered by date
        assert series[0] == 10.0
        assert series[-1] == 19.0

    def test_prepare_consumption_series_missing_dates(self):
        """Test series preparation with missing dates (filled with 0)."""
        records = [
            {"consumption_date": date.today() - timedelta(days=2), "quantity": 10.0},
            {"consumption_date": date.today(), "quantity": 15.0},
        ]

        # The function uses earliest to latest record dates
        series = prepare_consumption_series(records, fill_missing=True)

        assert len(series) == 3
        # Day 0 (2 days ago): 10 (from record)
        # Day 1 (1 day ago): 0 (missing, filled)
        # Day 2 (today): 15 (from record)
        assert series[0] == 10.0
        assert series[1] == 0.0
        assert series[2] == 15.0


# =========================================================================
# Stockout Calculator Tests
# =========================================================================

class TestStockoutCalculator:
    """Tests for stockout calculation functions."""

    def test_calculate_days_of_supply_basic(self):
        """Test basic days of supply calculation."""
        # Use daily forecast instead of average daily demand
        daily_forecast = [10.0] * 30
        dos = calculate_days_of_supply(
            current_stock=100,
            daily_forecast=daily_forecast,
            safety_stock=20
        )
        # (100 - 20) / 10 = 8 days
        assert abs(dos - 8.0) < 0.01

    def test_calculate_days_of_supply_no_safety(self):
        """Test days of supply without safety stock."""
        daily_forecast = [10.0] * 30
        dos = calculate_days_of_supply(
            current_stock=100,
            daily_forecast=daily_forecast,
            safety_stock=0
        )
        assert abs(dos - 10.0) < 0.01

    def test_calculate_days_of_supply_zero_demand(self):
        """Test days of supply with zero demand."""
        daily_forecast = [0.0] * 30
        dos = calculate_days_of_supply(
            current_stock=100,
            daily_forecast=daily_forecast,
            safety_stock=10
        )
        # When demand is zero, stock lasts for the entire forecast horizon
        assert dos == 30.0

    def test_calculate_days_of_supply_below_safety(self):
        """Test days of supply when stock below safety."""
        daily_forecast = [10.0] * 30
        dos = calculate_days_of_supply(
            current_stock=10,
            daily_forecast=daily_forecast,
            safety_stock=20
        )
        assert dos == 0.0

    def test_calculate_days_of_supply_variable_forecast(self):
        """Test days of supply with variable daily forecast."""
        # Increasing demand: 5, 6, 7, 8, 9, 10...
        daily_forecast = [float(5 + i) for i in range(30)]
        dos = calculate_days_of_supply(
            current_stock=100,
            daily_forecast=daily_forecast,
            safety_stock=0
        )
        # Sum of 5+6+7+8+9+10+11+12+13+14 = 95
        # Sum of 5+6+7+8+9+10+11+12+13+14+15 = 110 > 100
        # So between 10 and 11 days
        assert 10 < dos < 11

    def test_calculate_stockout_probability_normal(self):
        """Test stockout probability with normal distribution."""
        # Create forecast distribution: (mean, std) for each day
        forecast_distribution = [(10.0, 2.0)] * 30

        prob = calculate_stockout_probability(
            current_stock=100,
            forecast_distribution=forecast_distribution,
            safety_stock=20
        )

        # Total demand ~ 300, stock after safety = 80 -> very high probability
        assert prob > 0.99

    def test_calculate_stockout_probability_low_risk(self):
        """Test stockout probability with low risk."""
        forecast_distribution = [(5.0, 1.0)] * 30

        prob = calculate_stockout_probability(
            current_stock=500,
            forecast_distribution=forecast_distribution,
            safety_stock=50
        )

        # Total demand ~ 150, stock after safety = 450 -> very low probability
        assert prob < 0.01

    def test_calculate_stockout_probability_zero_stock(self):
        """Test stockout probability with zero available stock."""
        forecast_distribution = [(10.0, 2.0)] * 30

        prob = calculate_stockout_probability(
            current_stock=20,
            forecast_distribution=forecast_distribution,
            safety_stock=20
        )

        # Available = 0 -> certain stockout
        assert prob == 1.0

    def test_calculate_stockout_probability_monte_carlo(self):
        """Test Monte Carlo stockout probability."""
        # Multiple scenarios
        daily_forecasts = [
            [10.0] * 30,
            [11.0] * 30,
            [9.0] * 30,
        ]

        prob = calculate_stockout_probability_monte_carlo(
            current_stock=100,
            daily_forecasts=daily_forecasts,
            safety_stock=20,
            n_simulations=1000
        )

        assert 0 <= prob <= 1
        # All scenarios have high demand -> high probability
        assert prob > 0.9

    def test_forecast_distribution_from_result(self):
        """Test converting forecast result to distribution."""
        forecast_result = ForecastResult(
            predictions=[10.0, 12.0, 11.0],
            lower_bound=[8.0, 10.0, 9.0],
            upper_bound=[12.0, 14.0, 13.0],
            model_weights={},
            mae=1.0,
            horizon_days=3,
            model_name="test",
            confidence=0.8
        )

        dist = forecast_distribution_from_result(forecast_result)

        assert len(dist) == 3
        for mean, std in dist:
            assert mean >= 0
            assert std >= 0
        # First: mean=10, std=(12-8)/(2*1.96) = 4/3.92 = 1.02
        assert abs(dist[0][0] - 10.0) < 0.01
        assert abs(dist[0][1] - 1.02) < 0.02


# =========================================================================
# Risk Scorer Tests
# =========================================================================

class TestRiskScorer:
    """Tests for stockout risk scoring functions."""

    def test_calculate_stockout_risk_score_minimal(self):
        """Test risk score for minimal risk situation."""
        score = calculate_stockout_risk_score(
            days_of_supply=30.0,
            stockout_probability=0.01,
            medicine_criticality="LOW",
            forecast_confidence=0.9,
            lead_time_days=7
        )
        # High DOS, low prob, low criticality, high confidence -> low score
        assert 0 <= score <= 20

    def test_calculate_stockout_risk_score_critical(self):
        """Test risk score for critical risk situation."""
        score = calculate_stockout_risk_score(
            days_of_supply=1.0,
            stockout_probability=0.95,
            medicine_criticality="CRITICAL",
            forecast_confidence=0.5,
            lead_time_days=14
        )
        # Low DOS, high prob, critical medicine, long lead time, low confidence -> high score
        assert 80 <= score <= 100

    def test_calculate_stockout_risk_score_medium(self):
        """Test risk score for medium risk."""
        score = calculate_stockout_risk_score(
            days_of_supply=10.0,
            stockout_probability=0.3,
            medicine_criticality="MEDIUM",
            forecast_confidence=0.7,
            lead_time_days=7
        )
        assert 40 <= score <= 60

    def test_get_risk_level(self):
        """Test risk level classification."""
        assert get_risk_level(10) == "MINIMAL"
        assert get_risk_level(25) == "LOW"
        assert get_risk_level(50) == "MEDIUM"
        assert get_risk_level(70) == "HIGH"
        assert get_risk_level(90) == "CRITICAL"
        assert get_risk_level(0) == "MINIMAL"
        assert get_risk_level(100) == "CRITICAL"

    def test_get_recommended_action(self):
        """Test recommended action by risk level."""
        assert get_recommended_action("MINIMAL") == "NO_ACTION"
        assert get_recommended_action("LOW") == "MONITOR"
        assert get_recommended_action("MEDIUM") == "PLAN_TRANSFER"
        assert get_recommended_action("HIGH") == "URGENT_TRANSFER"
        assert get_recommended_action("CRITICAL") == "IMMEDIATE_TRANSFER"
        # Unknown level defaults to MONITOR
        assert get_recommended_action("UNKNOWN") == "MONITOR"

    def test_assess_stockout_risk(self):
        """Test full risk assessment."""
        forecast_result = ForecastResult(
            predictions=[10.0] * 30,
            lower_bound=[8.0] * 30,
            upper_bound=[12.0] * 30,
            model_weights={},
            mae=1.0,
            horizon_days=30,
            model_name="test",
            confidence=0.85
        )

        assessment = assess_stockout_risk(
            hospital_name="Test Hospital",
            medicine_name="Test Medicine",
            current_stock=50,
            safety_stock=20,
            forecast_result=forecast_result,
            medicine_criticality="MEDIUM",
            lead_time_days=7
        )

        assert isinstance(assessment, RiskAssessment)
        assert assessment.current_stock == 50
        assert assessment.safety_stock == 20
        assert assessment.average_daily_demand == 10.0
        assert assessment.days_of_supply == 3.0  # (50-20)/10
        assert assessment.risk_level in ["MINIMAL", "LOW", "MEDIUM", "HIGH", "CRITICAL"]
        assert 0 <= assessment.risk_score <= 100
        assert 0 <= assessment.confidence <= 1
        assert assessment.recommended_action in [
            "NO_ACTION", "MONITOR", "PLAN_TRANSFER", "URGENT_TRANSFER", "IMMEDIATE_TRANSFER"
        ]
        assert len(assessment.explanation) > 0

    def test_generate_risk_explanation(self):
        """Test risk explanation generation."""
        assessment = RiskAssessment(
            days_of_supply=5.0,
            stockout_date=date.today() + timedelta(days=5),
            stockout_probability=0.4,
            risk_score=55,
            risk_level="MEDIUM",
            confidence=0.8,
            recommended_action="PLAN_TRANSFER",
            explanation="Moderate risk detected",
            forecast_horizon=30,
            current_stock=100,
            safety_stock=20,
            average_daily_demand=10.0
        )

        explanation = generate_risk_explanation(
            hospital_name="Test Hospital",
            medicine_name="Test Medicine",
            assessment=assessment,
            lead_time_days=7,
            safety_stock=20
        )

        assert "Test Hospital" in explanation
        assert "Test Medicine" in explanation
        assert "55/100" in explanation
        assert "MEDIUM" in explanation
        assert "5.0" in explanation


# =========================================================================
# Explanation Generator Tests
# =========================================================================

class TestExplanationGenerator:
    """Tests for explanation generation functions."""

    def test_generate_forecast_explanation(self):
        """Test forecast explanation generation."""
        forecast_result = ForecastResult(
            predictions=[10.0] * 30,
            lower_bound=[8.0] * 30,
            upper_bound=[12.0] * 30,
            mae=1.5,
            confidence=0.85,
            horizon_days=30,
            model_name='ensemble',
            model_weights={'sma': 0.2, 'wma': 0.3, 'holt_winters': 0.5},
        )

        assessment = RiskAssessment(
            days_of_supply=8.0,
            stockout_date=date.today() + timedelta(days=8),
            stockout_probability=0.1,
            risk_score=25,
            risk_level="LOW",
            confidence=0.85,
            recommended_action="MONITOR",
            explanation="Test explanation",
            forecast_horizon=30,
            current_stock=100,
            safety_stock=20,
            average_daily_demand=10.0
        )

        explanation = generate_forecast_explanation(
            hospital_name="Test Hospital",
            medicine_name="Test Medicine",
            forecast=forecast_result,
            current_stock=100,
            safety_stock=20,
            risk_assessment=assessment,
            lead_time_days=7
        )

        assert "Test Hospital" in explanation
        assert "Test Medicine" in explanation
        # The model_weights keys are the individual models, not 'ensemble'
        assert "Simple Moving Average" in explanation or "Weighted Moving Average" in explanation
        assert "Holt-Winters" in explanation
        assert "MAE" in explanation
        assert "confidence" in explanation.lower() or "85%" in explanation

    def test_generate_transfer_explanation(self):
        """Test transfer explanation generation."""
        batches = [
            {"batch_number": "BATCH-001", "quantity": 30, "expiry_date": date(2027, 6, 15)},
            {"batch_number": "BATCH-002", "quantity": 20, "expiry_date": date(2027, 7, 1)},
        ]

        explanation = generate_transfer_explanation(
            donor_name="Hospital A",
            recipient_name="Hospital B",
            medicine_name="Paracetamol 500mg",
            transfer_qty=50,
            donor_stock=200,
            recipient_stock=10,
            recipient_risk_score=85,
            transport_hours=2.5,
            batches=batches,
            rationale="Recipient has critical stockout risk"
        )

        assert "Hospital A" in explanation
        assert "Hospital B" in explanation
        assert "Paracetamol" in explanation
        assert "50" in explanation
        assert "BATCH-001" in explanation
        assert "BATCH-002" in explanation  # Batch content is in output, not the title "FEFO"

    def test_generate_procurement_explanation(self):
        """Test procurement explanation generation."""
        explanation = generate_procurement_explanation(
            hospital_name="Test Hospital",
            medicine_name="Insulin",
            suggested_qty=200,
            current_stock=50,
            projected_demand=450,
            lead_time_days=7,
            safety_stock=100,
            eoq=180,
            supplier_name="PharmaCorp"
        )

        assert "Test Hospital" in explanation
        assert "Insulin" in explanation
        assert "200" in explanation
        assert "PharmaCorp" in explanation
        assert "EOQ" in explanation or "eoq" in explanation.lower()

    def test_generate_expiry_explanation(self):
        """Test expiry explanation generation."""
        batches_at_risk = [
            {"batch_number": "BATCH-001", "quantity": 100, "days_to_expiry": 30, "status": "EXPIRING_SOON"},
            {"batch_number": "BATCH-002", "quantity": 50, "days_to_expiry": 15, "status": "CRITICAL"},
        ]
        fefo_order = ["BATCH-002", "BATCH-001", "BATCH-003"]

        explanation = generate_expiry_explanation(
            hospital_name="Test Hospital",
            medicine_name="Epinephrine",
            batches_at_risk=batches_at_risk,
            total_expiring_value=7500.0,
            fefo_order=fefo_order,
            risk_score=85
        )

        assert "Test Hospital" in explanation
        assert "Epinephrine" in explanation
        assert "85/100" in explanation
        assert "7,500.00" in explanation  # Formatted as currency
        assert "BATCH-001" in explanation
        assert "FEFO" in explanation

    def test_format_forecast_comparison(self):
        """Test forecast comparison formatting."""
        evaluations = {
            "sma": {"mae": 3.2, "rmse": 4.1, "mape": 18.5, "smape": 16.2, "coverage": 0.85},
            "ensemble": {"mae": 1.9, "rmse": 2.5, "mape": 10.8, "smape": 10.2, "coverage": 0.94},
        }

        formatted = format_forecast_comparison(evaluations, best_model="ensemble", holdout_period="30 days")

        assert "sma" in formatted
        assert "ensemble" in formatted
        assert "3.2" in formatted
        assert "1.9" in formatted
        assert "BEST" in formatted or "ensemble" in formatted
        assert "30 days" in formatted


# =========================================================================
# Integration Tests - Full Pipeline
# =========================================================================

class TestForecastingPipeline:
    """Integration tests for the full forecasting pipeline."""

    def test_sma_to_risk_pipeline(self):
        """Test complete pipeline: SMA -> forecast -> risk assessment."""
        # Fit SMA
        forecaster = SimpleMovingAverageForecaster(window=7)
        forecaster.fit(SEASONAL_SERIES)

        # Generate forecast
        forecast = forecaster.predict(horizon=30)

        # Assess risk
        assessment = assess_stockout_risk(
            hospital_name="Test Hospital",
            medicine_name="Test Medicine",
            current_stock=200,
            safety_stock=50,
            forecast_result=forecast,
            medicine_criticality="MEDIUM",
            lead_time_days=7
        )

        assert assessment.risk_level in ["MINIMAL", "LOW", "MEDIUM", "HIGH", "CRITICAL"]
        assert 0 <= assessment.risk_score <= 100

    def test_holt_winters_to_risk_pipeline(self):
        """Test complete pipeline: Holt-Winters -> forecast -> risk assessment."""
        forecaster = HoltWintersForecaster(seasonal_period=7)
        forecaster.fit(SEASONAL_SERIES)

        forecast = forecaster.predict(horizon=30)

        assessment = assess_stockout_risk(
            hospital_name="Test Hospital",
            medicine_name="Test Medicine",
            current_stock=100,
            safety_stock=30,
            forecast_result=forecast,
            medicine_criticality="CRITICAL",
            lead_time_days=14
        )

        assert assessment.risk_level in ["MINIMAL", "LOW", "MEDIUM", "HIGH", "CRITICAL"]
        assert assessment.explanation is not None
        assert len(assessment.explanation) > 50  # Meaningful explanation

    def test_ensemble_to_explanation_pipeline(self):
        """Test complete pipeline: Ensemble -> forecast -> explanation."""
        forecaster = EnsembleForecaster(
            models=["sma", "holt_winters"],
            weights={"sma": 0.4, "holt_winters": 0.6},
            sma_window=7,
            hw_seasonal_period=7
        )
        forecaster.fit(SEASONAL_SERIES)
        forecast = forecaster.predict(horizon=30)

        assessment = assess_stockout_risk(
            hospital_name="Test Hospital",
            medicine_name="Test Medicine",
            current_stock=150,
            safety_stock=40,
            forecast_result=forecast,
            medicine_criticality="MEDIUM",
            lead_time_days=7
        )

        explanation = generate_forecast_explanation(
            hospital_name="City General",
            medicine_name="Paracetamol 500mg",
            forecast=forecast,
            current_stock=150,
            safety_stock=40,
            risk_assessment=assessment,
            lead_time_days=7
        )

        assert "City General" in explanation
        assert "Paracetamol" in explanation
        # The model_weights keys are the individual models, not 'ensemble'
        assert "Simple Moving Average" in explanation or "Holt-Winters" in explanation


if __name__ == "__main__":
    pytest.main([__file__, "-v"])