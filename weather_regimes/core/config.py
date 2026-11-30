"""
weather_regimes/core/config.py — Central Configuration Manager
=============================================================
Zero-import-side-effect, working-directory-independent configuration loader.
Anchors all paths relative to the canonical project repository root.
"""

from pathlib import Path
import os
import yaml

# Resolve anchor paths relative to this file location (working-directory independent)
PACKAGE_ROOT = Path(__file__).resolve().parent.parent
PROJECT_ROOT = PACKAGE_ROOT.parent
CONFIGS_DIR = PROJECT_ROOT / "configs"


def get_project_config() -> dict:
    """Load and return the central project configuration dictionary."""
    config_file = CONFIGS_DIR / "project_config.yaml"
    if not config_file.exists():
        raise FileNotFoundError(
            f"Project configuration file not found at expected path: {config_file}"
        )
    with open(config_file, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def get_dataset_config() -> dict:
    """Load and return the dataset & meteorological domain configuration dictionary."""
    config_file = CONFIGS_DIR / "dataset_config.yaml"
    if not config_file.exists():
        raise FileNotFoundError(
            f"Dataset configuration file not found at expected path: {config_file}"
        )
    with open(config_file, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def get_archive_path(year: int, processed: bool = False) -> Path:
    """
    Resolve the absolute path to raw GRIB or processed NetCDF on Drive D:
    Validates that the external drive archive is accessible.
    """
    cfg = get_dataset_config()["era5"]
    root_str = cfg["processed_root"] if processed else cfg["archive_root"]
    pattern = cfg["processed_file_pattern"] if processed else cfg["raw_file_pattern"]
    root = Path(root_str)
    
    # Check if root drive is available
    if not root.exists():
        raise RuntimeError(
            f"External ERA5 archive path '{root}' is not accessible. "
            f"Verify that Drive D: is mounted and '{root}' exists."
        )
    return root / pattern.format(year=year)


def get_project_dir(subdir_key: str) -> Path:
    """Resolve an internal project directory path by key."""
    cfg = get_project_config()
    rel_path = cfg["paths"].get(subdir_key, subdir_key)
    return PROJECT_ROOT / rel_path


def ensure_directory(directory_path: Path) -> Path:
    """
    Explicitly creates a directory when commanded by an executing task.
    NOTE: NEVER invoked at import time (zero side-effects on import).
    """
    directory_path.mkdir(parents=True, exist_ok=True)
    return directory_path


def get_manifest_path() -> Path:
    """Resolve the canonical path to the download manifest ledger."""
    return PROJECT_ROOT / "reports" / "archive_manifests" / "download_manifest.json"


def resolve_processed_nc(year: int = 2024, input_nc: str = None) -> Path:
    """
    Resolve the processed daily NetCDF dataset path with archive-first prioritization.
    
    Resolution Order:
    1. Explicit path: If input_nc is provided, verify it exists and return it.
    2. Authoritative external archive: D:\\ERA5_Raw_Archive\\processed\\era5_india_daily_{year}.nc.
    3. Local project cache fallback: <PROJECT_ROOT>/data/processed/era5_india_daily_{year}.nc.
    4. Raise FileNotFoundError with diagnostic message if neither exists.
    
    Guarantees:
    - Never copies, moves, or duplicates files between drives.
    - Fully working-directory independent.
    - Zero import-time side-effects.
    """
    if input_nc:
        p = Path(input_nc).resolve()
        if not p.exists():
            raise FileNotFoundError(f"Explicit NetCDF input file not found: {input_nc}")
        return p

    # 1. Check authoritative archive on Drive D:
    try:
        archive_path = get_archive_path(year=year, processed=True)
        if archive_path.exists():
            return archive_path
    except Exception:
        pass

    # 2. Check local project cache fallback
    local_path = PROJECT_ROOT / "data" / "processed" / f"era5_india_daily_{year}.nc"
    if local_path.exists():
        return local_path

    d_path = Path(r"D:\ERA5_Raw_Archive\processed") / f"era5_india_daily_{year}.nc"
    raise FileNotFoundError(
        f"Processed daily NetCDF dataset for year {year} not found. "
        f"Checked authoritative archive ({d_path}) and local fallback ({local_path})."
    )

