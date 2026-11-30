"""
src/verify_grib_scientific.py — Backward-Compatibility CLI Wrapper
Directs legacy executions to weather_regimes.ingestion.verify_grib.
"""
import sys
import warnings
from pathlib import Path

# Add project root to sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

warnings.warn(
    "src/verify_grib_scientific.py has moved to weather_regimes.ingestion.verify_grib. "
    "Please update your imports and scripts.",
    DeprecationWarning,
    stacklevel=2
)

from weather_regimes.ingestion.verify_grib import main

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
