"""
Loader for the trained MediChain AI Demand & Stockout ML model artifact
(backend/app/ai/trained_models/medichain_trained_model.json).
"""

from __future__ import annotations

import json
import math
from functools import lru_cache
from pathlib import Path
from typing import Dict, Any, List
import numpy as np

MODEL_PATH = Path(__file__).resolve().parent / "medichain_trained_model.json"


@lru_cache(maxsize=1)
def load_trained_model() -> Dict[str, Any]:
    if not MODEL_PATH.exists():
        return {}
    return json.loads(MODEL_PATH.read_text(encoding="utf-8"))


def predict_next_day_demand(
    lag1: float,
    lag3: float,
    lag7: float,
    rolling_7d_mean: float,
    rolling_14d_mean: float,
    rolling_7d_std: float,
    dow: int,
    hospital_beds: int = 300,
    criticality: str = "MEDIUM",
) -> float:
    model = load_trained_model().get("demand_regressor")
    if not model:
        return max(0.0, rolling_7d_mean)

    crit_map = {"CRITICAL": 4.0, "HIGH": 3.0, "MEDIUM": 2.0, "LOW": 1.0}
    x = np.array(
        [
            lag1,
            lag3,
            lag7,
            rolling_7d_mean,
            rolling_14d_mean,
            rolling_7d_std,
            math.sin(2.0 * math.pi * dow / 7.0),
            math.cos(2.0 * math.pi * dow / 7.0),
            hospital_beds / 100.0,
            crit_map.get(str(criticality).upper(), 2.0),
        ],
        dtype=float,
    )
    mean = np.array(model["scaler_mean"], dtype=float)
    std = np.array(model["scaler_std"], dtype=float)
    weights = np.array(model["weights"], dtype=float)
    xs = (x - mean) / std
    pred = float(weights[0] + np.dot(xs, weights[1:]))
    return max(0.0, round(pred, 2))


def predict_stockout_probability_7d(
    available_stock: int,
    rolling_7d_mean: float,
    rolling_14d_mean: float,
    rolling_7d_std: float,
    hospital_beds: int = 300,
    criticality: str = "MEDIUM",
) -> float:
    model = load_trained_model().get("stockout_classifier")
    if not model:
        dos = available_stock / max(rolling_7d_mean, 0.25)
        return 0.95 if dos < 3 else 0.7 if dos < 7 else 0.2

    crit_map = {"CRITICAL": 4.0, "HIGH": 3.0, "MEDIUM": 2.0, "LOW": 1.0}
    dos = available_stock / max(rolling_7d_mean, 0.25)
    x = np.array(
        [
            math.log1p(max(0, available_stock)),
            rolling_7d_mean,
            rolling_14d_mean,
            rolling_7d_std,
            dos,
            hospital_beds / 100.0,
            crit_map.get(str(criticality).upper(), 2.0),
        ],
        dtype=float,
    )
    mean = np.array(model["scaler_mean"], dtype=float)
    std = np.array(model["scaler_std"], dtype=float)
    weights = np.array(model["weights"], dtype=float)
    xs = (x - mean) / std
    z = float(weights[0] + np.dot(xs, weights[1:]))
    z = max(-30.0, min(30.0, z))
    return round(1.0 / (1.0 + math.exp(-z)), 4)
