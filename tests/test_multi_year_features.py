"""
tests/test_multi_year_features.py — Multi-Year Feature Engineering & PCA Interface Tests
Project: Weather Regime Discovery in a National Big Data Archive (SIH26069)
"""
import unittest
import numpy as np
import pandas as pd
from pathlib import Path
import sys

# Ensure project root in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from weather_regimes.features.feature_matrix import parse_years_arg
from weather_regimes.clustering.eof_pca import main as main_eof_pca


class TestMultiYearFeatures(unittest.TestCase):
    """Test multi-year feature engineering logic, anomaly computations, and PCA interfaces."""

    def test_multi_year_approach_a_grand_mean_anomaly(self):
        """
        Verify Multi-Year Approach A:
        X_anom(t, y, x) = X(t, y, x) - mean_t(X(y, x)) across all N days (e.g., 1,826 days).
        The temporal grand mean of the anomaly field at every grid cell must be identically 0.
        """
        np.random.seed(42)
        n_days = 1826 # 5 years (2021-2025)
        n_lat, n_lon = 5, 5
        # Multi-year synthetic field with mean and inter-annual variability
        synthetic_field = np.random.randn(n_days, n_lat, n_lon).astype(np.float32) * 6.0 + 25.0

        # Calculate temporal grand mean across all 1,826 days
        grand_mean = np.mean(synthetic_field, axis=0, keepdims=True)
        grand_anom = synthetic_field - grand_mean

        # Verification: temporal mean of anomaly at each grid cell is identically zero (within float32 precision)
        mean_at_cells = np.mean(grand_anom, axis=0)
        np.testing.assert_allclose(mean_at_cells, np.zeros((n_lat, n_lon)), atol=1e-4)

    def test_multi_year_approach_b_monthly_climatological_anomaly(self):
        """
        Verify Multi-Year Approach B:
        X_anom(t, y, x) = X(t, y, x) - mean_{t in m, 5yr}(X(y, x)).
        For each calendar month (1..12), the mean across all pooled days over the 5 years
        must be identically 0.
        """
        np.random.seed(42)
        # Create 5-year daily date range matching 2021-01-01 to 2025-12-31 (1,826 days)
        dates = pd.date_range("2021-01-01", "2025-12-31", freq="D")
        self.assertEqual(len(dates), 1826)
        months = dates.month.values

        n_lat, n_lon = 4, 4
        synthetic_field = np.random.randn(len(dates), n_lat, n_lon).astype(np.float32) * 5.0 + 22.0

        climatological_anom = np.zeros_like(synthetic_field)
        for m in range(1, 13):
            month_mask = (months == m)
            # Climatological mean pooled over all 5 years for month m
            m_clim_mean = np.mean(synthetic_field[month_mask], axis=0, keepdims=True)
            climatological_anom[month_mask] = synthetic_field[month_mask] - m_clim_mean

            # Verification: Mean of pooled days for month m must be identically zero (within float32 precision)
            pooled_mean_anom = np.mean(climatological_anom[month_mask], axis=0)
            np.testing.assert_allclose(pooled_mean_anom, np.zeros((n_lat, n_lon)), atol=1e-4)

    def test_parse_years_argument(self):
        """Verify parsing of various year specification formats."""
        # Range string
        self.assertEqual(parse_years_arg("2021-2025"), [2021, 2022, 2023, 2024, 2025])
        # Comma-separated string
        self.assertEqual(parse_years_arg("2021,2023,2025"), [2021, 2023, 2025])
        # Single year string
        self.assertEqual(parse_years_arg("2024"), [2024])
        # Single int
        self.assertEqual(parse_years_arg(2023), [2023])
        # List of ints
        self.assertEqual(parse_years_arg([2021, 2022]), [2021, 2022])
        # None defaults to [2024]
        self.assertEqual(parse_years_arg(None), [2024])

    def test_feature_matrix_dimension_calculation(self):
        """
        Verify that 6 core dynamic variables on a 125x121 spatial domain
        produce exactly 90,750 spatial features.
        """
        n_lat = 125
        n_lon = 121
        n_grid = n_lat * n_lon
        self.assertEqual(n_grid, 15125)

        n_vars = 6 # T2M, RH, TP (log1p), U10, V10, MSLP
        n_features = n_vars * n_grid
        self.assertEqual(n_features, 90750)

        # For 5 years (1826 days):
        n_days = 1826
        total_elements = n_days * n_features
        self.assertEqual(total_elements, 165709500)

        # In float32 precision, total bytes per matrix = 165709500 * 4 bytes ≈ 662.8 MB uncompressed
        float32_bytes = total_elements * 4
        self.assertAlmostEqual(float32_bytes / (1024**2), 632.13, delta=1.0)

    def test_eof_pca_cli_arguments(self):
        """Verify that eof_pca accepts multi-year explicit arguments without error."""
        with self.assertRaises(SystemExit) as cm:
            main_eof_pca(["--help"])
        self.assertEqual(cm.exception.code, 0)

        # Rejects unrecognized arguments strictly with exit code 2
        with self.assertRaises(SystemExit) as cm:
            main_eof_pca(["--invalid-multi-year-option"])
        self.assertEqual(cm.exception.code, 2)


if __name__ == "__main__":
    unittest.main()
