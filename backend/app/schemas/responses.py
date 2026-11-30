"""
backend/app/schemas/responses.py — Pydantic Response Models
===========================================================
Type-safe response schemas for all API endpoints.
"""

from typing import Any, Optional
from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Health
# ---------------------------------------------------------------------------
class ArtifactStatus(BaseModel):
    assignments_csv: bool
    metrics_csv: bool
    pca_model: bool
    primary_composites: bool
    clustering_figures: bool
    archive_accessible: bool


class HealthResponse(BaseModel):
    status: str = Field(description="Server health status")
    project: str = "SIH26069"
    version: str
    data_artifacts: ArtifactStatus
    timestamp: str


# ---------------------------------------------------------------------------
# Dataset
# ---------------------------------------------------------------------------
class DomainInfo(BaseModel):
    north: float
    south: float
    west: float
    east: float
    resolution_deg: float
    lat_points: int
    lon_points: int
    total_spatial_points: int


class TimeRangeInfo(BaseModel):
    start: str
    end: str
    total_days: int
    years: list[int]


class PrimaryModelInfo(BaseModel):
    approach: str
    algorithm: str
    k_clusters: int
    n_components: int
    label_column: str


class DatasetResponse(BaseModel):
    project_name: str
    problem_id: str
    organization: str
    domain: DomainInfo
    time_range: TimeRangeInfo
    variables_daily: list[str]
    variables_core_pca: list[str]
    primary_model: PrimaryModelInfo


# ---------------------------------------------------------------------------
# Regimes
# ---------------------------------------------------------------------------
class RegimeInfo(BaseModel):
    regime_id: int
    regime_name: str
    days: int
    percentage: float
    dominant_season: str


class RegimeListResponse(BaseModel):
    model_id: str
    n_regimes: int
    total_days: int
    regimes: list[RegimeInfo]


class RegimeDistributionResponse(BaseModel):
    model_id: str
    total_days: int
    n_regimes: int
    regimes: list[RegimeInfo]
    yearly_distribution: dict[str, list[int]]
    seasonal_distribution: dict[str, list[int]]


# ---------------------------------------------------------------------------
# Daily
# ---------------------------------------------------------------------------
class PrimaryRegimeInfo(BaseModel):
    regime_id: int
    regime_name: str
    dominant_season: str


class DailyResponse(BaseModel):
    date: str
    year: int
    month: int
    season: str
    primary_regime: PrimaryRegimeInfo
    all_experiments: dict[str, int]


class WeatherIndicator(BaseModel):
    key: str
    label: str
    variable: str
    value: Optional[float] = None
    anomaly: Optional[float] = None
    unit: str
    level: Optional[str] = None
    climatology_mean: Optional[float] = None
    tercile_low: Optional[float] = None
    tercile_high: Optional[float] = None
    monthly_min: Optional[float] = None
    monthly_median: Optional[float] = None
    monthly_mean: Optional[float] = None
    monthly_max: Optional[float] = None
    monthly_grid_min: Optional[float] = None
    monthly_grid_max: Optional[float] = None
    available: bool = True


class DailyWeatherResponse(BaseModel):
    date: str
    month_label: Optional[str] = None
    month_days: int = 0
    regime_id: Optional[int] = None
    regime_name: Optional[str] = None
    available: bool
    spatial_scope: str
    classification_method: str
    reference_days: int
    indicators: list[WeatherIndicator]


# ---------------------------------------------------------------------------
# Transitions
# ---------------------------------------------------------------------------
class TransitionResponse(BaseModel):
    model_id: str
    n_regimes: int
    regime_names: list[str]
    transition_counts: list[list[int]]
    transition_probabilities: list[list[float]]
    persistence: list[float]
    mean_duration_days: list[float]
    total_transitions: int


# ---------------------------------------------------------------------------
# Composites
# ---------------------------------------------------------------------------
class CompositeVariableData(BaseModel):
    absolute: list[list[float]] = Field(description="Absolute composite (125x121)")
    anomaly: list[list[float]] = Field(description="Anomaly composite (125x121)")
    unit: str


class CompositeResponse(BaseModel):
    model_id: str
    regime_id: int
    regime_name: str
    lats: list[float]
    lons: list[float]
    variables: dict[str, CompositeVariableData]


class CompositeListResponse(BaseModel):
    available_models: list[str]


# ---------------------------------------------------------------------------
# Models / PCA
# ---------------------------------------------------------------------------
class PCAApproachSummary(BaseModel):
    approach_name: str
    n_components: int
    explained_variance_ratio: list[float]
    cumulative_variance: list[float]
    eof1_variance: float
    k_targets: dict[str, int]


class PCAResponse(BaseModel):
    approach_a: Optional[PCAApproachSummary] = None
    approach_b: Optional[PCAApproachSummary] = None
    core_vars: list[str]
    time_range: Optional[dict[str, Any]] = None


class MetricsResponse(BaseModel):
    primary_model: Optional[dict[str, Any]] = None
    total_experiments: int
    all_experiments: Optional[list[dict[str, Any]]] = None


# ---------------------------------------------------------------------------
# Error
# ---------------------------------------------------------------------------
class ErrorResponse(BaseModel):
    detail: str
    status_code: int = 400
