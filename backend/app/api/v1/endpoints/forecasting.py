"""
Forecasting and Stockout Prediction API Endpoints.
"""
from typing import List, Optional
from datetime import datetime
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.deps import get_db, get_current_user, require_role
from app.models.user import UserRole
from app.services.forecasting_service import ForecastingService
from app.schemas.forecasting import (
    ForecastRequest,
    ForecastResponse,
    ForecastListResponse,
    StockoutRiskResponse,
    StockoutRiskListResponse,
    CriticalAlertResponse,
    ModelComparisonResponse,
    ForecastExplanationResponse,
    BatchForecastRequest,
    NetworkRiskRequest,
)
from app.schemas.common import PaginationMeta, PaginatedResponse
from app.schemas.forecasting import ForecastPageResponse, StockoutRiskPageResponse

router = APIRouter(prefix="/forecasting", tags=["Forecasting"])


# =========================================================================
# Dependency
# =========================================================================

def get_forecasting_service(db: AsyncSession = Depends(get_db)) -> ForecastingService:
    """Get forecasting service instance."""
    return ForecastingService(db)


# =========================================================================
# Demand Forecasting
# =========================================================================

@router.post(
    "/forecast",
    response_model=ForecastResponse,
    summary="Generate demand forecast for a hospital-medicine combination",
    description="Generate a demand forecast using specified forecasting model."
)
async def generate_forecast(
    request: ForecastRequest,
    current_user = Depends(get_current_user),
    forecasting_service: ForecastingService = Depends(get_forecasting_service)
):
    """
    Generate demand forecast.

    Args:
        request: Forecast request with hospital, medicine, horizon, model
        current_user: Authenticated user
        forecasting_service: Forecasting service

    Returns:
        ForecastResponse with predicted demand values
    """
    try:
        forecast, _ = await forecasting_service.generate_forecast(
            hospital_id=request.hospital_id,
            medicine_id=request.medicine_id,
            horizon_days=request.horizon_days,
            model=request.model,
            history_days=request.history_days
        )

        return ForecastResponse(
            hospital_id=request.hospital_id,
            medicine_id=request.medicine_id,
            hospital_name=forecast.metadata.get("hospital_name", "Unknown"),
            medicine_name=forecast.metadata.get("medicine_name", "Unknown"),
            model=request.model,
            model_weights=forecast.model_weights,
            horizon_days=forecast.horizon_days,
            history_days=forecast.metadata.get("history_days", 0),
            generated_at=datetime.utcnow(),
            mae=forecast.mae,
            confidence=forecast.confidence,
            forecast=[
                {
                    "forecast_date": forecast.dates[i] if i < len(forecast.dates) else None,
                    "predicted_demand": forecast.predictions[i],
                    "lower_bound": forecast.lower_bound[i] if forecast.lower_bound and i < len(forecast.lower_bound) else None,
                    "upper_bound": forecast.upper_bound[i] if forecast.upper_bound and i < len(forecast.upper_bound) else None,
                }
                for i in range(len(forecast.predictions))
            ]
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.post(
    "/forecast/batch",
    response_model=ForecastListResponse,
    summary="Generate forecasts for all medicines at a hospital",
    description="Generate demand forecasts for all medicines with inventory at a hospital."
)
async def generate_batch_forecast(
    request: BatchForecastRequest,
    current_user = Depends(get_current_user),
    forecasting_service: ForecastingService = Depends(get_forecasting_service)
):
    """
    Generate forecasts for all medicines at a hospital.

    Args:
        request: Batch forecast request
        current_user: Authenticated user
        forecasting_service: Forecasting service

    Returns:
        ForecastListResponse with forecasts for all medicines
    """
    try:
        forecasts = await forecasting_service.forecast_all_medicines(
            hospital_id=request.hospital_id,
            horizon_days=request.horizon_days,
            model=request.model
        )

        hospital = None
        # Get hospital name
        from app.models.hospital import Hospital
        from sqlalchemy import select
        result = await forecasting_service.db.execute(
            select(Hospital).where(Hospital.id == request.hospital_id)
        )
        hospital = result.scalar_one_or_none()

        forecast_responses = []
        for medicine_id, forecast, _ in forecasts:
            forecast_responses.append(ForecastResponse(
                hospital_id=request.hospital_id,
                medicine_id=medicine_id,
                hospital_name=hospital.name if hospital else "Unknown",
                medicine_name=forecast.metadata.get("medicine_name", "Unknown"),
                model=request.model,
                model_weights=forecast.model_weights,
                horizon_days=forecast.horizon_days,
                history_days=forecast.metadata.get("history_days", 0),
                generated_at=datetime.utcnow(),
                mae=forecast.mae,
                confidence=forecast.confidence,
                forecast=[
                    {
                        "forecast_date": forecast.dates[i] if i < len(forecast.dates) else None,
                        "predicted_demand": forecast.predictions[i],
                        "lower_bound": forecast.lower_bound[i] if forecast.lower_bound and i < len(forecast.lower_bound) else None,
                        "upper_bound": forecast.upper_bound[i] if forecast.upper_bound and i < len(forecast.upper_bound) else None,
                    }
                    for i in range(len(forecast.predictions))
                ]
            ))

        return ForecastListResponse(
            hospital_id=request.hospital_id,
            hospital_name=hospital.name if hospital else "Unknown",
            model=request.model,
            horizon_days=request.horizon_days,
            generated_at=datetime.utcnow(),
            forecasts=forecast_responses
        )
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.get(
    "/forecast/{hospital_id}/{medicine_id}",
    response_model=ForecastResponse,
    summary="Get demand forecast (GET endpoint)",
    description="Generate demand forecast using query parameters."
)
async def get_forecast(
    hospital_id: UUID,
    medicine_id: UUID,
    horizon_days: int = Query(30, ge=1, le=90),
    model: str = Query("ensemble", pattern="^(sma|wma|holt_winters|ensemble|arima)$"),
    history_days: int = Query(90, ge=30, le=365),
    current_user = Depends(get_current_user),
    forecasting_service: ForecastingService = Depends(get_forecasting_service)
):
    """
    Generate demand forecast via GET request.

    Args:
        hospital_id: Hospital UUID
        medicine_id: Medicine UUID
        horizon_days: Forecast horizon
        model: Forecasting model
        history_days: History days
        current_user: Authenticated user
        forecasting_service: Forecasting service

    Returns:
        ForecastResponse
    """
    try:
        forecast, _ = await forecasting_service.generate_forecast(
            hospital_id=hospital_id,
            medicine_id=medicine_id,
            horizon_days=horizon_days,
            model=model,
            history_days=history_days
        )

        return ForecastResponse(
            hospital_id=hospital_id,
            medicine_id=medicine_id,
            hospital_name=forecast.metadata.get("hospital_name", "Unknown"),
            medicine_name=forecast.metadata.get("medicine_name", "Unknown"),
            model=model,
            model_weights=forecast.model_weights,
            horizon_days=forecast.horizon_days,
            history_days=forecast.metadata.get("history_days", 0),
            generated_at=datetime.utcnow(),
            mae=forecast.mae,
            confidence=forecast.confidence,
            forecast=[
                {
                    "forecast_date": forecast.dates[i] if i < len(forecast.dates) else None,
                    "predicted_demand": forecast.predictions[i],
                    "lower_bound": forecast.lower_bound[i] if forecast.lower_bound and i < len(forecast.lower_bound) else None,
                    "upper_bound": forecast.upper_bound[i] if forecast.upper_bound and i < len(forecast.upper_bound) else None,
                }
                for i in range(len(forecast.predictions))
            ]
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


# =========================================================================
# Stockout Risk Assessment
# =========================================================================

@router.post(
    "/risk",
    response_model=StockoutRiskResponse,
    summary="Assess stockout risk for a hospital-medicine combination",
    description="Perform complete stockout risk assessment including days of supply, probability, and risk level."
)
async def assess_stockout_risk(
    request: ForecastRequest,
    current_user = Depends(get_current_user),
    forecasting_service: ForecastingService = Depends(get_forecasting_service)
):
    """
    Assess stockout risk.

    Args:
        request: Risk assessment request
        current_user: Authenticated user
        forecasting_service: Forecasting service

    Returns:
        StockoutRiskResponse with risk assessment
    """
    try:
        assessment = await forecasting_service.assess_stockout_risk(
            hospital_id=request.hospital_id,
            medicine_id=request.medicine_id,
            horizon_days=request.horizon_days,
            model=request.model
        )

        return StockoutRiskResponse(
            hospital_id=request.hospital_id,
            medicine_id=request.medicine_id,
            hospital_name=assessment.explanation.split(" at ")[1].split(":")[0] if " at " in assessment.explanation else "Unknown",
            medicine_name=assessment.explanation.split("for ")[1].split(" at ")[0] if "for " in assessment.explanation else "Unknown",
            current_stock=assessment.current_stock,
            safety_stock=assessment.safety_stock,
            average_daily_demand=assessment.average_daily_demand,
            days_of_supply=assessment.days_of_supply,
            stockout_date=assessment.stockout_date,
            stockout_probability=assessment.stockout_probability,
            risk_score=assessment.risk_score,
            risk_level=assessment.risk_level,
            confidence=assessment.confidence,
            recommended_action=assessment.recommended_action,
            explanation=assessment.explanation,
            forecast_horizon=assessment.forecast_horizon,
            generated_at=datetime.utcnow()
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.get(
    "/forecasts",
    response_model=ForecastPageResponse,
    summary="List stored forecasts for a hospital-medicine pair",
    description="Forecasts are computed deterministically from consumption history, so this "
    "lists forecasts for the filtered pair(s).",
)
async def list_forecasts(
    hospital_id: UUID = Query(..., description="Hospital UUID"),
    medicine_id: Optional[UUID] = Query(None, description="Medicine UUID; omitted = all medicines at hospital"),
    horizon_days: int = Query(30, ge=1, le=90),
    model: str = Query("ensemble", pattern="^(sma|wma|holt_winters|ensemble|arima)$"),
    history_days: int = Query(90, ge=30, le=365),
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    current_user = Depends(get_current_user),
    forecasting_service: ForecastingService = Depends(get_forecasting_service),
):
    try:
        if medicine_id is not None:
            forecast, _ = await forecasting_service.generate_forecast(
                hospital_id=hospital_id,
                medicine_id=medicine_id,
                horizon_days=horizon_days,
                model=model,
                history_days=history_days,
            )
            forecasts = [(medicine_id, forecast)]
        else:
            forecasts = [
                (mid, fc)
                for mid, fc, _ in await forecasting_service.forecast_all_medicines(
                    hospital_id=hospital_id, horizon_days=horizon_days, model=model
                )
            ]
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))

    def _to_response(medicine_uuid, fc) -> ForecastResponse:
        return ForecastResponse(
            hospital_id=hospital_id,
            medicine_id=medicine_uuid,
            hospital_name=fc.metadata.get("hospital_name", "Unknown"),
            medicine_name=fc.metadata.get("medicine_name", "Unknown"),
            model=model,
            model_weights=fc.model_weights,
            horizon_days=fc.horizon_days,
            history_days=fc.metadata.get("history_days", 0),
            generated_at=datetime.utcnow(),
            mae=fc.mae,
            confidence=fc.confidence,
            forecast=[
                {
                    "forecast_date": fc.dates[i],
                    "predicted_demand": fc.predictions[i],
                    "lower_bound": fc.lower_bound[i] if fc.lower_bound and i < len(fc.lower_bound) else None,
                    "upper_bound": fc.upper_bound[i] if fc.upper_bound and i < len(fc.upper_bound) else None,
                }
                for i in range(len(fc.predictions))
            ],
        )

    items = [_to_response(mid, fc) for mid, fc in forecasts]
    total = len(items)
    start = (page - 1) * size
    return ForecastPageResponse(
        data=items[start:start + size],
        meta=PaginationMeta(page=page, size=size, total=total, pages=(total + size - 1) // size),
    )


@router.get(
    "/forecasts/{forecast_id}",
    response_model=ForecastResponse,
    summary="Get a forecast by hospital/medicine pair",
    description="Path segment is '{hospital_id}:{medicine_id}' (or '{medicine_id}' using the "
    "only hospital available to the caller).",
)
async def get_forecast_by_id(
    forecast_id: str,
    horizon_days: int = Query(30, ge=1, le=90),
    model: str = Query("ensemble", pattern="^(sma|wma|holt_winters|ensemble|arima)$"),
    history_days: int = Query(90, ge=30, le=365),
    current_user = Depends(get_current_user),
    forecasting_service: ForecastingService = Depends(get_forecasting_service),
):
    parts = forecast_id.split(":")
    try:
        hospital_id = UUID(parts[0])
        medicine_id = UUID(parts[1])
    except (IndexError, ValueError):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="forecast_id must be '{hospital_id}:{medicine_id}'",
        )
    try:
        forecast, _ = await forecasting_service.generate_forecast(
            hospital_id=hospital_id,
            medicine_id=medicine_id,
            horizon_days=horizon_days,
            model=model,
            history_days=history_days,
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))
    return ForecastResponse(
        hospital_id=hospital_id,
        medicine_id=medicine_id,
        hospital_name=forecast.metadata.get("hospital_name", "Unknown"),
        medicine_name=forecast.metadata.get("medicine_name", "Unknown"),
        model=model,
        model_weights=forecast.model_weights,
        horizon_days=forecast.horizon_days,
        history_days=forecast.metadata.get("history_days", 0),
        generated_at=datetime.utcnow(),
        mae=forecast.mae,
        confidence=forecast.confidence,
        forecast=[
            {
                "forecast_date": forecast.dates[i],
                "predicted_demand": forecast.predictions[i],
                "lower_bound": forecast.lower_bound[i] if forecast.lower_bound and i < len(forecast.lower_bound) else None,
                "upper_bound": forecast.upper_bound[i] if forecast.upper_bound and i < len(forecast.upper_bound) else None,
            }
            for i in range(len(forecast.predictions))
        ],
    )


