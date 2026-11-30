"""
tests/test_configuration.py — Configuration & Path Resolution Tests
"""
import unittest
import os
import tempfile
from pathlib import Path

# Add project root to sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
import sys
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from weather_regimes.core.config import (
    get_project_config,
    get_dataset_config,
    get_archive_path,
    get_project_dir,
    ensure_directory,
    PROJECT_ROOT as CONFIG_PROJECT_ROOT,
)


class TestConfiguration(unittest.TestCase):
    """Test zero-side-effect configuration loading and path resolution."""

    def test_project_config_keys(self):
        """Verify project_config.yaml contains required keys and parameters."""
        cfg = get_project_config()
        self.assertIn("project", cfg)
        self.assertIn("paths", cfg)
        self.assertEqual(cfg["project"]["name"], "Weather Regime Discovery in a National Big Data Archive")
        self.assertEqual(cfg["project"]["problem_id"], "SIH26069")
        self.assertEqual(cfg["project"]["random_seed"], 42)

    def test_dataset_config_domain(self):
        """Verify dataset_config.yaml domain coordinates and variables."""
        cfg = get_dataset_config()
        self.assertIn("domain", cfg)
        self.assertIn("variables_raw", cfg)
        self.assertIn("features_daily", cfg)
        
        domain = cfg["domain"]
        self.assertEqual(domain["north"], 37.0)
        self.assertEqual(domain["south"], 6.0)
        self.assertEqual(domain["west"], 68.0)
        self.assertEqual(domain["east"], 98.0)
        self.assertEqual(domain["resolution_deg"], 0.25)
        self.assertEqual(domain["lat_points"], 125)
        self.assertEqual(domain["lon_points"], 121)
        self.assertEqual(domain["total_spatial_points"], 15125)
        
        # Verify 7 raw variables and 11 derived features
        self.assertEqual(len(cfg["variables_raw"]), 7)
        self.assertEqual(len(cfg["features_daily"]), 11)
        self.assertEqual(len(cfg["features_core_pca"]), 6)
        self.assertEqual(len(cfg["features_auxiliary"]), 5)

    def test_project_root_independence(self):
        """Verify PROJECT_ROOT resolution is working-directory independent."""
        self.assertTrue(CONFIG_PROJECT_ROOT.exists())
        self.assertTrue((CONFIG_PROJECT_ROOT / "configs").exists())
        self.assertEqual(str(CONFIG_PROJECT_ROOT).lower(), str(PROJECT_ROOT).lower())

    def test_archive_path_resolution(self):
        """Verify archive paths resolve to Drive D: without writing to D:."""
        raw_2023 = get_archive_path(2023, processed=False)
        proc_2023 = get_archive_path(2023, processed=True)
        
        self.assertTrue(str(raw_2023).startswith(r"D:\ERA5_Raw_Archive"))
        self.assertTrue(str(proc_2023).startswith(r"D:\ERA5_Raw_Archive\processed"))
        self.assertEqual(raw_2023.name, "era5_india_hourly_2023.grib")
        self.assertEqual(proc_2023.name, "era5_india_daily_2023.nc")

    def test_zero_import_side_effects(self):
        """Verify importing config module creates no temporary files or directories."""
        configs_dir = CONFIG_PROJECT_ROOT / "configs"
        before_files = set(os.listdir(configs_dir))
        
        # Re-import / call getters
        _ = get_project_config()
        _ = get_dataset_config()
        
        after_files = set(os.listdir(configs_dir))
        self.assertEqual(before_files, after_files)

    def test_explicit_ensure_directory(self):
        """Verify ensure_directory only creates paths when explicitly invoked."""
        with tempfile.TemporaryDirectory() as tmp_dir:
            target_sub = Path(tmp_dir) / "test_nested" / "output_dir"
            self.assertFalse(target_sub.exists())
            
            created = ensure_directory(target_sub)
            self.assertTrue(created.exists())
            self.assertTrue(created.is_dir())


if __name__ == "__main__":
    unittest.main()
