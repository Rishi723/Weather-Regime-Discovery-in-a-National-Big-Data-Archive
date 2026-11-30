"""
tests/test_audit_phase9.py — Automated Verification for Phase 9B Scientific Audit
Project: Weather Regime Discovery in a National Big Data Archive (SIH26069)
"""
import unittest
from pathlib import Path
import numpy as np
import pandas as pd

proj_root = Path(__file__).resolve().parent.parent
clust_dir = Path(r"D:\ERA5_Raw_Archive\processed\clustering_2021_2025")


class TestAuditPhase9(unittest.TestCase):
    """Automated tests verifying the findings of Phase 9B independent audit."""

    @classmethod
    def setUpClass(cls):
        cls.metrics_csv = clust_dir / "metrics" / "multi_year_clustering_metrics_summary.csv"
        cls.assign_csv = clust_dir / "assignments" / "cluster_assignments_2021_2025.csv"
        cls.comp_dir = clust_dir / "composites"
        if cls.metrics_csv.exists():
            cls.df_metrics = pd.read_csv(cls.metrics_csv)
        if cls.assign_csv.exists():
            cls.df_assign = pd.read_csv(cls.assign_csv)

    def test_total_configurations_count(self):
        """Verify exactly 192 configurations were executed in Phase 9."""
        if not self.metrics_csv.exists():
            self.skipTest("Metrics CSV missing.")
        self.assertEqual(len(self.df_metrics), 192)
        # All 192 configurations must have status == 'OK'
        self.assertEqual((self.df_metrics["status"] == "OK").sum(), 192)

    def test_daily_assignment_exact_counts(self):
        """Verify exact daily counts for Approach A K-Means K=4."""
        if not self.assign_csv.exists():
            self.skipTest("Assignments CSV missing.")
        labels = self.df_assign["appA_K-Means_k4"].values
        self.assertEqual(len(labels), 1826)
        counts = np.bincount(labels, minlength=4)
        np.testing.assert_array_equal(counts, np.array([232, 716, 537, 341]))

    def test_zero_winter_to_monsoon_transitions(self):
        """Verify exactly zero direct transitions between Winter and Monsoon."""
        if not self.assign_csv.exists():
            self.skipTest("Assignments CSV missing.")
        labels = self.df_assign["appA_K-Means_k4"].values
        # Winter is Regime 3 (index 2), Monsoon is Regime 2 (index 1)
        trans_counts = np.zeros((4, 4), dtype=int)
        for t in range(len(labels) - 1):
            trans_counts[labels[t], labels[t + 1]] += 1
        
        # Transitions between R3 (Winter) and R2 (Monsoon)
        self.assertEqual(trans_counts[2, 1], 0, "Non-zero transitions from Winter to Monsoon!")
        self.assertEqual(trans_counts[1, 2], 0, "Non-zero transitions from Monsoon to Winter!")

    def test_interannual_percentage_variance_bounded(self):
        """Verify that inter-annual cluster percentage standard deviation is below 4% points."""
        if not self.assign_csv.exists():
            self.skipTest("Assignments CSV missing.")
        df = self.df_assign
        years = [2021, 2022, 2023, 2024, 2025]
        labels = df["appA_K-Means_k4"].values
        yr_pcts = np.zeros((5, 4))
        for i, yr in enumerate(years):
            m = (df["year"] == yr).values
            yr_pcts[i] = np.bincount(labels[m], minlength=4) / m.sum() * 100.0
        
        stds = np.std(yr_pcts, axis=0)
        # All standard deviations must be <= 3.5% points
        for c in range(4):
            self.assertLess(stds[c], 3.5, f"Regime {c+1} inter-annual std dev exceeds bound: {stds[c]}")

    def test_approach_b_low_silhouette(self):
        """Verify that Approach B Silhouette scores remain in the range [0.0, 0.10], indicating weak geometric clustering."""
        if not self.metrics_csv.exists():
            self.skipTest("Metrics CSV missing.")
        df_b = self.df_metrics[self.df_metrics["anomaly_approach"] == "Approach_B"]
        max_sil_b = df_b["silhouette_score"].max()
        self.assertLess(max_sil_b, 0.10, f"Approach B Silhouette score unexpectedly high: {max_sil_b}")


if __name__ == "__main__":
    unittest.main()