@router.get(
    "/stockout-risks",
    response_model=StockoutRiskPageResponse,
    summary="List stockout risk assessments at a hospital",
    description="Computes the current stockout risk for every medicine with inventory at the hospital.",
)
async def list_stockout_risks(
    hospital_id: UUID = Query(..., description="Hospital UUID"),
    horizon_days: int = Query(30, ge=1, le=90),
    model: str = Query("ensemble", pattern="^(sma|wma|holt_winters|ensemble|arima)$"),
    risk_threshold: int = Query(0, ge=0, le=100),
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    current_user = Depends(get_current_user),
    forecasting_service: ForecastingService = Depends(get_forecasting_service),
):
    try:
        assessments = await forecasting_service.assess_all_stockout_risks(
            hospital_id=hospital_id, horizon_days=horizon_days, model=model, risk_threshold=risk_threshold
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))
    items = [
        StockoutRiskResponse(
            hospital_id=getattr(a, "hospital_id", hospital_id),
            medicine_id=getattr(a, "medicine_id", UUID("00000000-0000-0000-0000-000000000000")),
            hospital_name=getattr(a, "hospital_name", "Unknown"),
            medicine_name=getattr(a, "medicine_name", "Unknown"),
            current_stock=a.current_stock,
            safety_stock=a.safety_stock,
            average_daily_demand=a.average_daily_demand,
            days_of_supply=a.days_of_supply,
            stockout_date=a.stockout_date,
            stockout_probability=a.stockout_probability,
            risk_score=a.risk_score,
            risk_level=a.risk_level,
            confidence=a.confidence,
            recommended_action=a.recommended_action,
            explanation=a.explanation,
            forecast_horizon=a.forecast_horizon,
            generated_at=datetime.utcnow(),
        )
        for a in assessments
    ]
    total = len(items)
    start = (page - 1) * size
    return StockoutRiskPageResponse(
        data=items[start:start + size],
        meta=PaginationMeta(page=page, size=size, total=total, pages=(total + size - 1) // size if total > 0 else 0),
    )


@router.get(
    "/network-summary",
    response_model=StockoutRiskListResponse,
    summary="Network-wide stockout risk summary",
    description="Runs a network risk assessment and returns the aggregate counts.",
)
async def get_network_risk_summary(
    horizon_days: int = Query(30, ge=1, le=90),
    model: str = Query("ensemble", pattern="^(sma|wma|holt_winters|ensemble|arima)$"),
    risk_threshold: int = Query(0, ge=0, le=100),
    current_user = Depends(get_current_user),
    forecasting_service: ForecastingService = Depends(get_forecasting_service),
):
    try:
        assessments = await forecasting_service.get_network_stockout_risks(
            horizon_days=horizon_days, model=model, risk_threshold=risk_threshold
        )
        now = datetime.utcnow()
        responses = [
            StockoutRiskResponse(
                hospital_id=getattr(a, "hospital_id", UUID("00000000-0000-0000-0000-000000000000")),
                medicine_id=getattr(a, "medicine_id", UUID("00000000-0000-0000-0000-000000000000")),
                hospital_name=getattr(a, "hospital_name", "Unknown"),
                medicine_name=getattr(a, "medicine_name", "Unknown"),
                current_stock=a.current_stock,
                safety_stock=a.safety_stock,
                average_daily_demand=a.average_daily_demand,
                days_of_supply=a.days_of_supply,
                stockout_date=a.stockout_date,
                stockout_probability=a.stockout_probability,
                risk_score=a.risk_score,
                risk_level=a.risk_level,
                confidence=a.confidence,
                recommended_action=a.recommended_action,
                explanation=a.explanation,
                forecast_horizon=a.forecast_horizon,
                generated_at=now,
            )
            for a in assessments
        ]
        critical_count = sum(1 for a in assessments if a.risk_level == "CRITICAL")
        high_count = sum(1 for a in assessments if a.risk_level == "HIGH")
        return StockoutRiskListResponse(
            hospital_id=None,
            horizon_days=horizon_days,
            model=model,
            generated_at=now,
            total_assessments=len(assessments),
            critical_count=critical_count,
            high_count=high_count,
            assessments=responses[:50],
            top_risks=responses[:10],
        )
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.get(
    "/critical-shortages",
    response_model=PaginatedResponse[CriticalAlertResponse],
    summary="Critical shortages, paginated",
)
async def list_critical_shortages(
    horizon_days: int = Query(30, ge=1, le=90),
    model: str = Query("ensemble", pattern="^(sma|wma|holt_winters|ensemble|arima)$"),
    risk_threshold: int = Query(40, ge=0, le=100),
    limit: Optional[int] = Query(None, ge=1, le=100),
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    current_user = Depends(get_current_user),
    forecasting_service: ForecastingService = Depends(get_forecasting_service),
):
    alerts = await get_critical_alerts(
        horizon_days=horizon_days,
        model=model,
        risk_threshold=risk_threshold,
        current_user=current_user,
        forecasting_service=forecasting_service,
    )
    items = alerts[:limit] if limit else alerts
    total = len(items)
    start = (page - 1) * size
    return PaginatedResponse[CriticalAlertResponse](
        data=items[start:start + size],
        meta=PaginationMeta(page=page, size=size, total=total, pages=(total + size - 1) // size),
    )


@router.post(
    "/risk/batch",
    response_model=StockoutRiskListResponse,
    summary="Assess stockout risk for all medicines at a hospital",
    description="Get stockout risk assessments for all medicines with inventory at a hospital."
)
async def assess_batch_risk(
    request: BatchForecastRequest,
    current_user = Depends(get_current_user),
    forecasting_service: ForecastingService = Depends(get_forecasting_service)
):
    """
    Assess stockout risk for all medicines at a hospital.

    Args:
        request: Batch risk assessment request
        current_user: Authenticated user
        forecasting_service: Forecasting service

    Returns:
        StockoutRiskListResponse with all assessments
    """
    try:
        assessments = await forecasting_service.assess_all_stockout_risks(
            hospital_id=request.hospital_id,
            horizon_days=request.horizon_days,
            model=request.model,
            risk_threshold=request.risk_threshold
        )

        hospital = None
        from app.models.hospital import Hospital
        from sqlalchemy import select
        result = await forecasting_service.db.execute(
            select(Hospital).where(Hospital.id == request.hospital_id)
        )
        hospital = result.scalar_one_or_none()

        risk_responses = []
        critical_count = 0
        high_count = 0

        for assessment in assessments:
            if assessment.risk_level == "CRITICAL":
                critical_count += 1
            elif assessment.risk_level == "HIGH":
                high_count += 1

            risk_responses.append(StockoutRiskResponse(
                hospital_id=getattr(assessment, "hospital_id", request.hospital_id),
                medicine_id=getattr(assessment, "medicine_id", UUID("00000000-0000-0000-0000-000000000000")),
                hospital_name=getattr(assessment, "hospital_name", hospital.name if hospital else "Unknown"),
                medicine_name=getattr(assessment, "medicine_name", "Unknown"),
                current_stock=assessment.current_stock,
                safety_stock=assessment.safety_stock,
                average_daily_demand=assessment.average_daily_demand,
                days_of_supply=assessment.days_of_supply,
                stockout_date=assessment.stockout_date,
                stockout_probability=assessment.stockout_probability,
                risk_score=assessment.risk_score,
                risk_level=assessment.risk_level,
                confidence=assessment.confidence,
                recommended_action=assessment.recommended_action,
                explanation=assessment.explanation,
                forecast_horizon=assessment.forecast_horizon,
                generated_at=datetime.utcnow()
            ))

        return StockoutRiskListResponse(
            hospital_id=request.hospital_id,
            horizon_days=request.horizon_days,
            model=request.model,
            generated_at=datetime.utcnow(),
            total_assessments=len(assessments),
            critical_count=critical_count,
            high_count=high_count,
            assessments=risk_responses
        )
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.get(
    "/risk/{hospital_id}/{medicine_id}",
    response_model=StockoutRiskResponse,
    summary="Get stockout risk assessment (GET endpoint)",
    description="Get stockout risk assessment using query parameters."
)
async def get_stockout_risk(
    hospital_id: UUID,
    medicine_id: UUID,
    horizon_days: int = Query(30, ge=1, le=90),
    model: str = Query("ensemble", pattern="^(sma|wma|holt_winters|ensemble|arima)$"),
    current_user = Depends(get_current_user),
    forecasting_service: ForecastingService = Depends(get_forecasting_service)
):
    """
    Get stockout risk assessment via GET request.

    Args:
        hospital_id: Hospital UUID
        medicine_id: Medicine UUID
        horizon_days: Forecast horizon
        model: Forecasting model
        current_user: Authenticated user
        forecasting_service: Forecasting service

    Returns:
        StockoutRiskResponse
    """
    try:
        assessment = await forecasting_service.assess_stockout_risk(
            hospital_id=hospital_id,
            medicine_id=medicine_id,
            horizon_days=horizon_days,
            model=model
        )

        return StockoutRiskResponse(
            hospital_id=hospital_id,
            medicine_id=medicine_id,
            hospital_name=assessment.explanation.split(" at ")[1].split(":")[0] if " at " in assessment.explanation else "Unknown",
            medicine_name=assessment.explanation.split("for ")[1].split(" at ")[0] if "for " in assessment.explanation else "Unknown",
            current_stock=assessment.current_stock,
            safety_stock=assessment.safety_stock,
            average_daily_demand=assessment.average_daily_demand,
            days_of_supply=assessment.days_of_supply,
            stockout_date=assessment.stockout_date,
            stockout_probability=assessment.stockout_probability,
            risk_score=assessment.risk_score,
            risk_level=assessment.risk_level,
            confidence=assessment.confidence,
            recommended_action=assessment.recommended_action,
            explanation=assessment.explanation,
            forecast_horizon=assessment.forecast_horizon,
            generated_at=datetime.utcnow()
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


# =========================================================================
# Critical Alerts
# =========================================================================

@router.get(
    "/alerts/critical",
    response_model=List[CriticalAlertResponse],
    summary="Get critical stockout alerts across the network",
    description="Get all medicines with CRITICAL risk score across the entire hospital network."
)
async def get_critical_alerts(
    horizon_days: int = Query(30, ge=1, le=90),
    model: str = Query("ensemble", pattern="^(sma|wma|holt_winters|ensemble|arima)$"),
    risk_threshold: int = Query(80, ge=0, le=100),
    current_user = Depends(get_current_user),
    forecasting_service: ForecastingService = Depends(get_forecasting_service)
):
    """
    Get critical stockout alerts across the network.
    """
    try:
        assessments = await forecasting_service.get_network_stockout_risks(
            horizon_days=horizon_days,
            model=model,
            risk_threshold=risk_threshold
        )

        alerts = []
        for assessment in assessments:
            if assessment.risk_score >= risk_threshold:
                alerts.append(CriticalAlertResponse(
                    hospital_id=getattr(assessment, "hospital_id", UUID("00000000-0000-0000-0000-000000000000")),
                    medicine_id=getattr(assessment, "medicine_id", UUID("00000000-0000-0000-0000-000000000000")),
                    hospital_name=getattr(assessment, "hospital_name", "Unknown"),
                    medicine_name=getattr(assessment, "medicine_name", "Unknown"),
                    risk_score=assessment.risk_score,
                    risk_level=assessment.risk_level,
                    days_of_supply=assessment.days_of_supply,
                    stockout_date=assessment.stockout_date,
                    stockout_probability=assessment.stockout_probability,
                    current_stock=assessment.current_stock,
                    safety_stock=assessment.safety_stock,
                    recommended_action=assessment.recommended_action,
                    generated_at=datetime.utcnow()
                ))

        return alerts
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.get(
    "/alerts/hospital/{hospital_id}",
    response_model=List[CriticalAlertResponse],
    summary="Get critical alerts for a specific hospital",
    description="Get all medicines with CRITICAL/HIGH risk score for a specific hospital."
)
async def get_hospital_critical_alerts(
    hospital_id: UUID,
    horizon_days: int = Query(30, ge=1, le=90),
    model: str = Query("ensemble", pattern="^(sma|wma|holt_winters|ensemble|arima)$"),
    risk_threshold: int = Query(60, ge=0, le=100),
    current_user = Depends(get_current_user),
    forecasting_service: ForecastingService = Depends(get_forecasting_service)
):
    """
    Get critical alerts for a specific hospital.

    Args:
        hospital_id: Hospital UUID
        horizon_days: Forecast horizon
        model: Forecasting model
        risk_threshold: Minimum risk score
        current_user: Authenticated user
        forecasting_service: Forecasting service

    Returns:
        List of critical alerts for the hospital
    """
    try:
        assessments = await forecasting_service.assess_all_stockout_risks(
            hospital_id=hospital_id,
            horizon_days=horizon_days,
            model=model,
            risk_threshold=risk_threshold
        )

        alerts = []
        for assessment in assessments:
            if assessment.risk_score >= risk_threshold:
                alerts.append(CriticalAlertResponse(
                    hospital_id=hospital_id,
                    medicine_id=UUID("00000000-0000-0000-0000-000000000000"),
                    hospital_name=assessment.explanation.split(" at ")[-1].split(":")[0] if " at " in assessment.explanation else "Unknown",
                    medicine_name=assessment.explanation.split("for ")[1].split(" at ")[0] if "for " in assessment.explanation else "Unknown",
                    risk_score=assessment.risk_score,
                    risk_level=assessment.risk_level,
                    days_of_supply=assessment.days_of_supply,
                    stockout_date=assessment.stockout_date,
                    stockout_probability=assessment.stockout_probability,
                    current_stock=assessment.current_stock,
                    safety_stock=assessment.safety_stock,
                    recommended_action=assessment.recommended_action,
                    generated_at=datetime.utcnow()
                ))

        return alerts
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


# =========================================================================
# Model Comparison
# =========================================================================

@router.get(
    "/compare/{hospital_id}/{medicine_id}",
    response_model=ModelComparisonResponse,
    summary="Compare forecasting models",
    description="Compare performance of different forecasting models on holdout data."
)
async def compare_models(
    hospital_id: UUID,
    medicine_id: UUID,
    horizon_days: int = Query(30, ge=1, le=90),
    current_user = Depends(get_current_user),
    forecasting_service: ForecastingService = Depends(get_forecasting_service)
):
    """
    Compare forecasting models.

    Args:
        hospital_id: Hospital UUID
        medicine_id: Medicine UUID
        horizon_days: Forecast horizon
        current_user: Authenticated user
        forecasting_service: Forecasting service

    Returns:
        ModelComparisonResponse with model performance metrics
    """
    try:
        comparisons = await forecasting_service.compare_models(
            hospital_id=hospital_id,
            medicine_id=medicine_id,
            horizon_days=horizon_days
        )

        # Get names
        from app.models.hospital import Hospital
        from app.models.medicine import Medicine
        from sqlalchemy import select

        hospital_result = await forecasting_service.db.execute(
            select(Hospital).where(Hospital.id == hospital_id)
        )
        hospital = hospital_result.scalar_one_or_none()

        medicine_result = await forecasting_service.db.execute(
            select(Medicine).where(Medicine.id == medicine_id)
        )
        medicine = medicine_result.scalar_one_or_none()

        evaluation = await forecasting_service.evaluate_models(hospital_id, medicine_id)

        return ModelComparisonResponse(
            hospital_id=hospital_id,
            medicine_id=medicine_id,
            hospital_name=hospital.name if hospital else "Unknown",
            medicine_name=f"{medicine.generic_name} {medicine.strength} {medicine.form}" if medicine else "Unknown",
            holdout_days=evaluation["holdout_days"],
            train_days=evaluation["train_days"],
            best_model=evaluation["best_model"],
            comparisons=comparisons,
            generated_at=datetime.utcnow()
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


# =========================================================================
# Explanation
# =========================================================================

@router.get(
    "/explain/{hospital_id}/{medicine_id}",
    response_model=ForecastExplanationResponse,
    summary="Get forecast explanation",
    description="Generate human-readable explanation for a forecast and risk assessment."
)
async def get_forecast_explanation(
    hospital_id: UUID,
    medicine_id: UUID,
    horizon_days: int = Query(30, ge=1, le=90),
    model: str = Query("ensemble", pattern="^(sma|wma|holt_winters|ensemble|arima)$"),
    current_user = Depends(get_current_user),
    forecasting_service: ForecastingService = Depends(get_forecasting_service)
):
    """
    Get forecast explanation.

    Args:
        hospital_id: Hospital UUID
        medicine_id: Medicine UUID
        horizon_days: Forecast horizon
        model: Forecasting model
        current_user: Authenticated user
        forecasting_service: Forecasting service

    Returns:
        ForecastExplanationResponse with explanation text
    """
    try:
        explanation = await forecasting_service.generate_forecast_explanation(
            hospital_id=hospital_id,
            medicine_id=medicine_id,
            horizon_days=horizon_days,
            model=model
        )

        # Get names
        from app.models.hospital import Hospital
        from app.models.medicine import Medicine
        from sqlalchemy import select

        hospital_result = await forecasting_service.db.execute(
            select(Hospital).where(Hospital.id == hospital_id)
        )
        hospital = hospital_result.scalar_one_or_none()

        medicine_result = await forecasting_service.db.execute(
            select(Medicine).where(Medicine.id == medicine_id)
        )
        medicine = medicine_result.scalar_one_or_none()

        return ForecastExplanationResponse(
            hospital_id=hospital_id,
            medicine_id=medicine_id,
            hospital_name=hospital.name if hospital else "Unknown",
            medicine_name=f"{medicine.generic_name} {medicine.strength} {medicine.form}" if medicine else "Unknown",
            explanation=explanation,
            generated_at=datetime.utcnow()
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))