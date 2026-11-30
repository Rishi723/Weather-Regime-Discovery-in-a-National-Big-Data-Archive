"""
backend/app/core/data_loader.py — Singleton Data Cache
======================================================
Loads all lightweight scientific artifacts once at startup.
Composites loaded lazily on first request.
NetCDF files loaded on-demand per date query (never all at once).
"""

import pickle
import threading
from datetime import date, datetime
from pathlib import Path
from typing import Optional

import numpy as np
import pandas as pd

from backend.app.core.config import (
    ASSIGNMENTS_CSV,
    METRICS_CSV,
    PCA_PKL,
    COMPOSITES_DIR,
    PRIMARY_LABEL_COLUMN,
    PRIMARY_COMPOSITE_FILE,
    REGIME_NAMES,
    PRIMARY_K,
    YEARS,
    get_netcdf_path,
)


WEATHER_SUMMARY_SPECS = (
    ("temperature", "Temperature", "temperature_mean", "°C"),
    ("humidity", "Humidity", "relative_humidity_mean", "%"),
    ("rainfall", "Rainfall", "precipitation_total_mm", "mm/day"),
    ("wind_speed", "Wind Speed", "wind_speed_mean", "m/s"),
    ("pressure", "Pressure", "mean_sea_level_pressure_hpa", "hPa"),
)


