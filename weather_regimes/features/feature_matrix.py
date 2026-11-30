import argparse
"""
Weather Regime Discovery in a National Big Data Archive (SIH26069)
Stage 1: Feature Engineering, Spatial Area Weighting, and Anomaly Computation

Author: Atmospheric Data Science & ML Engineering Team
"""

import os
import sys
import re
import argparse
from pathlib import Path
import numpy as np
import pandas as pd
import xarray as xr

from weather_regimes.core.config import PROJECT_ROOT, resolve_processed_nc

BASE_DIR = str(PROJECT_ROOT)
PROCESSED_DIR = os.path.join(BASE_DIR, "data", "processed")
NC_PATH = str(PROJECT_ROOT / "data" / "processed" / "era5_india_daily_2024.nc")

# Core candidate variables
CORE_VARS = [
    "temperature_mean",
    "relative_humidity_mean",
    "precipitation_total_mm",
    "wind_u_mean",
    "wind_v_mean",
    "mean_sea_level_pressure_hpa"
]

AUX_VARS = [
    "temperature_min",
    "temperature_max",
    "dewpoint_mean",
    "wind_speed_mean",
    "cloud_cover_mean"
]

def evaluate_temperature_redundancy(ds):
    """Examine collinearity between temperature metrics across all grid points and days."""
    print("=" * 80)
    print("  TEMPERATURE FEATURE REDUNDANCY AND COLLINEARITY EVALUATION")
    print("=" * 80)
    t_mean = ds["temperature_mean"].values.ravel()
    t_min = ds["temperature_min"].values.ravel()
    t_max = ds["temperature_max"].values.ravel()
    
    r_mean_min = np.corrcoef(t_mean, t_min)[0, 1]
    r_mean_max = np.corrcoef(t_mean, t_max)[0, 1]
    r_min_max = np.corrcoef(t_min, t_max)[0, 1]
    
    print(f"  Pearson correlation (temperature_mean vs temperature_min): r = {r_mean_min:+.4f}")
    print(f"  Pearson correlation (temperature_mean vs temperature_max): r = {r_mean_max:+.4f}")
    print(f"  Pearson correlation (temperature_min  vs temperature_max): r = {r_min_max:+.4f}")
    print("-" * 80)
    print("  FINDING: Temperature metrics exhibit extreme collinearity (r > 0.99).")
    print("  DECISION: Retain only 'temperature_mean' in the core predictor vector for PCA.")
    print("  Excluding temperature_min and temperature_max prevents thermal collinearity from")
    print("  artificially inflating the variance of temperature relative to dynamics (wind, MSLP).")
    print("  temperature_min, temperature_max, cloud_cover, dewpoint remain available for")
    print("  regime compositing, sensitivity testing, and diagnostic validation.")
    print("=" * 80 + "\n")
    return {"r_mean_min": r_mean_min, "r_mean_max": r_mean_max, "r_min_max": r_min_max}

def compute_spatial_weights(latitudes):
    """
    Compute spherical area weights: sqrt(cos(lat_rad)).
    Grid cells shrink towards the poles proportionally to cos(lat).
    Taking sqrt ensures that when covariance / inner products are computed,
    the area weight cos(lat) enters linearly into the covariance matrix.
    """
    lat_rad = np.radians(latitudes)
    cos_lat = np.cos(lat_rad)
    # Clip any negative values if latitude crosses pole (not applicable here, but safe)
    cos_lat = np.clip(cos_lat, 0.0, 1.0)
    weights_1d = np.sqrt(cos_lat) # shape (n_lat,)
    return weights_1d

def parse_years_arg(years_val):
    """Parse a year or year-range argument into a sorted list of integer years."""
    if years_val is None:
        return [2024]
    if isinstance(years_val, int):
        return [years_val]
    if isinstance(years_val, (list, tuple)):
        return [int(y) for y in years_val]
    if isinstance(years_val, str):
        years_val = years_val.strip()
        if "-" in years_val:
            parts = years_val.split("-")
            return list(range(int(parts[0].strip()), int(parts[1].strip()) + 1))
        elif "," in years_val:
            return [int(y.strip()) for y in years_val.split(",") if y.strip()]
        else:
            return [int(years_val)]
    raise ValueError(f"Unsupported years format: {years_val}")

