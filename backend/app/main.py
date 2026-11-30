"""
backend/app/main.py — FastAPI Application Entry Point
=====================================================
SIH26069 Weather Regime Discovery API

Serves five-year (2021-2025) ERA5 weather regime discovery results
through REST endpoints. Reads existing scientific artifacts at startup
without re-running expensive computations.
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from backend.app.core.config import (
    APP_TITLE,
    APP_VERSION,
    APP_DESCRIPTION,
    CORS_ORIGINS,
    CLUSTERING_FIGURES_DIR,
    PCA_FIGURES_DIR,
    EDA_FIGURES_DIR,
    REGIME_FIGURES_DIR,
)
from backend.app.core.data_loader import DataCache
from backend.app.routers import health, dataset, regimes, daily, transitions, composites, models

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan handler.
    Loads the singleton data cache at startup. Releases at shutdown.
    """
    logger.info("Starting data cache initialization...")
    cache = DataCache.get()
    try:
        cache.initialize()
        logger.info(
            "Data cache initialized: %d assignments, %d metrics rows, PCA loaded.",
            len(cache.assignments_df) if cache.assignments_df is not None else 0,
            len(cache.metrics_df) if cache.metrics_df is not None else 0,
        )
    except FileNotFoundError as e:
        logger.error("Required artifact missing: %s", e)
        logger.warning("Server starting in DEGRADED mode — some endpoints will return 503.")

    yield

    logger.info("Shutting down — releasing data cache.")


# ---------------------------------------------------------------------------
# Application factory
# ---------------------------------------------------------------------------
app = FastAPI(
    title=APP_TITLE,
    version=APP_VERSION,
    description=APP_DESCRIPTION,
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS middleware — development configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# Register routers
# ---------------------------------------------------------------------------
app.include_router(health.router, prefix="/api")
app.include_router(dataset.router, prefix="/api")
app.include_router(regimes.router, prefix="/api")
app.include_router(daily.router, prefix="/api")
app.include_router(transitions.router, prefix="/api")
app.include_router(composites.router, prefix="/api")
app.include_router(models.router, prefix="/api")


# ---------------------------------------------------------------------------
# Static figure endpoints — serve pre-rendered PNGs
# ---------------------------------------------------------------------------
@app.get("/api/figures/clustering/{filename}", tags=["Figures"])
async def get_clustering_figure(filename: str):
    """Serve a pre-rendered clustering figure."""
    # Security: only allow .png files, no path traversal
    if not filename.endswith(".png") or "/" in filename or "\\" in filename or ".." in filename:
        from fastapi import HTTPException
        raise HTTPException(status_code=400, detail="Invalid filename.")
    path = CLUSTERING_FIGURES_DIR / filename
    if not path.is_file():
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail=f"Figure not found: {filename}")
    return FileResponse(path, media_type="image/png")


@app.get("/api/figures/pca/{filename}", tags=["Figures"])
async def get_pca_figure(filename: str):
    """Serve a pre-rendered PCA figure."""
    if not filename.endswith(".png") or "/" in filename or "\\" in filename or ".." in filename:
        from fastapi import HTTPException
        raise HTTPException(status_code=400, detail="Invalid filename.")
    path = PCA_FIGURES_DIR / filename
    if not path.is_file():
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail=f"Figure not found: {filename}")
    return FileResponse(path, media_type="image/png")


@app.get("/api/figures/eda/{filename}", tags=["Figures"])
async def get_eda_figure(filename: str):
    """Serve a pre-rendered EDA figure."""
    if not filename.endswith(".png") or "/" in filename or "\\" in filename or ".." in filename:
        from fastapi import HTTPException
        raise HTTPException(status_code=400, detail="Invalid filename.")
    path = EDA_FIGURES_DIR / filename
    if not path.is_file():
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail=f"Figure not found: {filename}")
    return FileResponse(path, media_type="image/png")


# ---------------------------------------------------------------------------
# Root redirect
# ---------------------------------------------------------------------------
@app.get("/", include_in_schema=False)
async def root():
    return {
        "message": "SIH26069 Weather Regime Discovery API",
        "docs": "/docs",
        "health": "/api/health",
    }
