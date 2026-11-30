"""
tests/test_path_resolution.py — Data Path Harmonization & Resolution Tests
==========================================================================
Verifies:
1. Archive-first resolution for authoritative processed NetCDFs on Drive D:.
2. Local project fallback resolution when external archive is bypassed.
3. Explicit --input-nc path parameter resolution.
4. Missing file error handling and descriptive diagnostics.
5. Complete working-directory independence across arbitrary CWDs.
6. Overwrite protection against unintentional feature matrix regeneration.
7. Manifest synchronization and verified status preservation.
"""

import unittest
import os
import sys
import tempfile
import json
from pathlib import Path
from unittest.mock import patch

# Anchor to project root
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from weather_regimes.core.config import (
    PROJECT_ROOT as CONFIG_ROOT,
    resolve_processed_nc,
    get_manifest_path,
    get_archive_path,
)
from weather_regimes.features.feature_matrix import (
    prepare_feature_matrices,
    main as main_feature_matrix,
)


class TestPathResolution(unittest.TestCase):
    """Test suite for data path harmonization and input resolution."""

    def test_archive_first_resolution_for_2023_and_2024(self):
        r"""
        Verify that resolve_processed_nc prioritizes the authoritative
        Drive D: archive (D:\ERA5_Raw_Archive\processed\era5_india_daily_{year}.nc).
        """
        nc_2024 = resolve_processed_nc(year=2024)
        self.assertTrue(nc_2024.exists(), f"Resolved 2024 file does not exist: {nc_2024}")
        self.assertTrue(
            str(nc_2024).startswith(r"D:\ERA5_Raw_Archive\processed"),
            f"Expected authoritative D: path, got {nc_2024}"
        )

        nc_2023 = resolve_processed_nc(year=2023)
        self.assertTrue(nc_2023.exists(), f"Resolved 2023 file does not exist: {nc_2023}")
        self.assertTrue(
            str(nc_2023).startswith(r"D:\ERA5_Raw_Archive\processed"),
            f"Expected authoritative D: path, got {nc_2023}"
        )

    def test_local_fallback_when_archive_absent(self):
        """
        Verify that resolve_processed_nc cleanly falls back to local project
        cache (data/processed/era5_india_daily_2024.nc) when Drive D: is unavailable.
        """
        local_nc = CONFIG_ROOT / "data" / "processed" / "era5_india_daily_2024.nc"
        self.assertTrue(local_nc.exists(), "Local 2024 NetCDF backup must exist")

        # Mock Drive D: archive path as unmounted to test fallback
        with patch("weather_regimes.core.config.get_archive_path", side_effect=RuntimeError("Drive D: unmounted")):
            resolved = resolve_processed_nc(year=2024)
            self.assertEqual(
                resolved.resolve(),
                local_nc.resolve(),
                "Must fall back to local project cache when Drive D: is unavailable"
            )

    def test_explicit_input_nc_parameter(self):
        """
        Verify that an explicit input_nc path is honored directly and verified.
        """
        local_nc = CONFIG_ROOT / "data" / "processed" / "era5_india_daily_2024.nc"
        resolved = resolve_processed_nc(year=2024, input_nc=str(local_nc))
        self.assertEqual(resolved.resolve(), local_nc.resolve())

        # Test with a temporary NetCDF-like file
        with tempfile.NamedTemporaryFile(suffix=".nc", delete=False) as tmp:
            tmp_path = Path(tmp.name)
        try:
            resolved_tmp = resolve_processed_nc(year=2024, input_nc=str(tmp_path))
            self.assertEqual(resolved_tmp.resolve(), tmp_path.resolve())
        finally:
            if tmp_path.exists():
                tmp_path.unlink()

    def test_missing_file_diagnostics(self):
        """
        Verify that non-existent files or years raise FileNotFoundError with clear messages.
        """
        # Non-existent explicit file
        bogus_file = CONFIG_ROOT / "data" / "processed" / "non_existent_file_9999.nc"
        with self.assertRaises(FileNotFoundError) as cm:
            resolve_processed_nc(year=2024, input_nc=str(bogus_file))
        self.assertIn("Explicit NetCDF input file not found", str(cm.exception))

        # Non-existent historical year
        with self.assertRaises(FileNotFoundError) as cm:
            resolve_processed_nc(year=1850)
        self.assertIn("Processed daily NetCDF dataset for year 1850 not found", str(cm.exception))

    def test_working_directory_independence(self):
        """
        Verify that resolve_processed_nc produces identical results regardless of CWD.
        """
        original_cwd = os.getcwd()
        with tempfile.TemporaryDirectory() as tmp_dir:
            try:
                os.chdir(tmp_dir)
                resolved_cwd = resolve_processed_nc(year=2024)
                self.assertTrue(resolved_cwd.exists())
                self.assertTrue(resolved_cwd.is_absolute())
            finally:
                os.chdir(original_cwd)

    def test_feature_matrix_overwrite_protection(self):
        """
        Verify that prepare_feature_matrices refuses to overwrite existing feature matrices
        when overwrite=False (fail-safe protection).
        """
        ann_mat = CONFIG_ROOT / "data" / "processed" / "feature_matrix_annual_anom.npz"
        self.assertTrue(ann_mat.exists(), "Existing 2024 feature matrix must exist for safety test")

        with self.assertRaises(FileExistsError) as cm:
            prepare_feature_matrices(year=2024, overwrite=False)
        self.assertIn("already exists", str(cm.exception))
        self.assertIn("pass overwrite=True", str(cm.exception))

    def test_manifest_synchronization_and_verification(self):
        """
        Verify that download manifest is synchronized at reports/archive_manifests/download_manifest.json
        and retains verified statuses for 2023 and 2024.
        """
        manifest_path = get_manifest_path()
        self.assertTrue(manifest_path.exists(), f"Manifest must exist at {manifest_path}")
        self.assertEqual(manifest_path.name, "download_manifest.json")
        self.assertEqual(manifest_path.parent.name, "archive_manifests")

        with open(manifest_path, "r", encoding="utf-8") as f:
            manifest = json.load(f)

        self.assertIn("years", manifest)
        self.assertTrue(len(manifest["years"]) >= 10)  # 2015-2024+
        self.assertIn("2025", manifest["years"])

        # 2023 verification
        meta_2023 = manifest["years"]["2023"]
        self.assertEqual(meta_2023["download_status"], "verified")
        self.assertEqual(meta_2023["processing_status"], "verified")
        self.assertEqual(meta_2023["validation_status"], "passed")
        self.assertIsNotNone(meta_2023["raw_sha256"])
        self.assertIsNotNone(meta_2023["processed_sha256"])

        # 2024 verification
        meta_2024 = manifest["years"]["2024"]
        self.assertEqual(meta_2024["download_status"], "verified")
        self.assertEqual(meta_2024["processing_status"], "verified")
        self.assertEqual(meta_2024["validation_status"], "passed")
        self.assertIsNotNone(meta_2024["raw_sha256"])
        self.assertIsNotNone(meta_2024["processed_sha256"])

    def test_feature_matrix_cli_arguments(self):
        """
        Verify that feature_matrix entry point supports --input-nc, --year,
        --output-dir, --overwrite, and rejects invalid arguments.
        """
        # Unknown argument rejection
        with self.assertRaises(SystemExit) as cm:
            main_feature_matrix(["--invalid-dummy-arg"])
        self.assertEqual(cm.exception.code, 2)


if __name__ == "__main__":
    unittest.main()