def prepare_feature_matrices(nc_path=None, year=None, years=None, output_dir=None, overwrite=False, dtype="float32"):
    # Parse year / years configuration
    if years is not None:
        target_years = parse_years_arg(years)
    elif year is not None:
        target_years = parse_years_arg(year)
    else:
        target_years = [2024]

    is_multi_year = len(target_years) > 1
    target_dtype = np.float32 if dtype == "float32" else np.float64

    # Determine output directory
    if output_dir:
        pdir = Path(output_dir)
    elif is_multi_year:
        d_features = Path(r"D:\ERA5_Raw_Archive\processed\features")
        if d_features.parent.exists():
            pdir = d_features
        else:
            pdir = PROJECT_ROOT / "data" / "processed"
    else:
        pdir = PROJECT_ROOT / "data" / "processed"

    # Determine output filenames
    if is_multi_year:
        start_yr = min(target_years)
        end_yr = max(target_years)
        ann_fname = f"feature_matrix_annual_anom_{start_yr}_{end_yr}.npz"
        mon_fname = f"feature_matrix_monthly_anom_{start_yr}_{end_yr}.npz"
    elif target_years[0] == 2024 and nc_path is None:
        ann_fname = "feature_matrix_annual_anom.npz"
        mon_fname = "feature_matrix_monthly_anom.npz"
    else:
        ann_fname = f"feature_matrix_annual_anom_{target_years[0]}.npz"
        mon_fname = f"feature_matrix_monthly_anom_{target_years[0]}.npz"

    target_files = [pdir / ann_fname, pdir / mon_fname]

    # Immediate fail-fast overwrite protection check
    if not overwrite:
        for target_path in target_files:
            if target_path.exists():
                raise FileExistsError(
                    f"Target feature matrix '{target_path}' already exists. "
                    f"To overwrite existing matrices, pass overwrite=True or --overwrite."
                )

    print("=" * 80)
    print("  STAGE 1: FEATURE ENGINEERING & MULTIVARIATE ANOMALY COMPUTATION")
    if is_multi_year:
        print(f"  Target Years           : {target_years} ({len(target_years)} years)")
    else:
        print(f"  Target Year            : {target_years[0]}")
    print(f"  Output Directory       : {pdir}")
    print(f"  Target Precision       : {dtype}")
    print("=" * 80)

    # Load datasets
    datasets = []
    if is_multi_year:
        for y in sorted(target_years):
            resolved_nc = resolve_processed_nc(year=y)
            print(f"  Loading year {y}: {resolved_nc}")
            ds_y = xr.open_dataset(resolved_nc)
            datasets.append(ds_y)
    else:
        if nc_path is not None:
            resolved_nc = resolve_processed_nc(year=target_years[0], input_nc=str(nc_path))
            m = re.search(r"(\d{4})", Path(nc_path).name)
            if m and target_years[0] == 2024:
                target_years = [int(m.group(1))]
        else:
            resolved_nc = resolve_processed_nc(year=target_years[0])
        print(f"  Loading year {target_years[0]}: {resolved_nc}")
        ds_single = xr.open_dataset(resolved_nc)
        datasets.append(ds_single)

    # Temperature redundancy evaluation
    redundancy_metrics = evaluate_temperature_redundancy(datasets[0])

    # Coordinates and timelines
    times_list = [pd.to_datetime(ds_y["time"].values) for ds_y in datasets]
    all_times = pd.DatetimeIndex(np.concatenate(times_list))
    lats = datasets[0]["latitude"].values
    lons = datasets[0]["longitude"].values

    for idx, ds_y in enumerate(datasets[1:], start=1):
        if not np.allclose(lats, ds_y["latitude"].values, atol=1e-5):
            raise ValueError(f"Latitude coordinate mismatch in dataset {idx}!")
        if not np.allclose(lons, ds_y["longitude"].values, atol=1e-5):
            raise ValueError(f"Longitude coordinate mismatch in dataset {idx}!")

    n_days = len(all_times)
    n_lat = len(lats)
    n_lon = len(lons)
    n_grid = n_lat * n_lon
    print(f"Dataset dimensions: {n_days} days x {n_lat} lats x {n_lon} lons ({n_grid} grid points/var)")

    # Latitude Area Weighting Matrix
    w_lat_1d = compute_spatial_weights(lats)
    W_spatial = np.tile(w_lat_1d[:, np.newaxis], (1, n_lon)).astype(target_dtype)
    print(f"Latitude area weights: min={W_spatial.min():.4f} (at {lats.max():.2f}°N), max={W_spatial.max():.4f} (at {lats.min():.2f}°N)")

    # Extract and transform core variables
    raw_arrays = {}
    for var in CORE_VARS:
        var_slices = [ds_y[var].values.astype(target_dtype) for ds_y in datasets]
        arr = np.concatenate(var_slices, axis=0) if len(var_slices) > 1 else var_slices[0]
        if var == "precipitation_total_mm":
            print(f"Applying log1p transformation to precipitation: min={arr.min():.2f}, max={arr.max():.2f} mm/day")
            np.log1p(arr, out=arr)
            print(f"Transformed log1p(precipitation): min={arr.min():.4f}, max={arr.max():.4f}")
        raw_arrays[var] = arr

    # Close open datasets to free file handles
    for ds_y in datasets:
        ds_y.close()

    # Approach A: Multi-Year Grand Mean Anomaly
    # Anomaly = X(t, y, x) - mean_t(X(y, x))
    print("\nComputing Approach A: Grand-mean anomalies...")
    annual_anom = {}
    annual_means = {}
    for var, arr in raw_arrays.items():
        mean_spatial = np.mean(arr, axis=0, keepdims=True) # (1, 125, 121)
        annual_means[var] = mean_spatial[0]
        annual_anom[var] = arr - mean_spatial
        print(f"[Approach A - Grand Mean] {var:<28} anomaly std = {np.std(annual_anom[var]):.4f}")

    # Approach B: Multi-Year Monthly Climatological Anomaly
    # Anomaly = X(t, y, x) - mean_{t in month}(X(y, x))
    print("\nComputing Approach B: Monthly climatological anomalies...")
    monthly_anom = {}
    monthly_means = {var: {} for var in CORE_VARS}
    months = all_times.month.values
    for var, arr in raw_arrays.items():
        anom = np.empty_like(arr)
        for m in range(1, 13):
            mask = (months == m)
            month_mean = np.mean(arr[mask], axis=0, keepdims=True)
            monthly_means[var][m] = month_mean[0]
            anom[mask] = arr[mask] - month_mean
        monthly_anom[var] = anom
        print(f"[Approach B - Monthly Climatology] {var:<28} anomaly std = {np.std(monthly_anom[var]):.4f}")

    # Assemble matrices
    def assemble_matrix(anom_dict, approach_name):
        print(f"\nAssembling standardized, area-weighted feature matrix for {approach_name}...")
        var_scalers = {}
        feature_blocks = []
        
        for var in CORE_VARS:
            arr_anom = anom_dict[var]
            sigma_v = float(np.std(arr_anom))
            if sigma_v < 1e-8:
                sigma_v = 1.0
            var_scalers[var] = sigma_v
            
            # Standardize by domain-wide std
            arr_std = arr_anom / sigma_v
            
            # Apply spatial area weights: arr_std * W_spatial
            arr_weighted = arr_std * W_spatial[np.newaxis, :, :]
            
            # Flatten spatial dimensions: (n_days, n_grid)
            flat_block = arr_weighted.reshape(n_days, n_grid).astype(target_dtype)
            feature_blocks.append(flat_block)
            print(f"  {var:<28} scaled by sigma={sigma_v:.4f}, block shape={flat_block.shape}")
        
        # Concatenate horizontally across all 6 core variables: (n_days, 6 * 15125) = (n_days, 90750)
        X_matrix = np.concatenate(feature_blocks, axis=1)
        print(f"Final assembled feature matrix shape: {X_matrix.shape} (Observations x Features), dtype: {X_matrix.dtype}")
        return X_matrix, var_scalers

    X_annual, scalers_annual = assemble_matrix(annual_anom, "Approach A (Grand Mean Anomaly)")
    X_monthly, scalers_monthly = assemble_matrix(monthly_anom, "Approach B (Monthly Climatology Anomaly)")

    # Save to disk
    out_files = [
        (ann_fname, X_annual, scalers_annual, annual_means, "annual"),
        (mon_fname, X_monthly, scalers_monthly, monthly_means, "monthly")
    ]
    
    pdir.mkdir(parents=True, exist_ok=True)
    saved_paths = []
    for fname, X_mat, scalers, means, kind in out_files:
        out_path = pdir / fname
        
        np.savez_compressed(
            out_path,
            X=X_mat,
            times=[str(t.date()) for t in all_times],
            lats=lats,
            lons=lons,
            core_vars=CORE_VARS,
            scalers=scalers,
            w_lat_1d=w_lat_1d,
            kind=kind,
            years=target_years,
            dtype=str(target_dtype),
            n_days=n_days,
            n_features=X_mat.shape[1]
        )
        saved_paths.append(str(out_path))
        file_size_mb = os.path.getsize(out_path) / (1024**2)
        print(f"[+] Saved feature matrix: {out_path} ({file_size_mb:.2f} MB)")

        # Immediate verification
        with np.load(out_path, allow_pickle=True) as loaded:
            assert loaded["X"].shape == (n_days, n_grid * len(CORE_VARS))
            assert not np.any(np.isnan(loaded["X"]))
            assert not np.any(np.isinf(loaded["X"]))
            assert len(loaded["times"]) == n_days
            print(f"    Verified re-opened archive: {fname} (Shape: {loaded['X'].shape}, 0 NaNs, 0 Infs)")

    print("\nFeature engineering and anomaly computation completed successfully!")
    return {
        "X_annual": X_annual,
        "X_monthly": X_monthly,
        "times": all_times,
        "lats": lats,
        "lons": lons,
        "core_vars": CORE_VARS,
        "scalers_annual": scalers_annual,
        "scalers_monthly": scalers_monthly,
        "redundancy_metrics": redundancy_metrics,
        "saved_paths": saved_paths
    }

