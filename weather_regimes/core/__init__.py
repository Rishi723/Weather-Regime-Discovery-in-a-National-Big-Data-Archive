"""
weather_regimes.core — Core Utilities & Configuration Management
"""
from .config import (
    get_project_config,
    get_dataset_config,
    get_archive_path,
    get_project_dir,
    ensure_directory,
    PROJECT_ROOT,
)

__all__ = [
    "get_project_config",
    "get_dataset_config",
    "get_archive_path",
    "get_project_dir",
    "ensure_directory",
    "PROJECT_ROOT",
]
