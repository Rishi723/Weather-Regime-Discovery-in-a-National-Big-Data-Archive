"""
backend/app/routers/health.py — Health Check Endpoint
"""

from datetime import datetime, timezone

from fastapi import APIRouter

from backend.app.core.config import APP_VERSION, validate_required_artifacts
from backend.app.schemas.responses import HealthResponse, ArtifactStatus

router = APIRouter(tags=["Health"])


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="Server health check",
    description="Returns server status and data artifact availability.",
)
async def health_check():
    artifacts = validate_required_artifacts()
    all_ok = all(artifacts.values())

    return HealthResponse(
        status="healthy" if all_ok else "degraded",
        version=APP_VERSION,
        data_artifacts=ArtifactStatus(**artifacts),
        timestamp=datetime.now(timezone.utc).isoformat(),
    )
