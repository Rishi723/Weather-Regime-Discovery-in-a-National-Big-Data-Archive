"""
backend/tests/test_endpoints.py — Comprehensive Backend API Tests
=================================================================
Tests all implemented endpoints against real scientific artifacts.
Verifies response schemas, data consistency, and error handling.
"""

import sys
from pathlib import Path

import pytest
import numpy as np
import pandas as pd

# Ensure project root is on sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


# =====================================================================
# 1. Health Endpoint
# =====================================================================
class TestHealthEndpoint:
    def test_health_returns_200(self, client):
        resp = client.get("/api/health")
        assert resp.status_code == 200

    def test_health_response_structure(self, client):
        data = client.get("/api/health").json()
        assert data["status"] in ("healthy", "degraded")
        assert data["project"] == "SIH26069"
        assert "version" in data
        assert "data_artifacts" in data
        assert "timestamp" in data

    def test_health_artifacts_all_present(self, client):
        data = client.get("/api/health").json()
        artifacts = data["data_artifacts"]
        assert artifacts["assignments_csv"] is True
        assert artifacts["metrics_csv"] is True
        assert artifacts["pca_model"] is True
        assert artifacts["primary_composites"] is True


# =====================================================================
# 2. Dataset Endpoint
# =====================================================================
class TestDatasetEndpoint:
    def test_dataset_returns_200(self, client):
        resp = client.get("/api/dataset")
        assert resp.status_code == 200

    def test_dataset_project_info(self, client):
        data = client.get("/api/dataset").json()
        assert data["problem_id"] == "SIH26069"
        assert "Weather Regime" in data["project_name"]

    def test_dataset_domain(self, client):
        data = client.get("/api/dataset").json()
        d = data["domain"]
        assert d["lat_points"] == 125
        assert d["lon_points"] == 121
        assert d["resolution_deg"] == 0.25
        assert d["north"] == 37.0
        assert d["south"] == 6.0

    def test_dataset_time_range(self, client):
        data = client.get("/api/dataset").json()
        t = data["time_range"]
        assert t["start"] == "2021-01-01"
        assert t["end"] == "2025-12-31"
        assert t["total_days"] == 1826
        assert t["years"] == [2021, 2022, 2023, 2024, 2025]

    def test_dataset_primary_model(self, client):
        data = client.get("/api/dataset").json()
        m = data["primary_model"]
        assert m["approach"] == "Approach_A"
        assert m["algorithm"] == "K-Means"
        assert m["k_clusters"] == 4
        assert m["n_components"] == 12


# =====================================================================
# 3. Regime Listing
# =====================================================================
class TestRegimeEndpoints:
    def test_regimes_returns_200(self, client):
        resp = client.get("/api/regimes")
        assert resp.status_code == 200

    def test_regimes_has_four(self, client):
        data = client.get("/api/regimes").json()
        assert data["n_regimes"] == 4
        assert len(data["regimes"]) == 4

    def test_regimes_total_days(self, client):
        data = client.get("/api/regimes").json()
        total = sum(r["days"] for r in data["regimes"])
        assert total == 1826

    def test_regime_names_match_audit(self, client):
        data = client.get("/api/regimes").json()
        names = {r["regime_id"]: r["regime_name"] for r in data["regimes"]}
        assert names[0] == "Post-Monsoon"
        assert names[1] == "Southwest Monsoon"
        assert names[2] == "Winter"
        assert names[3] == "Pre-Monsoon"

    def test_regime_percentages_sum_to_100(self, client):
        data = client.get("/api/regimes").json()
        total_pct = sum(r["percentage"] for r in data["regimes"])
        assert abs(total_pct - 100.0) < 0.1


# =====================================================================
# 4. Regime Distribution
# =====================================================================
class TestDistributionEndpoint:
    def test_distribution_returns_200(self, client):
        resp = client.get("/api/regimes/distribution")
        assert resp.status_code == 200

    def test_distribution_yearly_keys(self, client):
        data = client.get("/api/regimes/distribution").json()
        yearly = data["yearly_distribution"]
        for year in ["2021", "2022", "2023", "2024", "2025"]:
            assert year in yearly
            assert len(yearly[year]) == 4
            assert sum(yearly[year]) in (365, 366)  # leap year 2024

    def test_distribution_seasonal_keys(self, client):
        data = client.get("/api/regimes/distribution").json()
        seasonal = data["seasonal_distribution"]
        assert len(seasonal) >= 4  # At least 4 IMD seasons


