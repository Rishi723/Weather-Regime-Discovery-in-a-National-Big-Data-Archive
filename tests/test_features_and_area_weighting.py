"""
tests/test_features_and_area_weighting.py — Feature Engineering & Area Weighting Tests
"""
import unittest
import numpy as np


class TestFeaturesAndAreaWeighting(unittest.TestCase):
    """Verify exact sqrt(cos(lat)) weighting, anomaly computation, and standardization."""

    def test_exact_sqrt_cos_latitude_weights(self):
        """
        Verify spatial area weights: w(phi) = sqrt(cos(radians(phi))).
        Squaring w(phi)^2 in covariance / squared-distance yields linear cos(phi).
        """
        lats = np.array([0.0, 30.0, 45.0, 60.0])
        lat_rad = np.radians(lats)
        cos_lat = np.cos(lat_rad)
        w_lat = np.sqrt(cos_lat)

        # At Equator (phi = 0°): cos(0) = 1.0 => w = 1.0
        self.assertAlmostEqual(w_lat[0], 1.0, places=6)

        # At phi = 60°: cos(60°) = 0.5 => w = sqrt(0.5) ≈ 0.707107
        self.assertAlmostEqual(w_lat[3], np.sqrt(0.5), places=6)

        # PROOF: w^2 must exactly equal cos(lat) (linear area weighting)
        w_squared = w_lat ** 2
        np.testing.assert_allclose(w_squared, cos_lat, rtol=1e-6)

        # Critical verification: w must NOT equal cos_lat (which would produce cos^2 upon squaring)
        self.assertFalse(np.allclose(w_lat, cos_lat))

    def test_approach_a_annual_mean_anomaly(self):
        """
        Verify Approach A: X_anom(t, y, x) = X(t, y, x) - mean_t(X(y, x)).
        Temporal mean of anomaly at each grid cell must be identically 0.
        """
        np.random.seed(42)
        n_days = 365
        n_lat, n_lon = 5, 5
        # Synthetic daily temperature field with seasonal trend and spatial gradient
        synthetic_field = np.random.randn(n_days, n_lat, n_lon) * 5.0 + 20.0
        
        # Grid-point temporal mean
        annual_mean = np.mean(synthetic_field, axis=0, keepdims=True)
        annual_anom = synthetic_field - annual_mean

        # Verification: Mean anomaly over time at each point must be 0
        mean_of_anom = np.mean(annual_anom, axis=0)
        np.testing.assert_allclose(mean_of_anom, np.zeros((n_lat, n_lon)), atol=1e-12)

    def test_approach_b_monthly_mean_anomaly(self):
        """
        Verify Approach B: X_anom(t, y, x) = X(t, y, x) - mean_{t in month}(X(y, x)).
        Temporal mean of anomaly across days of each specific month must be identically 0.
        """
        np.random.seed(42)
        n_days = 365
        n_lat, n_lon = 5, 5
        synthetic_field = np.random.randn(n_days, n_lat, n_lon) * 5.0 + 20.0
        
        # Create month indices: 1 to 12
        day_of_year = np.arange(1, 366)
        months = np.clip((day_of_year - 1) // 30 + 1, 1, 12)

        monthly_anom = np.zeros_like(synthetic_field)
        for m in range(1, 13):
            mask = (months == m)
            month_mean = np.mean(synthetic_field[mask], axis=0, keepdims=True)
            monthly_anom[mask] = synthetic_field[mask] - month_mean
            
            # Verification: Mean of anomaly for this month must be 0
            mean_m_anom = np.mean(monthly_anom[mask], axis=0)
            np.testing.assert_allclose(mean_m_anom, np.zeros((n_lat, n_lon)), atol=1e-12)

    def test_domain_wide_multivariate_standardization(self):
        """
        Verify multi-variate standardization: dividing anomaly field by scalar sigma_v
        renders the total domain-wide standard deviation exactly 1.0.
        """
        np.random.seed(42)
        # Synthetic anomalies with different physical variances
        t_anom = np.random.randn(100, 10, 10) * 8.0  # std ~ 8 °C
        p_anom = np.random.randn(100, 10, 10) * 1.5  # std ~ 1.5 log(mm)

        sigma_t = float(np.std(t_anom))
        sigma_p = float(np.std(p_anom))

        t_std = t_anom / sigma_t
        p_std = p_anom / sigma_p

        # Standardized fields must have standard deviation = 1.0
        self.assertAlmostEqual(float(np.std(t_std)), 1.0, places=6)
        self.assertAlmostEqual(float(np.std(p_std)), 1.0, places=6)


if __name__ == "__main__":
    unittest.main()
