"""
tests/test_clustering_utilities.py — Unsupervised Clustering & Evaluation Metric Tests
"""
import unittest
import numpy as np
from sklearn.cluster import KMeans, AgglomerativeClustering
from sklearn.mixture import GaussianMixture
from sklearn.metrics import (
    silhouette_score,
    davies_bouldin_score,
    calinski_harabasz_score,
    adjusted_rand_score,
    normalized_mutual_info_score,
)


class TestClusteringUtilities(unittest.TestCase):
    """Test clustering algorithms, quality metrics, and calendar baseline utilities."""

    @classmethod
    def setUpClass(cls):
        """Create small synthetic 2D dataset with 4 well-separated Gaussian clusters."""
        np.random.seed(42)
        n_samples_per_cluster = 30
        
        # 4 cluster centers
        c1 = np.random.randn(n_samples_per_cluster, 3) * 0.5 + np.array([5.0, 0.0, 0.0])
        c2 = np.random.randn(n_samples_per_cluster, 3) * 0.5 + np.array([-5.0, 0.0, 0.0])
        c3 = np.random.randn(n_samples_per_cluster, 3) * 0.5 + np.array([0.0, 5.0, 0.0])
        c4 = np.random.randn(n_samples_per_cluster, 3) * 0.5 + np.array([0.0, -5.0, 0.0])
        
        cls.X_synth = np.vstack([c1, c2, c3, c4])  # 120 samples, 3 features
        cls.true_labels = np.repeat([0, 1, 2, 3], n_samples_per_cluster)

    def test_kmeans_clustering(self):
        """Verify KMeans partitions data into K=4 clusters with high separation."""
        kmeans = KMeans(n_clusters=4, random_state=42, n_init=10)
        labels = kmeans.fit_predict(self.X_synth)
        
        self.assertEqual(len(np.unique(labels)), 4)
        self.assertEqual(len(labels), 120)
        
        # Check alignment with ground truth synthetic clusters
        ari = adjusted_rand_score(self.true_labels, labels)
        self.assertAlmostEqual(ari, 1.0, places=2)

    def test_gmm_and_hierarchical_clustering(self):
        """Verify Gaussian Mixture Models and Agglomerative Ward clustering."""
        # GMM
        gmm = GaussianMixture(n_components=4, random_state=42)
        gmm_labels = gmm.fit_predict(self.X_synth)
        self.assertEqual(len(np.unique(gmm_labels)), 4)
        
        # Agglomerative Ward
        ward = AgglomerativeClustering(n_clusters=4, linkage="ward")
        ward_labels = ward.fit_predict(self.X_synth)
        self.assertEqual(len(np.unique(ward_labels)), 4)

    def test_clustering_evaluation_metrics(self):
        """Verify Silhouette, Davies-Bouldin, and Calinski-Harabasz metrics."""
        kmeans = KMeans(n_clusters=4, random_state=42, n_init=10)
        labels = kmeans.fit_predict(self.X_synth)

        # Silhouette score: well-separated clusters must have score > 0.6
        sil = silhouette_score(self.X_synth, labels)
        self.assertTrue(0.6 <= sil <= 1.0, f"Expected high silhouette score, got {sil}")

        # Davies-Bouldin index: lower is better (< 0.5 for well-separated)
        dbi = davies_bouldin_score(self.X_synth, labels)
        self.assertTrue(0.0 <= dbi <= 0.6, f"Expected low DBI, got {dbi}")

        # Calinski-Harabasz index: higher is better (> 100 for well-separated)
        chi = calinski_harabasz_score(self.X_synth, labels)
        self.assertTrue(chi > 100.0, f"Expected high CHI, got {chi}")

    def test_calendar_baseline_alignment_metrics(self):
        """Verify Adjusted Rand Index and Normalized Mutual Information benchmark metrics."""
        # Perfect match
        ari_perf = adjusted_rand_score(self.true_labels, self.true_labels)
        nmi_perf = normalized_mutual_info_score(self.true_labels, self.true_labels)
        self.assertAlmostEqual(ari_perf, 1.0, places=6)
        self.assertAlmostEqual(nmi_perf, 1.0, places=6)

        # Random mismatch
        np.random.seed(99)
        random_labels = np.random.randint(0, 4, size=120)
        ari_rand = adjusted_rand_score(self.true_labels, random_labels)
        self.assertTrue(-0.1 <= ari_rand <= 0.15)


if __name__ == "__main__":
    unittest.main()