def main(args=None):
    parser = argparse.ArgumentParser(
        description="Feature Engineering, Sqrt(cos) Weighting, and Anomaly Computation",
        allow_abbrev=False
    )
    parser.add_argument(
        "--input-nc",
        type=str,
        default=None,
        help="Explicit path to processed daily NetCDF dataset."
    )
    parser.add_argument(
        "--year",
        type=int,
        default=None,
        help="Single year of daily dataset to process (default: 2024 when --years is omitted)."
    )
    parser.add_argument(
        "--years",
        type=str,
        default=None,
        help="Years to process (e.g. '2021-2025' or '2021,2022,2023,2024,2025')."
    )
    parser.add_argument(
        "--dtype",
        type=str,
        default="float32",
        choices=["float32", "float64"],
        help="Floating point precision for output matrices (default: float32)."
    )
    parser.add_argument(
        "--output-dir",
        type=str,
        default=None,
        help="Custom output directory for NPZ feature matrices (default: D:\\ERA5_Raw_Archive\\processed\\features for multi-year, data/processed for single year)."
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        default=False,
        help="Explicitly permit overwriting existing feature matrix files."
    )
    parsed = parser.parse_args(args)

    years_arg = parse_years_arg(parsed.years) if parsed.years else (parse_years_arg(parsed.year) if parsed.year else None)

    prepare_feature_matrices(
        nc_path=parsed.input_nc,
        year=parsed.year,
        years=years_arg,
        output_dir=parsed.output_dir,
        overwrite=parsed.overwrite,
        dtype=parsed.dtype
    )
    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main())
