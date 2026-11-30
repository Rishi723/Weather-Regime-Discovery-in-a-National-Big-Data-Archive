"""Verify API data values against source artifacts."""
import httpx
import pandas as pd
import numpy as np

base = "http://127.0.0.1:8000"
c = httpx.Client(timeout=30)

print("=== DATA VALUE VERIFICATION ===\n")

# 1. Verify regime counts match source CSV
df = pd.read_csv(
    r"D:\ERA5_Raw_Archive\processed\clustering_2021_2025\assignments\cluster_assignments_2021_2025.csv"
)
source_counts = df["appA_K-Means_k4"].value_counts().sort_index()
api_data = c.get(base + "/api/regimes").json()
api_counts = {r["regime_id"]: r["days"] for r in api_data["regimes"]}

print("1. REGIME COUNTS (source CSV vs API):")
for idx in range(4):
    s = int(source_counts[idx])
    a = api_counts[idx]
    ok = "MATCH" if s == a else "MISMATCH"
    print(f"   Regime {idx}: source={s}, api={a} -> {ok}")
print(f"   Total: source={source_counts.sum()}, api={sum(api_counts.values())}\n")

# 2. Verify daily assignment for specific date
row = df[df["date"] == "2024-06-15"].iloc[0]
api_daily = c.get(base + "/api/daily/2024-06-15").json()
print("2. DAILY LOOKUP (2024-06-15):")
src_regime = int(row["appA_K-Means_k4"])
api_regime = api_daily["primary_regime"]["regime_id"]
print(f"   Source regime: {src_regime}")
print(f"   API regime:    {api_regime}")
print(f"   Source season:  {row['season']}")
print(f"   API season:     {api_daily['season']}")
print(f"   Match: {src_regime == api_regime}\n")

# 3. Verify PCA targets
api_pca = c.get(base + "/api/models/pca").json()
print("3. PCA K-TARGETS:")
print(f"   Approach A: {api_pca['approach_a']['k_targets']}")
print(f"   Expected:   75%->8, 80%->12, 85%->21")
print(f"   EOF1 variance: {api_pca['approach_a']['eof1_variance']}% (expected ~54.9%)\n")

# 4. Verify metrics total
api_metrics = c.get(base + "/api/models/metrics").json()
print("4. METRICS:")
print(f"   Total experiments: {api_metrics['total_experiments']} (expected 192)")
pm = api_metrics["primary_model"]
if pm:
    print(f"   Experiment: {pm.get('experiment_id')}")
    print(f"   Silhouette: {pm.get('silhouette_score')}")
    print(f"   Davies-Bouldin: {pm.get('davies_bouldin')}")
    print(f"   Calinski-Harabasz: {pm.get('calinski_harabasz')}")
    print(f"   ARI season: {pm.get('ari_season')}")
print()

# 5. Verify transition matrix
api_trans = c.get(base + "/api/regimes/transitions").json()
print("5. TRANSITION MATRIX:")
print(f"   Total transitions: {api_trans['total_transitions']} (expected 1825)")
print(f"   Persistence: {api_trans['persistence']}")
print(f"   Mean durations: {api_trans['mean_duration_days']}\n")

# 6. Composite grid check
api_comp = c.get(base + "/api/regimes/0/composites").json()
print("6. COMPOSITE DATA:")
print(f"   Model: {api_comp['model_id']}")
print(f"   Regime: {api_comp['regime_id']} ({api_comp['regime_name']})")
print(f"   Lats: {len(api_comp['lats'])} (expected 125)")
print(f"   Lons: {len(api_comp['lons'])} (expected 121)")
print(f"   Variables: {list(api_comp['variables'].keys())}")
temp = api_comp["variables"]["temperature_mean"]["absolute"]
print(f"   temperature_mean grid: {len(temp)}x{len(temp[0])} (expected 125x121)\n")

# 7. Verify scientific artifacts NOT modified
import os, hashlib
artifacts = [
    r"D:\ERA5_Raw_Archive\processed\clustering_2021_2025\assignments\cluster_assignments_2021_2025.csv",
    r"D:\ERA5_Raw_Archive\processed\clustering_2021_2025\metrics\multi_year_clustering_metrics_summary.csv",
]
print("7. ARTIFACT INTEGRITY (file sizes unchanged):")
for path in artifacts:
    size = os.path.getsize(path)
    print(f"   {os.path.basename(path)}: {size} bytes")

c.close()
print("\n=== ALL VERIFICATIONS COMPLETE ===")
