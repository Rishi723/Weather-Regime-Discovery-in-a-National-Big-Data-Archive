"""
tests/test_scientific_formulas.py — Thermodynamic & Physical Formula Verification Tests
"""
import unittest
import numpy as np


class TestScientificFormulas(unittest.TestCase):
    """Verify scientific formulas, constants, conversions, and boundary checks."""

    def test_august_roche_magnus_constants(self):
        """
        Verify saturation vapour pressure and relative humidity formulation:
        es(T) = 6.112 * exp((17.67 * T) / (T + 243.5)) with T in Celsius.
        """
        # Test reference point: at T = 0.0 °C, es must be exactly 6.112 hPa
        t_c = 0.0
        es_0 = 6.112 * np.exp((17.67 * t_c) / (t_c + 243.5))
        self.assertAlmostEqual(es_0, 6.112, places=4)

        # Test reference point at T = 20.0 °C: es ≈ 23.37 hPa (standard meteorological table value)
        t_20 = 20.0
        es_20 = 6.112 * np.exp((17.67 * t_20) / (t_20 + 243.5))
        self.assertAlmostEqual(es_20, 23.37, delta=0.1)

    def test_relative_humidity_calculation_and_clamping(self):
        """
        Verify RH calculation: 100 * (e(Td) / es(T)) with [0, 100]% clamping.
        """
        def calc_rh(t_c, td_c):
            es = 6.112 * np.exp((17.67 * t_c) / (t_c + 243.5))
            e = 6.112 * np.exp((17.67 * td_c) / (td_c + 243.5))
            rh = 100.0 * (e / es)
            return np.clip(rh, 0.0, 100.0)

        # When T == Td, RH must be 100.0%
        rh_sat = calc_rh(25.0, 25.0)
        self.assertAlmostEqual(rh_sat, 100.0, places=4)

        # When T = 30°C, Td = 15°C, RH ≈ 40%
        rh_dry = calc_rh(30.0, 15.0)
        self.assertTrue(35.0 <= rh_dry <= 45.0)

        # Extreme case: Td > T (supersaturation in numerical model / sensor artifact) must clamp to 100.0%
        rh_super = calc_rh(20.0, 25.0)
        self.assertEqual(rh_super, 100.0)

        # Negative extreme dewpoint
        rh_low = calc_rh(30.0, -50.0)
        self.assertTrue(0.0 <= rh_low <= 5.0)

    def test_unit_conversions(self):
        """Verify temperature (K -> °C) and pressure (Pa -> hPa) conversions."""
        # Temperature: K - 273.15
        t_k = np.array([273.15, 300.0, 310.15])
        t_c = t_k - 273.15
        np.testing.assert_allclose(t_c, [0.0, 26.85, 37.0], rtol=1e-5)

        # Pressure: Pa / 100.0 -> hPa
        p_pa = np.array([101325.0, 100000.0, 95000.0])
        p_hpa = p_pa / 100.0
        np.testing.assert_allclose(p_hpa, [1013.25, 1000.0, 950.0], rtol=1e-5)

    def test_wind_speed_vector_magnitude(self):
        """Verify wind speed calculation ws = sqrt(u^2 + v^2)."""
        u = np.array([3.0, -3.0, 0.0, 6.0])
        v = np.array([4.0, 4.0, 10.0, -8.0])
        ws = np.sqrt(u**2 + v**2)
        np.testing.assert_allclose(ws, [5.0, 5.0, 10.0, 10.0], rtol=1e-5)

        # Mean scalar wind speed must be >= vector magnitude of mean wind components
        u_mean = np.mean(u)
        v_mean = np.mean(v)
        ws_mean = np.mean(ws)
        vec_mean = np.sqrt(u_mean**2 + v_mean**2)
        self.assertTrue(ws_mean >= vec_mean - 1e-6)

    def test_precipitation_aggregation_and_log1p(self):
        """Verify precipitation conversion (m -> mm) and log1p transformation."""
        # 24 hourly values of 0.001 m (1 mm/hr) = 24 mm/day
        hourly_m = np.full(24, 0.001)
        daily_mm = np.sum(hourly_m) * 1000.0
        self.assertAlmostEqual(daily_mm, 24.0, places=4)

        # log1p transformation: ln(1 + P)
        # When P = 0 -> log1p(0) = 0
        self.assertEqual(np.log1p(0.0), 0.0)

        # When P = 24.0 mm -> log1p(24) = ln(25) ≈ 3.2189
        self.assertAlmostEqual(np.log1p(24.0), np.log(25.0), places=6)

        # Monotonicity test: P1 < P2 => log1p(P1) < log1p(P2)
        p_arr = np.array([0.0, 5.0, 25.0, 100.0, 500.0])
        log_arr = np.log1p(p_arr)
        self.assertTrue(np.all(np.diff(log_arr) > 0))


if __name__ == "__main__":
    unittest.main()
