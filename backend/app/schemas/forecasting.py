"""
Forecasting and Stockout Prediction Schemas.
"""
from typing import List, Dict, Any, Optional
from datetime import date, datetime
from uuid import UUID
from pydantic import BaseModel, Field, field_validator

from app.schemas.common import PaginatedResponse


# =========================================================================
# Forecast Request/Response
# =========================================================================

class ForecastRequest(BaseModel):
    """Request for generating a demand forecast."""
    hospital_id: UUID = Field(..., description="Hospital UUID")
    medicine_id: UUID = Field(..., description="Medicine UUID")
    horizon_days: int = Field(
        default=30,
        ge=1,
        le=90,
        description="Forecast horizon in days"
    )
    model: str = Field(
        default="ensemble",
        pattern="^(sma|wma|holt_winters|ensemble|arima)$",
        description="Forecasting model to use"
    )
    history_days: int = Field(
        default=90,
        ge=30,
        le=365,
        description="Days of historical data to use"
    )


class ForecastPoint(BaseModel):
    """Single point in a forecast."""
    forecast_date: date | None = Field(None, description="Forecast date")
    predicted_demand: float = Field(..., description="Predicted demand")
    lower_bound: float | None = Field(None, description="Lower confidence bound")
    upper_bound: float | None = Field(None, description="Upper confidence bound")


class ForecastResponse(BaseModel):
    """Response containing a demand forecast."""
    hospital_id: UUID
    medicine_id: UUID
    hospital_name: str
    medicine_name: str
    model: str
    model_weights: Dict[str, float]
    horizon_days: int
    history_days: int
    generated_at: datetime
    mae: float
    confidence: float
    forecast: List[ForecastPoint]

    class Config:
        from_attributes = True


class ForecastListResponse(BaseModel):
    """Response with multiple forecasts."""
    hospital_id: UUID
    hospital_name: str
    model: str
    horizon_days: int
    generated_at: datetime
    forecasts: List[ForecastResponse]


# =========================================================================
# Stockout Risk Schemas
# =========================================================================

class StockoutRiskResponse(BaseModel):
    """Response for stockout risk assessment."""
    hospital_id: UUID
    medicine_id: UUID
    hospital_name: str
    medicine_name: str
    current_stock: int
    safety_stock: int
    average_daily_demand: float
    days_of_supply: float
    stockout_date: Optional[date] = None
    stockout_probability: float
    risk_score: int
    risk_level: str
    confidence: float
    recommended_action: str
    explanation: str
    forecast_horizon: int
    generated_at: datetime

    class Config:
        from_attributes = True


class StockoutRiskListResponse(BaseModel):
    """Response with multiple stockout risk assessments."""
    hospital_id: Optional[UUID] = None
    horizon_days: int
    model: str
    generated_at: datetime
    total_assessments: int
    critical_count: int
    high_count: int
    assessments: List[StockoutRiskResponse]
    top_risks: List[StockoutRiskResponse] = Field(default_factory=list)


class ForecastPageResponse(PaginatedResponse[ForecastResponse]):
    """Paginated forecasts for one hospital-medicine pair."""


class StockoutRiskPageResponse(PaginatedResponse[StockoutRiskResponse]):
    """Paginated stockout risk assessments."""


class CriticalAlertResponse(BaseModel):
    """Critical stockout alert."""
    hospital_id: UUID
    medicine_id: UUID
    hospital_name: str
    medicine_name: str
    risk_score: int
    risk_level: str
    days_of_supply: float
    stockout_date: Optional[date] = None
    stockout_probability: float
    current_stock: int
    safety_stock: int
    recommended_action: str
    generated_at: datetime

    class Config:
        from_attributes = True


# =========================================================================
# Model Comparison Schemas
# =========================================================================

class ModelComparisonItem(BaseModel):
    """Single model comparison result."""
    model: str
    mae: float
    rmse: float
    mape: float
    smape: float
    coverage: float
    predictions: List[float]
    is_best: bool = False


class ModelComparisonResponse(BaseModel):
    """Response for model comparison."""
    hospital_id: UUID
    medicine_id: UUID
    hospital_name: str
    medicine_name: str
    holdout_days: int
    train_days: int
    best_model: str
    comparisons: List[ModelComparisonItem]
    generated_at: datetime

    class Config:
        from_attributes = True


# =========================================================================
# Explanation Schemas
# =========================================================================

class ForecastExplanationResponse(BaseModel):
    """Response for forecast explanation."""
    hospital_id: UUID
    medicine_id: UUID
    hospital_name: str
    medicine_name: str
    explanation: str
    generated_at: datetime


# =========================================================================
# Batch Forecast Request
# =========================================================================

class BatchForecastRequest(BaseModel):
    """Request for batch forecasting."""
    hospital_id: UUID
    horizon_days: int = Field(default=30, ge=1, le=90)
    model: str = Field(
        default="ensemble",
        pattern="^(sma|wma|holt_winters|ensemble|arima)$"
    )
    risk_threshold: int = Field(default=20, ge=0, le=100)


class NetworkRiskRequest(BaseModel):
    """Request for network-wide risk assessment."""
    horizon_days: int = Field(default=30, ge=1, le=90)
    model: str = Field(
        default="ensemble",
        pattern="^(sma|wma|holt_winters|ensemble|arima)$"
    )
    risk_threshold: int = Field(default=40, ge=0, le=100)