"""
src/cluster_multi_year.py — CLI Wrapper for 5-Year Multi-Year Weather Regime Clustering
Directs execution to weather_regimes.clustering.multi_year_clustering.
"""
import sys
from pathlib import Path

# Add project root to sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from weather_regimes.clustering.multi_year_clustering import main

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
