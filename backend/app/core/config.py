"""
backend/app/core/config.py — Backend Configuration
===================================================
Centralized path resolution and application settings.
Reads from existing project configuration files.
All paths are absolute and working-directory independent.
"""

from pathlib import Path
from functools import lru_cache

import yaml

# ---------------------------------------------------------------------------
# Anchored paths — resolved from THIS file's location, never from cwd
# ---------------------------------------------------------------------------
_THIS_DIR = Path(__file__).resolve().parent          # backend/app/core/
_APP_DIR = _THIS_DIR.parent                          # backend/app/
_BACKEND_DIR = _APP_DIR.parent                       # backend/
PROJECT_ROOT = _BACKEND_DIR.parent                   # Weather_Regime_Discovery/

CONFIGS_DIR = PROJECT_ROOT / "configs"

# ---------------------------------------------------------------------------
# External archive root (Drive D:)
# ---------------------------------------------------------------------------
ARCHIVE_ROOT = Path(r"D:\ERA5_Raw_Archive")
PROCESSED_DIR = ARCHIVE_ROOT / "processed"
CLUSTERING_DIR = PROCESSED_DIR / "clustering_2021_2025"

# ---------------------------------------------------------------------------
# Artifact paths — exact locations verified during Phase 10A inspection
# ---------------------------------------------------------------------------
ASSIGNMENTS_CSV = CLUSTERING_DIR / "assignments" / "cluster_assignments_2021_2025.csv"
METRICS_CSV = CLUSTERING_DIR / "metrics" / "multi_year_clustering_metrics_summary.csv"
COMPOSITES_DIR = CLUSTERING_DIR / "composites"
CLUSTERING_FIGURES_DIR = CLUSTERING_DIR / "figures"
CLUSTERING_MODELS_PKL = CLUSTERING_DIR / "models" / "all_fitted_clustering_models_2021_2025.pkl"

PCA_PKL = PROJECT_ROOT / "models" / "pca_models_and_scores_2021_2025.pkl"
PCA_FIGURES_DIR = PROJECT_ROOT / "reports" / "pca_2021_2025"
EDA_FIGURES_DIR = PROJECT_ROOT / "outputs" / "eda"
REGIME_FIGURES_DIR = PROJECT_ROOT / "outputs" / "regime_discovery"

# ---------------------------------------------------------------------------
# Primary scientific model — from Phase 9 / 9B audit
# ---------------------------------------------------------------------------
PRIMARY_APPROACH = "Approach_A"
PRIMARY_ALGORITHM = "K-Means"
PRIMARY_K = 4
PRIMARY_N_COMPONENTS = 12
PRIMARY_LABEL_COLUMN = "appA_K-Means_k4"
PRIMARY_COMPOSITE_FILE = "physical_composites_Approach_A_KMeans_K4.npz"

# Regime interpretations from Phase 9B independent audit
# Mapping: cluster_index -> (name, dominant_season)
REGIME_NAMES = {
    0: ("Post-Monsoon", "Post-Monsoon (OND)"),
    1: ("Southwest Monsoon", "Southwest Monsoon (JJAS)"),
    2: ("Winter", "Winter (JF)"),
    3: ("Pre-Monsoon", "Pre-Monsoon (MAM)"),
}

# ---------------------------------------------------------------------------
# Domain configuration
# ---------------------------------------------------------------------------
DOMAIN = {
    "north": 37.0,
    "south": 6.0,
    "west": 68.0,
    "east": 98.0,
    "resolution_deg": 0.25,
    "lat_points": 125,
    "lon_points": 121,
    "total_spatial_points": 15125,
}

YEARS = list(range(2021, 2026))
TOTAL_DAYS = 1826

# IMD Season definitions
IMD_SEASONS = {
    "Winter (JF)": [1, 2],
    "Pre-Monsoon (MAM)": [3, 4, 5],
    "Southwest Monsoon (JJAS)": [6, 7, 8, 9],
    "Post-Monsoon (OND)": [10, 11, 12],
}

# ---------------------------------------------------------------------------
# Variables
# ---------------------------------------------------------------------------
FEATURES_DAILY = [
    "temperature_mean", "temperature_min", "temperature_max",
    "dewpoint_mean", "relative_humidity_mean", "precipitation_total_mm",
    "wind_speed_mean", "wind_u_mean", "wind_v_mean",
    "mean_sea_level_pressure_hpa", "cloud_cover_mean",
]

FEATURES_CORE_PCA = [
    "temperature_mean", "relative_humidity_mean", "precipitation_total_mm",
    "wind_u_mean", "wind_v_mean", "mean_sea_level_pressure_hpa",
]

# Physical units for variables
VARIABLE_UNITS = {
    "temperature_mean": "K",
    "temperature_min": "K",
    "temperature_max": "K",
    "dewpoint_mean": "K",
    "relative_humidity_mean": "%",
    "precipitation_total_mm": "mm/day",
    "wind_speed_mean": "m/s",
    "wind_u_mean": "m/s",
    "wind_v_mean": "m/s",
    "mean_sea_level_pressure_hpa": "hPa",
    "cloud_cover_mean": "fraction",
}

# ---------------------------------------------------------------------------
# Application settings
# ---------------------------------------------------------------------------
APP_TITLE = "SIH26069 Weather Regime Discovery API"
APP_VERSION = "1.0.0"
APP_DESCRIPTION = (
    "REST API serving five-year (2021-2025) ERA5 weather regime discovery results "
    "for India. Smart India Hackathon 2026, Ministry of Earth Sciences."
)

# CORS — development configuration
CORS_ORIGINS = [
    "http://localhost:5173",   # Vite dev server
    "http://localhost:3000",   # Alternative React dev port
    "http://127.0.0.1:5173",
    "http://127.0.0.1:3000",
]


@lru_cache(maxsize=1)
def get_dataset_config() -> dict:
    """Load dataset configuration from the project's YAML config."""
    cfg_path = CONFIGS_DIR / "dataset_config.yaml"
    if not cfg_path.exists():
        return {}
    with open(cfg_path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def get_netcdf_path(year: int) -> Path:
    """Resolve the processed daily NetCDF path for a given year."""
    return PROCESSED_DIR / f"era5_india_daily_{year}.nc"


def validate_required_artifacts() -> dict[str, bool]:
    """Check which required artifacts are accessible. Returns status dict."""
    return {
        "assignments_csv": ASSIGNMENTS_CSV.is_file(),
        "metrics_csv": METRICS_CSV.is_file(),
        "pca_model": PCA_PKL.is_file(),
        "primary_composites": (COMPOSITES_DIR / PRIMARY_COMPOSITE_FILE).is_file(),
        "clustering_figures": CLUSTERING_FIGURES_DIR.is_dir(),
        "archive_accessible": ARCHIVE_ROOT.is_dir(),
    }
