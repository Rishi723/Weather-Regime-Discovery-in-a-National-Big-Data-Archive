"""
tests/test_cli_validation.py — Strict CLI Argument Validation Tests
"""
import unittest
import sys
from pathlib import Path

# Add project root to sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

# Import modular main functions
from weather_regimes.ingestion.check_storage import main as main_check_storage
from weather_regimes.ingestion.inspect_data import main as main_inspect_data
from weather_regimes.ingestion.download_era5 import main as main_download_era5
from weather_regimes.ingestion.verify_grib import main as main_verify_grib
from weather_regimes.preprocessing.quality_check import main as main_quality_check
from weather_regimes.preprocessing.audit_pipeline import main as main_audit_pipeline
from weather_regimes.preprocessing.preprocess_yearly import main as main_preprocess_yearly
from weather_regimes.preprocessing.validate_yearly import main as main_validate_yearly
from weather_regimes.analysis.eda import main as main_eda
from weather_regimes.features.feature_matrix import main as main_feature_matrix
from weather_regimes.clustering.eof_pca import main as main_eof_pca
from weather_regimes.clustering.cluster_models import main as main_cluster_models
from weather_regimes.clustering.season_baseline import main as main_season_baseline
from weather_regimes.clustering.interpret_regimes import main as main_interpret_regimes
from weather_regimes.clustering.audit_regimes import main as main_audit_regimes


class TestCLIValidation(unittest.TestCase):
    """Test that all modular entry points validate CLI arguments strictly."""

    def test_help_flags_exit_zero(self):
        """Verify all entry points return exit code 0 when invoked with --help."""
        modules = [
            ("check_storage", main_check_storage),
            ("inspect_data", main_inspect_data),
            ("download_era5", main_download_era5),
            ("verify_grib", main_verify_grib),
            ("quality_check", main_quality_check),
            ("audit_pipeline", main_audit_pipeline),
            ("preprocess_yearly", main_preprocess_yearly),
            ("validate_yearly", main_validate_yearly),
            ("eda", main_eda),
            ("feature_matrix", main_feature_matrix),
            ("eof_pca", main_eof_pca),
            ("cluster_models", main_cluster_models),
            ("season_baseline", main_season_baseline),
            ("interpret_regimes", main_interpret_regimes),
            ("audit_regimes", main_audit_regimes),
        ]
        
        for name, main_fn in modules:
            with self.subTest(module=name):
                with self.assertRaises(SystemExit) as cm:
                    # Redirect stderr/stdout during --help
                    main_fn(["--help"])
                self.assertEqual(cm.exception.code, 0, f"Module {name} --help did not exit with code 0")

    def test_unsupported_flags_rejected_with_code_2(self):
        """Verify unsupported arguments are strictly rejected with exit code 2."""
        modules_non_param = [
            ("check_storage", main_check_storage),
            ("inspect_data", main_inspect_data),
            ("quality_check", main_quality_check),
            ("audit_pipeline", main_audit_pipeline),
            ("eda", main_eda),
            ("feature_matrix", main_feature_matrix),
            ("eof_pca", main_eof_pca),
            ("cluster_models", main_cluster_models),
            ("season_baseline", main_season_baseline),
            ("interpret_regimes", main_interpret_regimes),
            ("audit_regimes", main_audit_regimes),
        ]
        
        for name, main_fn in modules_non_param:
            with self.subTest(module=name):
                with self.assertRaises(SystemExit) as cm:
                    main_fn(["--unsupported-invalid-arg"])
                self.assertEqual(cm.exception.code, 2, f"Module {name} did not exit with code 2 on unsupported arg")

    def test_parameterized_modules_argument_rejection(self):
        """Verify parameterized modules reject extra unknown flags with exit code 2."""
        # download_era5 with valid year plus invalid arg
        with self.assertRaises(SystemExit) as cm:
            main_download_era5(["--year", "2023", "--bogus-flag"])
        self.assertEqual(cm.exception.code, 2)

        # preprocess_yearly with required year plus invalid arg
        with self.assertRaises(SystemExit) as cm:
            main_preprocess_yearly(["--year", "2023", "--bogus-flag"])
        self.assertEqual(cm.exception.code, 2)

        # validate_yearly with invalid arg
        with self.assertRaises(SystemExit) as cm:
            main_validate_yearly(["--year", "2023", "--bogus-flag"])
        self.assertEqual(cm.exception.code, 2)

        # verify_grib with required args plus invalid arg
        with self.assertRaises(SystemExit) as cm:
            main_verify_grib(["--grib", "dummy.grib", "--year", "2023", "--bogus-flag"])
        self.assertEqual(cm.exception.code, 2)


if __name__ == "__main__":
    unittest.main()