# =====================================================================
# 5. Daily Lookup
# =====================================================================
class TestDailyEndpoint:
    def test_daily_valid_date(self, client):
        resp = client.get("/api/daily/2024-06-15")
        assert resp.status_code == 200

    def test_daily_response_structure(self, client):
        data = client.get("/api/daily/2024-06-15").json()
        assert data["date"] == "2024-06-15"
        assert data["year"] == 2024
        assert data["month"] == 6
        assert "season" in data
        assert "primary_regime" in data
        assert "all_experiments" in data

    def test_daily_first_date(self, client):
        data = client.get("/api/daily/2021-01-01").json()
        assert data["date"] == "2021-01-01"
        assert data["year"] == 2021
        assert data["season"] == "Winter (JF)"

    def test_daily_last_date(self, client):
        data = client.get("/api/daily/2025-12-31").json()
        assert data["date"] == "2025-12-31"
        assert data["year"] == 2025

    def test_daily_monsoon_date(self, client):
        data = client.get("/api/daily/2023-07-15").json()
        assert "Monsoon" in data["season"]

    def test_daily_regime_id_valid(self, client):
        data = client.get("/api/daily/2024-06-15").json()
        rid = data["primary_regime"]["regime_id"]
        assert 0 <= rid <= 3

    def test_daily_all_experiments_count(self, client):
        data = client.get("/api/daily/2024-06-15").json()
        # 36 experiment columns (2 approaches x 3 algorithms x 6 K values)
        assert len(data["all_experiments"]) == 36


# =====================================================================
# 6. Invalid Date Handling
# =====================================================================
class TestInvalidDateHandling:
    def test_date_before_range(self, client):
        resp = client.get("/api/daily/2020-12-31")
        assert resp.status_code == 400

    def test_date_after_range(self, client):
        resp = client.get("/api/daily/2026-01-01")
        assert resp.status_code == 400

    def test_date_invalid_format(self, client):
        resp = client.get("/api/daily/not-a-date")
        assert resp.status_code == 422  # FastAPI validation error


# =====================================================================
# 7. Transition Matrix
# =====================================================================
class TestTransitionEndpoint:
    def test_transitions_returns_200(self, client):
        resp = client.get("/api/regimes/transitions")
        assert resp.status_code == 200

    def test_transition_matrix_shape(self, client):
        data = client.get("/api/regimes/transitions").json()
        matrix = data["transition_probabilities"]
        assert len(matrix) == 4
        for row in matrix:
            assert len(row) == 4

    def test_transition_rows_sum_to_one(self, client):
        data = client.get("/api/regimes/transitions").json()
        for row in data["transition_probabilities"]:
            assert abs(sum(row) - 1.0) < 0.01

    def test_persistence_above_threshold(self, client):
        data = client.get("/api/regimes/transitions").json()
        for p in data["persistence"]:
            assert p > 0.85, f"Persistence {p} is below expected minimum"

    def test_transition_total(self, client):
        data = client.get("/api/regimes/transitions").json()
        assert data["total_transitions"] == 1825  # 1826 days - 1

    def test_regime_names_in_transitions(self, client):
        data = client.get("/api/regimes/transitions").json()
        assert len(data["regime_names"]) == 4


