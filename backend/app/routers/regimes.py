"""
backend/app/routers/regimes.py — Regime Endpoints
"""

from fastapi import APIRouter, HTTPException

from backend.app.core.config import (
    PRIMARY_LABEL_COLUMN,
    PRIMARY_K,
    REGIME_NAMES,
    TOTAL_DAYS,
)
from backend.app.core.data_loader import DataCache
from backend.app.schemas.responses import (
    RegimeListResponse,
    RegimeInfo,
    RegimeDistributionResponse,
)

router = APIRouter(prefix="/regimes", tags=["Regimes"])


@router.get(
    "",
    response_model=RegimeListResponse,
    summary="List weather regimes",
    description="Returns the four identified weather regimes for the primary model.",
)
async def list_regimes():
    cache = DataCache.get()
    dist = cache.get_regime_distribution()

    if not dist or "regimes" not in dist:
        raise HTTPException(
            status_code=503,
            detail="Regime distribution data not available. Data cache may not be initialized.",
        )

    return RegimeListResponse(
        model_id=f"Approach_A_KMeans_K{PRIMARY_K}",
        n_regimes=PRIMARY_K,
        total_days=TOTAL_DAYS,
        regimes=[RegimeInfo(**r) for r in dist["regimes"]],
    )


@router.get(
    "/distribution",
    response_model=RegimeDistributionResponse,
    summary="Regime population distribution",
    description=(
        "Returns regime population counts, percentages, yearly breakdown, "
        "and seasonal breakdown for the primary model."
    ),
)
async def get_distribution():
    cache = DataCache.get()
    dist = cache.get_regime_distribution()

    if not dist:
        raise HTTPException(
            status_code=503,
            detail="Regime distribution data not available.",
        )

    return RegimeDistributionResponse(
        model_id=f"Approach_A_KMeans_K{PRIMARY_K}",
        total_days=dist["total_days"],
        n_regimes=dist["n_regimes"],
        regimes=[RegimeInfo(**r) for r in dist["regimes"]],
        yearly_distribution=dist["yearly_distribution"],
        seasonal_distribution=dist["seasonal_distribution"],
    )
