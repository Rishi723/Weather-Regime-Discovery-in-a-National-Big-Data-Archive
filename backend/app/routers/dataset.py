"""
backend/app/routers/dataset.py — Dataset Information Endpoint
"""

from fastapi import APIRouter

from backend.app.core.config import (
    DOMAIN,
    YEARS,
    TOTAL_DAYS,
    FEATURES_DAILY,
    FEATURES_CORE_PCA,
    PRIMARY_APPROACH,
    PRIMARY_ALGORITHM,
    PRIMARY_K,
    PRIMARY_N_COMPONENTS,
    PRIMARY_LABEL_COLUMN,
)
from backend.app.schemas.responses import (
    DatasetResponse,
    DomainInfo,
    TimeRangeInfo,
    PrimaryModelInfo,
)

router = APIRouter(tags=["Dataset"])


@router.get(
    "/dataset",
    response_model=DatasetResponse,
    summary="Dataset overview",
    description="Returns project metadata, spatial domain, time range, and variable inventory.",
)
async def get_dataset():
    return DatasetResponse(
        project_name="Weather Regime Discovery in a National Big Data Archive",
        problem_id="SIH26069",
        organization="Ministry of Earth Sciences (MoES)",
        domain=DomainInfo(**DOMAIN),
        time_range=TimeRangeInfo(
            start="2021-01-01",
            end="2025-12-31",
            total_days=TOTAL_DAYS,
            years=YEARS,
        ),
        variables_daily=FEATURES_DAILY,
        variables_core_pca=FEATURES_CORE_PCA,
        primary_model=PrimaryModelInfo(
            approach=PRIMARY_APPROACH,
            algorithm=PRIMARY_ALGORITHM,
            k_clusters=PRIMARY_K,
            n_components=PRIMARY_N_COMPONENTS,
            label_column=PRIMARY_LABEL_COLUMN,
        ),
    )