# =====================================================================
# 8. Composites
# =====================================================================
class TestCompositeEndpoints:
    def test_composite_list(self, client):
        resp = client.get("/api/regimes/composites")
        assert resp.status_code == 200
        data = resp.json()
        assert len(data["available_models"]) >= 4

    def test_composite_regime_0(self, client):
        resp = client.get("/api/regimes/0/composites")
        assert resp.status_code == 200

    def test_composite_response_structure(self, client):
        data = client.get("/api/regimes/0/composites").json()
        assert data["regime_id"] == 0
        assert "lats" in data
        assert "lons" in data
        assert len(data["lats"]) == 125
        assert len(data["lons"]) == 121
        assert "variables" in data

    def test_composite_has_key_variables(self, client):
        data = client.get("/api/regimes/0/composites").json()
        assert "temperature_mean" in data["variables"]
        assert "precipitation_total_mm" in data["variables"]
        assert "mean_sea_level_pressure_hpa" in data["variables"]

    def test_composite_grid_shape(self, client):
        data = client.get("/api/regimes/0/composites").json()
        temp = data["variables"]["temperature_mean"]["absolute"]
        assert len(temp) == 125
        assert len(temp[0]) == 121

    def test_composite_has_units(self, client):
        data = client.get("/api/regimes/0/composites").json()
        assert data["variables"]["temperature_mean"]["unit"] == "K"
        assert data["variables"]["precipitation_total_mm"]["unit"] == "mm/day"

    def test_composite_all_regimes(self, client):
        for rid in range(4):
            resp = client.get(f"/api/regimes/{rid}/composites")
            assert resp.status_code == 200, f"Failed for regime {rid}"

    def test_composite_invalid_regime(self, client):
        resp = client.get("/api/regimes/5/composites")
        assert resp.status_code == 400

    def test_composite_negative_regime(self, client):
        resp = client.get("/api/regimes/-1/composites")
        assert resp.status_code == 400


# =====================================================================
# 9. PCA Metadata
# =====================================================================
class TestPCAEndpoint:
    def test_pca_returns_200(self, client):
        resp = client.get("/api/models/pca")
        assert resp.status_code == 200

    def test_pca_approach_a(self, client):
        data = client.get("/api/models/pca").json()
        a = data["approach_a"]
        assert a is not None
        assert a["n_components"] == 75
        assert a["eof1_variance"] > 50  # EOF1 ~54.9%
        assert len(a["explained_variance_ratio"]) == 75
        assert len(a["cumulative_variance"]) == 75

    def test_pca_approach_b(self, client):
        data = client.get("/api/models/pca").json()
        b = data["approach_b"]
        assert b is not None
        assert b["n_components"] == 75
        assert b["eof1_variance"] > 15  # EOF1 ~16.7%

    def test_pca_k_targets(self, client):
        data = client.get("/api/models/pca").json()
        a = data["approach_a"]
        assert a["k_targets"]["75%"] == 8
        assert a["k_targets"]["80%"] == 12
        assert a["k_targets"]["85%"] == 21

    def test_pca_core_vars(self, client):
        data = client.get("/api/models/pca").json()
        assert len(data["core_vars"]) == 6
        assert "temperature_mean" in data["core_vars"]

    def test_pca_cumulative_monotonic(self, client):
        data = client.get("/api/models/pca").json()
        cumvar = data["approach_a"]["cumulative_variance"]
        for i in range(1, len(cumvar)):
            assert cumvar[i] >= cumvar[i - 1]


# =====================================================================
# 10. Model Metrics
# =====================================================================
class TestMetricsEndpoint:
    def test_metrics_returns_200(self, client):
        resp = client.get("/api/models/metrics")
        assert resp.status_code == 200

    def test_metrics_primary_model_exists(self, client):
        data = client.get("/api/models/metrics").json()
        assert data["primary_model"] is not None

    def test_metrics_total_experiments(self, client):
        data = client.get("/api/models/metrics").json()
        assert data["total_experiments"] == 192

    def test_metrics_primary_has_key_fields(self, client):
        data = client.get("/api/models/metrics").json()
        m = data["primary_model"]
        assert "silhouette_score" in m
        assert "davies_bouldin" in m
        assert "calinski_harabasz" in m
        assert "ari_season" in m

    def test_metrics_all_experiments(self, client):
        resp = client.get("/api/models/metrics?include_all=true")
        assert resp.status_code == 200
        data = resp.json()
        assert data["all_experiments"] is not None
        assert len(data["all_experiments"]) == 192

    def test_metrics_no_nan_in_primary(self, client):
        data = client.get("/api/models/metrics").json()
        m = data["primary_model"]
        for key in ["silhouette_score", "davies_bouldin", "calinski_harabasz"]:
            assert m[key] is not None, f"{key} is None (was NaN)"


