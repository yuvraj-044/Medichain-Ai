"""
Stockout prediction calculations: days of supply, stockout probability, risk scoring.
"""
from typing import List, Tuple, Optional
from datetime import date, timedelta
import math
import numpy as np
from dataclasses import dataclass

from app.ai.forecasting.base import ForecastResult


@dataclass
class StockoutPrediction:
    """Stockout prediction result."""
    days_of_supply: float
    stockout_date: Optional[date]
    stockout_probability: float
    risk_score: int
    risk_level: str
    confidence: float
    recommended_action: str
    explanation: str


def calculate_days_of_supply(
    current_stock: int,
    daily_forecast: List[float],
    safety_stock: int = 0
) -> float:
    """
    Calculate how many days current stock will last.

    Args:
        current_stock: Current available stock (on_hand - reserved)
        daily_forecast: List of predicted daily demand
        safety_stock: Safety stock level to maintain

    Returns:
        Days of supply (can be fractional)
    """
    available = current_stock - safety_stock

    if available <= 0:
        return 0.0

    if not daily_forecast:
        return float('inf')

    cumulative = 0.0
    for day, demand in enumerate(daily_forecast, 1):
        cumulative += demand
        if cumulative >= available:
            # Interpolate within the day
            prev_cumulative = cumulative - demand
            if demand > 0:
                fraction = (available - prev_cumulative) / demand
            else:
                fraction = 1.0
            return day - 1 + fraction

    # Stock lasts beyond forecast horizon
    return float(len(daily_forecast))


def calculate_stockout_probability(
    current_stock: int,
    forecast_distribution: List[Tuple[float, float]],  # (mean, std) per day
    safety_stock: int = 0
) -> float:
    """
    Calculate probability of stockout within forecast horizon.

    Uses normal approximation for cumulative demand.

    Args:
        current_stock: Current available stock
        forecast_distribution: List of (mean, std) for each forecast day
        safety_stock: Safety stock to maintain

    Returns:
        Stockout probability (0-1)
    """
    available = current_stock - safety_stock

    if available <= 0:
        return 1.0

    if not forecast_distribution:
        return 0.0

    # Sum of means and variances (assuming independence)
    total_mean = sum(d[0] for d in forecast_distribution)
    total_var = sum(d[1] ** 2 for d in forecast_distribution)
    total_std = math.sqrt(total_var)

    if total_std == 0:
        return 1.0 if total_mean >= available else 0.0

    # P(cumulative demand > available) = 1 - CDF(available)
    z = (available - total_mean) / total_std

    # Standard normal CDF approximation
    prob = 1 - _normal_cdf(z)

    return max(0.0, min(1.0, prob))


def _normal_cdf(z: float) -> float:
    """Standard normal CDF approximation (Abramowitz & Stegun)."""
    if z < -6:
        return 0.0
    if z > 6:
        return 1.0

    # Hart's approximation
    t = 1.0 / (1.0 + 0.2316419 * abs(z))
    poly = ((((1.330274429 * t - 1.821255978) * t + 1.781477937) * t
             - 0.356563782) * t + 0.319381530) * t
    cdf = 1.0 - poly * math.exp(-z * z / 2.0) / math.sqrt(2.0 * math.pi)

    return cdf if z >= 0 else 1.0 - cdf


def calculate_stockout_probability_monte_carlo(
    current_stock: int,
    daily_forecasts: List[List[float]],  # Multiple forecast scenarios
    safety_stock: int = 0,
    n_simulations: int = 1000
) -> float:
    """
    Calculate stockout probability using Monte Carlo simulation.

    Args:
        current_stock: Current available stock
        daily_forecasts: List of forecast scenarios (each is list of daily demands)
        safety_stock: Safety stock to maintain
        n_simulations: Number of Monte Carlo simulations

    Returns:
        Stockout probability (0-1)
    """
    available = current_stock - safety_stock

    if available <= 0:
        return 1.0

    if not daily_forecasts:
        return 0.0

    # Resample scenarios
    scenarios = np.array(daily_forecasts)
    if len(scenarios) == 0:
        return 0.0

    n_scenarios = len(scenarios)
    stockouts = 0

    for _ in range(n_simulations):
        # Randomly sample a scenario
        scenario_idx = np.random.randint(0, n_scenarios)
        cumulative = np.cumsum(scenarios[scenario_idx])

        if np.any(cumulative >= available):
            stockouts += 1

    return stockouts / n_simulations


def forecast_distribution_from_result(
    result: ForecastResult
) -> List[Tuple[float, float]]:
    """
    Convert ForecastResult to distribution format for stockout calculation.

    Args:
        result: ForecastResult with predictions and bounds

    Returns:
        List of (mean, std) tuples
    """
    distribution = []
    for i in range(len(result.predictions)):
        mean = result.predictions[i]
        # Approximate std from prediction interval
        if i < len(result.upper_bound) and i < len(result.lower_bound):
            # 95% PI: mean +/- 1.96 * std
            std = (result.upper_bound[i] - result.lower_bound[i]) / (2 * 1.96)
        else:
            std = mean * 0.3  # Default 30% CV
        distribution.append((mean, std))

    return distribution