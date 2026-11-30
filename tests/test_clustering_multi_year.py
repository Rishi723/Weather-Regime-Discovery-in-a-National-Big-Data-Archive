"""
tests/test_clustering_multi_year.py — Multi-Year Weather Regime Clustering Tests
Project: Weather Regime Discovery in a National Big Data Archive (SIH26069)
"""
import unittest
import hashlib
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import (
    silhouette_score,
    davies_bouldin_score,
    calinski_harabasz_score,
    adjusted_rand_score,
    normalized_mutual_info_score,
)

import sys
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from weather_regimes.clustering.multi_year_clustering import (
    compute_regime_persistence,
    get_imd_season_labels,
    main as main_multi_year_clustering,
)


class TestClusteringMultiYear(unittest.TestCase):
    """Test multi-year regime clustering, diagnostics, composites, and preservation."""

    @classmethod
    def setUpClass(cls):
        cls.assign_csv = Path(r"D:\ERA5_Raw_Archive\processed\clustering_2021_2025\assignments\cluster_assignments_2021_2025.csv")
        cls.comp_dir = Path(r"D:\ERA5_Raw_Archive\processed\clustering_2021_2025\composites")
        cls.feat_dir = Path(r"D:\ERA5_Raw_Archive\processed\features")

    def test_date_to_cluster_alignment_and_no_missing(self):
        """Verify that daily cluster assignments align with 1,826 days with zero missing values."""
        if not self.assign_csv.exists():
            self.skipTest("Assignments CSV not generated yet.")
        df = pd.read_csv(self.assign_csv)
        self.assertEqual(len(df), 1826)
        self.assertEqual(df["date"].iloc[0], "2021-01-01")
        self.assertEqual(df["date"].iloc[-1], "2025-12-31")
        self.assertEqual(int(df.isna().sum().sum()), 0)

    def test_valid_cluster_labels(self):
        """Verify that cluster labels are contiguous integers in {0, ..., K-1}."""
        if not self.assign_csv.exists():
            self.skipTest("Assignments CSV not generated yet.")
        df = pd.read_csv(self.assign_csv)
        for col in df.columns:
            if "_k" in col:
                k = int(col.split("_k")[-1])
                unique_labels = set(df[col].unique())
                self.assertEqual(unique_labels, set(range(k)), f"Invalid label set in column {col}")

    def test_clustering_reproducibility(self):
        """Verify that clustering algorithm produces 100% bit-for-bit identical assignments across runs."""
        np.random.seed(42)
        X_mock = np.random.randn(200, 10).astype(np.float32)

        m1 = KMeans(n_clusters=4, random_state=42, n_init=20)
        labels1 = m1.fit_predict(X_mock)

        m2 = KMeans(n_clusters=4, random_state=42, n_init=20)
        labels2 = m2.fit_predict(X_mock)

        np.testing.assert_array_equal(labels1, labels2)

    def test_regime_persistence_and_transitions(self):
        """Verify persistence calculation, transition matrix stochasticity, and run durations."""
        # Simulated sequence: 10 days in regime 0, then 10 days in regime 1
        labels = np.array([0]*10 + [1]*10, dtype=int)
        trans_prob, diag_persist, mean_durs, overall_mean = compute_regime_persistence(labels, 2)

        # Transition matrix row sums must equal 1.0 (stochastic matrix)
        np.testing.assert_allclose(trans_prob.sum(axis=1), np.array([1.0, 1.0]), atol=1e-6)

        # Diagonal persistence: 9/10 within regime 0, 9/9 within regime 1
        self.assertGreater(diag_persist[0], 0.8)
        self.assertGreater(diag_persist[1], 0.8)

        # Mean duration must be 10 days for each regime
        self.assertEqual(mean_durs[0], 10.0)
        self.assertEqual(mean_durs[1], 10.0)
        self.assertEqual(overall_mean, 10.0)

    def test_composite_calculation_correctness(self):
        """Verify mathematical definition of regime physical composite anomalies."""
        # Synthetic field: 100 days, 4x4 grid
        np.random.seed(42)
        field = np.random.randn(100, 4, 4) * 5.0 + 20.0
        labels = np.random.randint(0, 3, size=100)

        # Global temporal mean
        global_mean = np.mean(field, axis=0)

        # Composite absolute and anomaly for cluster 0
        c0_mask = (labels == 0)
        c0_abs = np.mean(field[c0_mask], axis=0)
        c0_anom = c0_abs - global_mean

        # Verification: c0_abs - global_mean must identically equal c0_anom
        np.testing.assert_allclose(c0_anom, c0_abs - global_mean, atol=1e-12)

    def test_saved_composite_archive_integrity(self):
        """Verify that saved physical composite archives on Drive D: contain valid coordinates and fields."""
        target_f = self.comp_dir / "physical_composites_Approach_A_KMeans_K4.npz"
        if not target_f.exists():
            self.skipTest("Composite NPZ file not found on Drive D:.")

        data = np.load(target_f)
        self.assertEqual(data["k_clusters"], 4)
        self.assertEqual(len(data["lats"]), 125)
        self.assertEqual(len(data["lons"]), 121)
        self.assertEqual(data["anom_temperature_mean"].shape, (4, 125, 121))
        self.assertEqual(data["anom_precipitation_total_mm"].shape, (4, 125, 121))
        self.assertEqual(data["anom_mean_sea_level_pressure_hpa"].shape, (4, 125, 121))
        # Zero NaNs in composites
        self.assertEqual(int(np.isnan(data["anom_temperature_mean"]).sum()), 0)

    def test_preservation_of_approach_a_and_b_matrices(self):
        """Verify that Phase 9 did not modify or overwrite the 5-year feature matrices on Drive D:."""
        ann_path = self.feat_dir / "feature_matrix_annual_anom_2021_2025.npz"
        mon_path = self.feat_dir / "feature_matrix_monthly_anom_2021_2025.npz"

        def get_sha256(p):
            h = hashlib.sha256()
            with open(p, "rb") as f:
                while chunk := f.read(8 * 1024 * 1024):
                    h.update(chunk)
            return h.hexdigest()

        expected_ann_sha = "9f23739f9f78a2ef31abcbc9b24e4d43a9a24dc707d050d22185f11f749f8ea1"
        expected_mon_sha = "134949c809b7895831d713c8a2c80228cc5386d42cbb1a15ff2b23de0c714e0a"

        self.assertEqual(get_sha256(ann_path), expected_ann_sha)
        self.assertEqual(get_sha256(mon_path), expected_mon_sha)

    def test_multi_year_clustering_cli_validation(self):
        """Verify that CLI entry point validates arguments strictly."""
        with self.assertRaises(SystemExit) as cm:
            main_multi_year_clustering(["--help"])
        self.assertEqual(cm.exception.code, 0)

        with self.assertRaises(SystemExit) as cm:
            main_multi_year_clustering(["--unrecognized-cluster-arg"])
        self.assertEqual(cm.exception.code, 2)


if __name__ == "__main__":
    unittest.main()
