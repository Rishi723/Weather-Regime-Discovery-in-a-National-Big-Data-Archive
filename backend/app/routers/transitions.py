"""
backend/app/routers/transitions.py — Transition Analysis Endpoint
"""

from fastapi import APIRouter, HTTPException

from backend.app.core.config import PRIMARY_K
from backend.app.core.data_loader import DataCache
from backend.app.schemas.responses import TransitionResponse

router = APIRouter(prefix="/regimes", tags=["Transitions"])


@router.get(
    "/transitions",
    response_model=TransitionResponse,
    summary="Regime transition matrix",
    description=(
        "Returns the daily regime transition probability matrix, "
        "diagonal persistence values, and mean regime run durations."
    ),
)
async def get_transitions():
    cache = DataCache.get()
    result = cache.get_transition_matrix()

    if not result:
        raise HTTPException(
            status_code=503,
            detail="Transition data not available.",
        )

    return TransitionResponse(
        model_id=f"Approach_A_KMeans_K{PRIMARY_K}",
        **result,
    )
