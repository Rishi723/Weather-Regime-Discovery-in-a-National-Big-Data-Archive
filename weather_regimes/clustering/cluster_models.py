import argparse
"""
Weather Regime Discovery in a National Big Data Archive (SIH26069)
Stage 3: Preliminary Weather-Regime Clustering & Metric Evaluation

Author: Atmospheric Data Science & ML Engineering Team
"""

import os
import sys
import pickle
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns

from sklearn.cluster import KMeans, AgglomerativeClustering
from sklearn.mixture import GaussianMixture
from sklearn.metrics import silhouette_score, davies_bouldin_score, calinski_harabasz_score

from weather_regimes.core.config import PROJECT_ROOT

BASE_DIR = str(PROJECT_ROOT)
OUTPUT_DIR = str(PROJECT_ROOT / "outputs" / "regime_discovery")
MODELS_DIR = str(PROJECT_ROOT / "models")
REPORTS_DIR = str(PROJECT_ROOT / "reports")

def run_clustering_experiments(random_state=42):
    print("=" * 80)
    print("  STAGE 3: PRELIMINARY WEATHER-REGIME CLUSTERING EXPERIMENTS")
    print("=" * 80)
    
    # Load PCA artifacts
    pca_file = os.path.join(MODELS_DIR, "pca_models_and_scores.pkl")
    if not os.path.exists(pca_file):
        raise FileNotFoundError(f"PCA artifacts missing: {pca_file}. Run Stage 2 first.")
    
    with open(pca_file, "rb") as f:
        pca_artifacts = pickle.load(f)
        
    scores_annual = pca_artifacts["scores_annual"]
    scores_monthly = pca_artifacts["scores_monthly"]
    k_targets_ann = pca_artifacts["k_targets_annual"]
    k_targets_mon = pca_artifacts["k_targets_monthly"]
    times = pd.to_datetime(pca_artifacts["times"])
    
    print(f"Loaded PC scores: Annual shape={scores_annual.shape}, Monthly shape={scores_monthly.shape}")
    print(f"Annual PC targets: ~75%={k_targets_ann['75%']}, ~80%={k_targets_ann['80%']}, ~85%={k_targets_ann['85%']}")
    print(f"Monthly PC targets: ~75%={k_targets_mon['75%']}, ~80%={k_targets_mon['80%']}, ~85%={k_targets_mon['85%']}")

    # Setup experiment grid
    # Anomaly approaches: 'Annual' and 'Monthly'
    # Component choices: ~75% variance count, ~80% variance count, ~85% variance count, and standard 10 PCs
    approaches = {
        "Annual": {
            "scores": scores_annual,
            "comp_choices": {
                f"75% ({k_targets_ann['75%']} PCs)": k_targets_ann["75%"],
                f"80% ({k_targets_ann['80%']} PCs)": k_targets_ann["80%"],
                f"85% ({k_targets_ann['85%']} PCs)": k_targets_ann["85%"],
                "Top-10 PCs": 10
            }
        },
        "Monthly": {
            "scores": scores_monthly,
            "comp_choices": {
                f"75% ({k_targets_mon['75%']} PCs)": k_targets_mon["75%"],
                f"80% ({k_targets_mon['80%']} PCs)": k_targets_mon["80%"],
                f"85% ({k_targets_mon['85%']} PCs)": k_targets_mon["85%"],
                "Top-10 PCs": 10
            }
        }
    }
    
    k_range = [3, 4, 5, 6, 7, 8]
    algorithms = ["K-Means", "GMM", "Agglomerative (Ward)"]
    
    results = []
    fitted_models = {}
    assignments_dict = {}

    print("\nRunning clustering grid search across algorithms, K values, and PC truncations...")
    for anom_name, anom_data in approaches.items():
        scores_mat = anom_data["scores"]
        for comp_label, n_comp in anom_data["comp_choices"].items():
            X_sub = scores_mat[:, :n_comp]
            
            for alg in algorithms:
                for k in k_range:
                    if alg == "K-Means":
                        model = KMeans(n_clusters=k, n_init=20, random_state=random_state)
                        labels = model.fit_predict(X_sub)
                    elif alg == "GMM":
                        model = GaussianMixture(n_components=k, covariance_type="diag", n_init=10, random_state=random_state)
                        labels = model.fit_predict(X_sub)
                    elif alg == "Agglomerative (Ward)":
                        model = AgglomerativeClustering(n_clusters=k, linkage="ward")
                        labels = model.fit_predict(X_sub)
                        
                    # Calculate clustering metrics
                    sil = float(silhouette_score(X_sub, labels))
                    db = float(davies_bouldin_score(X_sub, labels))
                    ch = float(calinski_harabasz_score(X_sub, labels))
                    
                    # Population distribution
                    counts = np.bincount(labels, minlength=k)
                    min_pop = int(np.min(counts))
                    max_pop = int(np.max(counts))
                    pop_std = float(np.std(counts))
                    
                    exp_id = f"{anom_name}_{comp_label}_{alg}_K{k}"
                    fitted_models[exp_id] = model
                    assignments_dict[exp_id] = labels
                    
                    results.append({
                        "anomaly_approach": anom_name,
                        "component_choice": comp_label,
                        "n_components": n_comp,
                        "algorithm": alg,
                        "k_clusters": k,
                        "silhouette_score": round(sil, 4),
                        "davies_bouldin": round(db, 4),
                        "calinski_harabasz": round(ch, 2),
                        "min_cluster_days": min_pop,
                        "max_cluster_days": max_pop,
                        "pop_std": round(pop_std, 1),
                        "cluster_counts": counts.tolist(),
                        "experiment_id": exp_id
                    })

    df_results = pd.DataFrame(results)
    print(f"Total experiments executed: {len(df_results)}")

    # Save summary CSV
    odir = Path(OUTPUT_DIR)
    odir.mkdir(parents=True, exist_ok=True)
    csv_path = odir / "clustering_experiments_summary.csv"
    df_results.to_csv(csv_path, index=False)
    print(f"Saved clustering summary: {csv_path}")

    # Display top configurations based on multi-metric evaluation
    # Rank by Silhouette (higher), DB (lower), CH (higher)
    df_results["rank_sil"] = df_results["silhouette_score"].rank(ascending=False)
    df_results["rank_db"] = df_results["davies_bouldin"].rank(ascending=True)
    df_results["rank_ch"] = df_results["calinski_harabasz"].rank(ascending=False)
    df_results["composite_rank"] = (df_results["rank_sil"] + df_results["rank_db"] + df_results["rank_ch"]) / 3.0
    
    df_top = df_results.sort_values("composite_rank").head(15)
    print("\n" + "=" * 80)
    print("  TOP 10 CLUSTERING CONFIGURATIONS (COMPOSITE METRIC RANKING)")
    print("=" * 80)
    print(df_top[["anomaly_approach", "component_choice", "algorithm", "k_clusters", 
                  "silhouette_score", "davies_bouldin", "calinski_harabasz", "min_cluster_days", "composite_rank"]].to_string(index=False))
    print("=" * 80 + "\n")

    # Generate Evaluation Plots
    print("Generating Clustering Diagnostic Plots...")
    
    # 1. Metric Comparison Plot across K
    # Filter for standard ~80% variance component choice for clear visual comparison
    fig, axes = plt.subplots(3, 2, figsize=(16, 14), dpi=300)
    
    # Annual 80% on Left, Monthly 80% on Right
    comp_ann_80 = f"80% ({k_targets_ann['80%']} PCs)"
    comp_mon_80 = f"80% ({k_targets_mon['80%']} PCs)"
    
    df_ann_80 = df_results[(df_results["anomaly_approach"] == "Annual") & (df_results["component_choice"] == comp_ann_80)]
    df_mon_80 = df_results[(df_results["anomaly_approach"] == "Monthly") & (df_results["component_choice"] == comp_mon_80)]
    
    palette = {"K-Means": "#1f77b4", "GMM": "#ff7f0e", "Agglomerative (Ward)": "#2ca02c"}
    
    # Row 1: Silhouette Score
    sns.lineplot(data=df_ann_80, x="k_clusters", y="silhouette_score", hue="algorithm", marker="o", lw=2, ax=axes[0, 0], palette=palette)
    axes[0, 0].set_title(f"Silhouette Score — Approach A: Annual Anomaly ({comp_ann_80})", fontsize=11, fontweight="bold")
    axes[0, 0].set_ylabel("Silhouette Score (Higher is Better)", fontsize=10)
    axes[0, 0].grid(True, linestyle=":", alpha=0.6)
    
    sns.lineplot(data=df_mon_80, x="k_clusters", y="silhouette_score", hue="algorithm", marker="s", lw=2, ax=axes[0, 1], palette=palette)
    axes[0, 1].set_title(f"Silhouette Score — Approach B: Monthly Anomaly ({comp_mon_80})", fontsize=11, fontweight="bold")
    axes[0, 1].set_ylabel("Silhouette Score (Higher is Better)", fontsize=10)
    axes[0, 1].grid(True, linestyle=":", alpha=0.6)

    # Row 2: Davies-Bouldin Index
    sns.lineplot(data=df_ann_80, x="k_clusters", y="davies_bouldin", hue="algorithm", marker="o", lw=2, ax=axes[1, 0], palette=palette)
    axes[1, 0].set_title("Davies-Bouldin Index — Annual Anomaly", fontsize=11, fontweight="bold")
    axes[1, 0].set_ylabel("Davies-Bouldin (Lower is Better)", fontsize=10)
    axes[1, 0].grid(True, linestyle=":", alpha=0.6)
    
    sns.lineplot(data=df_mon_80, x="k_clusters", y="davies_bouldin", hue="algorithm", marker="s", lw=2, ax=axes[1, 1], palette=palette)
    axes[1, 1].set_title("Davies-Bouldin Index — Monthly Anomaly", fontsize=11, fontweight="bold")
    axes[1, 1].set_ylabel("Davies-Bouldin (Lower is Better)", fontsize=10)
    axes[1, 1].grid(True, linestyle=":", alpha=0.6)

    # Row 3: Calinski-Harabasz Index
    sns.lineplot(data=df_ann_80, x="k_clusters", y="calinski_harabasz", hue="algorithm", marker="o", lw=2, ax=axes[2, 0], palette=palette)
    axes[2, 0].set_title("Calinski-Harabasz Index — Annual Anomaly", fontsize=11, fontweight="bold")
    axes[2, 0].set_xlabel("Number of Weather Regimes (K)", fontsize=10)
    axes[2, 0].set_ylabel("Calinski-Harabasz (Higher is Better)", fontsize=10)
    axes[2, 0].grid(True, linestyle=":", alpha=0.6)
    
    sns.lineplot(data=df_mon_80, x="k_clusters", y="calinski_harabasz", hue="algorithm", marker="s", lw=2, ax=axes[2, 1], palette=palette)
    axes[2, 1].set_title("Calinski-Harabasz Index — Monthly Anomaly", fontsize=11, fontweight="bold")
    axes[2, 1].set_xlabel("Number of Weather Regimes (K)", fontsize=10)
    axes[2, 1].set_ylabel("Calinski-Harabasz (Higher is Better)", fontsize=10)
    axes[2, 1].grid(True, linestyle=":", alpha=0.6)

    plt.tight_layout()
    metrics_fig_path = os.path.join(OUTPUT_DIR, "04_clustering_metrics_comparison.png")
    plt.savefig(metrics_fig_path, bbox_inches="tight")
    plt.close()
    print(f"Saved: {metrics_fig_path}")

    # 2. Cluster Population Distribution Plot
    # Compare cluster balance for K=4, K=5, K=6 under K-Means and Ward Hierarchical
    fig, axes = plt.subplots(2, 3, figsize=(16, 9), dpi=300)
    fig.suptitle("Discovered Weather-Regime Day Counts (Population Balance)", fontsize=15, fontweight="bold", y=0.98)
    
    k_cand = [4, 5, 6]
    for col, k in enumerate(k_cand):
        # K-Means Annual
        exp_km = f"Annual_{comp_ann_80}_K-Means_K{k}"
        counts_km = assignments_dict[exp_km]
        binc_km = np.bincount(counts_km, minlength=k)
        
        # Ward Annual
        exp_wd = f"Annual_{comp_ann_80}_Agglomerative (Ward)_K{k}"
        counts_wd = assignments_dict[exp_wd]
        binc_wd = np.bincount(counts_wd, minlength=k)
        
        # Plot K-Means
        ax_km = axes[0, col]
        bars_km = ax_km.bar([f"Regime {i+1}" for i in range(k)], binc_km, color="#1f77b4", alpha=0.85, edgecolor="black")
        ax_km.set_title(f"K-Means (K={k})", fontsize=11, fontweight="bold")
        ax_km.set_ylabel("Number of Days (out of 366)", fontsize=9)
        ax_km.grid(axis="y", linestyle=":", alpha=0.6)
        ax_km.set_ylim(0, 180)
        for b in bars_km:
            h = b.get_height()
            ax_km.text(b.get_x() + b.get_width()/2.0, h + 3, f"{int(h)} d\n({h/366*100:.1f}%)", ha="center", va="bottom", fontsize=8, fontweight="bold")

        # Plot Ward Hierarchical
        ax_wd = axes[1, col]
        bars_wd = ax_wd.bar([f"Regime {i+1}" for i in range(k)], binc_wd, color="#2ca02c", alpha=0.85, edgecolor="black")
        ax_wd.set_title(f"Hierarchical Ward (K={k})", fontsize=11, fontweight="bold")
        ax_wd.set_ylabel("Number of Days (out of 366)", fontsize=9)
        ax_wd.grid(axis="y", linestyle=":", alpha=0.6)
        ax_wd.set_ylim(0, 180)
        for b in bars_wd:
            h = b.get_height()
            ax_wd.text(b.get_x() + b.get_width()/2.0, h + 3, f"{int(h)} d\n({h/366*100:.1f}%)", ha="center", va="bottom", fontsize=8, fontweight="bold")

    plt.tight_layout(rect=[0, 0, 1, 0.96])
    pop_fig_path = os.path.join(OUTPUT_DIR, "05_cluster_population_distribution.png")
    plt.savefig(pop_fig_path, bbox_inches="tight")
    plt.close()
    print(f"Saved: {pop_fig_path}")

    # Save assignments table for key models
    assignments_table = pd.DataFrame({"date": times.strftime("%Y-%m-%d")})
    # Add key candidate models
    for k in [4, 5, 6]:
        assignments_table[f"kmeans_annual_k{k}"] = assignments_dict[f"Annual_{comp_ann_80}_K-Means_K{k}"]
        assignments_table[f"ward_annual_k{k}"] = assignments_dict[f"Annual_{comp_ann_80}_Agglomerative (Ward)_K{k}"]
        assignments_table[f"gmm_annual_k{k}"] = assignments_dict[f"Annual_{comp_ann_80}_GMM_K{k}"]
        assignments_table[f"kmeans_monthly_k{k}"] = assignments_dict[f"Monthly_{comp_mon_80}_K-Means_K{k}"]

    odir = Path(OUTPUT_DIR)
    odir.mkdir(parents=True, exist_ok=True)
    ass_path = odir / "cluster_assignments.csv"
    assignments_table.to_csv(ass_path, index=False)
    print(f"Saved daily cluster assignments: {ass_path}")

    # Return key objects for Stage 4 & 5
    return {
        "df_results": df_results,
        "fitted_models": fitted_models,
        "assignments_dict": assignments_dict,
        "assignments_table": assignments_table,
        "times": times,
        "comp_ann_80": comp_ann_80,
        "comp_mon_80": comp_mon_80
    }

def main(args=None):
    parser = argparse.ArgumentParser(description="Weather Regime Clustering and Metric Evaluation", allow_abbrev=False)
    parser.parse_args(args)
    run_clustering_experiments()
    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main())