# =====================================================================
# 11. Figure Endpoints
# =====================================================================
class TestFigureEndpoints:
    def test_clustering_figure(self, client):
        resp = client.get(
            "/api/figures/clustering/01_clustering_metrics_comparison_2021_2025.png"
        )
        assert resp.status_code == 200
        assert resp.headers["content-type"] == "image/png"

    def test_figure_not_found(self, client):
        resp = client.get("/api/figures/clustering/nonexistent.png")
        assert resp.status_code == 404

    def test_figure_path_traversal_blocked(self, client):
        resp = client.get("/api/figures/clustering/..%2F..%2Fsecret.png")
        assert resp.status_code in (400, 404, 422)

    def test_figure_non_png_blocked(self, client):
        resp = client.get("/api/figures/clustering/test.txt")
        assert resp.status_code == 400


# =====================================================================
# 12. Root and Docs
# =====================================================================
class TestRootAndDocs:
    def test_root(self, client):
        resp = client.get("/")
        assert resp.status_code == 200

    def test_docs_accessible(self, client):
        resp = client.get("/docs")
        assert resp.status_code == 200

    def test_openapi_json(self, client):
        resp = client.get("/openapi.json")
        assert resp.status_code == 200
        data = resp.json()
        assert "paths" in data
        assert "/api/health" in data["paths"]


# =====================================================================
# 13. Data Consistency Checks
# =====================================================================
class TestDataConsistency:
    def test_assignments_match_source_csv(self, cache):
        """Verify cached assignments match the actual CSV file."""
        source_df = pd.read_csv(
            r"D:\ERA5_Raw_Archive\processed\clustering_2021_2025\assignments\cluster_assignments_2021_2025.csv"
        )
        assert len(cache.assignments_df) == len(source_df)
        assert len(cache.assignments_df) == 1826

    def test_metrics_match_source_csv(self, cache):
        """Verify cached metrics match the actual CSV file."""
        source_df = pd.read_csv(
            r"D:\ERA5_Raw_Archive\processed\clustering_2021_2025\metrics\multi_year_clustering_metrics_summary.csv"
        )
        assert len(cache.metrics_df) == len(source_df)
        assert len(cache.metrics_df) == 192

    def test_regime_counts_match_audit(self, cache):
        """Verify regime counts are consistent with Phase 9B audit values."""
        labels = cache.assignments_df["appA_K-Means_k4"]
        counts = labels.value_counts().sort_index()
        total = counts.sum()
        assert total == 1826
        # All regimes must have at least 100 days
        for idx in range(4):
            assert counts[idx] >= 100, f"Regime {idx} has only {counts[idx]} days"

    def test_pca_scores_shape(self, cache):
        """Verify PCA scores have expected dimensions."""
        scores_a = cache.pca_data["scores_annual"]
        assert scores_a.shape == (1826, 75)

    def test_composite_values_finite(self, cache):
        """Verify composite arrays contain no NaN or Inf."""
        data = cache.get_composite_data("Approach_A_KMeans_K4")
        assert data is not None
        for key, arr in data.items():
            if isinstance(arr, np.ndarray) and arr.dtype.kind == "f":
                assert np.all(np.isfinite(arr)), f"Non-finite values in {key}"