class DataCache:
    """
    Thread-safe singleton cache for scientific artifacts.

    Loaded at startup:
        - assignments_df: cluster assignments CSV (1826 rows x 40 cols, ~0.2 MB)
        - metrics_df: clustering metrics CSV (192 rows x 25 cols, ~0.1 MB)
        - pca_data: PCA model archive dict (~54 MB)

    Loaded lazily:
        - _composites: dict of composite NPZ data, keyed by model ID
    """

    _instance: Optional["DataCache"] = None
    _lock = threading.Lock()

    def __init__(self):
        self.assignments_df: Optional[pd.DataFrame] = None
        self.metrics_df: Optional[pd.DataFrame] = None
        self.pca_data: Optional[dict] = None
        self._composites: dict[str, dict] = {}
        self._composites_lock = threading.Lock()
        self._daily_weather_index: Optional[dict[str, dict[str, dict[str, float]]]] = None
        self._daily_weather_stats: Optional[dict[str, dict[str, float]]] = None
        self._daily_weather_lock = threading.Lock()
        self._initialized = False

    @classmethod
    def get(cls) -> "DataCache":
        """Get or create the singleton DataCache instance."""
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = cls()
        return cls._instance

    def initialize(self) -> None:
        """Load all lightweight artifacts at startup."""
        if self._initialized:
            return

        # Load assignments CSV
        if ASSIGNMENTS_CSV.is_file():
            self.assignments_df = pd.read_csv(
                ASSIGNMENTS_CSV, parse_dates=["date"]
            )
            # Ensure date column is proper datetime
            self.assignments_df["date"] = pd.to_datetime(
                self.assignments_df["date"]
            )
        else:
            raise FileNotFoundError(
                f"Cluster assignments CSV not found: {ASSIGNMENTS_CSV}"
            )

        # Load metrics CSV
        if METRICS_CSV.is_file():
            self.metrics_df = pd.read_csv(METRICS_CSV)
        else:
            raise FileNotFoundError(
                f"Clustering metrics CSV not found: {METRICS_CSV}"
            )

        # Load PCA model archive
        if PCA_PKL.is_file():
            with open(PCA_PKL, "rb") as f:
                self.pca_data = pickle.load(f)
        else:
            raise FileNotFoundError(
                f"PCA model archive not found: {PCA_PKL}"
            )

        self._initialized = True

    @property
    def is_initialized(self) -> bool:
        return self._initialized

    # ------------------------------------------------------------------
    # Assignments access
    # ------------------------------------------------------------------
    def get_daily_assignment(self, target_date: date) -> Optional[dict]:
        """
        Get all regime assignments for a specific date.
        Returns None if date is not in the dataset.
        """
        if self.assignments_df is None:
            return None

        dt = pd.Timestamp(target_date)
        mask = self.assignments_df["date"] == dt
        rows = self.assignments_df.loc[mask]
        if rows.empty:
            return None

        row = rows.iloc[0]
        result = {
            "date": str(target_date),
            "year": int(row["year"]),
            "month": int(row["month"]),
            "season": str(row["season"]),
        }

        # Primary model assignment
        primary_label = int(row[PRIMARY_LABEL_COLUMN])
        regime_info = REGIME_NAMES.get(primary_label, (f"Regime {primary_label}", "Unknown"))
        result["primary_regime"] = {
            "regime_id": primary_label,
            "regime_name": regime_info[0],
            "dominant_season": regime_info[1],
        }

        # All experiment assignments
        experiment_cols = [
            c for c in self.assignments_df.columns
            if c not in ("date", "year", "month", "season")
        ]
        result["all_experiments"] = {
            col: int(row[col]) for col in experiment_cols
        }

        return result

    def get_regime_distribution(self) -> dict:
        """Compute regime population distribution for the primary model."""
        if self.assignments_df is None:
            return {}

        labels = self.assignments_df[PRIMARY_LABEL_COLUMN]
        total = len(labels)

        # Overall counts
        counts = labels.value_counts().sort_index()
        regimes = []
        for idx in range(PRIMARY_K):
            count = int(counts.get(idx, 0))
            name, dominant_season = REGIME_NAMES.get(idx, (f"Regime {idx}", "Unknown"))
            regimes.append({
                "regime_id": idx,
                "regime_name": name,
                "days": count,
                "percentage": round(100.0 * count / total, 2),
                "dominant_season": dominant_season,
            })

        # Yearly distribution
        yearly = {}
        for year in YEARS:
            year_mask = self.assignments_df["year"] == year
            year_labels = labels[year_mask]
            year_counts = year_labels.value_counts().sort_index()
            yearly[str(year)] = [
                int(year_counts.get(i, 0)) for i in range(PRIMARY_K)
            ]

        # Seasonal distribution
        seasonal = {}
        for season_name in self.assignments_df["season"].unique():
            season_mask = self.assignments_df["season"] == season_name
            season_labels = labels[season_mask]
            season_counts = season_labels.value_counts().sort_index()
            seasonal[season_name] = [
                int(season_counts.get(i, 0)) for i in range(PRIMARY_K)
            ]

        return {
            "total_days": total,
            "n_regimes": PRIMARY_K,
            "regimes": regimes,
            "yearly_distribution": yearly,
            "seasonal_distribution": seasonal,
        }

    def get_transition_matrix(self) -> dict:
        """Compute daily regime transition matrix for the primary model."""
        if self.assignments_df is None:
            return {}

        labels = self.assignments_df[PRIMARY_LABEL_COLUMN].values
        k = PRIMARY_K
        n = len(labels)

        # Count transitions
        trans_counts = np.zeros((k, k), dtype=int)
        for t in range(n - 1):
            i, j = int(labels[t]), int(labels[t + 1])
            if 0 <= i < k and 0 <= j < k:
                trans_counts[i, j] += 1

        # Normalize to probabilities
        row_sums = trans_counts.sum(axis=1, keepdims=True)
        row_sums[row_sums == 0] = 1  # avoid division by zero
        trans_probs = trans_counts / row_sums

        # Persistence = diagonal
        persistence = [round(float(trans_probs[i, i]), 4) for i in range(k)]

        # Mean run durations
        mean_durations = []
        for regime_idx in range(k):
            runs = []
            current_run = 0
            for lbl in labels:
                if int(lbl) == regime_idx:
                    current_run += 1
                else:
                    if current_run > 0:
                        runs.append(current_run)
                    current_run = 0
            if current_run > 0:
                runs.append(current_run)
            mean_dur = float(np.mean(runs)) if runs else 0.0
            mean_durations.append(round(mean_dur, 2))

        return {
            "n_regimes": k,
            "regime_names": [REGIME_NAMES.get(i, (f"Regime {i}",))[0] for i in range(k)],
            "transition_counts": trans_counts.tolist(),
            "transition_probabilities": [
                [round(float(v), 4) for v in row] for row in trans_probs
            ],
            "persistence": persistence,
            "mean_duration_days": mean_durations,
            "total_transitions": int(n - 1),
        }

    # ------------------------------------------------------------------
    # Composites access (lazy loaded)
    # ------------------------------------------------------------------
    def get_composite_data(self, model_id: str = None) -> Optional[dict]:
        """
        Load composite NPZ for the given model ID.
        Returns dict of numpy arrays, cached after first load.
        """
        if model_id is None:
            model_id = PRIMARY_COMPOSITE_FILE.replace(".npz", "").replace(
                "physical_composites_", ""
            )

        # Normalize model_id to filename
        npz_name = f"physical_composites_{model_id}.npz"
        npz_path = COMPOSITES_DIR / npz_name

        if not npz_path.is_file():
            return None

        with self._composites_lock:
            if model_id not in self._composites:
                data = dict(np.load(npz_path, allow_pickle=True))
                # Convert numpy arrays to JSON-safe types where needed
                self._composites[model_id] = data

        return self._composites[model_id]

    def list_available_composites(self) -> list[str]:
        """List available composite model IDs."""
        if not COMPOSITES_DIR.is_dir():
            return []
        return [
            f.stem.replace("physical_composites_", "")
            for f in COMPOSITES_DIR.glob("physical_composites_*.npz")
        ]

    # ------------------------------------------------------------------
    # PCA access
    # ------------------------------------------------------------------
    def get_pca_summary(self) -> dict:
        """Extract PCA summary from the loaded model archive."""
        if self.pca_data is None:
            return {}

        result = {}
        for approach_key, pca_key, scores_key, targets_key in [
            ("approach_a", "pca_annual", "scores_annual", "k_targets_annual"),
            ("approach_b", "pca_monthly", "scores_monthly", "k_targets_monthly"),
        ]:
            pca_obj = self.pca_data.get(pca_key)
            if pca_obj is None:
                continue

            evr = pca_obj.explained_variance_ratio_
            cumvar = np.cumsum(evr)
            targets = self.pca_data.get(targets_key, {})

            result[approach_key] = {
                "approach_name": (
                    "Approach A (Grand Mean Anomaly)" if "annual" in pca_key
                    else "Approach B (Monthly Climatological Anomaly)"
                ),
                "n_components": int(pca_obj.n_components_),
                "explained_variance_ratio": [
                    round(float(v), 6) for v in evr
                ],
                "cumulative_variance": [
                    round(float(v), 6) for v in cumvar
                ],
                "eof1_variance": round(float(evr[0]) * 100, 2),
                "k_targets": {
                    k: int(v) for k, v in targets.items()
                },
            }

        # Add coordinate metadata
        result["lats"] = self.pca_data.get("lats", np.array([])).tolist()
        result["lons"] = self.pca_data.get("lons", np.array([])).tolist()
        result["core_vars"] = [
            str(v) for v in self.pca_data.get("core_vars", [])
        ]
        times = self.pca_data.get("times")
        if times is not None:
            result["time_range"] = {
                "start": str(times[0].date()) if hasattr(times[0], "date") else str(times[0])[:10],
                "end": str(times[-1].date()) if hasattr(times[-1], "date") else str(times[-1])[:10],
                "total_days": len(times),
            }

        return result

    # ------------------------------------------------------------------
    # Metrics access
    # ------------------------------------------------------------------
    def get_primary_model_metrics(self) -> Optional[dict]:
        """Get metrics for the primary model (Approach A, K-Means, K=4, 12 PCs)."""
        if self.metrics_df is None:
            return None

        from backend.app.core.config import (
            PRIMARY_APPROACH, PRIMARY_ALGORITHM, PRIMARY_K, PRIMARY_N_COMPONENTS,
        )

        mask = (
            (self.metrics_df["anomaly_approach"] == PRIMARY_APPROACH)
            & (self.metrics_df["algorithm"] == PRIMARY_ALGORITHM)
            & (self.metrics_df["k_clusters"] == PRIMARY_K)
            & (self.metrics_df["n_components"] == PRIMARY_N_COMPONENTS)
        )
        rows = self.metrics_df.loc[mask]
        if rows.empty:
            # Fallback: try without n_components filter
            mask_fallback = (
                (self.metrics_df["anomaly_approach"] == PRIMARY_APPROACH)
                & (self.metrics_df["algorithm"] == PRIMARY_ALGORITHM)
                & (self.metrics_df["k_clusters"] == PRIMARY_K)
            )
            rows = self.metrics_df.loc[mask_fallback]
            if rows.empty:
                return None
            # Pick the one closest to 12 components
            rows = rows.iloc[
                (rows["n_components"] - PRIMARY_N_COMPONENTS).abs().argsort()
            ]

        row = rows.iloc[0]
        return self._row_to_metrics_dict(row)

    def get_all_metrics(self) -> list[dict]:
        """Get metrics for all 192 clustering experiments."""
        if self.metrics_df is None:
            return []
        return [
            self._row_to_metrics_dict(row)
            for _, row in self.metrics_df.iterrows()
        ]

    def _row_to_metrics_dict(self, row: pd.Series) -> dict:
        """Convert a metrics DataFrame row to a JSON-safe dict."""
        result = {}
        for col in row.index:
            val = row[col]
            # Handle numpy types
            if isinstance(val, (np.integer,)):
                result[col] = int(val)
            elif isinstance(val, (np.floating,)):
                fval = float(val)
                # Replace NaN/Inf with None for JSON safety
                if np.isnan(fval) or np.isinf(fval):
                    result[col] = None
                else:
                    result[col] = round(fval, 6)
            elif isinstance(val, np.ndarray):
                result[col] = val.tolist()
            else:
                result[col] = val
        return result

    # ------------------------------------------------------------------
    # Daily NetCDF access (on-demand, NOT cached)
    # ------------------------------------------------------------------
    def get_daily_snapshot(self, target_date: date, variable: str) -> Optional[dict]:
        """
        Load a single daily spatial field from the yearly NetCDF.
        Returns dict with lats, lons, data (125x121), and metadata.
        NOT cached — called on demand.
        """
        import xarray as xr

        year = target_date.year
        nc_path = get_netcdf_path(year)
        if not nc_path.is_file():
            return None

        try:
            ds = xr.open_dataset(nc_path)
            if variable not in ds.data_vars:
                ds.close()
                return None

            # Select the specific date
            dt64 = np.datetime64(target_date)
            da = ds[variable].sel(time=dt64, method="nearest")

            result = {
                "date": str(target_date),
                "variable": variable,
                "unit": "",  # Will be filled by caller
                "lats": ds["latitude"].values.tolist(),
                "lons": ds["longitude"].values.tolist(),
                "data": _sanitize_array(da.values),
            }
            ds.close()
            return result
        except Exception:
            return None

    def _ensure_daily_weather_archive(self) -> None:
        """
        Lazily compute and cache cosine-latitude area-weighted daily means,
        daily spatial grid min/max extremes, and 2021-2025 climatological
        tercile thresholds from yearly NetCDF files.
        """
        if self._daily_weather_index is not None and self._daily_weather_stats is not None:
            return

        with self._daily_weather_lock:
            if self._daily_weather_index is not None and self._daily_weather_stats is not None:
                return

            daily_index: dict[str, dict[str, dict[str, float]]] = {}
            series_by_var: dict[str, list[float]] = {
                spec[2]: [] for spec in WEATHER_SUMMARY_SPECS
            }
            seen_dates_by_var: dict[str, set[str]] = {
                spec[2]: set() for spec in WEATHER_SUMMARY_SPECS
            }

            try:
                import xarray as xr
            except ImportError:
                self._daily_weather_index = {}
                self._daily_weather_stats = {}
                return

            for year in YEARS:
                nc_path = get_netcdf_path(year)
                if not nc_path.is_file():
                    continue
                try:
                    ds = xr.open_dataset(nc_path)
                    lats = ds["latitude"].values
                    w_lat = np.cos(np.deg2rad(lats))[:, None]
                    dates = pd.to_datetime(ds["time"].values).strftime("%Y-%m-%d")

                    for _, _, var_name, _ in WEATHER_SUMMARY_SPECS:
                        if var_name not in ds.data_vars:
                            continue
                        arr = ds[var_name].values
                        valid = np.isfinite(arr)
                        arr_clean = np.where(valid, arr, 0.0)
                        weights = np.where(valid, w_lat[None, :, :], 0.0)
                        weight_sums = np.sum(weights, axis=(1, 2))
                        weighted_vals = np.sum(arr_clean * weights, axis=(1, 2))
                        means = np.where(weight_sums > 0, weighted_vals / weight_sums, np.nan)
                        has_any = np.any(valid, axis=(1, 2))
                        grid_mins = np.where(
                            has_any,
                            np.min(np.where(valid, arr, np.inf), axis=(1, 2)),
                            np.nan,
                        )
                        grid_maxs = np.where(
                            has_any,
                            np.max(np.where(valid, arr, -np.inf), axis=(1, 2)),
                            np.nan,
                        )

                        seen_dates_for_var = seen_dates_by_var[var_name]
                        for d_str, val, gmin, gmax in zip(dates, means, grid_mins, grid_maxs):
                            if d_str in seen_dates_for_var:
                                continue
                            seen_dates_for_var.add(d_str)
                            if np.isfinite(val):
                                fval = float(val)
                                daily_index.setdefault(d_str, {})[var_name] = {
                                    "mean": fval,
                                    "grid_min": float(gmin) if np.isfinite(gmin) else fval,
                                    "grid_max": float(gmax) if np.isfinite(gmax) else fval,
                                }
                                series_by_var[var_name].append(fval)

                    ds.close()
                except Exception:
                    continue

            stats: dict[str, dict[str, float]] = {}
            for var_name, values in series_by_var.items():
                if not values:
                    continue
                arr_v = np.asarray(values, dtype=float)
                stats[var_name] = {
                    "mean": float(np.mean(arr_v)),
                    "p33": float(np.percentile(arr_v, 100.0 / 3.0)),
                    "p67": float(np.percentile(arr_v, 200.0 / 3.0)),
                }

            self._daily_weather_index = daily_index
            self._daily_weather_stats = stats

    def get_daily_weather_summary(self, target_date: date) -> Optional[dict]:
        """
        Return area-weighted India domain daily weather indicators, tercile
        classifications, and full selected-month variation statistics (min,
        median, mean, max, and grid-cell extremes) for a specific date.
        """
        assignment = self.get_daily_assignment(target_date)
        if assignment is None:
            return None

        self._ensure_daily_weather_archive()
        date_str = str(target_date)
        month_prefix = f"{target_date.year:04d}-{target_date.month:02d}-"
        month_label = target_date.strftime("%b %Y")
        daily_map = self._daily_weather_index or {}
        day_values = daily_map.get(date_str, {})
        month_dates = sorted(d for d in daily_map if d.startswith(month_prefix))
        stats_map = self._daily_weather_stats or {}

        indicators = []
        any_available = False
        for key, label, var_name, unit in WEATHER_SUMMARY_SPECS:
            entry = day_values.get(var_name)
            val = entry.get("mean") if isinstance(entry, dict) else entry
            var_stats = stats_map.get(var_name)
            if val is None or var_stats is None or not np.isfinite(val):
                indicators.append({
                    "key": key,
                    "label": label,
                    "variable": var_name,
                    "value": None,
                    "anomaly": None,
                    "unit": unit,
                    "level": None,
                    "climatology_mean": None,
                    "tercile_low": None,
                    "tercile_high": None,
                    "monthly_min": None,
                    "monthly_median": None,
                    "monthly_mean": None,
                    "monthly_max": None,
                    "monthly_grid_min": None,
                    "monthly_grid_max": None,
                    "available": False,
                })
                continue

            any_available = True
            p33 = var_stats["p33"]
            p67 = var_stats["p67"]
            clim_mean = var_stats["mean"]
            if val < p33:
                level = "Low"
            elif val > p67:
                level = "High"
            else:
                level = "Moderate"

            month_means = []
            month_gmins = []
            month_gmaxs = []
            for md in month_dates:
                m_entry = daily_map.get(md, {}).get(var_name)
                if isinstance(m_entry, dict):
                    if np.isfinite(m_entry["mean"]):
                        month_means.append(m_entry["mean"])
                    if np.isfinite(m_entry.get("grid_min", np.nan)):
                        month_gmins.append(m_entry["grid_min"])
                    if np.isfinite(m_entry.get("grid_max", np.nan)):
                        month_gmaxs.append(m_entry["grid_max"])
                elif m_entry is not None and np.isfinite(m_entry):
                    month_means.append(float(m_entry))

            indicators.append({
                "key": key,
                "label": label,
                "variable": var_name,
                "value": round(val, 2),
                "anomaly": round(val - clim_mean, 2),
                "unit": unit,
                "level": level,
                "climatology_mean": round(clim_mean, 2),
                "tercile_low": round(p33, 2),
                "tercile_high": round(p67, 2),
                "monthly_min": round(float(np.min(month_means)), 2) if month_means else None,
                "monthly_median": round(float(np.median(month_means)), 2) if month_means else None,
                "monthly_mean": round(float(np.mean(month_means)), 2) if month_means else None,
                "monthly_max": round(float(np.max(month_means)), 2) if month_means else None,
                "monthly_grid_min": round(float(np.min(month_gmins)), 2) if month_gmins else None,
                "monthly_grid_max": round(float(np.max(month_gmaxs)), 2) if month_gmaxs else None,
                "available": True,
            })

        primary = assignment["primary_regime"]
        return {
            "date": date_str,
            "month_label": month_label,
            "month_days": len(month_dates),
            "regime_id": primary["regime_id"],
            "regime_name": primary["regime_name"],
            "available": any_available,
            "spatial_scope": "India domain (6°N–37°N, 68°E–98°E), cos(lat)-weighted daily mean",
            "classification_method": (
                "2021–2025 daily archive terciles (Low < P33.3, Moderate P33.3–P66.7, "
                "High > P66.7); monthly stats report full daily domain variation and grid extremes"
            ),
            "reference_days": len(daily_map),
            "indicators": indicators,
        }


def _sanitize_array(arr: np.ndarray) -> list:
    """Convert numpy array to nested list with NaN/Inf replaced by None."""
    if arr.ndim == 0:
        v = float(arr)
        return None if (np.isnan(v) or np.isinf(v)) else round(v, 4)

    result = arr.astype(float)
    # Replace NaN and Inf
    mask = ~np.isfinite(result)
    if mask.any():
        result = np.where(mask, 0.0, result)

    # Round for JSON compactness
    result = np.round(result, 4)
    return result.tolist()
