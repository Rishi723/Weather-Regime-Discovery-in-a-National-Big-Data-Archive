"""
backend/app/routers/models.py — Model Performance Endpoints (PCA and Clustering Metrics)
"""

from fastapi import APIRouter, HTTPException, Query

from backend.app.core.data_loader import DataCache
from backend.app.schemas.responses import PCAResponse, PCAApproachSummary, MetricsResponse

router = APIRouter(prefix="/models", tags=["Models"])


@router.get(
    "/pca",
    response_model=PCAResponse,
    summary="PCA decomposition summary",
    description=(
        "Returns explained variance ratios, cumulative variance, EOF1 dominance, "
        "and PCA component targets for both anomaly approaches."
    ),
)
async def get_pca():
    cache = DataCache.get()
    summary = cache.get_pca_summary()

    if not summary:
        raise HTTPException(
            status_code=503,
            detail="PCA data not available.",
        )

    approach_a_data = summary.get("approach_a")
    approach_b_data = summary.get("approach_b")

    return PCAResponse(
        approach_a=PCAApproachSummary(**approach_a_data) if approach_a_data else None,
        approach_b=PCAApproachSummary(**approach_b_data) if approach_b_data else None,
        core_vars=summary.get("core_vars", []),
        time_range=summary.get("time_range"),
    )


@router.get(
    "/metrics",
    response_model=MetricsResponse,
    summary="Clustering evaluation metrics",
    description=(
        "Returns the primary model metrics and optionally all 192 experiment metrics. "
        "Use include_all=true to retrieve the full comparison table."
    ),
)
async def get_metrics(
    include_all: bool = Query(
        False,
        description="Include all 192 experiment metrics in the response.",
    ),
):
    cache = DataCache.get()

    primary = cache.get_primary_model_metrics()
    total = len(cache.metrics_df) if cache.metrics_df is not None else 0

    all_experiments = None
    if include_all:
        all_experiments = cache.get_all_metrics()

    return MetricsResponse(
        primary_model=primary,
        total_experiments=total,
        all_experiments=all_experiments,
    )
