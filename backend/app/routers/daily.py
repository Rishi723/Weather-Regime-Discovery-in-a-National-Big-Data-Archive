"""
backend/app/routers/daily.py — Daily Lookup Endpoint
"""

from datetime import date

from fastapi import APIRouter, HTTPException, Query

from backend.app.core.config import VARIABLE_UNITS, FEATURES_DAILY
from backend.app.core.data_loader import DataCache
from backend.app.schemas.responses import (
    DailyResponse,
    PrimaryRegimeInfo,
    DailyWeatherResponse,
    WeatherIndicator,
)

router = APIRouter(tags=["Daily"])


@router.get(
    "/daily/{target_date}",
    response_model=DailyResponse,
    summary="Daily regime lookup",
    description=(
        "Returns the weather regime assignment for a specific date, "
        "including the primary model label and all 36 experiment labels."
    ),
)
async def get_daily(target_date: date):
    # Validate date range
    if target_date < date(2021, 1, 1) or target_date > date(2025, 12, 31):
        raise HTTPException(
            status_code=400,
            detail=(
                f"Date {target_date} is outside the analysis period "
                f"(2021-01-01 to 2025-12-31)."
            ),
        )

    cache = DataCache.get()
    result = cache.get_daily_assignment(target_date)

    if result is None:
        raise HTTPException(
            status_code=404,
            detail=f"No data found for date {target_date}.",
        )

    return DailyResponse(
        date=result["date"],
        year=result["year"],
        month=result["month"],
        season=result["season"],
        primary_regime=PrimaryRegimeInfo(**result["primary_regime"]),
        all_experiments=result["all_experiments"],
    )


@router.get(
    "/daily/{target_date}/weather",
    response_model=DailyWeatherResponse,
    summary="Daily domain weather summary",
    description=(
        "Returns area-weighted daily weather characteristics (temperature, humidity, "
        "rainfall, wind speed, sea-level pressure) and tercile classifications "
        "(Low / Moderate / High) for a specific observation date."
    ),
)
async def get_daily_weather(target_date: date):
    if target_date < date(2021, 1, 1) or target_date > date(2025, 12, 31):
        raise HTTPException(
            status_code=400,
            detail=(
                f"Date {target_date} is outside the analysis period "
                f"(2021-01-01 to 2025-12-31)."
            ),
        )

    cache = DataCache.get()
    summary = cache.get_daily_weather_summary(target_date)

    if summary is None:
        raise HTTPException(
            status_code=404,
            detail=f"No data found for date {target_date}.",
        )

    return DailyWeatherResponse(
        date=summary["date"],
        month_label=summary["month_label"],
        month_days=summary["month_days"],
        regime_id=summary["regime_id"],
        regime_name=summary["regime_name"],
        available=summary["available"],
        spatial_scope=summary["spatial_scope"],
        classification_method=summary["classification_method"],
        reference_days=summary["reference_days"],
        indicators=[WeatherIndicator(**ind) for ind in summary["indicators"]],
    )
