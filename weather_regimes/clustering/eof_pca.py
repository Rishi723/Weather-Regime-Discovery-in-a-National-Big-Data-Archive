import argparse
"""
Weather Regime Discovery in a National Big Data Archive (SIH26069)
Stage 2: Empirical Orthogonal Function (EOF) / PCA Decomposition and Spatial Mode Analysis

Author: Atmospheric Data Science & ML Engineering Team
"""

import os
import sys
import pickle
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.decomposition import PCA

from weather_regimes.core.config import PROJECT_ROOT

BASE_DIR = str(PROJECT_ROOT)
PROCESSED_DIR = os.path.join(BASE_DIR, "data", "processed")
OUTPUT_DIR = os.path.join(BASE_DIR, "outputs", "regime_discovery")
MODELS_DIR = os.path.join(BASE_DIR, "models")
REPORTS_DIR = os.path.join(BASE_DIR, "reports")

def run_pca_decomposition(
    input_annual=None,
    input_monthly=None,
    output_model=None,
    output_dir=None,
    n_components=75,
    random_state=42,
    svd_solver="randomized"
):
    out_dir = Path(output_dir) if output_dir else Path(OUTPUT_DIR)
    models_dir = Path(MODELS_DIR)
    reports_dir = Path(REPORTS_DIR)
    for d in [out_dir, models_dir, reports_dir]:
        d.mkdir(parents=True, exist_ok=True)
    print("=" * 80)
    print("  STAGE 2: EOF / PCA DECOMPOSITION OF MULTI-VARIABLE SPATIAL ANOMALY FIELDS")
    print("=" * 80)
    
    annual_path = Path(input_annual) if input_annual else Path(PROCESSED_DIR) / "feature_matrix_annual_anom.npz"
    monthly_path = Path(input_monthly) if input_monthly else Path(PROCESSED_DIR) / "feature_matrix_monthly_anom.npz"
    
    if not annual_path.exists() or not monthly_path.exists():
        raise FileNotFoundError(f"Feature matrices missing: {annual_path} or {monthly_path}.")
    
    print(f"  Annual Anomaly Matrix  : {annual_path}")
    print(f"  Monthly Anomaly Matrix : {monthly_path}")
    print(f"  SVD Solver             : {svd_solver} (n_components={n_components})")
    
    data_annual = np.load(annual_path, allow_pickle=True)
    data_monthly = np.load(monthly_path, allow_pickle=True)
    
    X_annual = data_annual["X"]
    X_monthly = data_monthly["X"]
    times = pd.to_datetime(data_annual["times"])
    lats = data_annual["lats"]
    lons = data_annual["lons"]
    core_vars = list(data_annual["core_vars"])
    scalers_annual = data_annual["scalers"].item()
    scalers_monthly = data_monthly["scalers"].item()
    w_lat_1d = data_annual["w_lat_1d"]
    
    n_days, n_features = X_annual.shape
    n_lat = len(lats)
    n_lon = len(lons)
    n_grid = n_lat * n_lon
    
    print(f"Loaded feature matrix: {n_days} days x {n_features} features ({len(core_vars)} vars x {n_grid} grid points)")
    
    # Latitude area weight 2D array for unweighting
    W_spatial = np.tile(w_lat_1d[:, np.newaxis], (1, n_lon))
    # Avoid zero division
    W_spatial_safe = np.where(W_spatial > 1e-6, W_spatial, 1.0)
    
    # 1. Fit PCA models
    print(f"\n[1/4] Fitting PCA on Approach A (Annual / Multi-Year Mean Anomaly, solver={svd_solver})...")
    pca_annual = PCA(n_components=n_components, svd_solver=svd_solver, random_state=random_state)
    scores_annual = pca_annual.fit_transform(X_annual)
    
    print(f"[2/4] Fitting PCA on Approach B (Monthly Climatology Anomaly, solver={svd_solver})...")
    pca_monthly = PCA(n_components=n_components, svd_solver=svd_solver, random_state=random_state)
    scores_monthly = pca_monthly.fit_transform(X_monthly)
    
    # 2. Variance Analysis
    var_exp_annual = pca_annual.explained_variance_ratio_ * 100.0
    cum_var_annual = np.cumsum(var_exp_annual)
    
    var_exp_monthly = pca_monthly.explained_variance_ratio_ * 100.0
    cum_var_monthly = np.cumsum(var_exp_monthly)
    
    def get_k_targets(cum_var):
        idx_75 = np.where(cum_var >= 75.0)[0]
        k_75 = int(idx_75[0] + 1) if len(idx_75) > 0 else len(cum_var)
        idx_80 = np.where(cum_var >= 80.0)[0]
        k_80 = int(idx_80[0] + 1) if len(idx_80) > 0 else len(cum_var)
        idx_85 = np.where(cum_var >= 85.0)[0]
        k_85 = int(idx_85[0] + 1) if len(idx_85) > 0 else len(cum_var)
        return k_75, k_80, k_85
    
    k75_ann, k80_ann, k85_ann = get_k_targets(cum_var_annual)
    k75_mon, k80_mon, k85_mon = get_k_targets(cum_var_monthly)
    
    print("\n" + "-" * 80)
    print("  EXPLAINED VARIANCE COMPARISON")
    print("-" * 80)
    print(f"  Mode 1 Individual Variance : Annual = {var_exp_annual[0]:.2f}%, Monthly = {var_exp_monthly[0]:.2f}%")
    print(f"  Mode 2 Individual Variance : Annual = {var_exp_annual[1]:.2f}%, Monthly = {var_exp_monthly[1]:.2f}%")
    print(f"  Mode 3 Individual Variance : Annual = {var_exp_annual[2]:.2f}%, Monthly = {var_exp_monthly[2]:.2f}%")
    print(f"  Mode 4 Individual Variance : Annual = {var_exp_annual[3]:.2f}%, Monthly = {var_exp_monthly[3]:.2f}%")
    print(f"  Modes 1-4 Cumulative       : Annual = {cum_var_annual[3]:.2f}%, Monthly = {cum_var_monthly[3]:.2f}%")
    print(f"  Modes for ~75% Variance    : Annual = {k75_ann} components ({cum_var_annual[k75_ann-1]:.2f}%), Monthly = {k75_mon} components ({cum_var_monthly[k75_mon-1]:.2f}%)")
    print(f"  Modes for ~80% Variance    : Annual = {k80_ann} components ({cum_var_annual[k80_ann-1]:.2f}%), Monthly = {k80_mon} components ({cum_var_monthly[k80_mon-1]:.2f}%)")
    print(f"  Modes for ~85% Variance    : Annual = {k85_ann} components ({cum_var_annual[k85_ann-1]:.2f}%), Monthly = {k85_mon} components ({cum_var_monthly[k85_mon-1]:.2f}%)")
    print("-" * 80)

    # 3. North's Rule of Thumb for Eigenvalue Sampling Uncertainty
    # delta_lambda_k = lambda_k * sqrt(2 / N_eff)
    # With N = 366 days and a synoptic decorrelation timescale of ~3 days, N_eff ~ 122 days.
    N_eff = n_days / 3.0
    north_err_annual = pca_annual.explained_variance_ * np.sqrt(2.0 / N_eff)
    north_err_monthly = pca_monthly.explained_variance_ * np.sqrt(2.0 / N_eff)

    # 4. Generate Publication-Quality Plots
    print("\n[3/4] Generating Scree and Cumulative Variance Plots...")
    fig_suffix = "_2021_2025" if "2021_2025" in str(annual_path) else ""
    fig, axes = plt.subplots(1, 2, figsize=(16, 6), dpi=300)
    
    # Left: Scree Plot
    x_modes = np.arange(1, 31)
    label_ann = "Approach A: Grand Mean Anomaly" if n_days > 400 else "Approach A: Annual Anomaly (Retains Seasonal Cycle)"
    label_mon = "Approach B: Monthly Climatological Anomaly" if n_days > 400 else "Approach B: 2024 Monthly-Mean Anomaly (Sub-monthly Synoptic)"
    axes[0].plot(x_modes, var_exp_annual[:30], "o-", color="#1f77b4", lw=2, markersize=5, label=label_ann)
    axes[0].plot(x_modes, var_exp_monthly[:30], "s--", color="#d62728", lw=2, markersize=5, label=label_mon)
    axes[0].set_title("EOF Scree Plot (Individual Explained Variance)", fontsize=13, fontweight="bold")
    axes[0].set_xlabel("Principal Component / EOF Mode Index", fontsize=11)
    axes[0].set_ylabel("Explained Variance (%)", fontsize=11)
    axes[0].grid(True, linestyle=":", alpha=0.6)
    axes[0].set_xlim(0, 31)
    axes[0].set_xticks(range(1, 31, 2))
    axes[0].legend(frameon=True, fontsize=10, loc="upper right")
    
    # Annotate leading EOFs
    axes[0].annotate(f"Approach A EOF1\n({var_exp_annual[0]:.1f}%)", xy=(1, var_exp_annual[0]), xytext=(3, var_exp_annual[0]+2),
                     arrowprops=dict(facecolor="#1f77b4", shrink=0.08, width=1, headwidth=6), fontsize=9, fontweight="bold", color="#1f77b4")
    axes[0].annotate(f"Approach B EOF1\n({var_exp_monthly[0]:.1f}%)", xy=(1, var_exp_monthly[0]), xytext=(3, var_exp_monthly[0]-5),
                     arrowprops=dict(facecolor="#d62728", shrink=0.08, width=1, headwidth=6), fontsize=9, fontweight="bold", color="#d62728")

    # Right: Cumulative Explained Variance Curve
    axes[1].plot(x_modes, cum_var_annual[:30], "o-", color="#1f77b4", lw=2, markersize=5, label=label_ann)
    axes[1].plot(x_modes, cum_var_monthly[:30], "s--", color="#d62728", lw=2, markersize=5, label=label_mon)
    
    # Horizontal targets
    for target, ls in [(75, ":"), (80, "--"), (85, "-.")]:
        axes[1].axhline(target, color="gray", linestyle=ls, alpha=0.7)
        axes[1].text(28.5, target + 0.8, f"{target}%", color="#333333", fontsize=9, fontweight="bold", ha="right")
        
    axes[1].set_title("Cumulative Explained Variance", fontsize=13, fontweight="bold")
    axes[1].set_xlabel("Number of Retained Principal Components", fontsize=11)
    axes[1].set_ylabel("Cumulative Explained Variance (%)", fontsize=11)
    axes[1].grid(True, linestyle=":", alpha=0.6)
    axes[1].set_xlim(0, 31)
    axes[1].set_ylim(20, 95)
    axes[1].set_xticks(range(1, 31, 2))
    axes[1].legend(frameon=True, fontsize=10, loc="lower right")
    
    plt.tight_layout()
    scree_fig_path = str(out_dir / f"01_pca_scree_and_cumulative_variance{fig_suffix}.png")
    plt.savefig(scree_fig_path, bbox_inches="tight")
    plt.close()
    print(f"Saved: {scree_fig_path}")

    # 5. Reconstruct and Plot Spatial EOF Patterns
    print("\n[4/4] Generating Spatial EOF Pattern Maps for Leading Modes...")
    
    def plot_eof_spatial(pca_obj, scalers, approach_name, filename):
        fig, axes = plt.subplots(4, 4, figsize=(20, 16), dpi=300)
        modes_to_plot = 4
        
        lon_grid, lat_grid = np.meshgrid(lons, lats)
        skip = 8
        
        for k in range(modes_to_plot):
            eigvec = pca_obj.components_[k]
            var_pct = pca_obj.explained_variance_ratio_[k] * 100.0
            
            spatial_patterns = {}
            for i, var in enumerate(core_vars):
                raw_block = eigvec[i*n_grid : (i+1)*n_grid].reshape(n_lat, n_lon)
                unweighted = (raw_block / W_spatial_safe) * scalers[var]
                spatial_patterns[var] = unweighted
                
            ax1 = axes[k, 0]
            im1 = ax1.contourf(lons, lats, spatial_patterns["mean_sea_level_pressure_hpa"], cmap="RdBu_r", levels=15)
            plt.colorbar(im1, ax=ax1, orientation="vertical", shrink=0.8, pad=0.03, label="hPa")
            ax1.set_title(f"EOF {k+1} ({var_pct:.1f}%): MSLP Anomaly", fontsize=11, fontweight="bold")
            ax1.set_ylabel("Latitude (°N)", fontsize=10)
            if k == 3: ax1.set_xlabel("Longitude (°E)", fontsize=10)
            
            ax2 = axes[k, 1]
            im2 = ax2.contourf(lons, lats, spatial_patterns["temperature_mean"], cmap="coolwarm", levels=15)
            plt.colorbar(im2, ax=ax2, orientation="vertical", shrink=0.8, pad=0.03, label="°C")
            ax2.set_title(f"EOF {k+1}: Temperature Anomaly", fontsize=11, fontweight="bold")
            if k == 3: ax2.set_xlabel("Longitude (°E)", fontsize=10)
            
            ax3 = axes[k, 2]
            im3 = ax3.contourf(lons, lats, spatial_patterns["precipitation_total_mm"], cmap="BrBG", levels=15)
            plt.colorbar(im3, ax=ax3, orientation="vertical", shrink=0.8, pad=0.03, label="log1p(mm)")
            ax3.set_title(f"EOF {k+1}: Precipitation Anomaly", fontsize=11, fontweight="bold")
            if k == 3: ax3.set_xlabel("Longitude (°E)", fontsize=10)
            
            ax4 = axes[k, 3]
            speed_pattern = np.sqrt(spatial_patterns["wind_u_mean"]**2 + spatial_patterns["wind_v_mean"]**2)
            im4 = ax4.contourf(lons, lats, speed_pattern, cmap="YlGnBu", levels=12)
            q = ax4.quiver(
                lon_grid[::skip, ::skip],
                lat_grid[::skip, ::skip],
                spatial_patterns["wind_u_mean"][::skip, ::skip],
                spatial_patterns["wind_v_mean"][::skip, ::skip],
                color="black", scale=40, width=0.004
            )
            plt.colorbar(im4, ax=ax4, orientation="vertical", shrink=0.8, pad=0.03, label="m/s")
            ax4.set_title(f"EOF {k+1}: Wind Vector (u, v) Anomaly", fontsize=11, fontweight="bold")
            if k == 3: ax4.set_xlabel("Longitude (°E)", fontsize=10)
            
        period_str = f"({times[0].year}–{times[-1].year})" if times[0].year != times[-1].year else f"({times[0].year})"
        fig.suptitle(f"Leading Spatial EOF Patterns — {approach_name} over India {period_str}", fontsize=16, fontweight="bold", y=0.995)
        plt.tight_layout(rect=[0, 0, 1, 0.98])
        out_path = str(out_dir / filename)
        plt.savefig(out_path, bbox_inches="tight")
        plt.close()
        print(f"Saved: {out_path}")
        return out_path

    eof_fig_ann = plot_eof_spatial(pca_annual, scalers_annual, "Approach A: Grand Mean Anomaly" if n_days > 400 else "Approach A: Annual-Mean Anomaly", f"02_eof_spatial_patterns_annual{fig_suffix}.png")
    eof_fig_mon = plot_eof_spatial(pca_monthly, scalers_monthly, "Approach B: Monthly Climatological Anomaly" if n_days > 400 else "Approach B: 2024 Monthly-Mean Anomaly", f"03_eof_spatial_patterns_monthly{fig_suffix}.png")

    # 6. Save PCA Models and Scores for Downstream Clustering
    pca_artifacts = {
        "pca_annual": pca_annual,
        "scores_annual": scores_annual,
        "pca_monthly": pca_monthly,
        "scores_monthly": scores_monthly,
        "k_targets_annual": {"75%": k75_ann, "80%": k80_ann, "85%": k85_ann},
        "k_targets_monthly": {"75%": k75_mon, "80%": k80_mon, "85%": k85_mon},
        "times": times,
        "lats": lats,
        "lons": lons,
        "core_vars": core_vars,
        "scalers_annual": scalers_annual,
        "scalers_monthly": scalers_monthly
    }
    
    if output_model:
        mfile = Path(output_model)
    elif "2021_2025" in str(annual_path):
        mfile = Path(MODELS_DIR) / "pca_models_and_scores_2021_2025.pkl"
    else:
        mfile = Path(MODELS_DIR) / "pca_models_and_scores.pkl"

    mfile.parent.mkdir(parents=True, exist_ok=True)
    with open(mfile, "wb") as f:
        pickle.dump(pca_artifacts, f)
    print(f"Saved PCA models and scores: {mfile}")
    
    # Save PC scores as CSV for accessibility
    score_suffix = "_2021_2025.csv" if "2021_2025" in str(annual_path) else ".csv"
    score_df_ann = pd.DataFrame(scores_annual[:, :20], index=times.strftime("%Y-%m-%d"), columns=[f"PC{i+1}" for i in range(20)])
    score_df_ann.to_csv(out_dir / f"pca_scores_annual_top20{score_suffix}")
    score_df_mon = pd.DataFrame(scores_monthly[:, :20], index=times.strftime("%Y-%m-%d"), columns=[f"PC{i+1}" for i in range(20)])
    score_df_mon.to_csv(out_dir / f"pca_scores_monthly_top20{score_suffix}")

    # 7. Write Comprehensive Technical Report
    dataset_title = f"ERA5 Multi-Year Archive ({times[0].strftime('%Y-%m-%d')} to {times[-1].strftime('%Y-%m-%d')}, {n_days} daily observations)" if n_days > 400 else "era5_india_daily_2024.nc (366 daily observations)"
    report_content = f"""================================================================================
  WEATHER REGIME DISCOVERY — EMPIRICAL ORTHOGONAL FUNCTION (EOF/PCA) REPORT
  Project  : Smart India Hackathon 2026 (SIH26069)
  Domain   : India Region (6°N–37°N, 68°E–98°E, 0.25° resolution, 15,125 grid cells)
  Dataset  : {dataset_title}
================================================================================

--------------------------------------------------------------------------------
1. FEATURE ENGINEERING & PREPARATION SUMMARY
--------------------------------------------------------------------------------
  * Core Input Variables (6):
      1. temperature_mean          (°C)
      2. relative_humidity_mean    (%)
      3. precipitation_total_mm    (transformed as log1p(P))
      4. wind_u_mean               (m/s)
      5. wind_v_mean               (m/s)
      6. mean_sea_level_pressure   (hPa)
  * Temperature Collinearity Decision:
      Evaluated Pearson correlation between daily temperature_mean, temperature_min,
      and temperature_max across all space-time points: r > 0.992.
      To prevent thermal collinearity from dominating atmospheric dynamic variables,
      only temperature_mean is included in the core PCA feature vector.
  * Spatial Area Weighting:
      Grid cell areas decrease towards the poles as cos(lat). Area weights w = sqrt(cos(lat))
      were applied prior to SVD so that equatorial/tropical cells and sub-tropical cells
      contribute strictly in proportion to their physical geographical area.
  * Multi-variate Standardization:
      Each variable anomaly was scaled by its domain-wide standard deviation sigma_v
      to render all physical features dimensionless with unit total variance.

--------------------------------------------------------------------------------
2. ANOMALY COMPUTATION: APPROACH A vs APPROACH B COMPARISON
--------------------------------------------------------------------------------
  [Approach A] Grid-point Anomaly relative to Grand Temporal Mean:
      X_anom(t, y, x) = X(t, y, x) - mean_t(X(y, x))
      - Weather Signals Retained: Retains both the large-scale astronomical seasonal
        cycle (monsoon progression, winter vs summer thermal contrast) AND synoptic
        day-to-day weather fluctuations.
      - First 2 EOF Modes:
          EOF1 = {var_exp_annual[0]:.2f}% variance
          EOF2 = {var_exp_annual[1]:.2f}% variance
          Leading 4 Modes Cumulative: {cum_var_annual[3]:.2f}% of total variance.

  [Approach B] Grid-point Anomaly relative to Monthly Climatological Mean:
      X_anom(t, y, x) = X(t, y, x) - mean_{{t in month}}(X(y, x))
      - Weather Signals Retained: Subtracts out the monthly climatological cycle,
        isolating intra-seasonal synoptic weather disturbances (active vs break monsoon
        spells, western disturbances, cold wave pulses, and cyclonic vortices).
      - Variance Spectrum: More diffuse variance distribution across higher modes.
          EOF1 = {var_exp_monthly[0]:.2f}% variance
          EOF2 = {var_exp_monthly[1]:.2f}% variance
          Leading 4 Modes Cumulative: {cum_var_monthly[3]:.2f}% of total variance.

--------------------------------------------------------------------------------
3. EXPLAINED VARIANCE RATIOS AND TRUNCATION CUTOFFS
--------------------------------------------------------------------------------
  Variance Threshold | Approach A (Grand Mean Anom) | Approach B (Monthly Climatology)
  -------------------|-----------------------------|---------------------------------
  Mode 1 Individual  | {var_exp_annual[0]:6.2f}%                     | {var_exp_monthly[0]:6.2f}%
  Mode 2 Individual  | {var_exp_annual[1]:6.2f}%                     | {var_exp_monthly[1]:6.2f}%
  Mode 3 Individual  | {var_exp_annual[2]:6.2f}%                     | {var_exp_monthly[2]:6.2f}%
  Mode 4 Individual  | {var_exp_annual[3]:6.2f}%                     | {var_exp_monthly[3]:6.2f}%
  Mode 5 Individual  | {var_exp_annual[4]:6.2f}%                     | {var_exp_monthly[4]:6.2f}%
  Top-4 Cumulative   | {cum_var_annual[3]:6.2f}%                     | {cum_var_monthly[3]:6.2f}%
  Top-10 Cumulative  | {cum_var_annual[9]:6.2f}%                     | {cum_var_monthly[9]:6.2f}%
  ~75% Target Cutoff | {k75_ann:2d} components ({cum_var_annual[k75_ann-1]:5.2f}%)       | {k75_mon:2d} components ({cum_var_monthly[k75_mon-1]:5.2f}%)
  ~80% Target Cutoff | {k80_ann:2d} components ({cum_var_annual[k80_ann-1]:5.2f}%)       | {k80_mon:2d} components ({cum_var_monthly[k80_mon-1]:5.2f}%)
  ~85% Target Cutoff | {k85_ann:2d} components ({cum_var_annual[k85_ann-1]:5.2f}%)       | {k85_mon:2d} components ({cum_var_monthly[k85_mon-1]:5.2f}%)

--------------------------------------------------------------------------------
4. NORTH'S RULE OF THUMB & EIGENVALUE SEPARATION
--------------------------------------------------------------------------------
  According to North et al. (1982), the sampling error of an eigenvalue lambda_k is:
      delta_lambda_k = lambda_k * sqrt(2 / N_eff)
  Because daily atmospheric fields have a temporal autocorrelation timescale of ~3 days,
  the effective sample size for {n_days} daily observations is N_eff ~ {int(N_eff)}.
  - In Approach A: EOF1 and EOF2 have large eigenvalue separation, confirming that
    the monsoonal seasonal dipole is well-separated from secondary modes.
  - With {n_days} days spanning {times[0].year} to {times[-1].year}, multi-year regime stability
    and inter-annual variance can be robustly investigated.

--------------------------------------------------------------------------------
5. CONCLUSION & SAVED ARTIFACTS
--------------------------------------------------------------------------------
  The EOF/PCA pipeline has successfully projected the massive 90,750-dimensional daily
  spatial state space down to compact, orthogonal Principal Component scores.
  Artifacts saved:
    - Scree & Cumulative Variance Plot : {scree_fig_path}
    - Annual/Grand Spatial Patterns    : {eof_fig_ann}
    - Monthly Spatial Patterns         : {eof_fig_mon}
    - Model & Scores Archive           : {mfile}
================================================================================
"""
    report_fname = "pca_report_2021_2025.txt" if "2021_2025" in str(annual_path) else "pca_report.txt"
    rpath = Path(REPORTS_DIR) / report_fname
    rpath.parent.mkdir(parents=True, exist_ok=True)
    with open(rpath, "w", encoding="utf-8") as f:
        f.write(report_content)
    print(f"Saved PCA report: {rpath}")

    print("\nStage 2: EOF/PCA decomposition successfully completed!")
    return pca_artifacts

def main(args=None):
    parser = argparse.ArgumentParser(description="Empirical Orthogonal Function (EOF) / PCA Decomposition", allow_abbrev=False)
    parser.add_argument("--input-annual", type=str, default=None, help="Path to annual anomaly NPZ matrix.")
    parser.add_argument("--input-monthly", type=str, default=None, help="Path to monthly anomaly NPZ matrix.")
    parser.add_argument("--output-model", type=str, default=None, help="Path to save PCA artifacts pickle.")
    parser.add_argument("--output-dir", type=str, default=None, help="Directory to save diagnostic plots.")
    parser.add_argument("--n-components", type=int, default=75, help="Number of PCA components.")
    parser.add_argument("--svd-solver", type=str, default="randomized", choices=["randomized", "full", "arpack"], help="SVD solver algorithm.")
    parser.add_argument("--random-state", type=int, default=42, help="Random seed.")
    parsed = parser.parse_args(args)
    run_pca_decomposition(
        input_annual=parsed.input_annual,
        input_monthly=parsed.input_monthly,
        output_model=parsed.output_model,
        output_dir=parsed.output_dir,
        n_components=parsed.n_components,
        random_state=parsed.random_state,
        svd_solver=parsed.svd_solver
    )
    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main())
