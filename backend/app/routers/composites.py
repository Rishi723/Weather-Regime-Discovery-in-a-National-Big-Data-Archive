"""
backend/app/routers/composites.py — Composite Spatial Data Endpoints
"""

import numpy as np
from fastapi import APIRouter, HTTPException

from backend.app.core.config import (
    PRIMARY_K,
    REGIME_NAMES,
    VARIABLE_UNITS,
    FEATURES_DAILY,
)
from backend.app.core.data_loader import DataCache, _sanitize_array
from backend.app.schemas.responses import (
    CompositeResponse,
    CompositeVariableData,
    CompositeListResponse,
)

router = APIRouter(prefix="/regimes", tags=["Composites"])


@router.get(
    "/composites",
    response_model=CompositeListResponse,
    summary="List available composite models",
    description="Returns a list of model IDs for which physical composites are available.",
)
async def list_composites():
    cache = DataCache.get()
    models = cache.list_available_composites()
    return CompositeListResponse(available_models=models)


@router.get(
    "/{regime_id}/composites",
    response_model=CompositeResponse,
    summary="Regime physical composites",
    description=(
        "Returns the absolute and anomaly spatial composites for a specific regime. "
        "Each variable has a (125 x 121) grid over India."
    ),
)
async def get_regime_composites(
    regime_id: int,
    model: str = "Approach_A_KMeans_K4",
):
    # Validate regime_id
    if regime_id < 0 or regime_id >= PRIMARY_K:
        raise HTTPException(
            status_code=400,
            detail=(
                f"Invalid regime_id={regime_id}. "
                f"Valid range: 0 to {PRIMARY_K - 1}."
            ),
        )

    cache = DataCache.get()
    data = cache.get_composite_data(model)

    if data is None:
        raise HTTPException(
            status_code=404,
            detail=f"Composite data not found for model '{model}'.",
        )

    # Build per-variable composites
    lats = data["lats"].tolist() if isinstance(data["lats"], np.ndarray) else data["lats"]
    lons = data["lons"].tolist() if isinstance(data["lons"], np.ndarray) else data["lons"]

    variables = {}
    # Iterate through all available variables in the NPZ
    for var_name in FEATURES_DAILY:
        abs_key = f"abs_{var_name}"
        anom_key = f"anom_{var_name}"

        if abs_key in data and anom_key in data:
            abs_arr = data[abs_key]
            anom_arr = data[anom_key]

            # Extract the specific regime slice: shape (125, 121)
            if abs_arr.ndim == 3 and regime_id < abs_arr.shape[0]:
                variables[var_name] = CompositeVariableData(
                    absolute=_sanitize_array(abs_arr[regime_id]),
                    anomaly=_sanitize_array(anom_arr[regime_id]),
                    unit=VARIABLE_UNITS.get(var_name, ""),
                )

    regime_name, _ = REGIME_NAMES.get(regime_id, (f"Regime {regime_id}", "Unknown"))

    return CompositeResponse(
        model_id=model,
        regime_id=regime_id,
        regime_name=regime_name,
        lats=lats,
        lons=lons,
        variables=variables,
    )