# =====================================================================
# 14. Daily Weather Summary Endpoint
# =====================================================================
class TestDailyWeatherEndpoint:
    def test_daily_weather_returns_200(self, client):
        resp = client.get("/api/daily/2024-06-15/weather")
        assert resp.status_code == 200

    def test_daily_weather_five_indicators_and_units(self, client):
        data = client.get("/api/daily/2024-06-15/weather").json()
        assert data["date"] == "2024-06-15"
        assert data["available"] is True
        indicators = data["indicators"]
        assert len(indicators) == 5
        expected_units = {
            "temperature": "°C",
            "humidity": "%",
            "rainfall": "mm/day",
            "wind_speed": "m/s",
            "pressure": "hPa",
        }
        for ind in indicators:
            assert ind["key"] in expected_units
            assert ind["unit"] == expected_units[ind["key"]]
            assert ind["available"] is True
            assert ind["value"] is not None
            assert ind["anomaly"] is not None
            assert ind["level"] in ("Low", "Moderate", "High")

    def test_daily_weather_differs_within_same_regime(self, client):
        d1 = client.get("/api/daily/2024-06-15/weather").json()
        d2 = client.get("/api/daily/2024-07-15/weather").json()
        # Both fall in Southwest Monsoon yet have distinct daily meteorological values
        assert d1["regime_id"] == d2["regime_id"]
        vals1 = {i["key"]: i["value"] for i in d1["indicators"]}
        vals2 = {i["key"]: i["value"] for i in d2["indicators"]}
        assert vals1 != vals2

    def test_daily_weather_all_four_regimes(self, client):
        sample_dates = [
            ("2023-10-27", 0),  # Post-Monsoon
            ("2023-07-26", 1),  # Southwest Monsoon
            ("2021-01-15", 2),  # Winter
            ("2024-04-15", 3),  # Pre-Monsoon
        ]
        seen_regimes = set()
        for dt, expected_rid in sample_dates:
            resp = client.get(f"/api/daily/{dt}/weather")
            assert resp.status_code == 200
            payload = resp.json()
            assert payload["available"] is True
            assert payload["regime_id"] == expected_rid
            seen_regimes.add(payload["regime_id"])
            assert len(payload["indicators"]) == 5
        assert seen_regimes == {0, 1, 2, 3}

    def test_daily_weather_out_of_range(self, client):
        assert client.get("/api/daily/2020-12-31/weather").status_code == 400
        assert client.get("/api/daily/2026-01-01/weather").status_code == 400

    def test_daily_weather_unavailable_graceful(self, client, cache, monkeypatch):
        from datetime import date as dt_date
        monkeypatch.setattr(cache, "_daily_weather_index", {})
        monkeypatch.setattr(cache, "_daily_weather_stats", {})
        resp = client.get("/api/daily/2024-06-15/weather")
        assert resp.status_code == 200
        payload = resp.json()
        assert payload["available"] is False
        assert len(payload["indicators"]) == 5
        for ind in payload["indicators"]:
            assert ind["available"] is False
            assert ind["value"] is None
            assert ind["level"] is None
        summary = cache.get_daily_weather_summary(dt_date(2024, 6, 15))
        assert summary["available"] is False

    def test_monthly_stats_match_netcdf_march_2022_2023_2024(self, client):
        """Independently validate all 5 weather parameters for March 2022, 2023, 2024."""
        import xarray as xr

        var_by_key = {
            "temperature": "temperature_mean",
            "humidity": "relative_humidity_mean",
            "rainfall": "precipitation_total_mm",
            "wind_speed": "wind_speed_mean",
            "pressure": "mean_sea_level_pressure_hpa",
        }
        for yr in (2022, 2023, 2024):
            ds = xr.open_dataset(rf"D:\ERA5_Raw_Archive\processed\era5_india_daily_{yr}.nc")
            sub = ds.sel(time=ds["time"].dt.month == 3)
            w_lat = np.cos(np.deg2rad(sub["latitude"].values))[None, :, None]
            resp = client.get(f"/api/daily/{yr}-03-15/weather")
            assert resp.status_code == 200
            payload = resp.json()
            assert payload["month_label"] == f"Mar {yr}"
            assert payload["month_days"] == 31
            assert payload["available"] is True

            for ind in payload["indicators"]:
                var = var_by_key[ind["key"]]
                arr = sub[var].values
                w_all = np.broadcast_to(w_lat, arr.shape)
                daily_means = np.sum(arr * w_all, axis=(1, 2)) / np.sum(w_all, axis=(1, 2))
                assert abs(ind["monthly_min"] - round(float(np.min(daily_means)), 2)) <= 0.01
                assert abs(ind["monthly_median"] - round(float(np.median(daily_means)), 2)) <= 0.01
                assert abs(ind["monthly_mean"] - round(float(np.mean(daily_means)), 2)) <= 0.01
                assert abs(ind["monthly_max"] - round(float(np.max(daily_means)), 2)) <= 0.01
                assert abs(ind["monthly_grid_min"] - round(float(np.nanmin(arr)), 2)) <= 0.01
                assert abs(ind["monthly_grid_max"] - round(float(np.nanmax(arr)), 2)) <= 0.01
            ds.close()
